"""Renders docs/keymap.png: the bottom button bar with keys 3-9 drawn beneath it.

Usage: python3 tools/make_keymap.py docs/screens/1_player.png docs/keymap.png
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

S = 3  # scale
PAD = 70  # room for keys 3 and 9, which sit on the screen corners
KEY_X = {"3": 1, "4": 54, "5": 109, "6": 162, "7": 213, "8": 266, "9": 319}
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/segoeuib.ttf"]


def load(size):
    for p in FONTS:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def main(src, out):
    shot = Image.open(src).convert("RGB")
    bar = shot.crop((0, 145, 320, 170)).resize((320 * S, 25 * S), Image.NEAREST)
    w, h = 320 * S + 2 * PAD, 25 * S + 150
    img = Image.new("RGB", (w, h), (13, 15, 14))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([PAD - 10, 10, PAD + 320 * S + 10, 10 + 25 * S + 10], radius=14, fill=(0, 0, 0))
    img.paste(bar, (PAD, 15))
    top = 25 * S + 50
    big, small = load(30), load(17)
    for k, x in KEY_X.items():
        cx = PAD + x * S
        edge = k in "39"
        d.rounded_rectangle([cx - 46, top, cx + 46, top + 58], radius=12,
                            fill=(40, 44, 42), outline=(30, 215, 96) if edge else (70, 74, 72), width=2)
        d.text((cx, top + 29), k, font=big, fill=(240, 240, 240), anchor="mm")
        d.line([(cx, 15 + 25 * S + 6), (cx, top - 6)], fill=(30, 215, 96) if edge else (80, 84, 82), width=2)
    for k, label in (("3", "previous tab"), ("9", "next tab")):
        d.text((PAD + KEY_X[k] * S, top + 76), label, font=small, fill=(30, 215, 96), anchor="mm")
    d.text((PAD + 162 * S, top + 76), "4 – 8 press the button above them", font=small,
           fill=(170, 170, 170), anchor="mm")
    img.save(out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
