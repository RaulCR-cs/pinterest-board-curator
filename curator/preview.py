"""Draw a board before and after as a grid of tiles, so I can check the plan before moving pins.

Each tile is filled with the pin's dominant colour and labelled with its group. A thick dark bar
marks every pair of neighbours in the same group. No pin images are used.
"""
from PIL import Image, ImageDraw, ImageFont

from .arrange import neighbours

BONE = (224, 226, 222)
INK = (15, 15, 18)
GREY = (76, 81, 87)
TILE, GAP, PAD = 120, 10, 60


def _font(size):
    for name in ("bahnschrift.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _rgb(hexcode):
    try:
        return tuple(int(hexcode[i:i + 2], 16) for i in (1, 3, 5))
    except (TypeError, ValueError, IndexError):
        return (160, 165, 170)


def _grid(d, pins, columns, x0, y0, small):
    for i, p in enumerate(pins):
        r, c = divmod(i, columns)
        x, y = x0 + c * (TILE + GAP), y0 + r * (TILE + GAP)
        fill = _rgb(p.dominant_color)
        d.rectangle((x, y, x + TILE, y + TILE), fill=fill)
        light = sum(fill) / 3 > 140
        d.text((x + 8, y + TILE - 24), p.topic, fill=INK if light else BONE, font=small)
        for j in neighbours(i, columns):
            if pins[j].topic != p.topic:
                continue
            if j == i - 1:
                d.rectangle((x - GAP, y + 20, x, y + TILE - 20), fill=INK)
            else:
                d.rectangle((x + 20, y - GAP, x + TILE - 20, y), fill=INK)


def draw(before, after, columns, path, before_clashes, after_clashes):
    rows = -(-len(before) // columns)
    gw = columns * (TILE + GAP) - GAP
    gh = rows * (TILE + GAP) - GAP
    img = Image.new("RGB", (PAD * 3 + gw * 2, PAD * 2 + 70 + gh), BONE)
    d = ImageDraw.Draw(img)
    head, small = _font(30), _font(16)
    d.text((PAD, PAD), f"Now: {before_clashes} neighbours in the same group", fill=INK, font=head)
    d.text((PAD * 2 + gw, PAD), f"Plan: {after_clashes}", fill=INK, font=head)
    _grid(d, before, columns, PAD, PAD + 70, small)
    _grid(d, after, columns, PAD * 2 + gw, PAD + 70, small)
    img.save(path)
