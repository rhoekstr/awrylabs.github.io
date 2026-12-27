#!/usr/bin/env python3
"""Take the pictures on embeddings.html from the live Embedding Playground, into assets/embeddings/. Run it again when the tool's design changes.
The "court" bars on that page are the tool's own numbers: open Which meaning wins?, pick “court”, then add the word wedding.

Needs playwright and Pillow:

    python3 scripts/capture-embeddings.py
"""
import asyncio
import io
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

OUT = Path(__file__).parent.parent / "assets" / "embeddings"
SITE = "https://embeddings.awrylabs.com/"
SHOTS = {  # name: (tab, example to click, part of the page to keep, pixels to trim off the bottom)
    "grid": ("How close are these?", "Countries & capitals", ".A-grid-scroll .grid", 48),
    "near": ("near this word?", "“plant”", "#C-stage", 0),
}


async def shoot(browser, name, tab, example, part, trim):
    page = await browser.new_page(viewport={"width": 1366, "height": 960}, device_scale_factor=2)
    await page.goto(SITE)
    await page.wait_for_selector("#boot", state="hidden")
    await page.locator("[role=tab], nav button, .tab", has_text=tab).first.click()
    await page.locator("button:visible, [id$=scenarios] > *:visible", has_text=example).first.click()
    await page.wait_for_timeout(3500)
    await page.evaluate("document.querySelector('#tray').style.display='none'")
    image = Image.open(io.BytesIO(await page.locator(part).first.screenshot())).convert("RGB")
    image = image.crop((0, 0, image.width, image.height - trim))
    image.save(OUT / f"{name}.webp", quality=88, method=6)
    print(name, image.size)
    await page.close()


async def main():
    OUT.mkdir(exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        await asyncio.gather(*(shoot(browser, name, *shot) for name, shot in SHOTS.items()))
        await browser.close()


asyncio.run(main())
