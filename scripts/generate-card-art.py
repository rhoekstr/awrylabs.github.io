#!/usr/bin/env python3
"""Draw the animated project pictures on the home page cards: assets/cards/{morass,wopr,tyche,gravel,kindling,thallo,embeddings,tekmor,lumi,pisar,scrutable}.svg.
It also draws the contour lines behind the Morass page, morass/contours.svg.

Each is one SVG with its own CSS animation, so it stays sharp, weighs a few KB and needs no script.
The plain attributes are the still picture. It is saved as <name>-still.svg, and index.html shows it to people
who turn motion off, because browsers ignore that setting inside an image.

    python3 scripts/generate-card-art.py
"""
import json
import math
import random
import re
from pathlib import Path

OUT = Path(__file__).parent.parent / "assets" / "cards"


class Art:
    def __init__(self, seconds):
        self.T, self.css, self.n = seconds, [], 0

    def move(self, *keys, ease="ease-in-out"):
        """keys are (seconds, css). Returns the attribute that plays them once per cycle."""
        self.n += 1
        frames = "".join(f"{max(0, min(100, t / self.T * 100)):.2f}%{{{c}}}" for t, c in keys)
        self.css.append(f"@keyframes k{self.n}{{{frames}}}.k{self.n}{{animation:k{self.n} {self.T}s {ease} infinite}}")
        return f'class="k{self.n}"'

    def scene(self, a, b, body, still=False):
        """Show body from a to b seconds, with a short fade either side."""
        f = 0.25
        keys = [(0, "opacity:1"), (b - f, "opacity:1"), (b, "opacity:0"), (self.T - f, "opacity:0"), (self.T, "opacity:1")] if a == 0 else \
               [(0, "opacity:0"), (a - f, "opacity:0"), (a, "opacity:1"), (b - f, "opacity:1"), (b, "opacity:0"), (self.T, "opacity:0")]
        return f'<g opacity="{int(still)}" {self.move(*keys, ease="linear")}>{body}</g>'

    def pop(self, t, body):
        """body appears at t seconds."""
        return f'<g {self.move((0, "opacity:0"), (t, "opacity:0"), (t + .18, "opacity:1"), (self.T, "opacity:1"))}>{body}</g>'

    def save(self, name, bg, body, defs="", still=None):
        base = "*{transform-box:view-box;transform-origin:0 0}.c,.c *{transform-box:fill-box;transform-origin:center}"
        plain = "" if still else defs
        still, plain = (re.sub(r' class="[kf]\d+"', "", part) for part in (still or body, plain))
        for file, css, art, defs in ((name, base + "".join(self.css), body, defs), (f"{name}-still", base, still, plain)):
            s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><style>{css}</style>{defs}<rect width="96" height="96" fill="{bg}"/>{art}</svg>\n'
            (OUT / f"{file}.svg").write_text(s)
            print(f"  {file}.svg {len(s) / 1024:.1f} KB, {self.T} s")


def wopr():
    a = Art(20)
    dim, lit = "#00AA30", "#00FF41"
    # Global Thermonuclear War: two countries, two tracks
    def land(points, left, top, wide, squash):
        """An outline from (longitude, latitude) points, scaled to fit."""
        x0, y0 = min(p[0] for p in points), max(p[1] for p in points)
        k = wide / (max(p[0] for p in points) - x0)
        return "M" + "L".join(f"{left + (x - x0) * k:.1f} {top + (y0 - y) * k / squash:.1f}" for x, y in points) + "Z"

    us = land(((-124.7, 48.4), (-95, 49), (-88, 48), (-84, 46.5), (-82.5, 45), (-83, 42), (-79, 43), (-75, 45), (-71, 45), (-69, 47.3), (-67, 45), (-70, 43), (-70, 41.5),
               (-74, 40.5), (-76, 37), (-75.5, 35), (-81, 31.5), (-80, 27), (-80.5, 25.2), (-82, 27), (-83, 29.5), (-85, 29.8), (-89.5, 29.3), (-94, 29.6), (-97, 28), (-97.3, 26),
               (-99.5, 27.5), (-101.5, 29.8), (-104.5, 29.6), (-106.5, 31.8), (-114.8, 32.5), (-117, 32.5), (-120.6, 34.5), (-122.5, 37.5), (-124.3, 40.3)), 5, 58, 43, .78)
    ru = land(((28, 69), (33, 69.5), (41, 67), (38, 64.5), (44, 66), (54, 68.5), (68, 69), (70, 73), (80, 73.5), (90, 75.5), (104, 77.7), (113, 74), (130, 71), (140, 72.5), (160, 70),
               (180, 69), (180, 65), (170, 60), (163, 58), (157, 51), (156, 57), (160, 61), (142, 59), (137, 54), (141, 52), (135, 43.5), (131, 43), (131, 47.7), (120, 53), (117, 49.5),
               (98, 50.5), (87, 49), (80, 51), (70, 55), (61, 53.5), (61, 51), (50, 51.5), (47, 42), (38, 45), (40, 49.5), (33, 52), (28, 58), (30, 62)), 43, 29, 49, .5)
    war = f'<g fill="#002B10" stroke="{dim}" stroke-width="1.8" stroke-linejoin="round"><path d="{us}"/><path d="{ru}"/></g>'
    for path, end, t in (("M27 68Q34 6 60 42", (60, 42), .6), ("M74 38Q50 -18 15 66", (15, 66), 1.7)):
        draw = a.move((0, "stroke-dashoffset:100"), (t, "stroke-dashoffset:100"), (t + 1.9, "stroke-dashoffset:0"), (20, "stroke-dashoffset:0"), ease="linear")
        head = a.move((0, "stroke-dashoffset:0;opacity:0"), (t - .02, "stroke-dashoffset:0;opacity:0"), (t, "stroke-dashoffset:0;opacity:1"), (t + 1.9, "stroke-dashoffset:-100;opacity:1"), (t + 1.95, "stroke-dashoffset:-100;opacity:0"), (20, "stroke-dashoffset:-100;opacity:0"), ease="linear")
        war += f'<path d="{path}" pathLength="100" stroke-dasharray="100" fill="none" stroke="{lit}" stroke-width="2" {draw}/>'
        war += f'<path d="{path}" pathLength="100" stroke-dasharray=".1 200" fill="none" stroke="#D8FFE0" stroke-width="5.5" stroke-linecap="round" opacity="0" {head}/>'
        for k, r in enumerate((6, 10)):
            s = t + 1.9 + k * .22
            ring = a.move((0, "transform:scale(0);opacity:0"), (s, "transform:scale(0);opacity:1"), (s + .9, "transform:scale(1);opacity:.9" if k == 0 else "transform:scale(1);opacity:.35"), (20, "transform:scale(1);opacity:.35"), ease="ease-out")
            war += f'<g class="c"><circle cx="{end[0]}" cy="{end[1]}" r="{r}" fill="none" stroke="{lit}" stroke-width="2" {ring}/></g>'
    out = a.scene(0, 6, war, still=True)
    # Tic-tac-toe, played to a tie
    c, t0 = (22, 48, 74), 6.3
    body = f'<path d="M35 11V85M61 11V85M11 35H85M11 61H85" stroke="{dim}" stroke-width="2.6"/><g stroke="{lit}" stroke-width="3.8">'
    for k, i in enumerate((4, 0, 3, 5, 6, 2, 1, 7, 8)):  # O and X take turns; O starts in the middle
        x, y = c[i % 3], c[i // 3]
        body += a.pop(t0 + k * .24, f'<circle cx="{x}" cy="{y}" r="7.6"/>' if k % 2 == 0 else f'<path d="M{x-7} {y-7}l14 14m0-14l-14 14"/>')
    out += a.scene(6, 9.5, f'<g fill="none" stroke-linecap="round">{body}</g></g>')
    # Connect Four: discs drop until one side has a diagonal
    X, Y = (18, 38, 58, 78), (21, 39, 57, 75)
    body = f'<rect x="7" y="10" width="82" height="76" rx="7" fill="#002B10" stroke="{dim}" stroke-width="2.4"/>' + "".join(f'<circle cx="{x}" cy="{y}" r="7" fill="#000900"/>' for x in X for y in Y)
    for k, (cx, r) in enumerate(((0, 3), (1, 3), (1, 2), (2, 3), (3, 3), (2, 2), (2, 1), (3, 2), (0, 2), (3, 1), (3, 0))):
        s, d = 9.7 + k * .22, 10 + Y[r]
        m = a.move((0, f"transform:translateY(-{d}px)"), (s, f"transform:translateY(-{d}px)"), (s + .28, "transform:translateY(0)"), (20, "transform:translateY(0)"), ease="ease-in")
        mine = (cx, r) in ((0, 3), (1, 2), (2, 1), (3, 0))
        body += f'<circle cx="{X[cx]}" cy="{Y[r]}" r="{6.6 if mine else 5.4}" fill="{lit if mine else "none"}" stroke="{lit if mine else dim}" stroke-width="{0 if mine else 2.4}" {m}/>'
    out += a.scene(9.5, 13, body)
    # Dots and Boxes
    p = (20, 48, 76)
    body = ""
    for k, (i, j, v) in enumerate(((0, 0, 0), (1, 1, 1), (0, 0, 1), (1, 2, 0), (1, 0, 1), (0, 1, 0), (2, 1, 1), (1, 1, 0))):
        s = 13.2 + k * .28
        line = f"M{p[i]} {p[j]}" + (f"V{p[j + 1]}" if v else f"H{p[i + 1]}")
        body += a.pop(s, f'<path d="{line}" stroke="{lit}" stroke-width="3.6" stroke-linecap="round"/>')
        if k in (5, 7):
            q = 0 if k == 5 else 1
            body += a.pop(s + .1, f'<rect x="{p[q] + 5}" y="{p[q] + 5}" width="18" height="18" rx="3" fill="{dim}"/>')
    body += "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="#A8EEB4"/>' for x in p for y in p)
    out += a.scene(13, 16.5, body)
    # Go
    g = (16, 32, 48, 64, 80)
    body = f'<path d="{"".join(f"M{v} 16V80M16 {v}H80" for v in g)}" stroke="{dim}" stroke-width="1.8" stroke-linecap="square"/>'
    for k, (i, j) in enumerate(((2, 2), (2, 1), (1, 1), (3, 2), (3, 1), (3, 3), (1, 3), (2, 3), (4, 2), (1, 2))):
        x, y = g[i], g[j]
        body += a.pop(16.7 + k * .26, f'<circle cx="{x}" cy="{y}" r="6.8" fill="{lit}"/>' if k % 2 == 0 else f'<circle cx="{x}" cy="{y}" r="6" fill="#000900" stroke="{lit}" stroke-width="2"/>')
    out += a.scene(16.5, 20, body)
    a.save("wopr", "#000900", out)


def tyche():
    a = Art(15)
    pink, blue, green, yellow, violet, ink = "#FF10F0", "#00E5FF", "#39FF14", "#FFFF00", "#C77DFF", "#1A0633"

    def flips(s, turns, d=1.5):
        """A coin-style flip: squash to an edge and back, slower each time."""
        k, t = [(0, "transform:scaleX(1)"), (s, "transform:scaleX(1)")], s
        for i in range(turns):
            step = d * (i + 1.5) / sum(j + 1.5 for j in range(turns))
            k += [(t + step / 2, "transform:scaleX(.04)"), (t + step, "transform:scaleX(1)")]
            t += step
        return a.move(*k, (15, "transform:scaleX(1)"), ease="linear"), t - step / 2

    def swap(t):
        """Hide one face and show the other at t."""
        off = a.move((0, "opacity:1"), (t, "opacity:1"), (t + .01, "opacity:0"), (15, "opacity:0"), ease="linear")
        on = a.move((0, "opacity:0"), (t, "opacity:0"), (t + .01, "opacity:1"), (15, "opacity:1"), ease="linear")
        return off, on

    # Dice
    pips = {5: ((33, 33), (63, 33), (48, 48), (33, 63), (63, 63)), 2: ((35, 35), (61, 61)), 3: ((33, 33), (48, 48), (63, 63)), 4: ((34, 34), (62, 34), (34, 62), (62, 62))}
    colors = (blue, green, yellow, green, blue)
    faces = ""
    for f, (s, e) in {2: (0, .55), 4: (.55, .95), 3: (.95, 1.4), 5: (1.4, 15)}.items():
        k = [(0, f"opacity:{int(s == 0)}")] + ([(s, "opacity:0"), (s + .01, "opacity:1")] if s else []) + [(e, "opacity:1")] + ([(e + .01, "opacity:0"), (15, "opacity:0")] if e < 15 else [])
        faces += f'<g opacity="{int(f == 5)}" {a.move(*k, ease="linear")}>' + "".join(f'<circle cx="{x}" cy="{y}" r="5.6" fill="{colors[i]}"/>' for i, (x, y) in enumerate(pips[f])) + "</g>"
    roll = a.move((0, "transform:rotate(-200deg) scale(.82)"), (1.5, "transform:rotate(8deg) scale(1.04)"), (1.9, "transform:rotate(-10deg) scale(1)"), (15, "transform:rotate(-10deg) scale(1)"), ease="ease-out")
    out = a.scene(0, 3, f'<g class="c"><g transform="rotate(-10)" {roll}><rect x="20" y="20" width="56" height="56" rx="13" fill="{ink}" stroke="{pink}" stroke-width="4"/>{faces}</g></g>', still=True)
    # Coin
    star = "M48 32L52.7 42.6L64.2 43.8L55.6 51.5L58 62.8L48 57L38 62.8L40.4 51.5L31.8 43.8L43.3 42.6Z"
    m, t = flips(3.1, 4)
    off, on = swap(t)
    out += a.scene(3, 6, f'<g class="c"><g {m}><circle cx="48" cy="48" r="31" fill="{ink}" stroke="{blue}" stroke-width="4"/><circle cx="48" cy="48" r="23.5" fill="none" stroke="{blue}" stroke-width="1.8"/><path d="M54 35A14 14 0 1 0 61 55A12 12 0 0 1 54 35Z" fill="#E6D9FF" {off}/><path d="{star}" fill="{yellow}" {on}/></g></g>')
    # Slot machine: three reels stop one after another on 7 7 7
    seven = lambda x, y, c: f'<path d="M{x-6} {y-9}H{x+6}L{x-2} {y+9}" fill="none" stroke="{c}" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
    reels = ""
    for i, x in enumerate((25, 48, 71)):
        strip = seven(x, 48, yellow) + f'<circle cx="{x}" cy="16" r="7" fill="{pink}"/><path d="M{x} -25L{x+8} -16L{x} -7L{x-8} -16Z" fill="{blue}"/><rect x="{x-7}" y="-55" width="14" height="14" rx="3" fill="{green}"/><circle cx="{x}" cy="-80" r="7" fill="{pink}"/>' + seven(x, -112, blue)
        s = a.move((0, "transform:translateY(160px)"), (6.05, "transform:translateY(160px)"), (7.1 + i * .4, "transform:translateY(-4px)"), (7.25 + i * .4, "transform:translateY(0)"), (15, "transform:translateY(0)"), ease="ease-out")
        reels += f"<g {s}>{strip}</g>"
    out += a.scene(6, 9, f'<rect x="11" y="28" width="74" height="40" rx="8" fill="{ink}"/><g clip-path="url(#w)">{reels}</g><path d="M36.5 28V68M59.5 28V68" stroke="{pink}" stroke-width="2"/><rect x="11" y="28" width="74" height="40" rx="8" fill="none" stroke="{pink}" stroke-width="4"/>')
    # Card
    m, t = flips(9.2, 3, 1.4)
    off, on = swap(t)
    heart = "M48 64C38 56 33 50 33 43.5C33 38 37 35 41 35C44 35 46.7 36.8 48 39.5C49.3 36.8 52 35 55 35C59 35 63 38 63 43.5C63 50 58 56 48 64Z"
    out += a.scene(9, 12, f'<g class="c"><g {m}><rect x="24" y="14" width="48" height="68" rx="8" fill="{ink}" stroke="{violet}" stroke-width="4"/><path d="M34 24L62 72M62 24L34 72M48 24V72M34 48H62" stroke="{violet}" stroke-width="2.4" {off}/><path d="{heart}" fill="{pink}" {on}/></g></g>')
    # Rock, paper, scissors
    glyph = ('<path d="M35 55C33 45 40 38 49 38C58 38 63 45 61 54C60 61 54 63 47 63C40 63 36 61 35 55Z" fill="#39FF14"/>',
             '<path d="M37 35H55L61 41V65H37Z" fill="#00E5FF"/><path d="M42 46H56M42 52H56M42 58H51" stroke="#1A0633" stroke-width="2.4"/>',
             '<g fill="none" stroke="#FF10F0" stroke-width="4" stroke-linecap="round"><path d="M37 33L55 56M59 33L41 56"/><circle cx="37.500" cy="61" r="4.600"/><circle cx="58.500" cy="61" r="4.600"/></g>')
    body = f'<circle cx="48" cy="48" r="33" fill="{ink}" stroke="{green}" stroke-width="4"/>'
    for i, g in enumerate(glyph):
        s = [12.05 + .3 * i + .9 * r for r in range(2)]
        k = [(0, "opacity:0")]
        for q in s:
            k += [(q, "opacity:0"), (q + .01, "opacity:1")] + ([(q + .29, "opacity:1"), (q + .3, "opacity:0")] if not (i == 2 and q == s[-1]) else [])
        k.append((15, "opacity:1" if i == 2 else "opacity:0"))
        body += f'<g {a.move(*k, ease="linear")}>{g}</g>'
    out += a.scene(12, 15, body)
    a.save("tyche", "url(#g)", out, '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#2B0A55"/><stop offset="1" stop-color="#8B26FF"/></linearGradient><clipPath id="w"><rect x="13" y="30" width="70" height="36" rx="6"/></clipPath></defs>')


def morass():
    """A real game, move by move: the shipped engine playing itself, saved in scripts/data/morass-game.json.
    Each move spreads out from its pin, and the borders settle where the engine put them."""
    game = json.loads((Path(__file__).parent / "data/morass-game.json").read_text())
    a, T, end = Art(16), 16, 15.2
    land, clips, pins = "", "", ""
    for i, move in enumerate(game["moves"]):
        (x, y), t = move["at"], .4 + i * .78
        grow = lambda k: f"transform:translate({x}px,{y}px) scale({k})"
        clips += f'<clipPath id="c{i}"><circle r="140" {a.move((0, grow(0)), (t, grow(0)), (t + .9, grow(.43)), (t + 1.3, grow(1)), (T, grow(1)), ease="ease-out")}/></clipPath>'
        board = f'<path d="M0 0H96V96H0Z" fill="#5A5243" stroke="none"/><path d="{move["sand"]}" fill="#D7C7A8"/><path d="{move["slate"]}" fill="#7F929B"/>'
        land += f'<g clip-path="url(#c{i})">{board}</g>'
        shape = f'<circle cx="{x}" cy="{y}" r="3.2" fill="#8A5440" stroke="#EAD9B8" stroke-width=".9"/>' if move["player"] == 1 else f'<path d="M{x} {y - 4}l4 4l-4 4l-4 -4Z" fill="#22282B" stroke="#C3CDD1" stroke-width=".9"/>'
        pins += a.pop(t, shape)
    show = a.move((0, "opacity:0"), (.3, "opacity:1"), (end, "opacity:1"), (T - .1, "opacity:0"), (T, "opacity:0"), ease="linear")
    draw = lambda ground: f'<g {show}><g stroke="#15120D" stroke-width="1" stroke-linejoin="round">{ground}</g></g><path d="{game["hills"]}" fill="none" stroke="#4A3B28" stroke-opacity=".28" stroke-width=".7"/><g {show}>{pins}</g>'
    a.save("morass", "#5A5243", draw(land), f"<defs>{clips}</defs>", still=draw(board))  # the still needs only the last board
    # the same hills, smoothed, are the background of Morass's page
    smooth = ""
    for part in game["hills"].split("M")[1:]:
        q = [tuple(map(float, xy.split())) for xy in part.replace("Z", "").split("L")]
        mid = [((ax + bx) / 2, (ay + by) / 2) for (ax, ay), (bx, by) in zip(q, q[1:])]
        smooth += f"M{q[0][0]:g} {q[0][1]:g}L{mid[0][0]:.1f} {mid[0][1]:.1f}" + "".join(f"Q{x:g} {y:g} {mx:.1f} {my:.1f}" for (x, y), (mx, my) in zip(q[1:], mid[1:])) + f"L{q[-1][0]:g} {q[-1][1]:g}"
    (OUT.parent.parent / "morass/contours.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><path d="{smooth}" fill="none" stroke="#8a6a45" stroke-opacity=".2" stroke-width=".14"/></svg>\n')


def gravel():
    """Asheville, where the Swannanoa meets the French Broad, from Gravel's own flood run (gravel/asheville/dashboard.html).
    Real streets, real FEMA zones, and each road changes at the stage Gravel says it does: red is blocked, yellow is stranded."""
    page, read = (OUT.parent.parent / "gravel/asheville/dashboard.html").read_text(), json.JSONDecoder().raw_decode
    roads, zones = (read(page, page.index(f"{key} = ") + len(key) + 3)[0] for key in ("EDGES", "HAZARD"))
    lon, lat, km, q = -82.5625, 35.5672, 4.7, 4  # the middle, the width, and grid steps per unit
    k = 96 * q * 111.32 / km
    spot = lambda p: (round((p[0] - lon) * math.cos(math.radians(lat)) * k) + 48 * q, 48 * q - round((p[1] - lat) * k))
    inside = lambda pts, m: any(-m * q < x < (96 + m) * q and -m * q < y < (96 + m) * q for x, y in pts)

    def steps(line):
        """A path in small relative steps, which is a third the size."""
        return f"M{line[0][0]} {line[0][1]}l" + " ".join(f"{b[0] - a[0]} {b[1] - a[1]}" for a, b in zip(line, line[1:])).replace(" -", "-")

    links = {}  # each stretch of road once, and the worst that happens to it
    for road in roads:
        pts = [spot(p) for p in road["path"]]
        if inside(pts, 1):
            fate = (2, road["round"]) if road["round"] is not None else (1, road["strand"]) if road["strand"] is not None else (0, 0)
            for pair in zip(pts, pts[1:]):
                if pair[0] != pair[1]:
                    pair = tuple(sorted(pair))
                    links[pair] = max(links.get(pair, (0, 0)), fate, key=lambda f: f[0])
    groups = {}
    for pair, (kind, stage) in links.items():
        groups.setdefault((kind, stage if stage < 5 else math.ceil(stage / 4) * 4), []).append(pair)

    def draw(pairs):
        """Join the stretches end to end, going as straight as possible."""
        near, d = {}, ""
        for a, b in pairs:
            near.setdefault(a, set()).add(b)
            near.setdefault(b, set()).add(a)
        for start in sorted(near, key=lambda n: (len(near[n]) % 2 == 0, n)):
            while near[start]:
                line = [start]
                while near[line[-1]]:
                    at, was = line[-1], line[-2] if len(line) > 1 else line[-1]
                    to = min(near[at], key=lambda n: (-((at[0] - was[0]) * (n[0] - at[0]) + (at[1] - was[1]) * (n[1] - at[1])) / math.dist(n, at), n))
                    near[at].remove(to)
                    near[to].remove(at)
                    line.append(to)
                d += steps(line)
        return d

    a = Art(14)
    back, T = 12.2, 14
    water = {"river": "", "flood": "", "worst": ""}
    for zone in zones["features"]:
        p, g = zone["properties"], zone["geometry"]
        name = "river" if "FLOODWAY" in (p["ZONE_SUBTY"] or "") else "flood" if p["FLD_ZONE"] in ("AE", "A") else "worst"
        for ring in (r for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]) for r in poly):
            pts = [tuple(max(-9 * q, min(105 * q, v)) for v in spot(c)) for c in ring]
            pts = [b for a_, b in zip([None] + pts, pts) if a_ != b]
            if len(pts) > 3 and inside(pts, 0):
                water[name] += steps(pts) + "z"
    rise = lambda t0, t1: a.move((0, "opacity:0"), (t0, "opacity:0"), (t1, "opacity:1"), (back, "opacity:1"), (T - .6, "opacity:0"), (T, "opacity:0"))
    body = f'<path d="{water["worst"]}" fill="#143F6E" {rise(4.5, 9)}/><path d="{water["flood"]}" fill="#1B5694" {rise(.8, 5)}/><path d="{water["river"]}" fill="#1B5694"/>'
    lines = f'<path d="{draw(groups.pop((0, 0)))}"/>'
    for (kind, stage), pairs in sorted(groups.items()):
        t, calm = .4 + 9.6 * (stage / 60) ** .55, "stroke:#639ED3;stroke-width:2.3"  # the 60 stages in order, slower at the start
        now = ("", "stroke:#FFC83D;stroke-width:4.2", "stroke:#FF4B3E;stroke-width:4.6")[kind]
        m = a.move((0, calm), (t, calm), (t + .5, now), (back, now), (T - .6, calm), (T, calm))
        lines += f'<path d="{draw(pairs)}" stroke="{("", "#FFC83D", "#FF4B3E")[kind]}" stroke-width="{(0, 4.2, 4.6)[kind]}" {m}/>'
    a.save("gravel", "#071A2C", f'<g transform="scale({1 / q})" fill-rule="evenodd">{body}<g fill="none" stroke="#639ED3" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">{lines}</g></g>',
           "<desc>Roads © OpenStreetMap contributors. Flood zones: FEMA National Flood Hazard Layer. Analysis: Gravel.</desc>")


def kindling():
    """Rows are people, columns are things. Heat goes from what you like, to people who like it too, to the thing they
    have and you don't. That one catches fire, and the fire takes everything."""
    a = Art(14)
    M, you = ("100100", "010011", "010110", "010100", "101001", "001110"), 3
    ash, at = "#4B2C1F", lambda i: 13 + i * 14
    mine = [c for c in range(6) if M[you][c] == "1"]
    alike = [r for r in range(6) if r != you and any(M[r][c] == "1" for c in mine)]
    pick = max((c for c in range(6) if c not in mine), key=lambda c: sum(M[r][c] == "1" for r in alike))
    found, caught, out_at = 4.4, 6, 11.6  # the recommendation glows, catches, and the fire starts to die
    gone = (12.9, "transform:scale(1);opacity:0"), (14, "transform:scale(0);opacity:0")
    dots, lines, fire = "", "", ["", "", ""]  # the fire is drawn a colour at a time, so the flames run together
    for k in range(4):  # four ways to flicker, shared by all the flames
        a.css.append(f"@keyframes f{k}{{0%{{transform:skewX({4 - k}deg)}}35%{{transform:skewX({k - 5}deg) scaleY(.86)}}70%{{transform:skewX({k + 1}deg) scaleY(1.08)}}100%{{transform:skewX(-3deg) scaleY(.93)}}}}.f{k}{{animation:f{k} {.62 + k * .11:.2f}s ease-in-out infinite alternate}}")
    for r in range(6):
        for c in range(6):
            x, y, here = at(c), at(r), (r, c) == (you, pick)
            if M[r][c] == "0" and not here:
                dots += f'<circle cx="{x}" cy="{y}" r="1.5" fill="{ash}"/>'
                continue
            if not here:
                dots += f'<circle cx="{x}" cy="{y}" r="5" fill="{ash}"/>'
            if r == you: t, hue = .6 + (0 if here else mine.index(c) * .25), "#FFC445"
            elif r in alike and c in mine: t, hue = 1.5 + abs(r - you) * .26, "#F47A12"
            elif r in alike: t, hue = 2.8 + abs(c - pick) * .12 + r * .1, "#D9480F" if c == pick else "#A8330A"
            else: t = None  # nobody passed the heat on, until the fire
            if t and not here:
                m = a.move((0, "transform:scale(0);opacity:0"), (t, "transform:scale(0);opacity:1"), (t + .22, "transform:scale(1.35);opacity:1"), (t + .6, "transform:scale(1);opacity:1"), (out_at, "transform:scale(1);opacity:1"), *gone)
                dots += f'<g transform="translate({x} {y})"><circle r="5.4" fill="{hue}" {m}/></g>'
            if r in alike and c == pick:  # this column's heat runs into the empty place in your row
                m = a.move((0, "stroke-dashoffset:100;opacity:0"), (found - .75, "stroke-dashoffset:100;opacity:0"), (found - .7, "stroke-dashoffset:100;opacity:1"), (found, "stroke-dashoffset:0;opacity:1"), (out_at - 2, "stroke-dashoffset:0;opacity:1"), (out_at - 1.5, "stroke-dashoffset:0;opacity:0"), (14, "stroke-dashoffset:0;opacity:0"))
                lines += f'<path d="M{x} {y}V{at(you)}" pathLength="100" stroke-dasharray="100" stroke="#D9480F" stroke-width="3.4" {m}/>'
            # Fire climbs faster than it falls
            far = math.hypot(c - pick, (r - you) * (.75 if r < you else 1.25))
            t = caught if here else caught + .55 + far * .5
            big = 1.45 if here else 1.12 - .06 * ((r * 5 + c * 3) % 4)
            s, end = lambda q: f"transform:scale({q * big:.2f})", out_at + (.9 if here else .12 * ((r * 3 + c) % 5))
            m = a.move((0, s(0) + ";opacity:0"), (t, s(0) + ";opacity:1"), (t + .3, s(1.3) + ";opacity:1"), (t + .65, s(1) + ";opacity:1"), (9.2, s(1.05) + ";opacity:1"), (10.4, s(1.5) + ";opacity:1"), (end, s(1.3) + ";opacity:1"), (end + .7, s(0) + ";opacity:1"), (14, s(0) + ";opacity:0"))
            for i in range(3):
                fire[i] += f'<g transform="translate({x} {y + (6 if here else 4)}) scale({(-1) ** (r + c)} 1)"><g transform="scale({big:.2f})" opacity="{int(here)}" {m}><use href="#f{i}" class="f{(r + c * 2) % 4}"/></g></g>'
    beats = [(found + .7 + i * .45, f"transform:scale({(1.12, .9)[i % 2]});opacity:1") for i in range(3)]
    m = a.move((0, "transform:scale(0);opacity:0"), (found, "transform:scale(0);opacity:1"), (found + .3, "transform:scale(1.4);opacity:1"), *beats, (caught + .3, "transform:scale(1.08);opacity:1"), (out_at, "transform:scale(1);opacity:1"), *gone)
    star = f'<g transform="translate({at(pick)} {at(you)})"><g {m}><circle r="15" fill="url(#h)"/><circle r="7.2" fill="#FFF3CF"/></g></g>'
    glow = a.move((0, "opacity:0"), (caught, "opacity:0"), (caught + 3, "opacity:1"), (out_at, "opacity:1"), (13.2, "opacity:0"), (14, "opacity:0"))
    a.save("kindling", "#1A0D09", f'<rect width="96" height="96" fill="url(#b)" opacity="0" {glow}/>' + dots + lines + star + "".join(fire),
           '<defs><radialGradient id="h"><stop offset=".3" stop-color="#FFB02E"/><stop offset="1" stop-color="#F47A12" stop-opacity="0"/></radialGradient>'
           '<linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#3A1208"/><stop offset="1" stop-color="#8A2A08"/></linearGradient>'
           '<path id="f0" d="M0 2C-6.500 2 -7.600 -4 -5 -9C-3.500 -12 -1 -14 .5 -21C2 -15.500 7.400 -11 6.900 -4.500C6.500 0 4 2 0 2Z" fill="#F0600F"/><path id="f1" d="M0 1.500C-4 1.500 -4.700 -2.500 -3 -5.500C-2 -7.500 -.5 -9 .3 -13C1.300 -9.500 4.600 -7 4.300 -3C4 .3 2.500 1.500 0 1.500Z" fill="#FFC445"/><path id="f2" d="M0 1C-2 1 -2.400 -1.200 -1.400 -3C-.8 -4.200 0 -5 .3 -7C.9 -5 2.400 -3.800 2.200 -1.600C2 .3 1.200 1 0 1Z" fill="#FFF6DC"/></defs>')


def thallo():
    a = Art(16)
    hues = ("#FF2D2D", "#FF7F11", "#FFC400", "#7ED321", "#00C9A7", "#1E9BFF", "#5B4BFF", "#C13BE8")
    petal = "M0 0C-9 -5 -10 -18 0 -25C10 -18 9 -5 0 0Z"
    g, tw, n = 1.618, 14, 8  # each ring is 1.618 times the last, and turned a little
    rings = ""
    for m in range(-5, 3):
        ring = ""
        for i in range(n):
            c, r = hues[(i - m) % n], i * 45
            w = 2.5 / g ** (m * .72)
            p = f'<path d="{petal}" transform="rotate({r})" fill="none" stroke="{c}" stroke-width="{w:.2f}" stroke-linejoin="round"/>'
            if m == 0 and i == 0:
                p = p.replace("<path", '<path pathLength="100" stroke-dasharray="100" ' + a.move((0, "stroke-dashoffset:100"), (.3, "stroke-dashoffset:100"), (1.6, "stroke-dashoffset:0"), (16, "stroke-dashoffset:0")))
            elif m == 0:
                p = a.pop(2 + i * .17, p)
            ring += p
        if m:
            t = 3.4 + (abs(m) - 1) * .5
            near = "transform:scale(%.3f) rotate(%.1fdeg);opacity:0" % ((1 / g, -tw) if m > 0 else (g, tw))
            ring = f'<g {a.move((0, near), (t, near), (t + .8, "transform:none;opacity:1"), (16, "transform:none;opacity:1"), ease="ease-out")}>{ring}</g>'
        rings += f'<g transform="rotate({m * tw}) scale({g ** m:.4f})">{ring}</g>'
    # Then the whole flower opens by one ring, the way the app moves
    zoom = a.move((0, "transform:scale(1) rotate(0deg)"), (5.5, "transform:scale(1) rotate(0deg)"), (15.7, f"transform:scale({g}) rotate({tw + 45}deg)"), (16, f"transform:scale({g}) rotate({tw + 45}deg)"))
    fade = a.move((0, "opacity:1"), (15, "opacity:1"), (15.7, "opacity:0"), (15.95, "opacity:0"), (16, "opacity:1"), ease="linear")
    a.save("thallo", "#171C22", f'<g transform="translate(48 48)"><g {fade}><g {zoom}>{rings}</g></g></g>')


def embeddings():
    a = Art(11)
    navy, gold = "#1A2845", "#B8860B"
    man, king, woman, queen = (19, 67), (31, 26), (60, 71), (72, 30)  # the same step takes man to king and woman to queen
    word = lambda p, s, dy: f'<text x="{p[0]}" y="{p[1] + dy}" text-anchor="middle" font-family="Georgia,serif" font-weight="700" font-size="11.500" fill="{navy}">{s}</text>'
    dot = lambda p, s, dy: f'<circle cx="{p[0]}" cy="{p[1]}" r="5" fill="{navy}"/>' + word(p, s, dy)

    def line(p, q, t, d, look, gap=8):
        n = math.dist(p, q); u = ((q[0] - p[0]) / n, (q[1] - p[1]) / n)
        s, e = (p[0] + u[0] * gap, p[1] + u[1] * gap), (q[0] - u[0] * gap, q[1] - u[1] * gap)
        m = a.move((0, "stroke-dashoffset:100;opacity:0"), (t - .02, "stroke-dashoffset:100;opacity:0"), (t, "stroke-dashoffset:100;opacity:1"), (t + d, "stroke-dashoffset:0;opacity:1"), (11, "stroke-dashoffset:0;opacity:1"))
        return f'<path d="M{s[0]:.1f} {s[1]:.1f}L{e[0]:.1f} {e[1]:.1f}" pathLength="100" stroke-dasharray="100" fill="none" stroke-linecap="round" {look} {m}/>'

    def head(q, p, t, gap=7):
        """An arrowhead just short of q, pointing away from p."""
        r = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])); x, y = q[0] - gap * math.cos(math.radians(r)), q[1] - gap * math.sin(math.radians(r))
        return a.pop(t, f'<path d="M-6.500 -5L0 0L-6.500 5" transform="translate({x:.1f} {y:.1f}) rotate({r:.1f})" fill="none" stroke="{gold}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')

    strong, thin = f'stroke="{gold}" stroke-width="3"', f'stroke="{navy}" stroke-opacity=".35" stroke-width="1.800"'
    body = a.pop(.4, dot(man, "man", 17)) + a.pop(1, dot(king, "king", -10)) + line(man, king, 1.5, 1, strong) + head(king, man, 2.4)
    body += a.pop(3.2, dot(woman, "woman", 17)) + line(man, woman, 3.6, .8, thin) + line(woman, queen, 4.7, 1, strong) + head(queen, woman, 5.6)
    body += a.pop(5.9, f'<circle cx="{queen[0]}" cy="{queen[1]}" r="5" fill="#FAF7F0" stroke="{gold}" stroke-width="3"/>' + word(queen, "queen", -10)) + line(king, queen, 6.5, .8, thin)
    grid = '<path d="M0 24H96M0 48H96M0 72H96M24 0V96M48 0V96M72 0V96" stroke="#E9E2CC" stroke-width="1.200"/>'
    a.save("embeddings", "#FAF7F0", grid + f'<g {a.move((0, "opacity:1"), (10.4, "opacity:1"), (10.95, "opacity:0"), (11, "opacity:0"), ease="linear")}>{body}</g>')


# From the menu Tekmor built for 300 groceries. For each thing under Produce: where the meaning of its name puts it (two
# dimensions of the real vectors), and which of Produce's eleven headings it is filed under.
PRODUCE = (
    "12,40,0 10,25,0 89,46,0 67,60,0 9,18,1 64,40,1 18,30,1 37,36,1 57,38,1 65,55,2 50,15,2 29,29,2 35,41,3 25,56,3 81,33,3 16,50,3 33,76,3 38,78,3 28,79,4"
    " 47,58,4 85,49,4 85,44,4 19,54,4 80,67,4 63,67,4 84,64,4 33,71,4 84,59,4 14,73,4 53,64,4 37,73,5 21,71,5 54,57,5 25,13,6 14,28,6 21,11,6 72,58,6 73,38"
    ",7 8,43,7 51,86,7 69,85,7 56,87,7 80,23,7 71,63,7 42,85,7 64,23,7 31,88,7 51,70,7 10,49,7 15,44,7 71,79,7 26,75,7 60,17,7 76,81,7 40,52,8 41,68,8 56,7"
    "9,8 48,82,8 70,53,8 43,81,8 30,24,9 17,68,9 22,50,9 77,12,10 76,35,10 44,45,10 68,19,10 33,10,10 78,19,10 46,8,10 45,14,10 61,63,10 79,29,10 56,22,10 "
    "40,32,10 62,36,10 28,9,10 23,17,10 88,31,10 59,26,10"
)
ARTICHOKES = 54  # under Stalks & Shoots
MAIN, PRODUCE_AT = 16, 5  # the menu's main headings, and which one is Produce


def tekmor():
    """Eighty kinds of produce, scattered, become the bottom of a menu tree. Then there is a way down to the one you want."""
    a = Art(14)
    pale, mid, line, gold = "#8FDDD1", "#4FB8AC", "#2C776E", "#FFC445"
    things = [tuple(map(int, t.split(","))) for t in PRODUCE.split()]
    sort, up, way, end = 1.3, 2.9, 6.2, 12.8
    root = (48, 8)
    tops = [(5.5 + 85 * i / (MAIN - 1), 27) for i in range(MAIN)]
    heads = [(6.5 + 83 * i / 10, 50) for i in range(11)]
    hidden = lambda t, over=.35: a.move((0, "opacity:0"), (t, "opacity:0"), (t + over, "opacity:1"), (end, "opacity:1"), (end + .4, "opacity:0"), (14, "opacity:0"))
    curve = lambda p, q: f"M{p[0]:.1f} {p[1]:.1f}C{p[0]:.1f} {(p[1] + q[1]) / 2:.1f} {q[0]:.1f} {(p[1] + q[1]) / 2:.1f} {q[0]:.1f} {q[1]:.1f}"
    top = tops[PRODUCE_AT]
    tree = f'<g fill="none" stroke="{line}" stroke-width="1.1"><path d="{"".join(curve(top, h) for h in heads)}" {hidden(up + .5)}/><path d="{"".join(curve(root, t) for t in tops)}" {hidden(up + 1.2)}/></g>'
    tree += f'<path d="{"".join(f"M{x - 2:.1f} {y}h4" for x, y in heads)}" stroke="{mid}" stroke-width="3.2" stroke-linecap="round" {hidden(up)}/>'
    tree += f'<path d="{"".join(f"M{x:.1f} {y}h0" for x, y in tops)}" stroke="{mid}" stroke-width="4" stroke-linecap="round" {hidden(up + .8)}/>'
    tree += f'<circle cx="{root[0]}" cy="{root[1]}" r="4" fill="{mid}" {hidden(up + 1.5)}/>'
    dots, placed, filled = "", [], [0] * len(heads)
    for i, (x0, y0, g) in enumerate(things):
        n, filled[g] = filled[g], filled[g] + 1
        x, y = heads[g][0] + (n % 2 * 2 - 1) * 1.8, heads[g][1] + 7.5 + n // 2 * 3.9
        placed.append((x, y))
        t, off = sort + g * .07 + (i % 7) * .05, f"transform:translate({x0 - x:.1f}px,{y0 - y:.1f}px)"
        m = a.move((0, off), (t, off), (t + 1.4, "transform:none"), (end, "transform:none"), (13.9, off), (14, off))
        dots += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.5" fill="{pale}" {m}/>'
    # the way down: the root, Produce, Stalks & Shoots, artichokes
    head, spot = heads[things[ARTICHOKES][2]], placed[ARTICHOKES]
    def draw(t, d):
        return a.move((0, "stroke-dashoffset:100;opacity:0"), (t - .02, "stroke-dashoffset:100;opacity:0"), (t, "stroke-dashoffset:100;opacity:1"), (t + d, "stroke-dashoffset:0;opacity:1"), (end - .4, "stroke-dashoffset:0;opacity:1"), (end, "stroke-dashoffset:0;opacity:0"), (14, "stroke-dashoffset:0;opacity:0"))
    def show(t):
        return a.move((0, "opacity:0"), (t, "opacity:0"), (t + .2, "opacity:1"), (end - .4, "opacity:1"), (end, "opacity:0"), (14, "opacity:0"))
    path = f'<circle cx="{root[0]}" cy="{root[1]}" r="4.6" fill="{gold}" {show(way)}/>'
    path += f'<g fill="none" stroke="{gold}" stroke-width="2.3" stroke-linecap="round" stroke-dasharray="100"><path d="{curve(root, top)}" pathLength="100" {draw(way + .3, .7)}/><path d="{curve(top, head)}" pathLength="100" {draw(way + 1.4, .8)}/></g>'
    path += f'<circle cx="{top[0]:.1f}" cy="{top[1]}" r="3.4" fill="{gold}" {show(way + .9)}/>'
    path += f'<path d="M{head[0] - 2.8:.1f} {head[1]}h5.6" stroke="{gold}" stroke-width="4.4" stroke-linecap="round" {show(way + 2.1)}/>'
    pulse = a.move((0, "transform:scale(0)"), (way + 2.6, "transform:scale(0)"), (way + 2.9, "transform:scale(1.6)"), (way + 3.3, "transform:scale(1)"), (way + 4.2, "transform:scale(1)"), (way + 4.5, "transform:scale(1.4)"), (way + 4.9, "transform:scale(1)"), (end - .4, "transform:scale(1)"), (end, "transform:scale(0)"), (14, "transform:scale(0)"))
    path += f'<g class="c"><circle cx="{spot[0]:.1f}" cy="{spot[1]:.1f}" r="2.9" fill="{gold}" {pulse}/></g>'
    a.save("tekmor", "#06231F", tree + dots + path)


def lumi():
    """Snow falling on the first place's travel sticker, which capture-lumi.py copies from the game."""
    a, dice = Art(12), random.Random(4)
    sticker = (OUT.parent / "lumi" / "inari.svg").read_text()
    sticker = sticker[sticker.index(">") + 1:sticker.rindex("</svg>")]
    snow, still = "", ""
    for layer, (falls, size, count) in enumerate(((1, 1.3, 9), (2, .9, 11))):
        flakes = "".join(f"M{dice.uniform(3, 93):.1f} {dice.uniform(0, 96):.1f}h0" for _ in range(count))
        line = f'stroke="#fff" stroke-width="{size * 2}" stroke-linecap="round" opacity=".9"'
        both = f'<path d="{flakes}" {line}/><path d="{flakes}" transform="translate(0 -96)" {line}/>'
        keys = [(0, "transform:translateY(0)")]
        for k in range(falls):  # each fall ends where it began
            keys += [(12 * (k + 1) / falls - .001, "transform:translateY(96px)"), (12 * (k + 1) / falls, "transform:translateY(0)")]
        snow += f"<g {a.move(*keys, ease='linear')}>{both}</g>"
        still += both
    place = f'<g transform="translate(3 3) scale(.09)">{sticker}</g>'
    a.save("lumi", "#0f1b38", place + snow, still=place + still)


def pisar():
    """A typewriter spells the font's name in its own letters, read from the Pisar project, whose folder beside this one is awry-gothic."""
    letters = OUT.parent.parent.parent / "awry-gothic" / "svg" / "regular"
    if not letters.exists():
        return print(f"  pisar.svg skipped: no {letters}")
    a, k, x, word, bars, still = Art(9), .0275, -1275, "", "", ""
    carriage = []
    for n, (name, wide, rest) in enumerate((("P-cap", 600, -52), ("i", 300, 38), ("s", 600, -24), ("a", 600, 52), ("r", 450, 12))):
        t = .9 + n * .62  # when this letter hits the paper
        d = re.findall(r' d="([^"]+)"', (letters / f"{name}.svg").read_text())
        ink = f'<path transform="translate({x * k:.2f} 0) scale({k})" d="{"".join(d)}"/>'
        word += f'<g {a.move((0, "opacity:0"), (t, "opacity:0"), (t + .02, "opacity:1"), (8.2, "opacity:1"), (8.5, "opacity:0"), (9, "opacity:0"), ease="linear")}>{ink}</g>'
        middle = -(x + wide / 2) * k  # the paper moves so each letter lands in the same place
        carriage += [(t - .2, f"transform:translateX({middle:.1f}px)"), (t + .16, f"transform:translateX({middle:.1f}px)")]
        x += wide
        down = f"transform:rotate({rest}deg)"
        hit = a.move((0, down), (t - .13, down), (t, "transform:rotate(0deg) scaleY(2.1)"), (t + .05, "transform:rotate(0deg) scaleY(2.1)"), (t + .2, down), (9, down), ease="linear")
        bars += f'<path d="M0 -12V-27" transform="rotate({rest})" {hit}/>'
    first = carriage[0][1]
    slide = a.move((0, first), *carriage, (4.3, "transform:translateX(0)"), (8.4, "transform:translateX(0)"), (8.9, first), (9, first))
    fan = "".join(f'<path d="M0 -12V-27" transform="rotate({r})"/>' for r in (-66, -38, -10, 25, 66))
    body = f'<g {slide}><path d="M8 7H88V56H8Z" fill="#f6f0e3"/><g transform="translate(48 18)" fill="#26211d">{word}</g><rect x="1" y="50" width="94" height="11" rx="3" fill="#0b0908"/><path d="M4 53H92" stroke="#5d5450" stroke-width="1.6"/></g>'
    body += f'<path d="M12 98A36 34 0 0 1 84 98Z" fill="#14100e"/><g transform="translate(48 98)" stroke="#e4dfdc" stroke-width="2.8" stroke-linecap="round">{fan}{bars}</g>'
    a.save("pisar", "#4a4139", body)


def scrutable():
    """Choose a bar and its line answers. The lines and numbers are a chart Scrutable drew, saved by capture-scrutable.py."""
    chart = (OUT.parent / "scrutable" / "gap-light.svg").read_text()
    a, white, bars = Art(9), "#f2f2f2", ""
    lines, chosen, still = "", "", ""
    for n, (name, rgb, color, dash) in enumerate((("Downtown", "75, 63, 166", "#9184d9", ""), ("Eastside", "174, 119, 16", "#c1861d", "5 3"),
                                                  ("Lakeview", "77, 123, 159", "#5f93bd", "2 2.4"))):  # rgb finds its line in the light chart; color is from the dark one
        points = re.search(rf' d="([^"]+)"[^>]*stroke="rgb\({rgb}\)"', chart)[1]
        path = re.sub(r"([ML])([\d.]+) ([\d.]+)", lambda m: f"{m[1]}{5 + (float(m[2]) - 61.8) * 86 / 262:.1f} {7 + (float(m[3]) - 12) * 48 / 202:.1f}", points)
        value = int(re.search(rf">{name}<.*?>([\d,]+)<", chart, re.S)[1].replace(",", ""))
        line = f'<path d="{path}" stroke="{color}" stroke-width="{{}}"/>'
        lines += line.format(1.3)
        start, on = n * 3, line.format(3.8) + (f'<path d="{path}" stroke="#232532" stroke-width="1.4" stroke-dasharray="{dash}"/>' if dash else "")  # its pattern is inside the line
        keys = [(0, "opacity:1"), (2.8, "opacity:1"), (3, "opacity:0"), (8.8, "opacity:0"), (9, "opacity:1")] if n == 0 else \
               [(0, "opacity:0"), (start - .2, "opacity:0"), (start, "opacity:1"), (start + 2.8, "opacity:1"), (start + 3, "opacity:0"), *([(9, "opacity:0")] if n < 2 else [])]
        chosen += f"<g {a.move(*keys)}>{on}</g>"
        still += on if n == 0 else ""
        bars += f'<path d="M19 {64 + n * 10.5}h{value * 66 / 11869:.1f}v5h-{value * 66 / 11869:.1f}z" fill="{color}"/>'
    at = [f"transform:translateY({n * 10.5}px)" for n in range(3)]
    ring = f'<rect x="5" y="61.5" width="86" height="10" rx="2.5" stroke="{white}" stroke-width="1.6"/><path d="M8.8 66.6l2 2 3.6-4.2" stroke="{white}" stroke-width="1.8"/>'
    slide = a.move((0, at[0]), (2.8, at[0]), (3, at[1]), (5.8, at[1]), (6, at[2]), (8.8, at[2]), (9, at[0]))
    draw = lambda on, ring: f'<g fill="none" stroke-linejoin="round">{lines}{on}</g>{bars}<g fill="none" stroke-linecap="round" stroke-linejoin="round">{ring}</g>'
    a.save("scrutable", "#232532", draw(chosen, f"<g {slide}>{ring}</g>"), still=draw(still, ring))


if __name__ == "__main__":
    morass(); wopr(); tyche(); gravel(); kindling(); thallo(); embeddings(); tekmor(); lumi(); pisar(); scrutable()
