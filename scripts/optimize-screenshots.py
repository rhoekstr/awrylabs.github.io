#!/usr/bin/env python3
"""Make the small WebP copies of the Morass screenshots that /morass/ shows.

Reads every PNG in morass/screenshots, scales it down if it is wider than
needed on a sharp screen, and saves a .webp beside it. The PNGs are left alone.
Run it after dropping in new screenshots:

    python3 scripts/optimize-screenshots.py
"""
from pathlib import Path

from PIL import Image

SHOTS = Path(__file__).parent.parent / "morass" / "screenshots"
before = after = 0
for path in sorted(SHOTS.glob("*.png")):
    im = Image.open(path).convert("RGB")
    im.thumbnail((1600 if im.width > im.height else 760, 10_000), Image.LANCZOS)  # Mac windows show larger
    out = path.with_suffix(".webp")
    im.save(out, "WEBP", quality=84, method=6)
    before, after = before + path.stat().st_size, after + out.stat().st_size
    print(f"{out.name:20} {im.width}x{im.height}  {path.stat().st_size / 1024:6.1f} -> {out.stat().st_size / 1024:6.1f} KB")
print(f"total {before / 1024:.0f} -> {after / 1024:.0f} KB")
