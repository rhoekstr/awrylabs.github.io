#!/usr/bin/env python3
"""Draw who can still reach a hospital in a flood: assets/gravel-access.svg, and a -still.svg for reduced motion.

This is Gravel's own example 12 (examples/python/12_hospital_access_flood.py) with bridges staying open: every FEMA flood
zone in western North Carolina floods at once, 200 random runs. It also saves people.csv and hospitals.csv for
scripts/generate-gravel-timeline.py, for a flood that closes every road it crosses around Asheville.

    pip install "gravel-fragility[viz,interop]"
    python3 scripts/generate-gravel-access.py GRAVEL/examples/python WORK counties-10m.json

WORK holds western_nc.osm.pbf (western_nc.py in the examples says how to make it) and keeps the results. Delete its .csv
and .geojson files to work them out again, which takes a minute or two and about 7 GB of memory. counties-10m.json is
https://cdn.jsdelivr.net/npm/us-atlas@3/counties-10m.json
"""
import math
import re
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

OUT = Path(__file__).parent.parent / "assets"
examples, work, atlas = map(Path, sys.argv[1:4])
sys.path.insert(0, str(examples))
import western_nc as nc  # noqa: E402

ASHEVILLE = (-82.66, 35.50, -82.45, 35.69)
WEST, SOUTH, EAST, NORTH = -84.38, 34.94, -82.44, 35.80
W = 1000
T = 9  # seconds in the loop

if not (work / "main-roads.geojson").exists():
    from gravel import services
    from gravel.services import us
    from shapely import linestrings, line_merge, union_all

    graph, tags = nc.load_roads(str(work / "western_nc.osm.pbf"))
    hospitals, people = nc.load_hospitals(), nc.load_people()
    chance, _ = nc.flood_chances(graph, tags, work / "western_nc_flood")
    result = services.access(graph, hospitals, people, edge_probabilities=chance, runs=200, seed=1, time_limits=[30, 60])
    print(result.summary())
    result.to_frame().to_csv(work / "access.csv", index=False)
    hospitals.table.to_csv(work / "hospitals.csv", index=False)
    services.access(graph, hospitals, us.population(ASHEVILLE), closed=chance > 0).to_frame().to_csv(work / "people.csv", index=False)
    a, b, _ = (np.asarray(v) for v in graph.to_coo())
    big = np.isin(np.asarray(tags.get("highway")), ["motorway", "trunk", "primary"])
    a, b = np.unique(np.sort(np.stack([a[big], b[big]], axis=1), axis=1), axis=0).T
    at = np.asarray(graph.node_coordinates())[:, ::-1]
    lines = line_merge(union_all(linestrings(np.stack([at[a], at[b]], axis=1))))
    gpd.GeoSeries(lines.geoms, crs=4326).to_file(work / "main-roads.geojson")

k = W / (EAST - WEST)
up = k / math.cos(math.radians(35.37))
H = round((NORTH - SOUTH) * up)
spot = lambda lon, lat: (round((lon - WEST) * k, 1), round((NORTH - lat) * up, 1))


def path(lines, tolerance):
    d = ""
    for line in lines.simplify(tolerance):
        for part in getattr(line, "geoms", [line]):
            for ring in ([part.exterior] if part.geom_type == "Polygon" else [part]):
                pts = [spot(*p[:2]) for p in ring.coords]
                if any(-5 < x < W + 5 and -5 < y < H + 5 for x, y in pts):
                    d += "M" + "L".join(f"{x:g} {y:g}" for x, y in pts)
    return d


counties = gpd.read_file(atlas, layer="counties")
counties = counties[counties["id"].astype(str).str.zfill(5).isin(nc.COUNTIES)].geometry
roads = gpd.read_file(work / "main-roads.geojson").geometry
roads = roads[roads.length > .004]
places = pd.read_csv(work / "access.csv")
places = places[(places["status"] == "counted") & (places["population"] > 0)].sort_values("population", ascending=False)
lost = places["cut_off"] > .5
print(f"{len(places)} places, {lost.sum()} cut off in more than half of runs; average share cut off {np.average(places['cut_off'], weights=places['population']):.1%}")

dots = ""
for home, gone in zip(places.itertuples(), lost):
    x, y = spot(home.lon, home.lat)
    dots += f'<circle cx="{x:g}" cy="{y:g}" r="{3 + math.sqrt(home.population) / 5:.1f}"' + (' class="k"' if gone else "") + (' fill="#FFC83D" stroke="#071A2C"/>' if gone else "/>")
marks = ""
for h in pd.read_csv(work / "hospitals.csv").itertuples():
    x, y = spot(h.lon, h.lat)
    if 8 < x < W - 8 and 8 < y < H - 8:
        marks += f'<use href="#h" x="{x:g}" y="{y:g}"/>'

calm = "fill:#0D2A45;stroke:#D5E6F7"
style = f"@keyframes k{{0%,18%{{{calm}}}30%,90%{{fill:#FFC83D;stroke:#071A2C}}100%{{{calm}}}}}.k{{animation:k {T}s linear infinite}}"
art = ('<desc>Roads © OpenStreetMap contributors. Hospitals: USGS. People: 2020 Census. Flood zones: FEMA. Analysis: Gravel 5.0.</desc>'
       '<defs><g id="h"><rect x="-12" y="-12" width="24" height="24" rx="4" fill="#F2F8FF" stroke="#071A2C" stroke-width="2.5"/>'
       '<path d="M-5-6.5v13M5-6.5v13M-5 0h10" fill="none" stroke="#134A80" stroke-width="3.5"/></g></defs>')
art += f'<rect width="{W}" height="{H}" fill="#071A2C"/><path d="{path(counties, .002)}" fill="#0D2A45" stroke="#24507A" stroke-width="1.5"/>'
art += f'<path d="{path(roads, .0025)}" fill="none" stroke="#3A6E9F" stroke-width="1.6" stroke-linejoin="round"/>'
art += f'<g fill="#0D2A45" stroke="#D5E6F7" stroke-width="1.8">{dots}</g>{marks}'
for name, css, body in (("gravel-access", f"<style>{style}</style>", art), ("gravel-access-still", "", re.sub(r' class="k"', "", art))):
    s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">{css}{body}</svg>\n'
    (OUT / f"{name}.svg").write_text(s)
    print(f"{name}.svg {W}x{H} {len(s) / 1024:.0f} KB")
