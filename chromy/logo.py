"""Draw Chromy's logo (the motif of res/icon.svg) and its name with Pillow, at any size.

    python3 chromy/logo.py <size> <out.png> [--mono]

The letters of the name are drawn here, from the arcs and the round ends of the logo, so no font is needed.
"""
import math
import sys

from PIL import Image, ImageDraw

DISC, MARK, DOT = "#0b3b3c", "#ffffff", "#ffb020"
SCALE = 8  # supersampling


def logo(size: int, mono: bool = False, colour: str = MARK) -> Image.Image:
    """The disc with the C and the dot; mono draws only the mark, in one colour, a little larger."""
    n = size * SCALE
    zoom, centre = (n / 320, 256) if mono else (n / 416, 256)  # mono: the mark fills the picture
    image = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    def box(x, y, r):
        return [((x - r - centre) * zoom + n / 2, (y - r - centre) * zoom + n / 2),
                ((x + r - centre) * zoom + n / 2, (y + r - centre) * zoom + n / 2)]

    if not mono:
        draw.ellipse(box(256, 256, 208), fill=DISC)
    draw.arc(box(256, 256, 144), 40, 320, fill=colour, width=round(48 * zoom))
    for y in (178.9, 333.1):  # round ends of the C
        draw.ellipse(box(347.9, y, 24), fill=colour)
    draw.ellipse(box(360, 256, 28), fill=colour if mono else DOT)
    return image.resize((size, size), Image.LANCZOS)


def wordmark(width: int, height: int, colour: str) -> Image.Image:
    """The logo followed by the name "chromy", at the left of a picture of the given size."""
    image = Image.new("RGBA", (width * SCALE, height * SCALE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    unit = height * SCALE / 100  # the picture is 100 units high; every measure below is in these units
    top, base, pen = 36.0, 72.0, 7.6  # the middle of the strokes at the top and at the foot of the letters
    r = (base - top) / 2  # of the round letters
    x = 124.0  # where the name starts

    def dot(px, py):
        draw.ellipse([(px - pen / 2) * unit, (py - pen / 2) * unit, (px + pen / 2) * unit, (py + pen / 2) * unit], fill=colour)

    def line(x1, y1, x2, y2):
        draw.line([x1 * unit, y1 * unit, x2 * unit, y2 * unit], fill=colour, width=round(pen * unit))
        dot(x1, y1)
        dot(x2, y2)

    def arc(cx, cy, radius, start, end):
        out = radius + pen / 2
        draw.arc([(cx - out) * unit, (cy - out) * unit, (cx + out) * unit, (cy + out) * unit], start, end,
                 fill=colour, width=round(pen * unit))
        for angle in (start, end):
            dot(cx + radius * math.cos(math.radians(angle)), cy + radius * math.sin(math.radians(angle)))

    def arch(left, radius):  # the right side of h and m: up from the stem, over and down
        arc(left + radius, top + radius, radius, 180, 360)
        line(left + 2 * radius, top + radius, left + 2 * radius, base)

    gap = pen + 7
    arc(x + r, top + r, r, 42, 318)  # c
    x += 2 * r - 2 + gap
    line(x, top - 21, x, base)  # h
    arch(x, 14.5)
    x += 29 + gap
    line(x, top, x, base)  # r
    arc(x + 13, top + 13, 13, 180, 285)
    x += 15 + gap
    arc(x + r, top + r, r, 0, 360)  # o
    x += 2 * r + gap
    line(x, top, x, base)  # m
    arch(x, 12.5)
    arch(x + 25, 12.5)
    x += 50 + gap - 1
    line(x, top, x + 15.5, base)  # y
    line(x + 31, top, x + 9.5, base + 14)

    image = image.resize((width, height), Image.LANCZOS)
    image.alpha_composite(logo(height), (0, 0))
    return image


if __name__ == "__main__":
    logo(int(sys.argv[1]), "--mono" in sys.argv).save(sys.argv[2])
