#!/usr/bin/env python3
"""Take the pictures of Timbrel's mixing desk on timbrel.html from the live site, into assets/timbrel/, and make its share image,
assets/og/timbrel.png. It also writes the pictures' sizes and Timbrel's download size into timbrel.html. Run it again after each release, because the desk
gets new controls and a new look with them. It presses Play, but the browser is muted.

Needs playwright, and Pillow 11.3 or later for AVIF:

    python3 scripts/capture-timbrel.py
"""
import asyncio
import io
import re
from html import unescape
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image
from playwright.async_api import async_playwright

OUT = Path(__file__).parent.parent / "assets" / "timbrel"
PAGE = OUT.parent.parent / "timbrel.html"
DESK, PIANO = (unescape(re.search(rf'href="([^"]+)"[^>]*>{words}', PAGE.read_text())[1]) for words in ("a damp night", "Start with the piano"))
# Name: window size and sharpness. The picture is whatever fits, so make the big one taller when the desk grows. Then check that no
# sticker it shows is on the page too: each is used only once.
SHOTS = {"desk": (1280, 1400, 1.5)}

SHARE = """<body style="margin:0"><style>
  div { box-sizing: border-box; position: relative; width: 1200px; height: 630px; padding: 58px 70px; overflow: hidden; background: #221c18 linear-gradient(170deg, #ffffff1c, #0000 40%); color: #f4ead2; border: 14px solid #0d0a08; font-family: "Avenir Next Condensed", "Arial Narrow", sans-serif }
  h1 { margin: 0; font-size: 130px; line-height: .9; font-weight: 800; text-transform: uppercase } h1 b { color: #f2b92f; font-weight: 800 }
  p { margin: 26px 0 0; font-size: 34px; font-weight: 600 }
  .rain { position: absolute; left: 0; right: 0; bottom: 0; width: 1172px; background: #0b1a12; border-top: 14px solid #0d0a08 }
  i { position: absolute; width: 150px; height: 150px; background: url(stickers.svg) calc(var(--c) * -150px) calc(var(--r) * -150px) / 900px auto no-repeat; filter: drop-shadow(0 2px 3px #000a) }
  u { position: absolute; right: 60px; top: 372px; font-size: 27px; font-weight: 600; text-decoration: none; opacity: .8 }
</style><div><h1>Timbrel<br><b>From scratch</b></h1><p>Rain, birds, a piano and whole songs, made from code.</p><img class="rain" src="downpour.svg"><u>awrylabs.com/timbrel</u>
<i style="--r:1;--c:0;right:50px;top:40px;rotate:8deg"></i><i style="--r:3;--c:0;right:236px;top:28px;rotate:-7deg"></i><i style="--r:0;--c:1;right:62px;top:204px;rotate:-5deg"></i></div>"""


def fix(pattern, text, places=1):
    page, found = re.subn(pattern, text, PAGE.read_text())
    assert found == places, f"timbrel.html has {found} of {pattern}, not {places}"
    PAGE.write_text(page)


def save(picture, name, quality, small=None):
    """As WebP, and the desk as AVIF too, which is a third smaller. `small` is a width for a second copy."""
    formats = {"webp": {"quality": quality, "method": 6}} | ({"avif": {"quality": 48, "speed": 4}} if name.startswith("desk") else {})
    for kind, how in formats.items():
        picture.save(OUT / f"{name}.{kind}", **how)
        if small:
            picture.resize((small, round(picture.height * small / picture.width)), Image.LANCZOS).save(OUT / f"{name}-{small}.{kind}", **how)
        print(f"  {name}.{kind} {picture.width}x{picture.height} {(OUT / f'{name}.{kind}').stat().st_size / 1024:.0f} KB")
    fix(rf'({name}\.webp[^>]*? width=)"\d+" height="\d+"', rf'\1"{picture.width}" height="{picture.height}"')


async def check(page, sounds):
    """The desk ignores what it doesn't know in a link, so a renamed sound would leave a wrong picture."""
    on = await page.locator(".module.on h2").all_text_contents()
    assert on == sounds, f"{on} are on, not {sounds}"
    assert not await page.inner_text("#problem"), await page.inner_text("#problem")


def download_size():
    sizes = (len(urlopen(Request(f"https://timbrel.awrylabs.com/{name}.wasm", headers={"Accept-Encoding": "gzip", "User-Agent": "Mozilla/5.0"})).read()) for name in ("timbrel", "notes", "musicxml"))
    fix(r"about \d+ KB, plus \d+ for songs and \d+ for sheet music", "about {} KB, plus {} for songs and {} for sheet music".format(*(round(size / 5000) * 5 for size in sizes)))


async def shoot(browser, name, width, height, sharpness):
    page = await browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=sharpness)
    await page.goto(DESK)
    await page.click("#play")
    await page.wait_for_timeout(11500)  # the history screen shows the last ten seconds
    await page.mouse.move(0, 0)
    await check(page, ["Rain", "Crickets", "Surf"])
    assert await page.locator("#signal.lit").count(), "the desk is silent"
    picture = Image.open(io.BytesIO(await page.screenshot())).convert("RGB")
    picture = picture.resize((960, round(picture.height * 960 / picture.width)), Image.LANCZOS)  # it is a small photo on the page
    save(picture, name, 74)


async def piano(browser):
    page = await browser.new_page(viewport={"width": 1280, "height": 1000}, device_scale_factor=2)
    await page.goto(PIANO)
    await page.wait_for_timeout(1500)
    await check(page, ["Piano"])
    panel = page.locator(".module").filter(has=page.get_by_role("heading", name="Piano", exact=True))
    picture = Image.open(io.BytesIO(await panel.screenshot())).convert("RGB")
    save(picture, "piano", 74, 720)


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
    download_size()
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--mute-audio"])
        await asyncio.gather(*(shoot(browser, name, *how) for name, how in SHOTS.items()), piano(browser), share(browser))
        await browser.close()


asyncio.run(main())
