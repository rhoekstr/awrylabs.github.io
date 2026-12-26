#!/usr/bin/env python3
"""Take the pictures of Asteria on asteria.html from the live site, into assets/asteria/. Run it again when Asteria's design changes.

It never asks SondeHub for anything. The balloons are the real readings Asteria keeps from December 25, 2026, each drawn where it was
last heard: they are handed to the page as if each had just come in, because by the time the last one reported, most had landed.
Needs playwright and Pillow:

    python3 scripts/capture-asteria.py
"""
import asyncio
import io
import json
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

OUT = Path(__file__).parent.parent / "assets" / "asteria"
SITE = "https://asteria.awrylabs.com/"
SHOTS = {  # name: (when, what to click)
    "globe": ("2026-12-26T18:40:00-05:00", ['[data-go="topic g"]']),
    "sky": ("2026-12-26T21:30:00-05:00", ["[data-view=sky]"]),
    "balloons": ("2026-12-25T20:00:00-05:00", ["[data-view=balloons]"]),
    "probes": ("2026-12-26T18:40:00-05:00", ["[data-view=probes]"]),
}


async def shoot(browser, name, when, clicks):
    context = await browser.new_context(viewport={"width": 1060, "height": 690}, device_scale_factor=2, timezone_id="America/New_York")
    page = await context.new_page()
    await page.add_init_script(f"localStorage.setItem('asteria place','Asheville');localStorage.setItem('asteria still','yes');const gap={int(datetime.fromisoformat(when).timestamp() * 1000)}-Date.now(),now=Date.now.bind(Date);Date.now=()=>now()+gap;")
    await page.goto(SITE)
    await page.wait_for_selector("#panel h2")
    saved = await page.evaluate("fetch('data/balloons-sample.json').then(r => r.json())")
    heard = datetime.fromisoformat(when).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    readings = {b["id"]: {"serial": b["id"], "lat": b["lat"], "lon": b["lon"], "alt": b["alt"], "vel_v": b["up"], "vel_h": b["speed"], "heading": b["heading"], "temp": b["temp"], "datetime": heard} for b in saved["balloons"]}
    await page.route("**/*sondehub.org/**", lambda route: route.fulfill(status=200, headers={"access-control-allow-origin": "*"}, content_type="application/json", body=json.dumps(readings)))
    for what in clicks:
        await page.click(what)
    await page.wait_for_timeout(2500)
    await page.evaluate("for(const id of ['time','place'])document.getElementById(id).style.visibility='hidden'")
    box = await page.locator("#c").bounding_box()
    foot = 0 if name == "balloons" else 40
    shot = await page.screenshot(clip={"x": box["x"], "y": box["y"], "width": box["width"], "height": box["height"] - foot})
    picture = Image.open(io.BytesIO(shot)).convert("RGB")
    wide, high = picture.size
    tall = min(high, round(wide * 5 / 6))
    picture = picture.crop((0, (high - tall) // 2, wide, (high + tall) // 2)).resize((1080, 900), Image.LANCZOS)
    picture.save(OUT / f"{name}.webp", quality=86, method=6)
    print(f"  {name}.webp {wide}x{high} {(OUT / f'{name}.webp').stat().st_size / 1024:.0f} KB |", (await page.inner_text("#panel h2")).replace("\n", " "))
    await context.close()


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--host-resolver-rules=MAP asteria.awrylabs.com 185.199.108.153"])
        await asyncio.gather(*(shoot(browser, name, *how) for name, how in SHOTS.items()))
        await browser.close()


asyncio.run(main())
