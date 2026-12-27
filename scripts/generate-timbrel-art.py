#!/usr/bin/env python3
"""Draw Timbrel's pictures from its real sound: assets/cards/timbrel.svg for the cards, and three kinds of rain for its page.

The card's trace is rain that builds from a drizzle to a downpour and eases off again, while the dial turns to match. Loud parts
are pulled in a little so the drizzle still shows at card size. The strips on the page are all drawn to one true scale.

Needs numpy and a built copy of Timbrel (./scripts/check.sh in its repository), at the version that is live. Run it again when the
rain changes, and check the drops per second on timbrel.html against crates/timbrel/src/rain.rs:

    python3 scripts/generate-timbrel-art.py ../Timbrel
"""
import importlib.util
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("cards", HERE / "generate-card-art.py")
cards = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cards)

RAINS = {"drizzle": 0.0, "steady": 0.45, "downpour": 1.0}  # the page's links to the radio use the same settings
SCREEN, GREEN, OLIVE, DARK, CREAM = "#0e1b15", "#7dffa0", "#565d38", "#191b13", "#e9dfb5"

PLAY = """
import sys
from timbrel import Engine
kind, value = sys.argv[1:]
engine = Engine(seed=7)
engine.start_rain(0, intensity=float(value) if kind == "steady" else 0.0, distance=0.0, level=0.8)
engine.render(seconds=1)
if kind == "steady":
    sys.stdout.buffer.write(engine.render(seconds=3).samples)
else:
    import math
    for step in range(120):  # up and down again over six seconds
        engine.set(0, "intensity", (1 - math.cos(step / 120 * 2 * math.pi)) / 2)
        sys.stdout.buffer.write(engine.render(seconds=0.05).samples)
"""


def rain(kind, value, columns):
    """The lowest and highest sample of the left ear in each column."""
    python = Path(sys.argv[1]).resolve() / ".venv/bin/python"
    sound = subprocess.run([python, "-c", PLAY, kind, str(value)], check=True, capture_output=True).stdout
    left = np.frombuffer(sound, "<f4").reshape(-1, 2)[:, 0]
    return [(float(part.min()), float(part.max())) for part in np.array_split(left, columns)]


def bars(columns, step, middle, height):
    return "".join(f"M{round(i * step, 2):g} {middle - height(high):.1f}V{middle + height(-low):.1f}" for i, (low, high) in enumerate(columns))


def strips():
    out = HERE.parent / "assets" / "timbrel"
    out.mkdir(exist_ok=True)
    traces = {name: rain("steady", value, 540) for name, value in RAINS.items()}
    top = max(max(-low, high) for columns in traces.values() for low, high in columns)
    for name, columns in traces.items():
        path = bars(columns, 2, 80, lambda v: max(v / top * 74, 0.6))
        (out / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 160"><path transform="translate(1)" d="{path}" stroke="{GREEN}" stroke-width="1.5" stroke-linecap="round"/></svg>\n')
        print(f"  {name}.svg")


def card():
    seconds, shown, count = 16, 40, 240
    art, step = cards.Art(seconds), 80 / shown
    columns = rain("sweep", 0, count)
    top = max(max(-low, high) for low, high in columns)
    path = bars(columns + columns[:shown], step, 34, lambda v: max((max(v, 0) / top) ** 0.7 * 20, 0.8))
    still = count // 8  # the still picture shows it building
    slide = art.move((0, "transform:translateX(0)"), (seconds, f"transform:translateX({-count * step:g}px)"), ease="linear")
    turn = lambda column: -130 + 260 * (1 - math.cos((column % count) / count * 2 * math.pi)) / 2
    dial = art.move(*((seconds * k / 24, f"transform:rotate({turn(shown + count * k / 24):.0f}deg)") for k in range(25)), ease="linear")
    lamp = art.move((0, "opacity:1"), (seconds / 2, "opacity:.55"), (seconds, "opacity:1"))
    ticks = "".join(f"M{30 + 12.5 * math.sin(a):.1f} {77 - 12.5 * math.cos(a):.1f}L{30 + 15 * math.sin(a):.1f} {77 - 15 * math.cos(a):.1f}" for a in (math.radians(d) for d in range(-130, 131, 52)))
    around = f'<rect x="5" y="9" width="86" height="50" rx="7" fill="{DARK}"/><rect x="8" y="12" width="80" height="44" rx="4.5" fill="{SCREEN}"/>'
    below = (f'<path d="{ticks}" stroke="{CREAM}" stroke-width="1.6" stroke-linecap="round"/><circle cx="30" cy="77" r="10" fill="{DARK}"/>'
             f'<g transform="translate(30 77)"><path d="M0 -3V-7.5" stroke="{CREAM}" stroke-width="3" stroke-linecap="round" %s/></g>'
             f'<path d="M56 70H72M56 76H72M56 82H72" stroke="{DARK}" stroke-width="3" stroke-linecap="round"/><circle cx="83" cy="76" r="4.2" fill="#ff6a3d" %s/>')
    defs = '<defs><clipPath id="s"><rect x="8" y="12" width="80" height="44" rx="4.5"/></clipPath></defs>'
    trace = f'<g clip-path="url(#s)"><g transform="translate(9)"><g %s><path d="{path}" stroke="{GREEN}" stroke-width="1.3" stroke-linecap="round"/></g></g></g>'
    body = around + trace % slide + below % (dial, lamp)
    calm = around + trace % f'transform="translate({-still * step:g})"' + below % (f'transform="rotate({turn(still + shown):.0f})"', "")
    art.save("timbrel", OLIVE, defs + body, still=defs + calm)


if __name__ == "__main__":
    strips()
    card()
