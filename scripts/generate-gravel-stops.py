#!/usr/bin/env python3
"""Fill in the stops on gravel.html: a button on the timeline picture and a line in the list for each release, and the window both open.
The words are from Gravel's HIGHLIGHTS.md, and the places from the picture, so run it after generate-gravel-timeline.py:

    python3 scripts/generate-gravel-stops.py ../Gravel/HIGHLIGHTS.md
"""
import re
import sys
from html import escape
from pathlib import Path

SITE = Path(__file__).parent.parent
NOTES = {"2.2": ", first public", "2.1": ", private", "2.0": ", private", "1.0": ", private"}  # nothing before 2.2 was published


def places(shape):
    """Where each stop is in the picture, in percent."""
    svg = (SITE / "assets" / f"gravel-timeline-{shape}-still.svg").read_text()
    width, height = (int(n) * 2 for n in re.search(r'viewBox="0 0 (\d+) (\d+)"', svg).groups())  # drawn at twice the size
    found = re.findall(r'<circle cx="(\d+)" cy="(\d+)" r="\d+"[^>]*/><text[^>]*>([\d.]+)</text>', svg)
    return {version: (int(x) / width * 100, int(y) / height * 100) for x, y, version in found}


def html(text):
    text = escape(" ".join(text.split()), quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", text)


wide, tall = places("wide"), places("tall")
stops, rows, boxes = [], [], []
for version, title, when, body in re.findall(r"(?ms)^## (\d+\.\d+): (.+?) \((.+?)\)\n(.+?)(?=^## |\Z)", Path(sys.argv[1]).read_text()):
    name, title, when = f"gravel-{version.replace('.', '-')}", html(title), when + NOTES.get(version, "")
    if version in wide:  # a release that doesn't change the map is only in the list
        (x, y), (tx, ty) = wide[version], tall[version]
        stops.append(f'<button type="button" popovertarget="{name}" data-hover tabindex="-1" aria-label="Gravel {version}: {title}" style="--x: {x:.1f}%; --y: {y:.1f}%; --tx: {tx:.1f}%; --ty: {ty:.1f}%"></button>')
    rows.append(f'<li><b>{version}</b><button type="button" popovertarget="{name}" data-hover="beside">{title}</button><time>{when}</time></li>')
    points = "".join(f"<li>{html(point)}</li>" for point in re.split(r"(?m)^- ", body)[1:])
    boxes.append(f'<div class="info" id="{name}" popover><button type="button" class="info__close" popovertarget="{name}" popovertargetaction="hide" aria-label="Close">×</button>'
                 f'<h3>{version}: {title}</h3><p class="info__when">{when}</p><ul>{points}</ul></div>')

page = SITE / "gravel.html"
text = page.read_text()
for name, lines in (("stops", stops), ("releases", ['<ol class="gv-log" reversed>', *("  " + row for row in rows), "</ol>", *boxes])):
    filled = "".join(f"          {line}\n" for line in lines)
    text, found = re.subn(rf"(<!-- {name} -->\n).*?( *<!-- /{name} -->)", lambda m: m[1] + filled + m[2], text, flags=re.S)
    assert found == 1, f"gravel.html needs one pair of <!-- {name} --> marks"
page.write_text(text)
print(f"  {len(rows)} releases")
