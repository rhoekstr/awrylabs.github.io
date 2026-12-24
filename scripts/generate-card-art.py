#!/usr/bin/env python3
"""Draw the animated project pictures on the home page cards: assets/cards/{wopr,tyche,kindling,thallo,embeddings}.svg.

Each is one SVG with its own CSS animation, so it stays sharp, weighs a few KB and needs no script.
The plain attributes are the still picture. It is saved as <name>-still.svg, and index.html shows it to people
who turn motion off, because browsers ignore that setting inside an image.

    python3 scripts/generate-card-art.py
"""
import math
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

    def save(self, name, bg, body, defs=""):
        base = "*{transform-box:view-box;transform-origin:0 0}.c,.c *{transform-box:fill-box;transform-origin:center}"
        still = re.sub(r' class="k\d+"', "", body)
        for file, css, art in ((name, base + "".join(self.css), body), (f"{name}-still", base, still)):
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


def kindling():
    a = Art(12)
    glyphs = ("M7 5L15 10L7 15Z", "M6 4H14V16L10 12.500L6 16Z", "M10 4L16 10L10 16L4 10Z", "M10 4.500A5.500 5.500 0 1 0 10 15.500A5.500 5.500 0 1 0 10 4.500Z",
              "M10 3.500L11.900 8L16.500 8.300L13 11.300L14.100 16L10 13.400L5.900 16L7 11.300L3.500 8.300L8.100 8Z", "M5 5H15V15H5Z")
    X, picks = (13, 38, 63), {4: (0, 1.2), 0: (1, 3.2), 5: (2, 5.2)}  # which item goes to which slot, and when
    tile = lambda f, s, g, gc: f'<rect width="20" height="20" rx="4.500" fill="{f}" stroke="{s}" stroke-width="1.600"/><path d="{g}" fill="{gc}"/>'
    slots = "".join(f'<rect x="{x}" y="9" width="20" height="20" rx="4.500" fill="none" stroke="#7A5038" stroke-width="1.600" stroke-dasharray="3 2.600"/>' for x in X)
    rest = lift = ""
    for i, g in enumerate(glyphs):
        x, y = X[i % 3], (38, 62)[i // 3]
        if i not in picks:
            rest += f'<g transform="translate({x} {y})">{tile("#3A2318", "#5E3E2C", g, "#8A6450")}</g>'
            continue
        slot, t = picks[i]
        here, there, up = f"transform:translate({x}px,{y}px)", f"transform:translate({X[slot]}px,9px)", f"transform:translate({(x + X[slot]) / 2}px,{(y + 9) / 2 - 4}px) scale(1.12)"
        glow = a.move((0, "opacity:0"), (t - .5, "opacity:0"), (t, "opacity:1"), (12, "opacity:1"))
        go = a.move((0, here), (t, here), (t + .5, up), (t + 1, there), (12, there))
        lift += f'<g transform="translate({X[slot]} 9)" {go}>{tile("#3A2318", "#5E3E2C", g, "#8A6450")}<g {glow}>{tile("#FFB02E", "#FFE3A3", g, "#4A1C05")}</g></g>'
    # The fire climbs a step with every pick
    tongue = lambda x, w, h: f"M{x - w} 100C{x - w * 1.1} {96 - h * .45} {x - w * .1} {96 - h * .5} {x} {96 - h}C{x + w * .15} {96 - h * .55} {x + w * 1.1} {96 - h * .4} {x + w} 100Z"
    fire = ""
    for color, fl in (("#C93A06", ((3, 13, 86), (22, 13, 34), (42, 13, 42), (62, 13, 32), (80, 13, 40), (94, 13, 90))),
                      ("#F47A12", ((2, 9, 60), (17, 10, 24), (35, 10, 27), (54, 10, 30), (72, 10, 22), (95, 9, 64))),
                      ("#FFC445", ((2, 6, 26), (26, 7, 14), (46, 7, 17), (64, 7, 13), (83, 7, 18), (95, 6, 27)))):
        for k, f in enumerate(fl):
            a.n += 1
            a.css.append(f"@keyframes k{a.n}{{to{{transform:scaleY({.8 + .05 * (k % 3)}) skewX({(-1) ** k * 4}deg)}}}}.k{a.n}{{transform-origin:0 96px;animation:k{a.n} {.42 + .07 * ((k * 5 + len(fire)) % 4):.2f}s ease-in-out infinite alternate}}")
            fire += f'<path d="{tongue(*f)}" fill="{color}" class="k{a.n}"/>'
    level = lambda y: f"transform:translateY({y}px)"
    climb = a.move((0, level(74)), (1.4, level(70)), (2.6, level(50)), (3.6, level(48)), (4.8, level(28)), (5.6, level(26)), (7.4, level(0)), (12, level(0)))
    body = slots + rest + f'<g transform="translate(0 18)" {climb}>{fire}</g>' + lift
    a.save("kindling", "#1C0F0A", f'<g {a.move((0, "opacity:0"), (.4, "opacity:1"), (11.4, "opacity:1"), (12, "opacity:0"))}>{body}</g>')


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
    man, king, woman, queen = (17, 71), (29, 29), (61, 75), (73, 33)  # the same step takes man to king and woman to queen
    word = lambda p, s, dy: f'<text x="{p[0]}" y="{p[1] + dy}" text-anchor="middle" font-family="Georgia,serif" font-weight="700" font-size="12.500" fill="{navy}">{s}</text>'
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


if __name__ == "__main__":
    wopr(); tyche(); kindling(); thallo(); embeddings()
