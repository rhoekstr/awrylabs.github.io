#!/usr/bin/env python3
"""Draw Timbrel's pictures from its real sound: assets/cards/timbrel.svg for the cards, and strips of rain, crickets, brown noise and strings for its page.

The card's trace is rain that builds from a drizzle to a downpour and eases off again, while the fader slides to match. Loud parts
are pulled in a little so the drizzle still shows at card size. Each set of strips on the page is drawn to one true scale. The stickers are Timbrel's own,
copied from its web page.

Needs numpy and a built copy of Timbrel (./scripts/check.sh in its repository), at the version that is live. Run it again when a
sound changes, and check the numbers on timbrel.html against rain.json, crickets.json, brown_noise.json and strings.json in crates/timbrel/sounds:

    python3 scripts/generate-timbrel-art.py ../Timbrel
"""
import importlib.util
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("cards", HERE / "generate-card-art.py")
cards = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cards)

# Seconds to skip, seconds to draw, then each strip and how to start its sound. The page's links to the desk use the same settings, and the first number is
# the sound's place on the desk, because the seed decides by place.
STRIPS = [
    (1, 3, {name: f"0, 'rain', intensity={value}, distance=0.0, level=0.8" for name, value in (("drizzle", 0.0), ("steady", 0.45), ("downpour", 1.0))}),
    (3, 6, {name: f"3, 'crickets', count=1, temperature={value}, level=0.8" for name, value in (("cool", 10), ("hot", 30))}),
    (1, 40, {name: f"4, 'brown_noise', brightness=0.3, swell={value}, level=0.6" for name, value in (("roar", 0), ("waves", 1))}),
    # At this tempo a tune takes five seconds, so each strip shows it twice, once the first notes have rung out
    (10, 10, {name: f"12, 'strings', tune=0, tempo=96, melody={melody}, touch={melody}, timing={timing}, level=0.7" for name, melody, timing in (("written", 0, 0), ("loose", 0.7, 1))}),
]
# The rows of Timbrel's sticker sheet that timbrel.html and its share image use. --r is a place in this list, so add new ones at the end.
STICKERS = ["header", "rain", "tone", "crickets", "brown_noise", "strings", "marimba", "drums", "own"]
SCREEN, GREEN, TEAL, SOOT, CREAM, ORANGE = "#0b1a12", "#93ffae", "#13545d", "#15110e", "#f4ead2", "#f07a2e"

PLAY = """
import sys
from timbrel import Engine
start, skip, seconds = sys.argv[1:]
engine = Engine(seed=7)
eval(f"engine.start({start})")
engine.render(seconds=int(skip))
if seconds != "sweep":
    sys.stdout.buffer.write(engine.render(seconds=int(seconds)).samples)
else:
    import math
    for step in range(120):  # up and down again over six seconds
        engine.set(0, "intensity", (1 - math.cos(step / 120 * 2 * math.pi)) / 2)
        sys.stdout.buffer.write(engine.render(seconds=0.05).samples)
"""


def play(start, skip, seconds, columns):
    """The lowest and highest sample of the left ear in each column."""
    python = Path(sys.argv[1]).resolve() / ".venv/bin/python"
    sound = subprocess.run([python, "-c", PLAY, start, str(skip), str(seconds)], check=True, capture_output=True).stdout
    left = np.frombuffer(sound, "<f4").reshape(-1, 2)[:, 0]
    return [(float(part.min()), float(part.max())) for part in np.array_split(left, columns)]


def bars(columns, step, middle, height):
    return "".join(f"M{round(i * step, 2):g} {middle - height(high):.1f}V{middle + height(-low):.1f}" for i, (low, high) in enumerate(columns))


def strips():
    out = HERE.parent / "assets" / "timbrel"
    out.mkdir(exist_ok=True)
    for skip, seconds, starts in STRIPS:
        traces = {name: play(start, skip, seconds, 540) for name, start in starts.items()}
        top = max(max(-low, high) for columns in traces.values() for low, high in columns)
        for name, columns in traces.items():
            path = bars(columns, 2, 80, lambda v: max(v / top * 74, 0.6))
            (out / f"{name}.svg").write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 160"><path transform="translate(1)" d="{path}" stroke="{GREEN}" stroke-width="1.5" stroke-linecap="round"/></svg>\n')
            print(f"  {name}.svg")


def card():
    seconds, shown, count = 16, 40, 240
    art, step = cards.Art(seconds), 80 / shown
    columns = play(STRIPS[0][2]["drizzle"], 1, "sweep", count)
    top = max(max(-low, high) for low, high in columns)
    path = bars(columns + columns[:shown], step, 34, lambda v: max((max(v, 0) / top) ** 0.7 * 20, 0.8))
    still = count // 8  # the still picture shows it building
    slide = art.move((0, "transform:translateX(0)"), (seconds, f"transform:translateX({-count * step:g}px)"), ease="linear")
    place = lambda column: 14 + 42 * (1 - math.cos((column % count) / count * 2 * math.pi)) / 2
    push = art.move(*((seconds * k / 24, f"transform:translateX({place(shown + count * k / 24):.1f}px)") for k in range(25)), ease="linear")
    sheet = (Path(sys.argv[1]) / "web" / "stickers.svg").read_text()
    drop = re.search(r"<!-- A raindrop with a mohawk -->\s*(<g.*?</g>)\s*<!--", sheet, re.S)[1]
    around = f'<rect x="4" y="7" width="88" height="48" rx="7" fill="{SOOT}"/><rect x="7" y="10" width="82" height="42" rx="4.5" fill="{SCREEN}"/>'
    ticks = "".join(f"M{x} 64V68M{x} 82V86" for x in range(14, 57, 7))
    below = (f'<path d="{ticks}" stroke="{CREAM}" stroke-width="1.6"/><path d="M11 75H59" stroke="{SOOT}" stroke-width="4.5" stroke-linecap="round"/>'
             f'<g %s><rect x="-5" y="66" width="10" height="18" rx="2" fill="{ORANGE}" stroke="{SOOT}" stroke-width="1.6"/><path d="M0 67V83" stroke="#fff" stroke-width="1.8"/></g>'
             f'<g transform="rotate(8 78 75) translate(59.5 55.5) scale(.38)" stroke-linejoin="round" stroke-linecap="round">{drop}</g>')
    defs = '<defs><clipPath id="s"><rect x="7" y="10" width="82" height="42" rx="4.5"/></clipPath></defs>'
    trace = f'<g clip-path="url(#s)"><g transform="translate(8 -3)"><g %s><path d="{path}" stroke="{GREEN}" stroke-width="1.3" stroke-linecap="round"/></g></g></g>'
    body = around + trace % slide + below % push
    calm = around + trace % f'transform="translate({-still * step:g})"' + below % f'transform="translate({place(still + shown):.1f})"'
    art.save("timbrel", TEAL, defs + body, still=defs + calm)


def stickers():
    """Only the rows we use, so that a new sound in Timbrel's own sheet moves nothing on our page."""
    sheet = (Path(sys.argv[1]) / "web" / "stickers.svg").read_text()
    rows = [re.search(rf'<g id="{row}" [^>]*>(.*?)\n    </g>', sheet, re.S)[1] for row in STICKERS]
    style = re.search(r"<style>.*?</style>", sheet, re.S)[0]
    (HERE.parent / "assets" / "timbrel" / "stickers.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 {100 * len(rows)}">{style}<g stroke-linejoin="round" stroke-linecap="round">'
        + "".join(f'<g transform="translate(0 {100 * i})">{row}\n</g>' for i, row in enumerate(rows)) + "</g></svg>\n")
    print("  stickers.svg")


if __name__ == "__main__":
    strips()
    card()
    stickers()
