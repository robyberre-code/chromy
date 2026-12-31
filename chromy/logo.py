"""Draw Chromy's logo (the motif of res/icon.svg) with Pillow, at any size.

    python3 chromy/logo.py <size> <out.png> [--mono]
"""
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


if __name__ == "__main__":
    logo(int(sys.argv[1]), "--mono" in sys.argv).save(sys.argv[2])
