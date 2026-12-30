#!/usr/bin/env python3
"""Make the heavy off-white paper behind pisar.html and its home page card: assets/pisar/paper.webp, a tile that repeats without a seam.

Needs Pillow:

    python3 scripts/generate-pisar-paper.py
"""
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

SIZE, OUT = 420, Path(__file__).parent.parent / "assets" / "pisar" / "paper.webp"
PAPER = (243, 237, 224)


def wrap(tile, change):
    """Run a filter on the tile with copies of itself all around, so its edges still meet."""
    big = Image.new("L", (SIZE * 3, SIZE * 3))
    for x in range(3):
        for y in range(3):
            big.paste(tile, (x * SIZE, y * SIZE))
    return change(big).crop((SIZE, SIZE, SIZE * 2, SIZE * 2))


def bumps(dice, blur, strength):
    """Paper with a surface, lit from the top left: how much each point leans toward the light, around 128."""
    noise = Image.frombytes("L", (SIZE, SIZE), bytes(dice.randrange(256) for _ in range(SIZE * SIZE)))
    height = wrap(noise, lambda i: i.filter(ImageFilter.GaussianBlur(blur)))
    lean = ImageChops.subtract(height, ImageChops.offset(height, 1, 1), scale=1, offset=128)
    low, high = lean.getextrema()
    reach = max(128 - low, high - 128)
    return lean.point(lambda v: round(128 + (v - 128) / reach * strength))


dice = random.Random(1874)
layers = [bumps(dice, 0.7, 9), bumps(dice, 1.8, 15), bumps(dice, 5, 7)]

fibers = Image.new("L", (SIZE, SIZE), 128)
pen = ImageDraw.Draw(fibers)
for _ in range(46):
    x, y, shade = dice.uniform(0, SIZE), dice.uniform(0, SIZE), dice.choice((110, 114, 143))
    dx, dy = dice.uniform(-1, 1), dice.uniform(-1, 1)
    path = [(x, y)]
    for _ in range(dice.randrange(5, 14)):
        dx, dy = dx + dice.uniform(-.4, .4), dy + dice.uniform(-.4, .4)
        x, y = x + dx, y + dy
        path.append((x, y))
    for ox in (-SIZE, 0, SIZE):
        for oy in (-SIZE, 0, SIZE):
            pen.line([(a + ox, b + oy) for a, b in path], fill=shade)
layers.append(wrap(fibers, lambda i: i.filter(ImageFilter.GaussianBlur(0.6))))

shade = layers[0]
for layer in layers[1:]:
    shade = ImageChops.add(shade, layer, offset=-128)
paper = Image.merge("RGB", [shade.point(lambda v, c=c: max(0, min(255, c + v - 128))) for c in PAPER])
paper.save(OUT, quality=62, method=6)
print(f"  {OUT.name} {OUT.stat().st_size / 1024:.0f} KB")
