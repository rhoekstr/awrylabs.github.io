#!/usr/bin/env python3
"""Fill in the real examples on tekmor.html, between the "examples" and "menu" markers.

Everything shown is what Tekmor returns from the menus its own benchmark built. The searches and what each person really
wanted come from benchmark/discovery in the Tekmor repository. Run it again when those menus are rebuilt:

    pip install "tekmor[sentence] @ git+https://github.com/rhoekstr/tekmor"
    python3 scripts/generate-tekmor-examples.py ../Tekmor
"""
import json
import re
import sys
import tempfile
from html import escape
from pathlib import Path

import tekmor

PAGE = Path(__file__).parent.parent / "tekmor.html"
REPO = Path(sys.argv[1])
SHOWN = [  # catalog, what is typed, what the example shows
    ("census", "homework", "The word they typed is about school. The answer is filed under computers."),
    ("groceries", "asparagus", "The answer sits on the same shelf, which is how it works in a store too."),
    ("census", "traffic", "Search answers with trips and travel times. The menus also offer departures."),
    ("census", "divorce", "They typed the ending. What they want to know about is the lasting."),
    ("census", "poverty", "This one it misses. The tables on inequality are filed under Income, and nothing on this screen points there."),
]
FROM = {"census": "754 Census tables", "groceries": "300 groceries"}
is_menu = lambda option: isinstance(option, tekmor.Category)

with tempfile.TemporaryDirectory() as folder:
    embedder = tekmor.sentence_embedder(REPO / ".cache/fastembed", file=Path(folder) / "vectors.sqlite")
    menus = {name: tekmor.Menu.load(REPO / f".cache/menus/{name}-repeats.json", embedder=embedder) for name in FROM}
    tabs = panels = ""
    for i, (catalog, typed, note) in enumerate(SHOWN):
        lines = (REPO / f"benchmark/discovery/{catalog}.jsonl").read_text().splitlines()
        case = next(c for c in map(json.loads, lines) if c["typed"] == typed)
        better = set(case["better"])

        def line(option):
            if is_menu(option):
                return f'<li class="tk-sub">{escape(option.title)} ›</li>'
            hit = option.id in better
            return f'<li{" class=tk-hit" if hit else ""}>{escape(option.label)}{"<span class=sr-only> (a better fit)</span>" if hit else ""}</li>'

        search, screen = menus[catalog].search(typed, limit=8), menus[catalog].screen(typed)
        opened, headings = False, ""
        for heading in screen.menus:
            hit = any(option.id in better for option in heading.options)
            headings += f'<details{" open" if hit and not opened else ""}><summary>{escape(heading.label)} <span>{len(heading.options)}</span></summary><ul>{"".join(map(line, heading.options))}</ul></details>'
            opened |= hit
        tabs += f'<button type="button" data-ex="{typed}" aria-pressed="{"false" if i else "true"}">{typed}</button>'
        panels += f'''
        <section class="tk-ex" id="ex-{typed}">
          <p class="tk-want"><span>Someone types</span> <b>{typed}</b> <span>into {FROM[catalog]}. What they care about:</span> <q>{escape(case["cares_about"])}</q></p>
          <div class="tk-cols">
            <div><h3>Search alone</h3><ol>{"".join(map(line, search))}</ol></div>
            <div><h3>Tekmor</h3><ol>{"".join(map(line, screen.results))}</ol>{headings}</div>
          </div>
          <p class="tk-note">{note}</p>
        </section>'''

    def branch(menu):
        inside = "".join(f"<li>{branch(o)}</li>" if is_menu(o) else f"<li>{escape(o.label)}</li>" for o in menu.options)
        return f"<details><summary>{escape(menu.title)} <span>{len(menu.distinct())}</span></summary><ul>{inside}</ul></details>"

    whole = "".join(branch(o) if is_menu(o) else f'<div class="tk-loose">{escape(o.label)}</div>' for o in menus["groceries"].top.options)

page = PAGE.read_text()
for name, made in (("examples", f'<div class="tk-tabs" role="group" aria-label="Pick a search" hidden>{tabs}</div>{panels}'), ("menu", whole)):
    page, n = re.subn(rf"(<!-- {name} -->).*?(<!-- /{name} -->)", lambda m: f"{m[1]}\n        {made}\n        {m[2]}", page, flags=re.S)
    assert n == 1, name
PAGE.write_text(page)
print(f"tekmor.html {len(page) / 1024:.0f} KB")
