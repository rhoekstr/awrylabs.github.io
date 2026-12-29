#!/usr/bin/env python3
"""Take the pictures of Lumi on lumi.html from the live site, into assets/lumi/, copy each place's travel sticker,
and make its share image, assets/og/lumi.jpg. Run it again when a place's look changes. The clock and the randomness are fixed, as in Lumi's own scripts/shots.mjs, so two runs of one version match.
The map comes from generate-lumi-map.mjs.
After retaking inari, run generate-card-art.py too: the home page card uses its sticker. It stops, and saves nothing for that picture, if the site opens some other place or shows an error.

Needs playwright and Pillow, and a computer with a graphics card:

    python3 scripts/capture-lumi.py            # everything
    python3 scripts/capture-lumi.py khovsgol   # just this one
"""
import asyncio
import io
import sys
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

OUT = Path(__file__).parent.parent / "assets" / "lumi"
SITE = "https://lumi.awrylabs.com/?still&place="
STILL = """let s = 7, now = 0, id = 0, q = new Map(); Math.random = () => (s = s * 16807 % 2147483647) / 2147483647; performance.now = () => now;
window.requestAnimationFrame = f => (q.set(++id, f), id); window.cancelAnimationFrame = i => q.delete(i);
window.__step = n => { for (let i = 0; i < n; i++) { now += 33; const c = [...q.values()]; q.clear(); c.forEach(f => f(now)); } };"""
SNOWMAN = "{ const L = Lumi, V = L.view(), x = V.x + V.w * %s, a = L.mk(x, 330, 50), b = L.mk(x, 332, 36), c = L.mk(x, 334, 26); b.on = a; c.on = b; c.dress = 1; c.hat = 0; } __step(30);"
SHOTS = {  # name: window size, what to do first, and the part to keep as left, top, right, bottom from 0 to 1
    "village": ((1600, 900), SNOWMAN % ".44", (0, 0, 1, 1)),
    "sleigh": ((1600, 900), "if (!Lumi.fire('sleigh')) throw Error('no sleigh'); __step(325);", (0.24, 0.42, 0.76, 0.84)),
    "lantern-lit": ((1600, 900), "", (0, 0.28, 0.48, 0.82)),
    "lantern-out": ((1600, 900), "Lumi.lamps()[0].poke(3); __step(40);", (0, 0.28, 0.48, 0.82)),
}
PLACES = ["inari", "xuexiang", "york", "woodstock", "khovsgol", "reine", "wengen", "quebec", "zakopane", "ilulissat", "ushuaia", "rothenburg", "ginzan", "goreme", "bukchon", "imlil", "semonkong", "namche", "suzdal", "srinagar", "capeevans", "naseby", "lonquimay", "kiandra"]  # every place, for its sticker


async def visit(browser, name, place, size):
    page = await browser.new_page(viewport={"width": size[0], "height": size[1]}, device_scale_factor=1.5)
    await page.add_init_script(STILL)
    await page.goto(SITE + place)
    await page.wait_for_function("window.Lumi", polling=50)  # the clock is stopped, so the usual way of waiting never looks
    opened = await page.evaluate("document.getElementById('fail').hidden ? Lumi.scene().id : 'an error'")  # an unknown id opens some other place
    if opened != place:
        sys.exit(f"{name}: asked for {place}, got {opened}. Is it live, and spelled as in the game's web/map/map.js?")
    return page


async def sticker(browser, place):
    page = await visit(browser, place, place, (400, 300))
    (OUT / f"{place}.svg").write_text(await page.evaluate("Lumi.scene().sticker()") + "\n")
    print(f"  {place}.svg")
    await page.close()


async def shoot(browser, name, size, first, part):
    page = await visit(browser, name, "inari", size)
    await page.evaluate("document.fonts.ready")
    await page.evaluate("code => { __step(3); new Function(code)(); __step(8); }", first)
    await page.add_style_tag(content="header, nav, #hint { visibility: hidden !important }")
    picture = Image.open(io.BytesIO(await page.screenshot(timeout=60000))).convert("RGB")
    wide, high = picture.size
    picture = picture.crop((round(wide * part[0]), round(high * part[1]), round(wide * part[2]), round(high * part[3])))
    if picture.width > 2000:
        picture = picture.resize((2000, round(picture.height * 2000 / picture.width)), Image.LANCZOS)
    picture.save(OUT / f"{name}.webp", quality=84, method=6)
    card = picture
    if name == "village":  # the postcard at the top, cut to its shape, and a small WebP for older browsers
        wide = round(picture.height * 4 / 3)
        left = round((picture.width - wide) * 0.42)
        card = picture.crop((left, 0, left + wide, picture.height)).resize((1200, 900), Image.LANCZOS)
        picture.resize((1000, round(picture.height * 1000 / picture.width)), Image.LANCZOS).save(OUT / "village-1000.webp", quality=84, method=6)
    card.save(OUT / ("village-card.avif" if name == "village" else f"{name}.avif"), quality=60, speed=3)
    print(f"  {name}.webp {picture.width}x{picture.height} {(OUT / f'{name}.webp').stat().st_size / 1024:.0f} KB")
    await page.close()

SHARE = """<body style="margin:0"><style>
  @font-face { font-family: Fell; src: url(im-fell-english-400.woff2) }
  div { position: relative; width: 1200px; height: 630px; overflow: hidden; background: url(village.webp) 50% 30% / 1200px auto; color: #f8efd9; font-family: Fell }
  div::before { content: ""; position: absolute; inset: 0; background: linear-gradient(#0f1b3800 45%, #0f1b38f2 88%) }
  h1 { position: absolute; left: 56px; bottom: 36px; margin: 0; font-size: 92px; font-weight: 400; line-height: 1 } p { position: absolute; right: 56px; bottom: 50px; margin: 0; font-size: 32px }
</style><div><h1>Go play in the snow</h1><p>awrylabs.com/lumi</p></div>"""


async def share(browser):
    page = await browser.new_page(viewport={"width": 1200, "height": 630})
    draft = OUT / "share-draft.html"  # beside the picture and the font it uses
    draft.write_text(SHARE)
    try:
        await page.goto(draft.as_uri())
        await page.evaluate("document.fonts.ready")
        await page.screenshot(path=OUT.parent / "og" / "lumi.jpg", quality=88)  # WhatsApp shows no picture over 600 KB
    finally:
        draft.unlink()
    print("  og/lumi.jpg")


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--ignore-gpu-blocklist", "--use-angle=metal"])
        only = sys.argv[1:] or [*SHOTS, *PLACES]
        for name in only:  # one at a time, because each one fills the graphics card
            await (sticker(browser, name) if name in PLACES else shoot(browser, name, *SHOTS[name]))
        if "village" in only:  # it is the share picture's background
            await share(browser)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
