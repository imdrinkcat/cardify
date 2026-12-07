"""Entry point: python3 -m cardify [--sim] [--demo] ..."""

import argparse
import os
import sys
import time


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cardify", description="Spotify remote for CardputerZero")
    ap.add_argument("--config", help="config.json from auth.py (default ~/.config/cardify/config.json)")
    ap.add_argument("--demo", action="store_true", help="fake data, no Spotify account needed")
    ap.add_argument("--sim", action="store_true", help="desktop window instead of /dev/fb0")
    ap.add_argument("--screenshot", metavar="DIR", help="render demo screens to PNG files and exit")
    ap.add_argument("--fb", default=os.environ.get("CPZ_FB", "/dev/fb0"))
    ap.add_argument("--rotate", type=int, default=None, help="rotate output (0/90/180/270)")
    ap.add_argument("--bgr", action="store_true", help="swap red/blue if colours look wrong")
    ap.add_argument("--no-grab", action="store_true", help="don't take the keyboard exclusively")
    args = ap.parse_args(argv)

    from .ui import App
    from .worker import Worker

    if args.demo or args.screenshot:
        from .demo import DemoSpotify

        sp = DemoSpotify()
    else:
        from .spotify_api import Spotify, default_config_path

        path = args.config or default_config_path()
        if not os.path.exists(path):
            sys.exit("No config at %s\nRun auth.py first (see README)." % path)
        sp = Spotify(path)

    worker = Worker(sp)
    worker.start()
    app = App(sp, worker)

    if args.screenshot:
        return screenshots(app, args.screenshot)
    if args.sim:
        from .display import run_tk

        run_tk(app)
    else:
        from .display import FramebufferDisplay, run_framebuffer
        from .keys import KeyReader

        disp = FramebufferDisplay(args.fb, rotate=args.rotate, bgr=args.bgr)
        reader = KeyReader(grab=not args.no_grab)
        run_framebuffer(app, disp, reader)
    worker.stop()
    return 0


def screenshots(app, out):
    from PIL import Image

    from .keys import Key

    os.makedirs(out, exist_ok=True)

    def settle(secs=1.0):
        end = time.monotonic() + secs
        while time.monotonic() < end:
            app.frame(time.monotonic())
            time.sleep(0.05)

    def shot(name, pressed=False):
        if not pressed:  # drop leftovers from earlier steps (toasts, key flashes)
            app.toast = None
            app.flash_slot = None
        app.dirty = True
        img = app.frame(time.monotonic())
        img.save(os.path.join(out, name + ".png"))
        img.resize((960, 510), Image.NEAREST).save(os.path.join(out, name + "@3x.png"))
        print("wrote", name)

    def key(name, char=None):
        app.on_key(Key(name, char if char is not None else (name if len(name) == 1 else None)))

    settle(1.5)
    shot("1_player")
    key("9")  # -> Mode tab
    key("5")  # repeat (captured mid-press)
    shot("2_mode", pressed=True)
    settle(0.6)
    key("9")  # -> Queue tab
    settle(0.6)
    key("7")
    key("7")
    shot("3_queue")
    key("9")  # -> Lists
    settle(0.6)
    key("7")
    shot("4_lists")
    key("9")  # -> Search
    key("4")  # Edit
    for ch in "yoasobi":
        key(ch)
    shot("5_search_typing")
    key("ENTER")
    settle(0.6)
    key("7")
    settle(0.3)
    shot("6_search_results")
    key("9")  # -> Devices
    settle(0.6)
    shot("7_devices")
    key("h")
    shot("8_help")
    key("4")
    key("9")  # wraps round to Player
    settle(0.3)
    key("5")  # pause (captured mid-press)
    shot("9_paused", pressed=True)
    app.w.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
