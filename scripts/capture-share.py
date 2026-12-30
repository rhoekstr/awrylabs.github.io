#!/usr/bin/env python3
"""Make each project's share picture, assets/og/<name>.jpg (1200x630), from the top of its own page. Run it again when a page's first screen changes.

It also takes the still of the county map that gravel.html shows on phones, assets/gravel-counties.webp.

Asteria's is a copy of https://asteria.awrylabs.com/share.png. capture-timbrel.py and capture-lumi.py make theirs. Stories use generate-page-og.py.
Needs playwright and Pillow:

    python3 scripts/capture-share.py            # all of them
    python3 scripts/capture-share.py tyche wopr
"""
import asyncio
import io
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

ROOT = Path(__file__).parent.parent
PAGES = {  # name: (page, the part to fit into the picture, anything to leave out)
    "morass": ("morass/index.html", ".mo-hero"),
    "gravel": ("gravel.html", ".gv > :first-child"),
    "kindling": ("kindling.html", ".ki-hero"),
    "tekmor": ("tekmor.html", ".tm-front"),
    "thallo": ("thallo.html", ".th-hero"),
    "pisar": ("pisar.html", ".ps-top", ".ps-top .small"),
    "scrutable": ("scrutable.html", ".sc-top", ".sc-top .small, .sc-top .badge"),
    "wopr": ("wopr.html", ".wp-top"),
    "tyche": ("tyche.html", ".ty-hero"),
    "embeddings": ("embeddings.html", ".em > :first-child"),
}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


async def shoot(browser, base, name, path, part, skip="nothing"):
    page = await browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=2, reduced_motion="reduce")
    await page.goto(f"{base}/{path}")
    await page.evaluate("document.fonts.ready")
    await page.add_style_tag(content=f".nav-links {{ visibility: hidden }} html {{ scrollbar-width: none }} {part} ~ * {{ visibility: hidden }} {skip} {{ display: none !important }}")
    # shrink the page until the first screen fits, but never enlarge it
    await page.evaluate("""part => { const e = document.querySelector(part); let z = 1;
      while (z > .5 && e.getBoundingClientRect().bottom > 612) { z -= .02; document.body.style.zoom = z; } }""", part)
    await page.wait_for_timeout(500)
    picture = Image.open(io.BytesIO(await page.screenshot())).convert("RGB").resize((1200, 630), Image.LANCZOS)
    out = ROOT / "assets/og" / f"{name}.jpg"
    picture.save(out, quality=86, optimize=True, progressive=True)
    print(f"  {out.name} {out.stat().st_size / 1024:.0f} KB")
    await page.close()


async def counties(browser, base):
    page = await browser.new_page(viewport={"width": 390, "height": 269}, device_scale_factor=1000 / 390, color_scheme="dark")
    await page.goto(f"{base}/assets/gravel-fragility-map.html")
    await page.add_style_tag(content="html, body { background: #0c2238 !important }")
    picture = Image.open(io.BytesIO(await page.screenshot())).convert("RGB").resize((1000, 690), Image.LANCZOS)
    picture.save(ROOT / "assets/gravel-counties.webp", quality=70, method=6)
    await page.close()


async def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        names = sys.argv[1:] or PAGES
        await asyncio.gather(*(shoot(browser, f"http://127.0.0.1:{server.server_port}", name, *PAGES[name]) for name in names))
        if "gravel" in names:
            await counties(browser, f"http://127.0.0.1:{server.server_port}")
        await browser.close()


asyncio.run(main())
