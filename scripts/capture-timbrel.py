#!/usr/bin/env python3
"""Take the pictures of Timbrel's mixing desk and bedtime mixer on timbrel.html from the live site, into assets/timbrel/, and make its share image,
assets/og/timbrel.png. Run it again after each release, because the desk gets new controls and a new look with them. It presses Play, but the browser is muted.

Needs playwright and Pillow:

    python3 scripts/capture-timbrel.py
"""
import asyncio
import io
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

OUT = Path(__file__).parent.parent / "assets" / "timbrel"
DESK = "https://timbrel.awrylabs.com/#v=1&seed=7&rain.intensity=0.2&rain.distance=0.1&rain.level=0.6&crickets.count=12&crickets.temperature=20&crickets.level=0.4&surf.size=0.3&surf.level=0.4"  # the same mix as the code on timbrel.html
# Name: window size and sharpness. The picture is whatever fits, so make the big one taller when the desk grows. Then check that no
# sticker it shows is on the page too: each is used only once.
SHOTS = {"desk": (1280, 1324, 1.5), "desk-phone": (390, 660, 2)}

MIXER = "https://timbrel.awrylabs.com/mixer/"
TONIGHT = ["Rain", "Wind", "Fire", "Chimes"]

SHARE = """<body style="margin:0"><style>
  div { box-sizing: border-box; position: relative; width: 1200px; height: 630px; padding: 58px 70px; overflow: hidden; background: #221c18 linear-gradient(170deg, #ffffff1c, #0000 40%); color: #f4ead2; border: 14px solid #0d0a08; font-family: "Avenir Next Condensed", "Arial Narrow", sans-serif }
  h1 { margin: 0; font-size: 130px; line-height: .9; font-weight: 800; text-transform: uppercase } h1 b { color: #f2b92f; font-weight: 800 }
  p { margin: 26px 0 0; font-size: 34px; font-weight: 600 }
  .rain { position: absolute; left: 0; right: 0; bottom: 0; width: 1172px; background: #0b1a12; border-top: 14px solid #0d0a08 }
  i { position: absolute; width: 150px; height: 150px; background: url(stickers.svg) calc(var(--c) * -150px) calc(var(--r) * -150px) / 900px auto no-repeat; filter: drop-shadow(0 2px 3px #000a) }
  u { position: absolute; right: 60px; top: 372px; font-size: 27px; font-weight: 600; text-decoration: none; opacity: .8 }
</style><div><h1>Timbrel<br><b>From scratch</b></h1><p>Rain, surf, crickets, chimes and more, made from code.</p><img class="rain" src="downpour.svg"><u>awrylabs.com/timbrel</u>
<i style="--r:3;--c:0;right:50px;top:40px;rotate:8deg"></i><i style="--r:6;--c:0;right:236px;top:28px;rotate:-7deg"></i><i style="--r:0;--c:1;right:62px;top:204px;rotate:-5deg"></i></div>"""


async def shoot(browser, name, width, height, sharpness):
    page = await browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=sharpness)
    await page.goto(DESK)
    await page.click("#play")
    await page.wait_for_timeout(11500)  # the history screen shows the last ten seconds
    await page.mouse.move(0, 0)
    picture = Image.open(io.BytesIO(await page.screenshot())).convert("RGB")
    if name == "desk":
        picture.resize((960, 993), Image.LANCZOS).save(OUT / "desk-960.webp", quality=74, method=6)  # for ordinary screens
    picture.save(OUT / f"{name}.webp", quality=70 if name == "desk-phone" else 74, method=6)
    print(f"  {name}.webp {picture.width}x{picture.height} {(OUT / f'{name}.webp').stat().st_size / 1024:.0f} KB")


async def mixer(browser, name, width, height, sharpness):
    """The bedtime mixer's tiles, with a few of them on."""
    page = await browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=sharpness)
    await page.goto(MIXER)
    for sound in TONIGHT:
        await page.get_by_role("button", name=sound, exact=True).click()
    await page.mouse.move(0, 0)
    await page.wait_for_timeout(600)
    picture = Image.open(io.BytesIO(await page.locator("#tiles").screenshot())).convert("RGB")
    picture.save(OUT / f"{name}.webp", quality=80, method=6)
    print(f"  {name}.webp {picture.width}x{picture.height} {(OUT / f'{name}.webp').stat().st_size / 1024:.0f} KB")


async def share(browser):
    page = await browser.new_page(viewport={"width": 1200, "height": 630})
    draft = OUT / "share-draft.html"  # beside the pictures it uses
    draft.write_text(SHARE)
    try:
        await page.goto(draft.as_uri())
        await page.screenshot(path=OUT.parent / "og" / "timbrel.png")
    finally:
        draft.unlink()
    print("  og/timbrel.png")


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--mute-audio"])
        await asyncio.gather(*(shoot(browser, name, *how) for name, how in SHOTS.items()),
                             mixer(browser, "mixer", 1100, 900, 1.5), mixer(browser, "mixer-phone", 390, 844, 2), share(browser))
        await browser.close()


asyncio.run(main())
