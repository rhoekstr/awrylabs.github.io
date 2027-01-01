#!/usr/bin/env python3
"""Take the pictures that stand in for our live charts until they load, into assets/charts/. Run it again when a chart in assets/charts/*.js, or Scrutable, changes.

Needs playwright and Pillow:

    python3 scripts/capture-charts.py            # all of them
    python3 scripts/capture-charts.py gravel
"""
import asyncio
import io
import re
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

ROOT = Path(__file__).parent.parent
# The page with each chart, and the part to take: everything, or one chart without its buttons.
CHARTS = {
    "scrutable": ("scrutable.html", None),
    "gravel": ("stories/the-question-routing-doesnt-ask/", "Isolation risk in every county"),
}

WIDTHS = {1280: "", 768: "-tablet", 390: "-phone"}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    request_queue_size = 128  # the usual 5 drops some of a chart's files


async def take(browser, base, name, width, mode):
    address, title = CHARTS[name]
    page = await browser.new_page(viewport={"width": width, "height": 900}, device_scale_factor=2, color_scheme=mode, reduced_motion="reduce")
    await page.goto(f"{base}/{address}")
    box = page.locator(f'[data-chart="{name}"]')
    await box.scroll_into_view_if_needed()
    if title:
        await box.get_by_role("button").click()
    part = box.get_by_role("region", name=title, exact=True) if title else box.locator("> div")
    await part.wait_for()
    await page.emulate_media(reduced_motion="no-preference")  # shows the usual play button
    await page.mouse.move(0, 0)  # a place under the pointer has a thick border
    await page.wait_for_timeout(1200)
    picture = Image.open(io.BytesIO(await part.screenshot())).convert("RGB")
    if title:  # from under the title and its buttons to the end, inside the card's edge
        top = await part.get_by_role("heading", name=title).evaluate("h => h.getBoundingClientRect().bottom") - (await part.bounding_box())["y"] + 34
        picture = picture.crop((4, round(top * 2), picture.width - 4, picture.height - 4))
    if width > 1000:
        picture = picture.resize((1600, round(picture.height * 1600 / picture.width)), Image.LANCZOS)
    out = ROOT / "assets/charts" / f"{name}{WIDTHS[width]}-{mode}.webp"
    picture.save(out, quality=62 if title else 80, method=6)  # a map has thousands of edges
    print(f"  {out.name} {picture.size} {out.stat().st_size / 1024:.0f} KB")
    await page.close()


async def main():
    server = Server(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        await asyncio.gather(*(take(browser, f"http://127.0.0.1:{server.server_port}", name, width, mode)
                               for name in sys.argv[1:] or CHARTS for width in (WIDTHS if name == 'scrutable' else (1280, 390)) for mode in ("light", "dark")))
        await browser.close()
    for file in (ROOT / "scrutable.html", ROOT / "gravel.html", ROOT / "stories/the-question-routing-doesnt-ask/index.html"):  # so that nothing moves as a picture loads
        size = lambda m: '{}width="{}" height="{}"'.format(m[1], *Image.open(ROOT / "assets/charts" / m[2]).size)
        words = re.sub(r'((?:src|srcset)="/?assets/charts/([^"]+)"[^>]*?)width="\d+" height="\d+"', size, file.read_text())
        file.write_text(words)


asyncio.run(main())
