#!/usr/bin/env python3
"""Take the charts on scrutable.html from Scrutable's own playground, into assets/scrutable/, in light and dark. Run it again when the charts change.

The charts are the files its Menu saves. The dashboard is a picture of the page after Health is chosen, and phones get a narrow one.
Needs playwright and Pillow, and Scrutable built first (`npm run build` in its folder):

    python3 scripts/capture-scrutable.py ../Scrutable/dist/playground

Its folder can be ahead of the live playground. If it is, download the live files into a folder and use that.
Add "light" or "dark" to take only those. The two can run at the same time.
"""
import io
import re
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

OUT = Path(__file__).parent.parent / "assets" / "scrutable"


def keep(picture, name):
    """Save a picture, unless the one we have looks the same. Every run moves a few edges by a fraction of a pixel."""
    file = OUT / f"{name}.webp"
    if file.exists() and (old := Image.open(file).convert("RGB")).size == picture.size:
        change = ImageChops.difference(old.reduce(4), picture.reduce(4)).convert("L").getextrema()[1]
        if change < 12:  # noise reached 9 when this was written; a changed digit is nearly always more
            return print(f"  {name}.webp looks the same ({change})")
    picture.save(file, quality=88, method=6)
    print(f"  {name}.webp", picture.size)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def pick(page, sample):
    """Open one of the playground's samples, on its tab if the playground has tabs."""
    tab = {"Tree planting": "geographies", "Permits": "processes"}.get(sample, "general")
    if page.locator(f'a[href="#{tab}"]').count():
        page.evaluate("tab => { location.hash = tab }", tab)
    page.get_by_role("radio", name=sample, exact=True).check()


def cards(browser, site, mode):
    """The table of small charts, a survey and a map. On a phone, the first two stop after two rows."""
    page = browser.new_page(viewport={"width": 1180, "height": 900}, device_scale_factor=2, color_scheme=mode, reduced_motion="reduce")
    page.set_default_timeout(8000)
    page.goto(site)
    for name, sample, title, third in (("small", "City jobs", "Every department at a glance", "Libraries"),
                                       ("survey", "Staff survey", "What people said, on both sides", "I have the tools that I need"),
                                       ("map", "Tree planting", "Trees planted in each state", None)):
        pick(page, sample)
        card = page.get_by_role("region", name=title, exact=True)
        card.wait_for()
        page.emulate_media(reduced_motion="no-preference")  # shows the usual play button
        for width, end in ((1180, ""), (400, "-phone")):
            page.set_viewport_size({"width": width, "height": 900})
            page.mouse.move(0, 0)
            page.wait_for_timeout(1000)
            box, y = card.bounding_box(), page.evaluate("scrollY")
            bottom = card.get_by_role("button", name=third).or_(card.get_by_text(third, exact=True)).first.bounding_box()["y"] - 14 if end and third else box["y"] + box["height"]
            clip = {"x": box["x"] + 1, "y": box["y"] + y + 1, "width": box["width"] - 2, "height": bottom - box["y"] - 2}
            picture = Image.open(io.BytesIO(page.screenshot(full_page=True, clip=clip))).convert("RGB")
            if picture.width > 1600:
                picture = picture.resize((1600, round(picture.height * 1600 / picture.width)), Image.LANCZOS)
            keep(picture, f"{name}{end}-{mode}")
        page.set_viewport_size({"width": 1180, "height": 900})
        page.emulate_media(reduced_motion="reduce")
    page.close()


def take(browser, site, mode):
    page = browser.new_page(viewport={"width": 1180, "height": 900}, device_scale_factor=2, color_scheme=mode, reduced_motion="reduce")  # so no chart is caught halfway
    page.goto(site)
    chart = lambda title: page.get_by_role("region", name=title, exact=True)

    def save(title, name, to=None):
        chart(title).get_by_role("button", name=f"Menu: {title}").click()
        with page.expect_download() as file:
            chart(title).get_by_text("Download picture (SVG)").click()
        svg = re.sub(r"\d+\.\d{2,}", lambda n: f"{float(n[0]):.1f}", Path(file.value.path()).read_text())  # a tenth of a pixel is plenty
        (to or OUT / f"{name}-{mode}.svg").write_text(svg)
        print(f"  {name}-{mode}.svg {len(svg) / 1024:.0f} KB")

    for width, end in ((400, "-phone"), (1180, "")):  # before anything is chosen
        page.set_viewport_size({"width": width, "height": 900})
        page.wait_for_timeout(800)
        save("How long people have worked here", f"spread{end}")
        save("Pay and years worked, team by team", f"field{end}")
        flow = chart("Where people came from, and the hours they work").get_by_role("button", name="The military")
        flow.click()  # only its bands stay
        page.wait_for_timeout(800)
        save("Where people came from, and the hours they work", f"flow{end}")
        flow.click()
    chart("Largest departments").get_by_role("button", name="Health 13,345").click()
    page.wait_for_timeout(800)
    page.mouse.move(0, 0)
    page.evaluate("document.activeElement.blur()")
    page.emulate_media(reduced_motion="no-preference")  # shows the usual play button
    page.wait_for_timeout(800)
    everything, last = page.locator("#charts").bounding_box(), chart("Employees over time").bounding_box()  # the top three rows are enough
    clip = {"x": everything["x"], "y": everything["y"] + page.evaluate("scrollY"), "width": everything["width"], "height": last["y"] + last["height"] + 16 - everything["y"]}
    picture = Image.open(io.BytesIO(page.screenshot(full_page=True, clip=clip))).convert("RGB")
    keep(picture.resize((1600, round(picture.height * 1600 / picture.width)), Image.LANCZOS), f"together-{mode}")
    page.set_viewport_size({"width": 400, "height": 900})
    page.wait_for_timeout(800)
    top, end = chart("Jobs filled now").bounding_box(), chart("Employees over time").bounding_box()
    y = page.evaluate("scrollY")
    clip = {"x": top["x"] - 12, "y": top["y"] + y - 12, "width": top["width"] + 24, "height": end["y"] + end["height"] - top["y"] + 24}
    phone = Image.open(io.BytesIO(page.screenshot(full_page=True, clip=clip))).convert("RGB")
    keep(phone, f"together-phone-{mode}")
    page.emulate_media(reduced_motion="reduce")
    page.set_viewport_size({"width": 1180, "height": 900})
    pick(page, "Library visits")
    if mode == "light":  # every line, for the home page card
        save("Visits each month", "scrutable-visits", Path(__file__).parent / "data" / "scrutable-visits.svg")
    chart("Visits each month").get_by_role("button", name="Lakeview").click()  # its line has a gap
    page.wait_for_timeout(800)
    save("Visits each month", "gap")
    page.set_viewport_size({"width": 400, "height": 900})
    page.wait_for_timeout(800)
    save("Visits each month", "gap-phone")
    pick(page, "Trail repairs")
    chart("Why repairs are open").wait_for()
    save("Why repairs are open", "overlap-phone")
    page.set_viewport_size({"width": 1180, "height": 900})
    page.wait_for_timeout(800)
    save("Why repairs are open", "overlap")
    pick(page, "Permits")
    chart("Where applications are, and how long each phase takes").wait_for()
    save("Where applications are, and how long each phase takes", "process")
    page.set_viewport_size({"width": 400, "height": 900})
    page.wait_for_timeout(800)
    save("Where applications are, and how long each phase takes", "process-phone")
    page.close()


def main():
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "../Scrutable/dist/playground")
    if not (folder / "scrutable.js").exists():
        sys.exit(f"No built playground in {folder}. Run `npm run build` in Scrutable's folder first.")
    OUT.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(folder)))
    Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for mode in sys.argv[2:] or ("light", "dark"):
            cards(browser, f"http://127.0.0.1:{server.server_port}/", mode)
            take(browser, f"http://127.0.0.1:{server.server_port}/", mode)
        browser.close()


main()
