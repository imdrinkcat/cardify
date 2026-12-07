"""Generates the 100x100 launcher icon (music note on a green tile)."""

import sys

from PIL import Image, ImageDraw


def make(path, size=100):
    s = size * 4  # draw large, downsample for smooth edges
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=s // 5, fill=(30, 215, 96, 255))
    ink = (18, 18, 18, 255)
    # beamed eighth notes
    d.ellipse([s * 0.20, s * 0.60, s * 0.42, s * 0.78], fill=ink)
    d.ellipse([s * 0.55, s * 0.52, s * 0.77, s * 0.70], fill=ink)
    d.rectangle([s * 0.36, s * 0.26, s * 0.42, s * 0.70], fill=ink)
    d.rectangle([s * 0.71, s * 0.18, s * 0.77, s * 0.62], fill=ink)
    d.polygon([(s * 0.36, s * 0.26), (s * 0.77, s * 0.18), (s * 0.77, s * 0.29), (s * 0.36, s * 0.37)], fill=ink)
    img.resize((size, size), Image.LANCZOS).save(path)


if __name__ == "__main__":
    make(sys.argv[1] if len(sys.argv) > 1 else "cardify_100.png")
