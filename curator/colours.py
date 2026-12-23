"""Name a pin's dominant colour, so pins with no text can still be spread out.

Most pins I save have no title, and Pinterest's alt text for them is often empty, so the words
alone leave most of a board in "other". Every pin does come with a dominant colour, though.
The buckets have fixed names, so the same colour always lands in the same group.
"""
import colorsys


def family(hexcode: str) -> str:
    try:
        r, g, b = (int(hexcode[i:i + 2], 16) / 255 for i in (1, 3, 5))
    except (TypeError, ValueError, IndexError):
        return "unknown"
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    hue = h * 360
    if l < 0.16:
        return "black"
    if s < 0.14 or (s < 0.25 and l < 0.3):
        return "charcoal" if l < 0.38 else "gray" if l < 0.72 else "white"
    if hue < 15 or hue >= 345:
        return "red"
    if hue < 48:
        return "brown" if l < 0.45 else "tan"
    if hue < 70:
        return "yellow"
    if hue < 170:
        return "green"
    if hue < 260:
        return "blue"
    return "purple"


def rgb_to_hex(css: str) -> str:
    """'rgb(111, 94, 79)' from a page's style, as '#6f5e4f'."""
    nums = [int(float(x)) for x in css[css.find("(") + 1:css.find(")")].split(",")[:3]]
    return "#" + "".join(f"{n:02x}" for n in nums)
