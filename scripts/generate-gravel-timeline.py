#!/usr/bin/env python3
"""Draw Gravel's release timeline: assets/gravel-timeline-{wide,tall}.svg, and a -still.svg of each for reduced motion.

A real drive across Asheville, computed by Gravel, with one stop per release in Gravel's HIGHLIGHTS.md. The map changes
when Gravel did: 2.5 floods it, 3.0 sends the drive around a closure, 3.2 catches the roads that only cross the water
(4.0 made that the default), 4.1 reopens the bridges, and 5.0 shows the hospitals and who can't reach one.
Set NEXT to add a dashed last stop for what is planned next: it has no version yet, so it is not in HIGHLIGHTS.md.

    pip install "gravel-fragility[viz,interop]"
    python3 scripts/generate-gravel-timeline.py HIGHLIGHTS.md asheville.osm.pbf flood.gpkg people.csv hospitals.csv

flood.gpkg is what gravel.datasets.nfhl.fetch(bbox) returns, saved with .to_file(). people.csv and hospitals.csv
come from scripts/generate-gravel-access.py, which works out who is cut off on a much larger map, because the way
around a flood can leave this one.
"""
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import geopandas as gpd
import gravel
import numpy as np
import pandas as pd
from gravel.datasets import nfhl, osm

OUT = Path(__file__).parent.parent / "assets"
PRIVATE, PUBLIC = ("1.0", "2.0", "2.1"), "2.2"  # nothing before 2.2 was published
FLOODS, REROUTES, CROSSES, BRIDGES, SERVICES = "2.5", "3.0", "3.2", "4.1", "5.0"
NEXT = None  # planned, not released: ("Next", "what it is about")
STEP, HOLD = 1.15, 6  # seconds per release, and at the end
Q = 2  # grid steps per unit
# name: width, height, middle (lat, lon), km across, the drive's ends (lat, lon), label size
SHAPES = {
    "wide": (1040, 400, (35.5885, -82.5480), 10.4, ((35.5790, -82.6010), (35.5900, -82.4950)), 23),
    "tall": (400, 680, (35.5930, -82.5360), 6.2, ((35.6260, -82.5560), (35.5560, -82.5250)), 21),
}

log, pbf, zones, people, hospitals = sys.argv[1:6]
people, hospitals = pd.read_csv(people), pd.read_csv(hospitals)
RELEASES = [m[1] for m in re.finditer(r"(?m)^## (\d+\.\d+): .+ \(.+\)$", Path(log).read_text())][::-1]
STOPS = [*RELEASES, NEXT[0]] if NEXT else RELEASES
END = STEP * len(STOPS) + .6
T = END + HOLD
when = {v: .6 + STEP * i for i, v in enumerate(STOPS)}

roads, tags = osm.load_with_metadata(pbf)
cfg = gravel.SimplificationConfig()
cfg.elevated_edges = osm.elevated_edges(tags)
cfg.emit_geometry, cfg.estimate_degradation = True, False
made = gravel.simplify_graph(roads, None, None, cfg)
graph, shapes = made.graph, made.edge_geometry
place = np.asarray(graph.node_coordinates())
source, target, seconds = (np.asarray(a) for a in graph.to_coo())
flood = gpd.read_file(zones)
flood["FLD_ZONE"] = nfhl.zone_codes(flood)
ends = nfhl.edge_probabilities(graph, flood, rule=gravel.HazardRule.BOTH_ENDPOINTS) > 0
crossed = nfhl.edge_probabilities(graph, flood, rule=gravel.HazardRule.INTERSECTS, geometry=shapes) > 0
reopens = crossed & (nfhl.edge_probabilities(graph, flood, geometry=shapes, elevated=shapes.elevated) == 0)


def main_part(open_edges):
    """Which nodes are on the largest connected part."""
    root = list(range(graph.node_count))

    def top(n):
        while root[n] != n:
            root[n] = root[root[n]]
            n = root[n]
        return n

    for a, b in zip(source[open_edges], target[open_edges]):
        root[top(a)] = top(b)
    part = np.array([top(n) for n in range(graph.node_count)])
    return part == np.bincount(part).argmax()


whole = main_part(np.ones(len(source), bool))
stranded = whole[source] & ~main_part(~ends)[source] & ~ends


def drive(a, b, closed=()):
    """The edges of the quickest drive."""
    keep = np.ones(len(source), bool)
    keep[list(closed)] = False
    g = graph if keep.all() else gravel.Graph.from_coo(graph.node_count, source[keep], target[keep], seconds[keep])
    path = gravel.CHQuery(gravel.build_ch(g)).route(source=int(a), target=int(b)).path
    best = {}
    for i in np.flatnonzero(keep):
        pair = (source[i], target[i])
        if pair not in best or seconds[i] < seconds[best[pair]]:
            best[pair] = i
    return [best[pair] for pair in zip(path, path[1:])]


def draw(name):
    width, height, (lat, lon), km, ways, size = SHAPES[name]
    k = width * Q * 111.32 / km
    spot = lambda la, lo: (round((lo - lon) * math.cos(math.radians(lat)) * k + width * Q / 2), round(height * Q / 2 - (la - lat) * k))
    inside = lambda pts, m=6: any(-m * Q < x < (width + m) * Q and -m * Q < y < (height + m) * Q for x, y in pts)
    line_of = lambda i: [spot(*p) for p in shapes.polyline(int(i))]
    steps = lambda line: f"M{line[0][0]} {line[0][1]}l" + " ".join(f"{b[0] - a[0]} {b[1] - a[1]}" for a, b in zip(line, line[1:])).replace(" -", "-")

    css, count = [], 0

    def move(*keys, ease="linear"):
        nonlocal count
        count += 1
        css.append(f"@keyframes k{count}{{" + "".join(f"{t / T * 100:.2f}%{{{c}}}" for t, c in keys) + f"}}.k{count}{{animation:k{count} {T:.2f}s {ease} infinite}}")
        return f'class="k{count}"'

    def appear(t, over=.6, top=1):
        return f'opacity="{top}" ' + move((0, "opacity:0"), (t, "opacity:0"), (t + over, f"opacity:{top}"), (T - .7, f"opacity:{top}"), (T, "opacity:0"))

    # the map: each stretch of road once, by what happens to it
    kinds = defaultdict(set)
    for i in range(len(source)):
        pts = line_of(i)
        if inside(pts):
            kind = "bridge" if reopens[i] else "ends" if ends[i] else "crossed" if crossed[i] else "stranded" if stranded[i] else "dry"
            kinds[kind].update(tuple(sorted(p)) for p in zip(pts, pts[1:]) if p[0] != p[1])
    kinds["bridge"] -= kinds["ends"] | kinds["crossed"]
    kinds["crossed"] -= kinds["ends"]
    kinds["stranded"] -= kinds["ends"] | kinds["crossed"] | kinds["bridge"]
    kinds["dry"] -= kinds["ends"] | kinds["crossed"] | kinds["stranded"] | kinds["bridge"]

    def join(pairs):
        """Join the stretches end to end, going as straight as possible."""
        near, d = defaultdict(set), ""
        for a, b in pairs:
            near[a].add(b)
            near[b].add(a)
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

    water = ""
    for shape in flood[flood["FLD_ZONE"].isin(("A", "AE", "AO", "AH"))].geometry.simplify(.00008):
        for poly in getattr(shape, "geoms", [shape]):
            for ring in (poly.exterior, *poly.interiors):
                pts = [tuple(max(-20 * Q, min((m + 20) * Q, v)) for v, m in zip(spot(y, x), (width, height))) for x, y in ring.coords]
                pts = [b for a, b in zip([None] + pts, pts) if a != b]
                if len(pts) > 3 and inside(pts, 0):
                    water += steps(pts) + "z"
    red, amber, calm, soon, clear = "#FF4B3E", "#FFC83D", "#2F608F", "#A9D2FF", "#7CF0C8"
    turn = lambda kind, t, color, w: f'<path d="{join(kinds[kind])}" stroke="{color}" stroke-width="{w}" ' + move((0, f"stroke:{calm};stroke-width:2"), (t, f"stroke:{calm};stroke-width:2"), (t + .7, f"stroke:{color};stroke-width:{w}"), (T - .7, f"stroke:{color};stroke-width:{w}"), (T, f"stroke:{calm};stroke-width:2")) + "/>"
    art = f'<path d="{water}" fill="#134A80" fill-rule="evenodd" {appear(when[FLOODS], 1)}/>'
    art += f'<g fill="none" stroke="{calm}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="{join(kinds["dry"])}"/>'
    art += turn("stranded", when[FLOODS] + .7, amber, 3.4) + turn("crossed", when[CROSSES], red, 4) + turn("ends", when[FLOODS] + .3, red, 4)
    look = lambda color, w: f"stroke:{color};stroke-width:{w}"
    art += f'<path d="{join(kinds["bridge"])}" stroke="{clear}" stroke-width="7" ' + move((0, look(calm, 2)), (when[CROSSES], look(calm, 2)), (when[CROSSES] + .7, look(red, 4)), (when[BRIDGES], look(red, 4)), (when[BRIDGES] + .5, look(clear, 7)), (T - .7, look(clear, 7)), (T, look(calm, 2))) + "/></g>"
    print(f"{name}: {len(kinds['bridge'])} stretches of bridge reopen")

    # the drive
    good = np.flatnonzero(whole)
    a, b = (good[np.argmin(((place[good] - w) * (1, math.cos(math.radians(lat)))).__pow__(2).sum(1))] for w in ways)
    route = drive(a, b)
    path = [spot(*p) for i in route for p in shapes.polyline(int(i))]
    path = [q for p, q in zip([None] + path, path) if p != q]
    run = np.concatenate([[0], np.cumsum([math.dist(p, q) for p, q in zip(path, path[1:])])])
    at = lambda d: tuple(float(np.interp(d, run, [p[j] for p in path])) for j in (0, 1))
    far = [run[-1] * (.02 + .96 * i / (len(STOPS) - 1)) for i in range(len(STOPS))]

    def piece(d0, d1):
        return [at(d0)] + [p for p, d in zip(path, run) if d0 < d < d1] + [at(d1)]

    body = ""
    for i, v in enumerate(RELEASES[1:], 1):
        pts = piece(far[i - 1], far[i])
        d = "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pts)
        t = when[v]
        if v in PRIVATE or v == PUBLIC:  # dashes, because nobody else could see it yet
            body += f'<path d="{d}" stroke-dasharray="3 13" {appear(t - STEP + .2, STEP - .3)}/>'
        else:
            body += f'<path d="{d}" pathLength="100" stroke-dasharray="100" ' + move((0, "stroke-dashoffset:100"), (t - STEP + .25, "stroke-dashoffset:100"), (t, "stroke-dashoffset:0"), (T - .7, "stroke-dashoffset:0;opacity:1"), (T - .01, "stroke-dashoffset:0;opacity:0"), (T, "stroke-dashoffset:100;opacity:0")) + "/>"
    planned = ""
    if NEXT:
        d = "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in piece(far[-2], far[-1]))
        planned = f'<g fill="none" stroke-linecap="round" stroke-linejoin="round" {appear(when[NEXT[0]] - .5)}><path d="{d}" stroke="#071A2C" stroke-width="13" opacity=".75"/><path d="{d}" stroke="{soon}" stroke-width="5" stroke-dasharray="16 15"/></g>'
    # 3.0: the stretch before it closes, and the drive goes around
    n = RELEASES.index(REROUTES)
    mids = np.cumsum([0] + [sum(math.dist(p, q) for p, q in zip(l, l[1:])) for l in map(line_of, route)])
    shut = [e for e, d0, d1 in zip(route, mids, mids[1:]) if far[n - 1] + (far[n] - far[n - 1]) * .35 < (d0 + d1) / 2 < far[n - 1] + (far[n] - far[n - 1]) * .65]
    if not shut:
        shut = [route[int(np.searchsorted(mids, (far[n - 1] + far[n]) / 2)) - 1]]
    around = drive(a, b, shut)
    detour = [e for e in around if e not in set(route)]
    lines = "".join(steps(line_of(e)) for e in detour if inside(line_of(e)))
    minutes = lambda r: sum(seconds[e] for e in r) / 60
    print(f"{name}: drive {minutes(route):.1f} min, around the closure {minutes(around):.1f} min")
    art_route = f'<g fill="none" stroke="#071A2C" stroke-width="13" stroke-linecap="round" stroke-linejoin="round" opacity=".75">{re.sub(r" stroke-dasharray=.3 13.", "", body)}</g>'
    art_route += f'<path d="{lines}" fill="none" stroke="#7CF0C8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" {appear(when[REROUTES] + .3)}/>'
    art_route += planned
    art_route += f'<g fill="none" stroke="#F2F8FF" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round">{body}</g>'
    x, y = at((far[n - 1] + far[n]) / 2)
    art_route += f'<g {appear(when[REROUTES], .3)}><circle cx="{x:.0f}" cy="{y:.0f}" r="15" fill="#071A2C"/><path d="M{x - 8:.0f} {y - 8:.0f}l16 16m0-16l-16 16" stroke="{red}" stroke-width="6" stroke-linecap="round"/></g>'

    # 5.0: the hospitals, and the neighborhoods that can't drive to one
    homes = signs = ""
    for home in people[people["status"] == "counted"].itertuples():
        x, y = spot(home.lat, home.lon)
        if inside([(x, y)], -8):
            lost, r = home.cut_off > .5, 5 + math.sqrt(home.population) / 5
            homes += f'<circle cx="{x}" cy="{y}" r="{r:.0f}" ' + (f'fill="{amber}"/>' if lost else 'fill="none" stroke="#F2F8FF" stroke-width="3" opacity=".6"/>')
    for x, y in (spot(h.lat, h.lon) for h in hospitals.itertuples()):
        if inside([(x, y)], -12):
            signs += f'<path d="M{x - 17} {y - 17}h34v34h-34z" fill="#F2F8FF" stroke="#071A2C" stroke-width="4"/><path d="M{x - 7} {y - 9}v18m14-18v18m-14-9h14" fill="none" stroke="#134A80" stroke-width="5"/>'
    homes, signs = (f'<g {appear(when[SERVICES], .8)}>{part}</g>' for part in (homes, signs))

    # the stops
    stops, put = "", []
    for i, v in enumerate(STOPS):
        x, y = at(far[i])
        p, q = at(max(0, far[i] - 30)), at(min(run[-1], far[i] + 30))
        dx, dy = q[0] - p[0], q[1] - p[1]
        long = math.hypot(dx, dy) or 1
        nx, ny = -dy / long, dx / long
        options = []
        for side in (1, -1):
            for reach in (21, 25, 30) if not NEXT or v != NEXT[0] else (36, 42, 50):
                lx, ly = x + side * nx * reach * Q, y + side * ny * reach * Q
                w, h = size * .62 * len(v) * Q / 2 + 4, size * Q / 2
                if NEXT and v == NEXT[0]:
                    w, h = size * .37 * len(NEXT[1]) * Q / 2 + 4, size * Q * .9
                off = max(0, w - lx + 8, lx + w - width * Q + 8, h - ly + 8, ly + h - height * Q + 8)
                hit = sum(max(0, w + w2 - abs(lx - x2)) * max(0, h + h2 - abs(ly - y2)) for x2, y2, w2, h2 in put)
                over = sum(abs(px - lx) < w and abs(py - ly) < h for px, py in (at(d) for d in np.linspace(0, run[-1], 400)))
                options.append((off * 100 + hit + over * 60 + reach, lx, ly, w, h))
        _, lx, ly, w, h = min(options)
        put.append((lx, ly, w, h))
        private, t = v in PRIVATE, when[v]
        if NEXT and v == NEXT[0]:
            stops += f'<g {appear(t, .4)}><circle cx="{x:.0f}" cy="{y:.0f}" r="21" fill="#071A2C" stroke="{soon}" stroke-width="5" pathLength="80" stroke-dasharray="6 4"/><text x="{lx:.0f}" y="{ly:.0f}" style="fill:{soon}">{v}<tspan x="{lx:.0f}" dy="{size * Q * .72:.0f}" style="font-size:{size * Q * .66:.0f}px;font-weight:600">{NEXT[1]}</tspan></text></g>'
            continue
        r = 15 if v == PUBLIC or v.endswith(".0") else 11
        dot = f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{"#071A2C" if private else "#F2F8FF"}" stroke="{"#F2F8FF" if private else "#071A2C"}" stroke-width="4"/>'
        ring = f'<circle cx="{x:.0f}" cy="{y:.0f}" r="24" fill="none" stroke="#7CF0C8" stroke-width="5"/>' if v == PUBLIC else ""
        stops += f'<g {appear(t, .25)}>{ring}{dot}<text x="{lx:.0f}" y="{ly + size * Q * .35:.0f}">{v}</text></g>'
    text = f'text{{font:700 {size * Q}px ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;text-anchor:middle;fill:#F2F8FF;stroke:#071A2C;stroke-width:12px;stroke-linejoin:round;paint-order:stroke}}'
    credit = "<desc>Roads © OpenStreetMap contributors. Flood zones: FEMA National Flood Hazard Layer. Analysis: Gravel.</desc>"
    inner = f'<g transform="scale({1 / Q})">{art}{homes}{art_route}{signs}{stops}</g>'
    for file, style, drawn in ((name, text + "".join(css), inner), (f"{name}-still", text, re.sub(r' class="k\d+"', "", inner))):
        s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}"><style>{style}</style>{credit}<rect width="{width}" height="{height}" fill="#071A2C"/>{drawn}</svg>\n'
        (OUT / f"gravel-timeline-{file}.svg").write_text(s)
        print(f"  gravel-timeline-{file}.svg {len(s) / 1024:.0f} KB, {T:.1f} s")


for name in SHAPES:
    draw(name)
