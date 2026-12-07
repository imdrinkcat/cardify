"""Screens and rendering for the 320x170 CardputerZero display."""

import os
import time
import urllib.error

from PIL import Image, ImageDraw, ImageFont

from .display import HEIGHT, WIDTH
from .spotify_api import SpotifyError
from .worker import art_url

GREEN = (30, 215, 96)
BG = (18, 18, 18)
PANEL = (34, 34, 34)
FG = (255, 255, 255)
SUB = (179, 179, 179)
DIM = (110, 110, 110)
TRACK = (70, 70, 70)
RED = (240, 90, 90)
SEL = (52, 52, 52)

FONT_CANDIDATES = [
    os.environ.get("CPZ_FONT", ""),
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/msyh.ttc",
    "/System/Library/Fonts/PingFang.ttc",
]

_fonts = {}


def font(size):
    f = _fonts.get(size)
    if f:
        return f
    for path in FONT_CANDIDATES:
        if path and os.path.exists(path):
            try:
                f = ImageFont.truetype(path, size)
                break
            except OSError:
                continue
    else:
        try:
            f = ImageFont.load_default(size=size)
        except TypeError:
            f = ImageFont.load_default()
    _fonts[size] = f
    return f


def text_w(text, f):
    return f.getlength(text)


def ellipsize(text, f, width):
    if text_w(text, f) <= width:
        return text
    while text and text_w(text + "…", f) > width:
        text = text[:-1]
    return text + "…"


def fmt_ms(ms):
    s = max(0, int(ms or 0)) // 1000
    return "%d:%02d" % (s // 60, s % 60)


def artists_of(item):
    if not item:
        return ""
    if item.get("artists"):
        return ", ".join(a.get("name", "") for a in item["artists"])
    show = item.get("show") or {}
    return show.get("publisher") or show.get("name") or ""


def describe_error(e):
    if isinstance(e, SpotifyError):
        reason = (e.reason or "").upper()
        msg = e.message.lower()
        if e.status == 404 or reason == "NO_ACTIVE_DEVICE" or "no active device" in msg:
            return "No active device - press D"
        if reason == "PREMIUM_REQUIRED" or "premium" in msg:
            return "Spotify Premium required"
        if reason == "VOLUME_CONTROL_DISALLOW" or "volume" in msg:
            return "Volume is locked on this device"
        if e.status == 403:
            return "Not allowed: " + e.message
        if reason == "INVALID_GRANT" or "refresh token" in msg:
            return "Login expired - run auth.py again"
        return "Spotify %s: %s" % (e.status, e.message)
    if isinstance(e, (urllib.error.URLError, OSError)):
        return "Network error"
    return str(e)[:60]


def is_no_device(e):
    return isinstance(e, SpotifyError) and (
        e.status == 404 or (e.reason or "").upper() == "NO_ACTIVE_DEVICE")


# ------------------------------------------------------------------ drawing
def draw_marquee(img, text, f, x, y, w, color, t):
    """Draws text clipped to width w, scrolling if too long. Returns True if animating."""
    tw = text_w(text, f)
    d = ImageDraw.Draw(img)
    if tw <= w:
        d.text((x, y), text, font=f, fill=color)
        return False
    h = f.size + 6
    strip = Image.new("RGB", (int(w), h), BG)
    sd = ImageDraw.Draw(strip)
    gap = 40
    period = tw + gap
    off = 0 if t < 2.0 else ((t - 2.0) * 28) % period
    sd.text((-off, 0), text, font=f, fill=color)
    sd.text((-off + period, 0), text, font=f, fill=color)
    img.paste(strip, (int(x), int(y)))
    return True


def icon_play(d, cx, cy, s, fill):
    d.polygon([(cx - s * 0.4, cy - s * 0.55), (cx - s * 0.4, cy + s * 0.55), (cx + s * 0.6, cy)], fill=fill)


def icon_pause(d, cx, cy, s, fill):
    bw = s * 0.3
    d.rectangle([cx - s * 0.45, cy - s * 0.5, cx - s * 0.45 + bw, cy + s * 0.5], fill=fill)
    d.rectangle([cx + s * 0.45 - bw, cy - s * 0.5, cx + s * 0.45, cy + s * 0.5], fill=fill)


def icon_skip(d, cx, cy, s, fill, forward=True):
    k = 1 if forward else -1
    d.polygon([(cx - k * s * 0.5, cy - s * 0.5), (cx - k * s * 0.5, cy + s * 0.5),
               (cx + k * s * 0.3, cy)], fill=fill)
    x = cx + k * s * 0.35
    d.rectangle([min(x, x + k * s * 0.15), cy - s * 0.5, max(x, x + k * s * 0.15), cy + s * 0.5], fill=fill)


def icon_heart(d, cx, cy, s, fill, outline):
    r = s * 0.28
    pts = [(cx, cy + s * 0.45), (cx - s * 0.5, cy - s * 0.02), (cx + s * 0.5, cy - s * 0.02)]
    if fill:
        d.ellipse([cx - s * 0.5, cy - s * 0.4, cx - s * 0.5 + 2 * r, cy - s * 0.4 + 2 * r], fill=fill)
        d.ellipse([cx + s * 0.5 - 2 * r, cy - s * 0.4, cx + s * 0.5, cy - s * 0.4 + 2 * r], fill=fill)
        d.polygon(pts, fill=fill)
    else:
        d.arc([cx - s * 0.5, cy - s * 0.4, cx - s * 0.5 + 2 * r, cy - s * 0.4 + 2 * r], 150, 360, fill=outline)
        d.arc([cx + s * 0.5 - 2 * r, cy - s * 0.4, cx + s * 0.5, cy - s * 0.4 + 2 * r], 180, 30, fill=outline)
        d.line([pts[1], pts[0], pts[2]], fill=outline)


def icon_speaker(d, x, y, fill):
    d.rectangle([x, y + 3, x + 2, y + 7], fill=fill)
    d.polygon([(x + 2, y + 3), (x + 6, y), (x + 6, y + 10), (x + 2, y + 7)], fill=fill)


# ------------------------------------------------------------- button bar
# Number keys 3..9 sit right below the screen. The x centres of 4..8 match
# the CardputerZero Template nav bar (32px buttons, space-between over 304px,
# shifted by {30, 17, 2, -15, -30}); 3 and 9 fall on the screen corners, so
# they get small corner icons and switch tabs.
BAR_H = 24
BAR_Y = HEIGHT - BAR_H
SLOT_X = (54, 109, 162, 213, 266)
SLOT_KEYS = ("4", "5", "6", "7", "8")
SLOT_HALF = 23
CORNER_L = (2, 27)  # key 3
CORNER_R = (WIDTH - 27, WIDTH - 2)  # key 9
TAB_PREV, TAB_NEXT = "3", "9"


class Btn:
    __slots__ = ("label", "icon", "action", "keys", "active", "enabled", "key_label")

    def __init__(self, label="", action=None, icon=None, keys=(), active=False, enabled=True,
                 key_label=None):
        self.label = label
        self.icon = icon
        self.action = action
        self.keys = keys  # extra keys (letters / arrows) that trigger this button
        self.active = active
        self.enabled = enabled
        self.key_label = key_label  # None: slot digit, "": no tag


def draw_icon(d, name, cx, cy, color):
    if name == "prev":
        icon_skip(d, cx, cy, 11, color, forward=False)
    elif name == "next":
        icon_skip(d, cx, cy, 11, color, forward=True)
    elif name == "play":
        icon_play(d, cx + 1, cy, 12, color)
    elif name == "pause":
        icon_pause(d, cx, cy, 11, color)
    elif name == "heart":
        icon_heart(d, cx, cy + 1, 14, None, color)
    elif name == "heart_on":
        icon_heart(d, cx, cy + 1, 14, color, color)
    elif name == "up":
        d.polygon([(cx - 6, cy + 3), (cx + 6, cy + 3), (cx, cy - 4)], fill=color)
    elif name == "down":
        d.polygon([(cx - 6, cy - 3), (cx + 6, cy - 3), (cx, cy + 4)], fill=color)


def draw_bar(d, buttons, flash=None, corners=None):
    """buttons: 5 Btn/None over keys 4..8. corners: None (hidden), True or False (dimmed)."""
    d.rectangle([0, BAR_Y, WIDTH, HEIGHT], fill=(8, 8, 8))
    y0, y1 = BAR_Y + 2, HEIGHT - 2
    cy = (y0 + y1) / 2
    for i, b in enumerate(buttons):
        if b is None:
            continue
        cx = SLOT_X[i]
        x0, x1 = cx - SLOT_HALF, cx + SLOT_HALF
        hot = flash == i and b.enabled
        d.rounded_rectangle([x0, y0, x1, y1], radius=5, fill=GREEN if hot else PANEL,
                            outline=GREEN if (b.active and not hot) else None)
        if hot:
            color = BG
        elif not b.enabled:
            color = TRACK
        elif b.active:
            color = GREEN
        else:
            color = FG
        kl = SLOT_KEYS[i] if b.key_label is None else b.key_label
        tag_w = text_w(kl, font(8)) + 1 if kl else 0
        if kl:
            d.text((x0 + 3, y0), kl, font=font(8), fill=BG if hot else DIM)
        left = x0 + 3 + tag_w  # label is centred in the space right of the key tag
        avail = x1 - 2 - left
        if b.icon:
            draw_icon(d, b.icon, left + avail / 2, cy, color)
        else:
            for size in (11, 10, 9):
                f = font(size)
                if text_w(b.label, f) <= avail:
                    break
            label = ellipsize(b.label, f, avail)
            d.text((left + (avail - text_w(label, f)) / 2, cy - size * 0.72), label, font=f, fill=color)
    if corners is None:
        return
    for side, (x0, x1), key in (("L", CORNER_L, TAB_PREV), ("R", CORNER_R, TAB_NEXT)):
        hot = flash == side and corners
        d.rounded_rectangle([x0, y0, x1, y1], radius=5, fill=GREEN if hot else PANEL)
        col = BG if hot else (SUB if corners else TRACK)
        d.text((x0 + 3, y0), key, font=font(8), fill=BG if hot else (DIM if corners else TRACK))
        mx = (x0 + x1) / 2 + 2
        k = -1 if side == "L" else 1
        d.polygon([(mx - 3 * k, cy - 5), (mx - 3 * k, cy + 5), (mx + 3 * k, cy)], fill=col)


def header(d, app, title, context="", right="", context_color=FG):
    """Tab name (green) + context on the left; count and tab dots on the right."""
    d.rectangle([0, 0, WIDTH, 18], fill=PANEL)
    x = WIDTH - 6
    if not app.overlays:
        for j in reversed(range(len(app.tabs))):
            d.ellipse([x - 4, 7, x, 11], fill=GREEN if j == app.tab else TRACK)
            x -= 7
        x -= 3
    if right:
        rw = text_w(right, font(10))
        d.text((x - rw, 4), right, font=font(10), fill=SUB)
        x -= rw + 6
    if app.toast:
        d.text((6, 2), ellipsize(app.toast, font(12), x - 8), font=font(12),
               fill=RED if app.toast_err else GREEN)
        return
    d.text((6, 2), title, font=font(12), fill=GREEN)
    tx = 6 + text_w(title, font(12)) + 7
    if context:
        d.text((tx, 2), ellipsize(context, font(12), x - tx - 2), font=font(12), fill=context_color)


# ------------------------------------------------------------------ app
class App:
    def __init__(self, sp, worker):
        self.sp = sp
        self.w = worker
        self.running = True
        self.state = None
        self.state_t = 0.0
        self.got_state = False
        self.poll_error = None
        self.toast = None
        self.toast_err = False
        self.toast_until = 0.0
        self.dirty = True
        self.last_frame = 0.0
        self.animating = False
        self.pending_vol = None
        self.vol_deadline = 0.0
        self.saved = {}
        self.mute_restore = None
        self.last_device_id = None
        self.track_uri = None
        self.track_t0 = time.monotonic()
        self.flash_slot = None
        self.flash_until = 0.0
        self.overlays = []  # modal screens on top of the tabs (help)
        self.tabs = [NowPlaying(self, "player"), NowPlaying(self, "mode"), QueueTab(self),
                     playlists_tab(self), SearchTab(self), devices_tab(self)]
        self.tab = 0

    # navigation ---------------------------------------------------------
    @property
    def screen(self):
        return self.overlays[-1] if self.overlays else self.tabs[self.tab]

    def switch(self, i):
        self.overlays.clear()
        self.tab = i % len(self.tabs)
        self.tabs[self.tab].on_enter()
        self.dirty = True

    def go(self, name):
        self.switch([t.tab_name for t in self.tabs].index(name))
        return self.tabs[self.tab]

    def home(self):
        self.switch(0)

    def push(self, s):
        self.overlays.append(s)
        self.dirty = True

    def pop(self):
        if self.overlays:
            self.overlays.pop()
        self.dirty = True

    def notify(self, msg, err=False, secs=2.5):
        self.toast, self.toast_err = msg, err
        self.toast_until = time.monotonic() + secs
        self.dirty = True

    def error(self, e):
        self.notify(describe_error(e), err=True, secs=3.5)

    def flash(self, slot):
        self.flash_slot = slot
        self.flash_until = time.monotonic() + 0.18
        self.dirty = True

    # api helpers (callables run on the worker thread) -------------------
    def call(self, fn, ok_msg=None, on_ok=None, on_err=None):
        def ok(res):
            if ok_msg:
                self.notify(ok_msg)
            if on_ok:
                on_ok(res)

        self.w.submit(fn, ok, on_err or self.error)

    def play_anywhere(self, **kw):
        """Start playback; if no device is active, fall back to a known device."""
        sp, last = self.sp, self.last_device_id

        def run():
            try:
                return sp.play(**kw)
            except SpotifyError as e:
                if not is_no_device(e):
                    raise
                devs = sp.devices()
                if not devs:
                    raise SpotifyError(404, "No devices. Open Spotify on a phone/PC", "NO_ACTIVE_DEVICE")
                ids = [d["id"] for d in devs]
                target = last if last in ids else ids[0]
                return sp.play(device_id=target, **kw)

        return run

    # state ---------------------------------------------------------------
    def progress(self, now=None):
        st = self.state
        if not st:
            return 0
        p = st.get("progress_ms") or 0
        if st.get("is_playing"):
            p += int(((now or time.monotonic()) - self.state_t) * 1000)
        dur = (st.get("item") or {}).get("duration_ms") or 0
        return min(p, dur) if dur else p

    def item(self):
        return (self.state or {}).get("item")

    def device(self):
        return (self.state or {}).get("device")

    def volume(self):
        if self.pending_vol is not None:
            return self.pending_vol
        dev = self.device()
        return dev.get("volume_percent") if dev else None

    def patch(self, **kw):
        if not self.state:
            return
        self.state = dict(self.state)
        self.state["progress_ms"] = self.progress()
        self.state_t = time.monotonic()
        self.state.update(kw)
        self.dirty = True

    def _on_state(self, st, t):
        self.got_state = True
        self.poll_error = None
        if self.pending_vol is not None and st and st.get("device"):
            st["device"] = dict(st["device"], volume_percent=self.pending_vol)
        self.state, self.state_t = st, t
        dev = (st or {}).get("device") or {}
        if dev.get("id"):
            self.last_device_id = dev["id"]
        uri = ((st or {}).get("item") or {}).get("uri")
        if uri != self.track_uri:
            self.track_uri = uri
            self.track_t0 = time.monotonic()
            if uri and uri not in self.saved and uri.startswith("spotify:track:"):
                sp = self.sp
                self.w.submit(lambda: sp.is_saved(uri),
                              lambda v: self.saved.__setitem__(uri, v), lambda e: None, repoll=False)
        self.dirty = True

    # main loop hooks -------------------------------------------------------
    def wait_time(self):
        if self.animating or self.pending_vol is not None or self.flash_slot is not None:
            return 0.08
        return 0.25

    GOTO = {"q": "Queue", "p": "Lists", "d": "Devices", "s": "Search", "/": "Search"}

    def on_key(self, k):
        self.dirty = True
        if k.ctrl and k.name == "c":
            self.running = False
            return
        scr = self.screen
        if self.overlays:
            if not scr.press(k):
                scr.on_key(k)
            return
        if not scr.text_input:
            n = k.name
            if n in (TAB_PREV, TAB_NEXT):
                self.flash("L" if n == TAB_PREV else "R")
                self.switch(self.tab + (-1 if n == TAB_PREV else 1))
                return
            if n in self.GOTO:
                tab = self.go(self.GOTO[n])
                if self.GOTO[n] == "Search":
                    tab.start_edit()
                return
            if n in ("h", "?"):
                self.push(HelpScreen(self))
                return
            if n in ("ESC", "BACKSPACE") and self.tab != 0:
                self.home()
                return
        if scr.press(k):
            return
        scr.on_key(k)

    def frame(self, now):
        for kind, a, b in self.w.drain():
            if kind == "state":
                self._on_state(a, b)
            elif kind == "poll_error":
                self.poll_error = describe_error(a)
                self.got_state = True
                self.dirty = True
            elif kind == "error":
                self.error(a)
            elif kind == "call":
                a(b)
                self.dirty = True
            elif kind == "art":
                self.dirty = True
        if self.pending_vol is not None and now >= self.vol_deadline:
            v, sp = self.pending_vol, self.sp
            self.pending_vol = None
            if self.state and self.state.get("device"):
                self.state = dict(self.state, device=dict(self.state["device"], volume_percent=v))
            self.call(lambda: sp.volume(v))
        if self.toast and now > self.toast_until:
            self.toast = None
            self.dirty = True
        if self.flash_slot is not None and now > self.flash_until:
            self.flash_slot = None
            self.dirty = True
        interval = 0.08 if self.animating else 1.0
        if not self.dirty and now - self.last_frame < interval:
            return None
        self.dirty = False
        self.last_frame = now
        img = Image.new("RGB", (WIDTH, HEIGHT), BG)
        scr = self.screen
        self.animating = bool(scr.draw(img, now))
        corners = None if self.overlays else not scr.text_input
        draw_bar(ImageDraw.Draw(img), scr.buttons(), self.flash_slot, corners)
        return img


class Screen:
    tab_name = ""
    text_input = False  # when True, digit keys type instead of pressing buttons

    def __init__(self, app):
        self.app = app

    def on_enter(self):
        """Called when its tab becomes visible."""

    def buttons(self):
        """Five Btn (or None) for the slots above keys 4..8."""
        return [None] * 5

    def hidden_buttons(self):
        """Buttons not on screen whose letter shortcuts should still work."""
        return []

    def press(self, k):
        """Runs the button bound to key k. Returns True if one matched."""
        for i, b in enumerate(self.buttons()):
            if b is None:
                continue
            if (k.name == SLOT_KEYS[i] and not self.text_input) or k.name in b.keys:
                if b.enabled and b.action:
                    self.app.flash(i)
                    b.action()
                return True
        for b in self.hidden_buttons():
            if b and k.name in b.keys and b.enabled and b.action:
                b.action()
                return True
        return False

    def on_key(self, k):
        pass

    def draw(self, img, now):
        return False


NAV_UP = ("UP", "f")
NAV_DOWN = ("DOWN", "x")
NAV_LEFT = ("LEFT", "z")
NAV_RIGHT = ("RIGHT", "c")


class NowPlaying(Screen):
    """Two tabs share this view: 'player' (transport + volume) and 'mode'."""

    def __init__(self, app, mode):
        super().__init__(app)
        self.mode = mode
        self.tab_name = "Player" if mode == "player" else "Mode"

    # actions ---------------------------------------------------------------
    def toggle_play(self):
        app, sp, st = self.app, self.app.sp, self.app.state
        if st and st.get("device") and st.get("is_playing"):
            app.patch(is_playing=False)
            app.call(lambda: sp.pause())
        elif st and st.get("device"):
            app.patch(is_playing=True)
            app.call(lambda: sp.play())
        else:
            app.notify("Resuming…")
            app.call(app.play_anywhere(), on_err=self._no_device)

    def next(self):
        self.app.patch(progress_ms=0)
        sp = self.app.sp
        self.app.call(lambda: sp.next())

    def prev(self):
        self.app.patch(progress_ms=0)
        sp = self.app.sp
        self.app.call(lambda: sp.previous())

    def seek(self, delta):
        app, sp = self.app, self.app.sp
        if app.state and app.state.get("item"):
            pos = max(0, app.progress() + delta)
            app.patch(progress_ms=pos)
            app.call(lambda: sp.seek(pos))

    def mute(self):
        v = self.app.volume()
        if v is None:
            return
        if v > 0:
            self.app.mute_restore = v
            self._vol(-v)
        else:
            self._vol(self.app.mute_restore or 40)

    def shuffle(self):
        app, sp, st = self.app, self.app.sp, self.app.state
        if not st:
            return
        new = not st.get("shuffle_state")
        app.patch(shuffle_state=new)
        app.call(lambda: sp.shuffle(new), "Shuffle on" if new else "Shuffle off")

    def repeat(self):
        app, sp, st = self.app, self.app.sp, self.app.state
        if not st:
            return
        order = ["off", "context", "track"]
        cur = st.get("repeat_state", "off")
        new = order[(order.index(cur) + 1) % 3 if cur in order else 0]
        app.patch(repeat_state=new)
        app.call(lambda: sp.repeat(new),
                 {"off": "Repeat off", "context": "Repeat all", "track": "Repeat one"}[new])

    def like(self):
        app, sp = self.app, self.app.sp
        uri = (app.item() or {}).get("uri")
        if not uri or not uri.startswith("spotify:track:"):
            return
        new = not app.saved.get(uri, False)
        app.saved[uri] = new
        app.call(lambda: sp.set_saved(uri, new), "Added to Liked Songs" if new else "Removed from Liked",
                 on_err=lambda e: (app.saved.__setitem__(uri, not new), app.error(e)))

    def _no_device(self, e):
        if is_no_device(e):
            self.app.go("Devices")
            self.app.notify("Pick a device to play on")
        else:
            self.app.error(e)

    def _vol(self, delta):
        app = self.app
        dev = app.device()
        if not dev:
            app.notify("No active device - see Devices tab", err=True)
            return
        if dev.get("supports_volume") is False:
            app.notify("Volume is locked on this device", err=True)
            return
        v = app.volume()
        v = max(0, min(100, (v if v is not None else 50) + delta))
        app.pending_vol = v
        app.vol_deadline = time.monotonic() + 0.3

    # buttons ---------------------------------------------------------------
    def _sets(self):
        app = self.app
        st = app.state or {}
        playing = bool(st.get("is_playing"))
        uri = (app.item() or {}).get("uri") or ""
        liked = app.saved.get(uri, False)
        rep = st.get("repeat_state", "off")
        has_dev = bool(st.get("device"))
        has_item = bool(app.item())
        player = [
            Btn(icon="prev", action=self.prev, keys=NAV_LEFT + ("PREVSONG",), enabled=has_dev),
            Btn(icon="pause" if playing else "play", action=self.toggle_play,
                keys=("SPACE", "ENTER", "PLAYPAUSE"), active=playing),
            Btn(icon="next", action=self.next, keys=NAV_RIGHT + ("NEXTSONG",), enabled=has_dev),
            Btn(icon="heart_on" if liked else "heart", action=self.like, keys=("l",),
                active=liked, enabled=uri.startswith("spotify:track:")),
            Btn("Queue", lambda: app.go("Queue")),
        ]
        mode = [
            Btn("Shuf", self.shuffle, keys=("u",), active=bool(st.get("shuffle_state")), enabled=has_dev),
            Btn("Rep1" if rep == "track" else "Rep", self.repeat, keys=("r",),
                active=rep != "off", enabled=has_dev),
            Btn("-10s", lambda: self.seek(-10000), keys=(",",), enabled=has_item),
            Btn("+10s", lambda: self.seek(10000), keys=(".",), enabled=has_item),
            Btn("Help", lambda: app.push(HelpScreen(app))),
        ]
        # No on-screen volume buttons; F/X (Fn+arrows) and media keys still work.
        volume = [
            Btn("Vol-", lambda: self._vol(-5), keys=NAV_DOWN + ("-", "VOLDOWN"), enabled=has_dev),
            Btn("Vol+", lambda: self._vol(+5), keys=NAV_UP + ("=", "VOLUP"), enabled=has_dev),
        ]
        shown, other = (player, mode) if self.mode == "player" else (mode, player)
        return shown, other + volume

    def buttons(self):
        return self._sets()[0]

    def hidden_buttons(self):
        return self._sets()[1]

    def on_key(self, k):
        if k.name in ("m", "MUTE"):
            self.mute()
        elif k.name == "ESC":  # only reached on the first tab
            self.app.running = False

    # drawing ---------------------------------------------------------------
    def draw(self, img, now):
        app = self.app
        d = ImageDraw.Draw(img)
        st = app.state
        dev = app.device()
        anim = False

        if app.poll_error:
            ctx, color = app.poll_error, RED
        elif dev:
            ctx, color = dev.get("name", ""), FG
        elif not app.got_state:
            ctx, color = "Connecting…", SUB
        else:
            ctx, color = "No active device", SUB
        header(d, app, self.tab_name, ctx, context_color=color)

        item = app.item()
        ax, ay, asz = 8, 24, 88
        art = app.w.art_cache.get(art_url(st)) if st else None
        if art:
            if art.size != (asz, asz):
                art = art.resize((asz, asz))
            img.paste(art, (ax, ay))
        else:
            d.rectangle([ax, ay, ax + asz - 1, ay + asz - 1], fill=PANEL)
            d.ellipse([ax + 28, ay + 50, ax + 44, ay + 62], fill=DIM)
            d.rectangle([ax + 42, ay + 22, ax + 45, ay + 56], fill=DIM)
            d.polygon([(ax + 45, ay + 22), (ax + 60, ay + 30), (ax + 60, ay + 36), (ax + 45, ay + 28)], fill=DIM)

        tx, tw = 106, WIDTH - 112
        if item:
            t = now - app.track_t0
            anim |= draw_marquee(img, item.get("name", ""), font(17), tx, 23, tw, FG, t)
            d.text((tx, 47), ellipsize(artists_of(item), font(13), tw), font=font(13), fill=SUB)
            album = (item.get("album") or {}).get("name") or (item.get("show") or {}).get("name") or ""
            d.text((tx, 66), ellipsize(album, font(11), tw), font=font(11), fill=DIM)
            cx = tx
            chips = []
            if not st.get("is_playing"):
                chips.append(("Paused", SUB))
            if app.saved.get(item.get("uri"), False):
                chips.append(("Liked", GREEN))
            if st.get("shuffle_state"):
                chips.append(("Shuffle", GREEN))
            rep = st.get("repeat_state", "off")
            if rep != "off":
                chips.append(("Repeat 1" if rep == "track" else "Repeat", GREEN))
            for label, ccol in chips:
                w = text_w(label, font(10)) + 10
                if cx + w > WIDTH - 6:
                    break
                d.rounded_rectangle([cx, 90, cx + w, 104], radius=7, outline=ccol)
                d.text((cx + 5, 90), label, font=font(10), fill=ccol)
                cx += w + 4
        elif app.got_state:
            d.text((tx, 28), "Nothing playing", font=font(16), fill=FG)
            d.text((tx, 52), "Press 9 to reach the", font=font(12), fill=SUB)
            d.text((tx, 68), "Devices tab", font=font(12), fill=SUB)

        # progress + volume
        dur = (item or {}).get("duration_ms") or 0
        pos = app.progress(now)
        py = 119
        d.rounded_rectangle([8, py, WIDTH - 8, py + 4], radius=2, fill=TRACK)
        if dur:
            px = 8 + (WIDTH - 16) * min(1.0, pos / dur)
            d.rounded_rectangle([8, py, max(10, px), py + 4], radius=2,
                                fill=GREEN if st.get("is_playing") else SUB)
            d.ellipse([px - 4, py - 2, px + 4, py + 6], fill=FG)
            d.text((8, py + 6), fmt_ms(pos), font=font(10), fill=SUB)
            right = "-" + fmt_ms(dur - pos)
            d.text((WIDTH - 8 - text_w(right, font(10)), py + 6), right, font=font(10), fill=SUB)
        vol = app.volume()
        if vol is not None:
            vx, vy = WIDTH // 2 - 30, py + 9
            icon_speaker(d, vx, vy, SUB)
            d.rectangle([vx + 12, vy + 4, vx + 52, vy + 6], fill=TRACK)
            d.rectangle([vx + 12, vy + 4, vx + 12 + 40 * vol / 100, vy + 6],
                        fill=GREEN if app.pending_vol is not None else SUB)
            d.text((vx + 56, py + 6), "%d" % vol, font=font(10),
                   fill=GREEN if app.pending_vol is not None else SUB)
        return anim


class ListScreen(Screen):
    ROW_H = 25
    TOP = 20

    def __init__(self, app, name, loader=None, row=None, on_enter=None, empty="Nothing here",
                 enter_label="Play", extra="page", reload_on_enter=False):
        super().__init__(app)
        self.tab_name = name
        self.loader = loader  # offset -> (items, has_more); runs on the worker thread
        self.row = row
        self.on_select = on_enter
        self.empty = empty
        self.enter_label = enter_label
        self.extra = extra  # Btn for the right-most slot, "page" or None
        self.reload_on_enter = reload_on_enter
        self.items = []
        self.sel = 0
        self.top = 0
        self.loaded = False
        self.loading = False
        self.has_more = False
        self.err = None

    @property
    def rows(self):
        return (BAR_Y - self.TOP) // self.ROW_H

    def on_enter(self):
        if self.loader and (self.reload_on_enter or not self.loaded):
            self.reload()

    def reload(self):
        if self.loading:
            return
        self.loaded = True
        self.items, self.sel, self.top = [], 0, 0
        self._load(0)

    def _load(self, offset):
        if self.loading or not self.loader:
            return
        self.loading = True
        self.err = None

        def ok(res):
            items, more = res
            self.items = self.items + list(items)
            self.has_more = more
            self.loading = False
            self.sel = min(self.sel, max(0, len(self.items) - 1))

        def err(e):
            self.loading = False
            self.err = describe_error(e)

        loader = self.loader
        self.app.w.submit(lambda: loader(offset), ok, err, repoll=False)

    def move(self, delta):
        if not self.items:
            return
        self.sel = max(0, min(len(self.items) - 1, self.sel + delta))
        if self.sel < self.top:
            self.top = self.sel
        if self.sel >= self.top + self.rows:
            self.top = self.sel - self.rows + 1
        if self.has_more and self.sel >= len(self.items) - 3:
            self._load(len(self.items))

    def select(self):
        if self.items and self.on_select:
            self.on_select(self.items[self.sel])

    def buttons(self):
        has = bool(self.items)
        if self.extra == "page":
            extra = Btn("Pg", lambda: self.move(self.rows), keys=NAV_RIGHT + ("PAGEDOWN",),
                        enabled=has and self.top + self.rows < len(self.items))
        else:
            extra = self.extra
        return [
            Btn("Reload", self.reload, keys=("r",), enabled=self.loader is not None and not self.loading),
            Btn(icon="up", action=lambda: self.move(-1), keys=NAV_UP, enabled=has and self.sel > 0),
            Btn(self.enter_label, self.select, keys=("ENTER", "SPACE"), enabled=has),
            Btn(icon="down", action=lambda: self.move(1), keys=NAV_DOWN,
                enabled=has and (self.sel < len(self.items) - 1)),
            extra,
        ]

    def hidden_buttons(self):
        return [Btn("PgUp", lambda: self.move(-self.rows), keys=NAV_LEFT + ("PAGEUP",)),
                Btn("PgDn", lambda: self.move(self.rows), keys=NAV_RIGHT + ("PAGEDOWN",))]

    def context(self):
        return ""

    def draw_header(self, d):
        count = "%d/%d" % (self.sel + 1, len(self.items)) if self.items else ""
        header(d, self.app, self.tab_name, self.context(), count, context_color=SUB)

    def draw(self, img, now):
        d = ImageDraw.Draw(img)
        self.draw_header(d)
        y0 = self.TOP
        if not self.items:
            msg = self.err or ("Loading…" if self.loading else self.empty)
            d.text((12, y0 + 30), msg, font=font(13), fill=RED if self.err else SUB)
        for i in range(self.top, min(len(self.items), self.top + self.rows)):
            y = y0 + (i - self.top) * self.ROW_H
            primary, secondary, mark = self.row(self.items[i])
            if i == self.sel:
                d.rectangle([0, y, WIDTH, y + self.ROW_H - 1], fill=SEL)
                d.rectangle([0, y, 2, y + self.ROW_H - 1], fill=GREEN)
            x = 10
            if mark:
                d.ellipse([8, y + 9, 15, y + 16], fill=mark)
                x = 22
            d.text((x, y), ellipsize(primary, font(12), WIDTH - x - 8), font=font(12),
                   fill=GREEN if mark == GREEN else FG)
            d.text((x, y + self.ROW_H - 12), ellipsize(secondary, font(10), WIDTH - x - 8),
                   font=font(10), fill=SUB)
        return False


class QueueTab(ListScreen):
    """Now playing + up next. Jump = skip forward until that track plays."""

    MAX_SKIP = 20

    def __init__(self, app):
        super().__init__(app, "Queue", self._fetch, self._row, self._jump,
                         empty="Queue is empty", enter_label="Jump", reload_on_enter=True)
        self.seen_uri = None

    def _fetch(self, offset):
        r = self.app.sp.queue()
        items = []
        cur = r.get("currently_playing")
        if cur:
            items.append((0, cur))
        items += [(k + 1, it) for k, it in enumerate(r.get("queue") or []) if it]
        return items, False

    @staticmethod
    def _row(entry):
        k, it = entry
        who = artists_of(it)
        if k == 0:
            return it.get("name", ""), "Now playing · " + who, GREEN
        return it.get("name", ""), ("Next" if k == 1 else "+%d" % k) + " · " + who, None

    def _jump(self, entry):
        k, it = entry
        app = self.app
        if k == 0:
            app.home()
            return
        n = min(k, self.MAX_SKIP)
        sp = app.sp

        def run():
            for j in range(n):
                sp.next()
                if j < n - 1:
                    time.sleep(0.25)  # keep the skips in order on the device

        app.notify("Skipping to " + it.get("name", ""))
        app.call(run, on_ok=lambda _: app.w.poll_soon(0.2))
        app.home()

    def reload(self):
        self.seen_uri = self.app.track_uri
        super().reload()

    def draw(self, img, now):
        # refresh when the song changes while the queue is on screen
        if self.loaded and not self.loading and self.app.track_uri != self.seen_uri:
            self.reload()
        return super().draw(img, now)


def devices_tab(app):
    sp = app.sp

    def load(offset):
        return sp.devices(), False

    def row(dev):
        bits = [dev.get("type", "")]
        if dev.get("volume_percent") is not None:
            bits.append("vol %d%%" % dev["volume_percent"])
        if dev.get("is_active"):
            bits.insert(0, "Playing here")
        if dev.get("is_restricted"):
            bits.append("restricted")
        return dev.get("name", "?"), " · ".join(b for b in bits if b), GREEN if dev.get("is_active") else DIM

    def enter(dev):
        did = dev["id"]
        app.notify("Switching to " + dev.get("name", ""))
        app.call(lambda: sp.transfer(did, True), on_ok=lambda _: app.w.poll_soon(0.8))
        app.home()

    return ListScreen(app, "Devices", load, row, enter, empty="No devices. Open Spotify on phone/PC",
                      enter_label="Use", extra=None, reload_on_enter=True)


def playlists_tab(app):
    sp = app.sp

    def load(offset):
        r = sp.playlists(offset)
        return [p for p in r.get("items", []) if p], bool(r.get("next"))

    def row(p):
        total = (p.get("tracks") or p.get("items") or {}).get("total")
        owner = (p.get("owner") or {}).get("display_name") or ""
        sec = " · ".join(x for x in ["%s tracks" % total if total is not None else "", owner] if x)
        return p.get("name") or "(untitled)", sec, None

    def enter(p):
        app.notify("Playing " + (p.get("name") or ""))
        app.call(app.play_anywhere(context_uri=p["uri"]))
        app.home()

    return ListScreen(app, "Lists", load, row, enter, empty="No playlists")


class SearchTab(ListScreen):
    TOP = 40
    ROW_H = 26

    def __init__(self, app):
        super().__init__(app, "Search", None, self._row, self._play, empty="Press 4 to type a search")
        self.query = ""
        self.editing = False

    @property
    def text_input(self):
        return self.editing

    @staticmethod
    def _row(t):
        album = (t.get("album") or {}).get("name", "")
        return t.get("name", ""), " · ".join(x for x in [artists_of(t), album] if x), None

    def _play(self, t):
        album_uri = (t.get("album") or {}).get("uri")
        kw = {"context_uri": album_uri, "offset_uri": t["uri"]} if album_uri else {"uris": [t["uri"]]}
        self.app.notify("Playing " + t.get("name", ""))
        self.app.call(self.app.play_anywhere(**kw))
        self.app.home()

    def _queue(self):
        if not self.items:
            return
        t = self.items[self.sel]
        sp = self.app.sp
        self.app.call(lambda: sp.add_to_queue(t["uri"]), "Queued: " + t.get("name", ""))

    def _submit(self):
        q = self.query.strip()
        if not q:
            return
        sp = self.app.sp
        self.loader = lambda offset: (sp.search(q), False)
        self.editing = False
        self.reload()

    def start_edit(self):
        self.editing = True

    def _stop_edit(self):
        self.editing = False

    def _backspace(self):
        self.query = self.query[:-1]

    def buttons(self):
        if self.editing:
            return [
                Btn("Done", self._stop_edit, keys=("ESC",), key_label=""),
                None,
                Btn("Search", self._submit, keys=("ENTER",), key_label="", enabled=bool(self.query.strip())),
                None,
                Btn("Del", self._backspace, keys=("BACKSPACE",), key_label="", enabled=bool(self.query)),
            ]
        b = super().buttons()
        b[0] = Btn("Edit", self.start_edit, keys=("TAB",))
        if not self.items:
            b[2] = Btn("Type", self.start_edit, keys=("ENTER", "SPACE"))
        b[4] = Btn("+Que", self._queue, keys=("a",), enabled=bool(self.items))
        return b

    def hidden_buttons(self):
        return [] if self.editing else super().hidden_buttons()

    def on_key(self, k):
        if not self.editing:
            return
        if k.name == "DOWN" and self.items:
            self.editing = False
        elif k.char and not k.ctrl:
            self.query += k.char

    def draw_header(self, d):
        count = "%d/%d" % (self.sel + 1, len(self.items)) if self.items else ""
        header(d, self.app, "Search", "", count)
        d.rectangle([6, 21, WIDTH - 6, 37], fill=PANEL, outline=GREEN if self.editing else TRACK)
        f = font(12)
        shown = self.query
        while shown and text_w(shown, f) > WIDTH - 24:
            shown = shown[1:]
        d.text((10, 22), shown, font=f, fill=FG)
        if self.editing and int(time.monotonic() * 2) % 2 == 0:
            cx = 11 + text_w(shown, f)
            d.line([(cx, 24), (cx, 35)], fill=GREEN, width=1)

    def draw(self, img, now):
        if self.editing and not self.items:
            self.empty = "Type, then Enter. Esc = done"
        else:
            self.empty = "Press 4 to type a search"
        super().draw(img, now)
        return self.editing  # keep the cursor blinking


class HelpScreen(Screen):
    LINES = [
        ("3  /  9", "previous / next tab (corner arrows)"),
        ("4 – 8", "press the key under a button"),
        ("Q P S D", "queue, playlists, search, devices"),
        ("Space Z C", "play/pause, previous, next"),
        ("F X  M", "volume + / -, mute"),
        ("L U R , .", "like, shuffle, repeat, seek"),
        ("Esc", "back to Player / quit"),
    ]

    def buttons(self):
        return [Btn("Back", self.app.pop, keys=("ESC", "BACKSPACE", "h", "ENTER", "SPACE")),
                None, None, None, None]

    def draw(self, img, now):
        d = ImageDraw.Draw(img)
        header(d, self.app, "Help")
        for i, (key, what) in enumerate(self.LINES):
            y = 21 + i * 17
            d.text((8, y), key, font=font(11), fill=GREEN)
            d.text((84, y), what, font=font(11), fill=FG)
        return False
