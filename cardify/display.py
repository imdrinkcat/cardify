"""Output backends: Linux framebuffer (device) and a Tk window (desktop sim)."""

import os

WIDTH, HEIGHT = 320, 170


def _read(path, default=None):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


class FramebufferDisplay:
    """Writes PIL images to /dev/fbN (RGB565 or 32-bit)."""

    def __init__(self, dev="/dev/fb0", rotate=None, bgr=False):
        import numpy  # noqa: F401  (fail early with a clear error)

        sysfs = "/sys/class/graphics/" + os.path.basename(dev)
        self.bpp = int(_read(sysfs + "/bits_per_pixel", "16"))
        vw, vh = (int(v) for v in _read(sysfs + "/virtual_size", "320,170").split(","))
        w, h = vw, vh
        mode = _read(sysfs + "/modes", "")  # e.g. "U:320x170p-0"
        if mode and ":" in mode:
            try:
                res = mode.splitlines()[0].split(":", 1)[1].split("p")[0]
                w, h = (int(v) for v in res.split("x"))
            except ValueError:
                pass
        self.w, self.h = w, h
        self.bytespp = self.bpp // 8
        self.stride = int(_read(sysfs + "/stride", str(vw * self.bytespp)))
        if rotate is None:
            rotate = 90 if h > w else 0  # panel exposed in portrait
        self.rotate = rotate
        self.bgr = bgr
        self.fd = os.open(dev, os.O_RDWR)

    def show(self, img):
        import numpy as np
        from PIL import Image

        if self.rotate:
            img = img.rotate(self.rotate, expand=True)
        if img.size != (self.w, self.h):
            canvas = Image.new("RGB", (self.w, self.h))
            canvas.paste(img, (0, 0))
            img = canvas
        a = np.asarray(img, dtype=np.uint16)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        if self.bgr:
            r, b = b, r
        if self.bpp == 16:
            px = (((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)).astype("<u2")
            rows = px.view(np.uint8).reshape(self.h, self.w * 2)
        else:
            a8 = np.asarray(img, dtype=np.uint8)
            alpha = np.full(a8.shape[:2] + (1,), 255, np.uint8)
            order = a8[..., ::-1] if not self.bgr else a8  # fb is usually BGRA
            rows = np.concatenate([order, alpha], axis=2).reshape(self.h, self.w * 4)
        if self.stride != rows.shape[1]:
            pad = np.zeros((self.h, self.stride), np.uint8)
            pad[:, : rows.shape[1]] = rows
            rows = pad
        os.lseek(self.fd, 0, os.SEEK_SET)
        os.write(self.fd, rows.tobytes())

    def clear(self):
        os.lseek(self.fd, 0, os.SEEK_SET)
        os.write(self.fd, bytes(self.stride * self.h))

    def close(self):
        try:
            self.clear()
        finally:
            os.close(self.fd)


def run_framebuffer(app, display, reader):
    import time

    try:
        while app.running:
            for k in reader.read(app.wait_time()):
                app.on_key(k)
            frame = app.frame(time.monotonic())
            if frame is not None:
                display.show(frame)
    finally:
        reader.close()
        display.close()


def run_tk(app, scale=3):
    """Desktop simulator. Keys: arrows, Enter, Esc, Backspace, letters."""
    import time
    import tkinter as tk

    from PIL import ImageTk

    from .keys import Key

    root = tk.Tk()
    root.title("Cardify (sim)")
    label = tk.Label(root, bg="black")
    label.pack()
    names = {"Up": "UP", "Down": "DOWN", "Left": "LEFT", "Right": "RIGHT", "Return": "ENTER",
             "KP_Enter": "ENTER", "Escape": "ESC", "BackSpace": "BACKSPACE", "Tab": "TAB",
             "space": "SPACE", "Delete": "DELETE", "Home": "HOME", "End": "END",
             "Prior": "PAGEUP", "Next": "PAGEDOWN"}
    holder = {}

    def on_key(ev):
        if ev.keysym in names:
            k = Key(names[ev.keysym], " " if ev.keysym == "space" else None)
        elif ev.char and ev.char.isprintable():
            k = Key(ev.char.lower(), ev.char, bool(ev.state & 4))
        else:
            return
        app.on_key(k)
        tick()

    def tick():
        frame = app.frame(time.monotonic())
        if frame is not None:
            img = frame.resize((frame.width * scale, frame.height * scale))
            holder["img"] = ImageTk.PhotoImage(img)
            label.configure(image=holder["img"])

    def loop():
        if not app.running:
            root.destroy()
            return
        tick()
        root.after(int(app.wait_time() * 1000), loop)

    root.bind("<KeyPress>", on_key)
    loop()
    root.mainloop()
