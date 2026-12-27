#!/usr/bin/env python3
"""Take the picture of Timbrel's radio on timbrel.html from the live site, into assets/timbrel/. Run it again after each release,
because the radio gets new dials and a new look with them. It presses Play, but the browser is muted.

Needs playwright and Pillow:

    python3 scripts/capture-timbrel.py
"""
import asyncio
import io
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

OUT = Path(__file__).parent.parent / "assets" / "timbrel"
RADIO = "https://timbrel.awrylabs.com/#v=1&seed=7&rain.intensity=0.45&rain.distance=0.1&rain.level=0.8"
SHOTS = {"radio": (1280, ".set > :first-child", "#modules > :first-child"), "radio-phone": (390, ".screens", ".transport")}  # name: (window width, first part shown, last part shown)


async def shoot(browser, name, width, first, last):
    page = await browser.new_page(viewport={"width": width, "height": 1000}, device_scale_factor=2)
    await page.goto(RADIO)
    await page.click("#play")
    await page.wait_for_timeout(3500)
    await page.mouse.move(0, 0)
    top, end = await page.locator(first).bounding_box(), await page.locator(last).bounding_box()
    edge = 8
    clip = {"x": top["x"] - edge, "y": top["y"] - edge, "width": top["width"] + 2 * edge, "height": end["y"] + end["height"] - top["y"] + 2 * edge}
    picture = Image.open(io.BytesIO(await page.screenshot(clip=clip, full_page=True))).convert("RGB")
    picture.save(OUT / f"{name}.webp", quality=84, method=6)
    print(f"  {name}.webp {picture.width}x{picture.height} {(OUT / f'{name}.webp').stat().st_size / 1024:.0f} KB")


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--mute-audio"])
        await asyncio.gather(*(shoot(browser, name, *how) for name, how in SHOTS.items()))
        await browser.close()


asyncio.run(main())
