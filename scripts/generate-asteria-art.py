#!/usr/bin/env python3
"""Draw Asteria's animated globe: assets/cards/asteria.svg for the cards, and assets/asteria/globe.svg for its page.

The map, the satellites and their paths are Asteria's own, worked out by its code from real orbits. The 45 minutes shown are
around a real pass: the Space Station over Asheville before dawn on December 30, 2026, 75 degrees up. It turns gold while it is
above the horizon there. Needs node and a copy of the Asteria repository:

    python3 scripts/generate-asteria-art.py ../Asteria/web
"""
import importlib.util
import json
import math
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("cards", HERE / "generate-card-art.py")
cards = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cards)

START, MINUTES, SECONDS = "2026-12-30T11:33:00Z", 45, 15
SHOWN = {25544: "Space Station", 48274: "Tiangong", 20580: "Hubble", 54234: "NOAA-21", 7530: "AO-7", 60989: "Sentinel-2C"}
SEA, LAND, SKY, RIM, INK, GOLD = "#241d4b", "#4a3f82", "#1b1636", "#8d82c9", "#f6f2ff", "#ffd36b"
CAMERA = (24, -84)

TRACKS = """
import { readFileSync } from 'fs';
const [web, start, minutes, ids] = process.argv.slice(1), o = await import(web + '/src/orbit.js'), D = await import(web + '/src/data.js');
globalThis.fetch = async f => ({ ok: true, json: async () => JSON.parse(readFileSync(web + '/' + f)), text: async () => readFileSync(web + '/' + f, 'utf8') });
const C = await D.loadCore(), town = C.places.find(p => p.name === 'Asheville'), here = o.makePlace(town.lat, town.lon), d0 = o.toDays(Date.parse(start)), out = {};
for (const id of ids.split(',')) { const s = C.sats.find(s => s.id === +id); out[id] = Array.from({ length: minutes * 4 + 1 }, (_, i) => { const d = d0 + i / 5760, p = o.toGround(o.position(s, d), o.turn(d)); return [...p.map(x => x / o.RE), o.look(here, p).el]; }); }
console.log(JSON.stringify({ tracks: out, town: here.u, map: C.map }));
"""


def unit(lat, lon):
    a, o = math.radians(lat), math.radians(lon)
    return math.cos(a) * math.cos(o), math.cos(a) * math.sin(o), math.sin(a)


a, o = map(math.radians, CAMERA)
RIGHT, UP, OUT = (-math.sin(o), math.cos(o), 0), (-math.sin(a) * math.cos(o), -math.sin(a) * math.sin(o), math.cos(a)), unit(*CAMERA)
dot = lambda p, q: sum(x * y for x, y in zip(p, q))


def draw(data, size, R, coarse, dots, labels):
    """Returns the art and its picture for people who turn motion off."""
    art, mid = cards.Art(SECONDS), size / 2
    at = lambda p: (mid + R * dot(p, RIGHT), mid - R * dot(p, UP), dot(p, OUT))
    n = 1 if size < 200 else 0

    def shape(flat):
        pts, near = [], False
        for lon, lat in zip(flat[::2], flat[1::2]):
            x, y, z = at(unit(lat / 10, lon / 10))
            if z < 0:
                h = math.hypot(x - mid, y - mid) or 1
                x, y = mid + (x - mid) / h * R, mid + (y - mid) / h * R
            else:
                near = True
            if not pts or math.hypot(x - pts[-1][0], y - pts[-1][1]) > coarse:
                pts.append((x, y))
        box = max((max(p[i] for p in pts) - min(p[i] for p in pts) for i in (0, 1)), default=0)
        return "M" + "L".join(f"{x:.{n}f} {y:.{n}f}" for x, y in pts) + "Z" if near and len(pts) > 2 and box > coarse * 2 else ""

    land, lakes = ("".join(map(shape, data["map"][k])) for k in ("land", "lakes"))
    body = f'<circle cx="{mid}" cy="{mid}" r="{R}" fill="{SEA}"/><path d="{land}" fill="{LAND}" stroke="{LAND}" stroke-width="{size / 300:.2f}"/><path d="{lakes}" fill="{SEA}"/><circle cx="{mid}" cy="{mid}" r="{R}" fill="none" stroke="{RIM}" stroke-width="{size / 160:.2f}" opacity=".55"/>'
    still = body
    hx, hy, _ = at(data["town"])
    you = f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{dots * .85:.1f}" fill="{SKY}" stroke="{GOLD}" stroke-width="{dots * .5:.1f}"/>'
    say = lambda x, y, text, color, end=False: f'<text x="{x:.0f}" y="{y:.0f}" fill="{color}" font-size="{size / 27:.0f}" font-family="Avenir Next,Segoe UI,Roboto,sans-serif" font-weight="600"{" text-anchor=\"end\"" if end else ""} stroke="{SKY}" stroke-width="5" stroke-linejoin="round" paint-order="stroke">{text}</text>'
    if labels:
        you += say(hx - dots * 2, hy + size / 80, "You", GOLD, True)
    body, still = body + you, still + you
    for key, name in SHOWN.items():
        pts = [(*at(p[:3]), p[3]) for p in data["tracks"][str(key)]]
        seen = [z > 0 or math.hypot(x - mid, y - mid) > R for x, y, z, _ in pts]
        i = 0
        while i < len(pts):
            if not seen[i]:
                i += 1
                continue
            j = i
            while j + 1 < len(pts) and seen[j + 1]:
                j += 1
            if j - i >= 12:
                part, far = pts[i:j + 1], [0]
                for p, q in zip(part, part[1:]):
                    far.append(far[-1] + math.hypot(p[0] - q[0], p[1] - q[1]))
                when = lambda k: (i + k) / (len(pts) - 1) * SECONDS
                line = "M" + "L".join(f"{p[0]:.1f} {p[1]:.1f}" for p in part[::6] + ([part[-1]] if (len(part) - 1) % 6 else []))
                steps = sorted({round(k * (len(part) - 1) / 10) for k in range(11)})
                trail = size / 9
                for up in ((False, True) if key == 25544 else (False,)):  # gold is drawn over white, while it is above the town
                    color = GOLD if up else INK
                    high = [k for k, p in enumerate(part) if p[3] > 0] if up else range(len(part))
                    if not high:
                        continue
                    t0, t1 = when(high[0]), when(high[-1])
                    for dash, width, solid in ((trail, dots * .55, .55), (.01, dots * (2.4 if key == 25544 else 1.9), 1)):
                        first, last = max(t0, .02), min(t1, SECONDS - .02)
                        keys = [(when(k), f"stroke-dashoffset:{dash - far[k]:.1f}") for k in steps]
                        fade = [(0, "opacity:0"), (first, "opacity:0"), (min(first + .3, last), f"opacity:{solid}"), (max(last - .3, first), f"opacity:{solid}"), (last, "opacity:0"), (SECONDS, "opacity:0")]
                        if keys[0][0] > 0:
                            keys.insert(0, (0, keys[0][1]))
                        if keys[-1][0] < SECONDS:
                            keys.append((SECONDS, keys[-1][1]))
                        look = f'fill="none" stroke="{color}" stroke-width="{width:.1f}" stroke-linecap="{"round" if dash < 1 else "butt"}" stroke-dasharray="{dash if dash < 1 else round(dash, 1)} 9999"'
                        body += f'<g opacity="0" {art.move(*fade, ease="linear")}><path d="{line}" {look} stroke-dashoffset="9999" {art.move(*keys, ease="linear")}/></g>'
                    # the still picture: the station a little after it was highest, so it doesn't cover the town
                now = max(range(len(pts)), key=lambda k: data["tracks"]["25544"][k][3]) + 14
                if i <= now <= j:
                    k, color = now - i, GOLD if key == 25544 else INK
                    back = next((m for m in range(k, -1, -1) if far[k] - far[m] > trail), 0)
                    x, y = part[k][:2]
                    still += f'<path d="M{"L".join(f"{p[0]:.1f} {p[1]:.1f}" for p in part[back:k + 1:3] + [part[k]])}" fill="none" stroke="{color}" stroke-width="{dots * .55:.1f}" opacity=".55"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{dots * (1.2 if key == 25544 else .95):.1f}" fill="{color}"/>'
                    if labels and key == 25544:
                        still += say(x + dots * 2, y - size / 60, name, color)
            i = j + 1
    if labels:  # the station's name follows it while it is gold
        pts = [(*at(p[:3]), p[3]) for p in data["tracks"]["25544"]]
        high = [k for k, p in enumerate(pts) if p[3] > 0]
        t = lambda k: k / (len(pts) - 1) * SECONDS
        put = lambda k: f"transform:translate({pts[k][0]:.0f}px,{pts[k][1]:.0f}px)"
        ks = sorted({high[0] + round(m * (high[-1] - high[0]) / 6) for m in range(7)})
        go = art.move((0, put(ks[0])), *((t(k), put(k)) for k in ks), (SECONDS, put(ks[-1])), ease="linear")
        see = art.move((0, "opacity:0"), (t(ks[0]), "opacity:0"), (t(ks[0]) + .3, "opacity:1"), (t(ks[-1]) - .3, "opacity:1"), (t(ks[-1]), "opacity:0"), (SECONDS, "opacity:0"), ease="linear")
        body += f'<g opacity="0" {see}><g {go}>{say(dots * 2, -size / 60, SHOWN[25544], GOLD)}</g></g>'
    return art, body, still


web = str(Path(sys.argv[1]).resolve())
data = json.loads(subprocess.check_output(["node", "--input-type=module", "-e", TRACKS, web, START, str(MINUTES), ",".join(map(str, SHOWN))], text=True))
art, body, still = draw(data, 96, 39, .9, 2.6, False)
art.save("asteria", SKY, body, still=still)
art, body, still = draw(data, 600, 225, 2.2, 7, True)
base = "*{transform-box:view-box;transform-origin:0 0}"
for name, css, picture in (("globe", base + "".join(art.css), body), ("globe-still", "", still)):
    s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600"><style>{css}</style>{picture}</svg>\n'
    (HERE.parent / "assets" / "asteria" / f"{name}.svg").write_text(s)
    print(f"  asteria/{name}.svg {len(s) / 1024:.1f} KB")
