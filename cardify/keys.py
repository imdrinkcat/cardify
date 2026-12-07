"""Keyboard input from Linux evdev (/dev/input/event*), no third-party deps.

The CardputerZero keyboard (TCA8418 matrix) shows up as an evdev keyboard.
It has no arrow keys: Fn+F/X/Z/C = Up/Down/Left/Right. Depending on the
kernel keymap those combos arrive either as KEY_UP... directly or as
KEY_FN + letter; both are handled here.
"""

import fcntl
import os
import select
import struct

EVENT_FMT = "llHHi"  # struct input_event: timeval, type, code, value
EVENT_SIZE = struct.calcsize(EVENT_FMT)
EV_KEY = 1
EVIOCGRAB = 0x40044590

# linux/input-event-codes.h -> (name, char, shifted char)
_CODES = {
    1: ("ESC", None, None), 14: ("BACKSPACE", None, None), 15: ("TAB", None, None),
    28: ("ENTER", None, None), 57: ("SPACE", " ", " "), 96: ("ENTER", None, None),
    103: ("UP", None, None), 108: ("DOWN", None, None), 105: ("LEFT", None, None),
    106: ("RIGHT", None, None), 102: ("HOME", None, None), 107: ("END", None, None),
    104: ("PAGEUP", None, None), 109: ("PAGEDOWN", None, None), 111: ("DELETE", None, None),
    113: ("MUTE", None, None), 114: ("VOLDOWN", None, None), 115: ("VOLUP", None, None),
    163: ("NEXTSONG", None, None), 164: ("PLAYPAUSE", None, None), 165: ("PREVSONG", None, None),
    200: ("PLAYPAUSE", None, None), 201: ("PLAYPAUSE", None, None),
    12: ("-", "-", "_"), 13: ("=", "=", "+"), 26: ("[", "[", "{"), 27: ("]", "]", "}"),
    39: (";", ";", ":"), 40: ("'", "'", '"'), 41: ("`", "`", "~"), 43: ("\\", "\\", "|"),
    51: (",", ",", "<"), 52: (".", ".", ">"), 53: ("/", "/", "?"),
}
for _i, (_c, _s) in enumerate(zip("1234567890", "!@#$%^&*()")):
    _CODES[2 + _i] = (_c, _c, _s)
for _row, _start in (("qwertyuiop", 16), ("asdfghjkl", 30), ("zxcvbnm", 44)):
    for _i, _c in enumerate(_row):
        _CODES[_start + _i] = (_c, _c, _c.upper())

SHIFT = {42, 54}
CTRL = {29, 97}
ALT = {56, 100}
FN = {464, 0x1d0}
FN_ARROWS = {"f": "UP", "x": "DOWN", "z": "LEFT", "c": "RIGHT",
             "k": "HOME", "n": "END", "l": "PAGEUP", "m": "PAGEDOWN"}


class Key:
    __slots__ = ("name", "char", "ctrl")

    def __init__(self, name, char=None, ctrl=False):
        self.name = name
        self.char = char
        self.ctrl = ctrl

    def __repr__(self):
        return "Key(%r, %r)" % (self.name, self.char)


def find_keyboards():
    env = os.environ.get("CPZ_KEYBOARD")
    if env:
        return [p for p in env.split(",") if p]
    found = []
    try:
        with open("/proc/bus/input/devices") as f:
            blocks = f.read().split("\n\n")
    except OSError:
        blocks = []
    for b in blocks:
        handlers, ev, keybits = "", 0, ""
        for line in b.splitlines():
            if line.startswith("H: Handlers="):
                handlers = line.split("=", 1)[1]
            elif line.startswith("B: EV="):
                ev = int(line.split("=", 1)[1].strip(), 16)
            elif line.startswith("B: KEY="):
                keybits = line.split("=", 1)[1].strip()
        if "kbd" not in handlers or not ev & (1 << EV_KEY):
            continue
        # Require some letter keys so power buttons / HDMI-CEC are skipped.
        words = keybits.split()
        if not words:
            continue
        low = int(words[-1], 16)  # bits 0..63 (or 0..31 on 32-bit)
        if not low & (1 << 30):  # KEY_A
            continue
        for h in handlers.split():
            if h.startswith("event"):
                found.append("/dev/input/" + h)
    if not found:
        found = sorted(
            "/dev/input/" + n for n in os.listdir("/dev/input") if n.startswith("event")
        ) if os.path.isdir("/dev/input") else []
    return found


class KeyReader:
    def __init__(self, paths=None, grab=True):
        self.fds = []
        self.shift = self.ctrl = self.alt = self.fn = False
        for p in paths or find_keyboards():
            try:
                fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK)
            except OSError:
                continue
            if grab:
                try:
                    fcntl.ioctl(fd, EVIOCGRAB, 1)  # keep keys away from the launcher
                except OSError:
                    pass
            self.fds.append(fd)
        if not self.fds:
            raise RuntimeError("no readable keyboard in /dev/input (add user to 'input' group?)")

    def close(self):
        for fd in self.fds:
            try:
                fcntl.ioctl(fd, EVIOCGRAB, 0)
            except OSError:
                pass
            os.close(fd)
        self.fds = []

    def read(self, timeout):
        r, _, _ = select.select(self.fds, [], [], timeout)
        keys = []
        for fd in r:
            try:
                data = os.read(fd, EVENT_SIZE * 64)
            except (BlockingIOError, InterruptedError):
                continue
            for off in range(0, len(data) - EVENT_SIZE + 1, EVENT_SIZE):
                _s, _u, etype, code, value = struct.unpack_from(EVENT_FMT, data, off)
                if etype != EV_KEY:
                    continue
                k = self._translate(code, value)
                if k:
                    keys.append(k)
        return keys

    def _translate(self, code, value):
        down = value != 0
        if code in SHIFT:
            self.shift = down
            return None
        if code in CTRL:
            self.ctrl = down
            return None
        if code in ALT:
            self.alt = down
            return None
        if code in FN:
            self.fn = down
            return None
        if value == 0:  # release; 1 = press, 2 = autorepeat
            return None
        entry = _CODES.get(code)
        if not entry:
            return None
        name, char, shifted = entry
        if self.fn and name in FN_ARROWS:
            return Key(FN_ARROWS[name])
        if self.shift and shifted:
            char = shifted
        return Key(name, char, self.ctrl)
