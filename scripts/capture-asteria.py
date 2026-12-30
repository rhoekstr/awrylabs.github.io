#!/usr/bin/env python3
"""Take the pictures of Asteria on asteria.html from the live site, into assets/asteria/. Run it again when Asteria's design changes.

Needs playwright and Pillow:

    python3 scripts/capture-asteria.py
    python3 scripts/capture-asteria.py ride solar   # only these views
"""
import asyncio
import io
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

OUT = Path(__file__).parent.parent / "assets" / "asteria"
SITE = "https://asteria.awrylabs.com/"
FAR = {"stars", "galaxies"}  # these sit side by side, so they are less tall
WIDE = {"ride", "solar"}  # these get a wide picture, and another taken in a narrower window for phones
SHOTS = {  # name: (when, what to click). The ride is taken as the Space Station passes over the Himalaya by day
    "globe": ("2026-12-26T18:40:00-05:00", ['[data-go="topic g"]']),
    "sky": ("2026-12-26T21:30:00-05:00", ["[data-view=sky]", "[data-go=paths]"]),
    "ride": ("2026-12-26T20:54:20-05:00", ["[data-view=ride]"]),
    "solar": ("2026-12-26T18:40:00-05:00", ["[data-view=solar]"]),
    "places": ("2026-12-26T18:40:00-05:00", []),
    "stand": ("2026-12-27T20:30:00-05:00", []),
    "stars": ("2026-12-26T18:40:00-05:00", ["[data-view=stars]"]),
    "galaxies": ("2026-12-26T18:40:00-05:00", ["[data-view=galaxies]"]),
}
HASH = {"places": "#solar//spot:Jezero%20Crater", "stand": "#stand/Io"}  # these open on a card of their own
NEAR = {"station": 25544, "hubble": 20580, "tiangong": 48274, "goes": 60133}  # satellites drawn as themselves on their cards
FACES = ["Jupiter", "Saturn", "Mars", "Pluto"]


async def shoot(browser, name, when, clicks, wide_one=False):
    file, across, down = (name, 2000, 1000) if wide_one else (f"{name}-phone" if name in WIDE else name, 1080, 720 if name in FAR else 900)
    context = await browser.new_context(viewport={"width": 1500 if wide_one else 1060, "height": 690}, device_scale_factor=2, timezone_id="America/New_York")
    page = await context.new_page()
    await page.add_init_script(f"localStorage.setItem('asteria place','Asheville');localStorage.setItem('asteria still','yes');const gap={int(datetime.fromisoformat(when).timestamp() * 1000)}-Date.now(),now=Date.now.bind(Date);Date.now=()=>now()+gap;")
    await page.goto(SITE + HASH.get(name, ""))
    await page.wait_for_selector("#panel h2")
    for what in clicks:
        await page.click(what)
    await page.wait_for_timeout(2500)
    await page.evaluate("for(const e of document.querySelectorAll('#time,#place,.zoom,.split,.split *'))e.style.visibility='hidden'")
    box = await page.locator("#c").bounding_box()
    shot = await page.screenshot(clip={"x": box["x"], "y": box["y"], "width": box["width"], "height": box["height"] - 40})
    picture = Image.open(io.BytesIO(shot)).convert("RGB")
    wide, high = picture.size
    part = min(1, high * across / down / wide), min(1, wide * down / across / high)  # the middle, in the right shape
    if name in FAR:  # the drawing sits in the middle of a lot of night
        part, down = (part[0] * 0.8, part[1] * 0.75), 675
    x, y = round(wide * part[0] / 2), round(high * part[1] / 2)
    cut = picture.crop((wide // 2 - x, high // 2 - y, wide // 2 + x, high // 2 + y)).resize((across, down), Image.LANCZOS)
    cut.save(OUT / f"{file}.webp", quality=86, method=6)
    print(f"  {file}.webp {wide}x{high} {(OUT / f'{file}.webp').stat().st_size / 1024:.0f} KB |", (await page.inner_text("#panel h2")).replace("\n", " "))
    await context.close()


async def close_up(browser, name):
    """A planet's face, cut just inside the gold ring around it."""
    context = await browser.new_context(viewport={"width": 1300, "height": 820}, device_scale_factor=3, timezone_id="America/New_York")
    page = await context.new_page()
    await page.add_init_script("localStorage.setItem('asteria place','Asheville');localStorage.setItem('asteria still','yes')")
    await page.goto(f"{SITE}#solar//body:{name}")
    await page.wait_for_selector("#panel h2")
    await page.wait_for_timeout(2500)
    x, y, r = 464, 435, 88
    picture = Image.open(io.BytesIO(await page.screenshot(clip={"x": x - r, "y": y - r, "width": 2 * r, "height": 2 * r}))).convert("RGB")
    picture.resize((480, 480), Image.LANCZOS).save(OUT / f"{name.lower()}.webp", quality=86, method=6)
    print(f"  {name.lower()}.webp")
    await context.close()


async def drawing(browser, name, number):
    """A satellite's drawing from its card, as it is: an SVG."""
    context = await browser.new_context(viewport={"width": 1300, "height": 820})
    page = await context.new_page()
    await page.add_init_script("localStorage.setItem('asteria place','Asheville');localStorage.setItem('asteria still','yes')")
    await page.goto(f"{SITE}#globe//sat:{number}")
    svg = await page.locator("#panel svg.craft").first.evaluate("e => e.outerHTML")
    (OUT / f"{name}.svg").write_text(svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1).replace(' class="craft small"', "").replace(' aria-hidden="true"', "") + "\n")
    print(f"  {name}.svg |", (await page.inner_text("#panel h2")).replace("\n", " "))
    await context.close()


async def main():
    only = sys.argv[1:]
    views = {name: how for name, how in SHOTS.items() if not only or name in only}
    if only and len(views) < len(set(only)):
        sys.exit(f"The views are {', '.join(SHOTS)}.")
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--ignore-gpu-blocklist", "--use-angle=metal"])
        await asyncio.gather(*(shoot(browser, name, *how) for name, how in views.items()), *(shoot(browser, name, *views[name], True) for name in WIDE & views.keys()))
        if not only:
            await asyncio.gather(*(close_up(browser, name) for name in FACES), *(drawing(browser, *one) for one in NEAR.items()))
        await browser.close()


asyncio.run(main())
