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

from PIL import Image
from playwright.sync_api import sync_playwright

OUT = Path(__file__).parent.parent / "assets" / "scrutable"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def play(browser, site, mode):
    """Two charts stopped on a date partway through."""
    page = browser.new_page(viewport={"width": 1180, "height": 900}, device_scale_factor=2, color_scheme=mode, reduced_motion="reduce")
    page.goto(site)
    chart = lambda title: page.get_by_role("region", name=title, exact=True)
    page.set_default_timeout(5000)
    chart("Employees over time").get_by_role("button", name="Go through the dates").click()  # with less movement, each press is one date
    for _ in range(100):
        if "Jun 2024" in chart("Jobs filled now").inner_text():
            break
        chart("Employees over time").get_by_role("button", name="Next date").click()
        page.wait_for_timeout(60)
    page.emulate_media(reduced_motion="no-preference")  # shows the usual play button
    page.evaluate("document.activeElement.blur()")
    page.mouse.move(0, 0)
    for width, end in ((1180, ""), (400, "-phone")):
        page.set_viewport_size({"width": width, "height": 900})
        page.wait_for_timeout(1000)
        a, b, y = chart("Jobs filled now").bounding_box(), chart("Employees over time").bounding_box(), page.evaluate("scrollY")
        clip = {"x": a["x"] - 12, "y": a["y"] + y - 12, "width": b["x"] + b["width"] - a["x"] + 24, "height": b["y"] + b["height"] - a["y"] + 24}
        picture = Image.open(io.BytesIO(page.screenshot(full_page=True, clip=clip))).convert("RGB")
        if picture.width > 1600:
            picture = picture.resize((1600, round(picture.height * 1600 / picture.width)), Image.LANCZOS)
        picture.save(OUT / f"play{end}-{mode}.webp", quality=88, method=6)
        print(f"  play{end}-{mode}.webp", picture.size)
    page.close()


def small(browser, site, mode):
    """The table of small charts. A phone gets its first two departments."""
    page = browser.new_page(viewport={"width": 1180, "height": 900}, device_scale_factor=2, color_scheme=mode, reduced_motion="reduce")
    page.goto(site)
    table = page.get_by_role("region", name="Every department at a glance", exact=True)
    table.wait_for()
    page.emulate_media(reduced_motion="no-preference")  # shows the usual play button
    for width, end in ((1180, ""), (400, "-phone")):
        page.set_viewport_size({"width": width, "height": 900})
        page.wait_for_timeout(1000)
        box, y = table.bounding_box(), page.evaluate("scrollY")
        bottom = table.get_by_role("button", name="Libraries", exact=False).first.bounding_box()["y"] - 14 if end else box["y"] + box["height"]
        clip = {"x": box["x"] + 1, "y": box["y"] + y + 1, "width": box["width"] - 2, "height": bottom - box["y"] - 2}
        picture = Image.open(io.BytesIO(page.screenshot(full_page=True, clip=clip))).convert("RGB")
        if picture.width > 1600:
            picture = picture.resize((1600, round(picture.height * 1600 / picture.width)), Image.LANCZOS)
        picture.save(OUT / f"small{end}-{mode}.webp", quality=88, method=6)
        print(f"  small{end}-{mode}.webp", picture.size)
    page.close()


def take(browser, site, mode):
    page = browser.new_page(viewport={"width": 1180, "height": 900}, device_scale_factor=2, color_scheme=mode, reduced_motion="reduce")  # so no chart is caught halfway
    page.goto(site)
    chart = lambda title: page.get_by_role("region", name=title, exact=True)

    def save(title, name):
        chart(title).get_by_role("button", name=f"Menu: {title}").click()
        with page.expect_download() as file:
            chart(title).get_by_text("Download picture (SVG)").click()
        svg = re.sub(r"\d+\.\d{2,}", lambda n: f"{float(n[0]):.1f}", Path(file.value.path()).read_text())  # a tenth of a pixel is plenty
        (OUT / f"{name}-{mode}.svg").write_text(svg)
        print(f"  {name}-{mode}.svg {len(svg) / 1024:.0f} KB")

    for width, end in ((400, "-phone"), (1180, "")):  # before anything is chosen
        page.set_viewport_size({"width": width, "height": 900})
        page.wait_for_timeout(800)
        save("How long people have worked here", f"spread{end}")
        save("Pay and years worked, team by team", f"field{end}")
        flow = chart("Where people came from, and the hours they work").get_by_role("button", name="The military")
        flow.click()  # its share of each band stands out
        page.wait_for_timeout(800)
        save("Where people came from, and the hours they work", f"flow{end}")
        flow.click()
    chart("Largest departments").get_by_role("button", name="Health 13,345").click()
    page.wait_for_timeout(800)
    page.mouse.move(0, 0)
    page.evaluate("document.activeElement.blur()")
    page.emulate_media(reduced_motion="no-preference")  # shows the usual play button
    page.wait_for_timeout(800)
    everything, last = page.locator("#charts").bounding_box(), chart("Jobs funded and filled").bounding_box()  # the top three rows are enough
    clip = {"x": everything["x"], "y": everything["y"] + page.evaluate("scrollY"), "width": everything["width"], "height": last["y"] + last["height"] + 16 - everything["y"]}
    picture = Image.open(io.BytesIO(page.screenshot(full_page=True, clip=clip))).convert("RGB")
    picture.resize((1600, round(picture.height * 1600 / picture.width)), Image.LANCZOS).save(OUT / f"together-{mode}.webp", quality=88, method=6)
    print(f"  together-{mode}.webp", picture.size)
    page.set_viewport_size({"width": 400, "height": 900})
    page.wait_for_timeout(800)
    top, end = chart("Jobs filled now").bounding_box(), chart("Employees over time").bounding_box()
    y = page.evaluate("scrollY")
    clip = {"x": top["x"] - 12, "y": top["y"] + y - 12, "width": top["width"] + 24, "height": end["y"] + end["height"] - top["y"] + 24}
    phone = Image.open(io.BytesIO(page.screenshot(full_page=True, clip=clip))).convert("RGB")
    phone.save(OUT / f"together-phone-{mode}.webp", quality=86, method=6)
    print(f"  together-phone-{mode}.webp", phone.size)
    page.emulate_media(reduced_motion="reduce")
    page.set_viewport_size({"width": 1180, "height": 900})
    page.get_by_text("Library visits", exact=True).click()
    chart("Visits each month").get_by_role("button", name="Lakeview").click()  # its line has a gap, and choosing it makes the line thicker
    page.wait_for_timeout(800)
    save("Visits each month", "gap")
    page.set_viewport_size({"width": 400, "height": 900})
    page.wait_for_timeout(800)
    save("Visits each month", "gap-phone")
    page.get_by_text("Trail repairs", exact=True).click()
    chart("Why repairs are open").wait_for()
    save("Why repairs are open", "overlap-phone")
    page.set_viewport_size({"width": 1180, "height": 900})
    page.wait_for_timeout(800)
    save("Why repairs are open", "overlap")
    page.get_by_text("Bus service", exact=True).click()
    chart("Riders against the plan").wait_for()
    save("Riders against the plan", "plan")
    page.set_viewport_size({"width": 400, "height": 900})
    page.wait_for_timeout(800)
    save("Riders against the plan", "plan-phone")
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
            play(browser, f"http://127.0.0.1:{server.server_port}/", mode)
            small(browser, f"http://127.0.0.1:{server.server_port}/", mode)
            take(browser, f"http://127.0.0.1:{server.server_port}/", mode)
        browser.close()


main()
