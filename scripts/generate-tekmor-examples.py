#!/usr/bin/env python3
"""Fill in tekmor.html: the three small apps between the "examples" markers, what a few visits change between "learns", and
the whole grocery menu between "menu".

The apps and the visits are made up. Every result, heading, count, order and "beside" list in them is what Tekmor returns: groceries and
census from the menus its benchmark built with Claude, the library from a menu built here with no language model.
Run it from a copy of the Tekmor repository that has .cache/menus. The book catalog downloads itself:

    cd ../Tekmor && PYTHONPATH=src python3 ../awrylabs.github.io/scripts/generate-tekmor-examples.py
"""
import re
import tempfile
import zlib
from html import escape
from pathlib import Path

import tekmor
from tekmor import lab
from tekmor.effort import EffortModel
from tekmor.habits import Habits

PAGE = Path(__file__).parent.parent / "tekmor.html"
is_menu = lambda o: isinstance(o, tekmor.Category)
size = lambda o: len(o.distinct())
pick = lambda options, colors: colors[zlib.crc32(options.encode()) % len(colors)]
on = lambda *steps: f'class="tk-s{" on" if 3 in steps else ""}" data-on="{" ".join(map(str, steps))}"'  # 3 shows without scripts

# ---------------------------------------------------------------- pictures
SHAPES = {
    "bag": '<path d="M11 9h18l3 24H8z"/><path class="l" d="M12 17h16v9H12z"/>',
    "jar": '<path d="M13 6h14v5H13z" opacity=".55"/><path d="M11 11h18q3 0 3 4v16q0 3-3 3H11q-3 0-3-3V15q0-4 3-4z"/><path class="l" d="M8 18h24v9H8z"/>',
    "box": '<path d="M9 7h22v27H9z"/><path class="l" d="M9 14h22v9H9z"/>',
    "bottle": '<path d="M17 4h6v8q6 3 6 9v12q0 2-2 2H13q-2 0-2-2V21q0-6 6-9z"/><path class="l" d="M11 21h18v8H11z"/>',
    "fruit": '<circle cx="20" cy="23" r="12"/><path d="M20 12q1-7 8-7-1 7-8 7z" opacity=".55"/>',
    "loaf": '<path d="M6 32V20q0-10 14-10t14 10v12z"/><path d="M14 15l3 5m3-7l3 5m3-3l3 5" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" opacity=".6"/>',
}
COLORS = {"fruit": ["#C8553D", "#5E9A3E"], "loaf": ["#B4753A", "#C99148"], "bottle": ["#7A4A2B", "#D99A2B", "#3E6FA8"], "jar": ["#D99A2B", "#C8553D", "#2F7D5B"], "bag": ["#C8553D", "#3E6FA8", "#8A5A9E"], "box": ["#2F7D5B", "#3E6FA8", "#B4653A"]}
LOOKS = {  # what a thing comes in, by a word in its name
    "fruit": "Apples|Citrus|Berries|Fruit$|Quince", "bottle": "milk$|Syrup|Flavors|Extracts|Coloring|Milk|Oils|Juice|Drinks|Water",
    "jar": "Honey|Yeast|Shortening|Powder|Butters|Sweeteners", "loaf": "Dough|Bread|Crusts|Cakes|Buns|Cookies|Muffins", "bag": "Sugar|Meal|Chips|Marshmallows|Candied|Starch|Beans",
}


def product(name):
    shape = next((s for s, words in LOOKS.items() if re.search(words, name)), "box")
    return f'<svg viewBox="0 0 40 40" fill="{pick(name, COLORS[shape])}">{SHAPES[shape]}</svg>'


def tile(option, tap=0):
    return f'<li{f" data-tap={tap}" if tap else ""}>{product(option.label)}<span>{escape(option.label)}</span></li>'


def cover(option, tap=0):
    title, _, author = option.label.rpartition(": ")
    last, _, first = author.partition(", ")
    look = pick(title, ["#7A2E2E", "#1F4E5F", "#3D5A3A", "#6B4A1F", "#4A3565", "#8C4A2F", "#2B3A67"])
    return f'<li{f" data-tap={tap}" if tap else ""} style="--c:{look}"><b>{escape(title)}</b><i>{escape(f"{first} {last}")}</i></li>'


def window(kind, name, typed, side, scenes, steps):
    said = "".join(f'<li><button type="button" data-go="{i}"><span>{s}</span></button></li>' for i, s in enumerate(steps, 1))
    return f'''
        <section class="tk-ex" id="ex-{kind}" aria-label="{name}">
          <div class="tk-win tk-{kind}" aria-hidden="true">
            <div class="tk-bar"><b>{name}</b><span class="tk-find"><span data-type="{typed}">{typed}</span></span>{side}</div>
            <div class="tk-view">{scenes}</div>
            <svg class="tk-cur" viewBox="0 0 24 24"><path d="M5 2l14 11h-7l4 8-3 1.5-4-8-4 5z" fill="#111" stroke="#fff" stroke-width="1.5"/></svg>
          </div>
          <ol class="tk-steps">{said}</ol>
        </section>'''


with tempfile.TemporaryDirectory() as folder:
    embedder = tekmor.sentence_embedder(".cache/fastembed", file=Path(folder) / "vectors.sqlite")
    shop, census = (tekmor.Menu.load(f".cache/menus/{name}-repeats.json", embedder=embedder) for name in ("groceries", "census"))
    named = lambda menu, name: next(e for e in menu.top.distinct() if e.label == name)
    groups = lambda menu, entry: {g.label: g.options for g in menu.beside(entry.id)}

    # ------------------------------------------------------------ the grocery store
    screen, sugar = shop.screen("sugar"), named(shop, "Sugar & Sweeteners")
    assert sugar in screen.results
    near = groups(shop, sugar)
    purposes = next(o for o in shop.top.options if o.label == "Uses")
    baking = next(o for o in purposes.options if o.label == "Baking")
    assert sugar in baking.options
    home = [o for o in shop.top.options if is_menu(o)]
    shelf = lambda o: f'<li><b>{escape(o.label)}</b><small>{size(o)}</small><span>{escape(", ".join(x.label for x in o.options[:4]))}…</span></li>'
    scenes = f'''<div {on(1)}><h4>Shop by aisle</h4><ul class="tk-aisles">{"".join(f"<li>{escape(o.label)}<small>{size(o)}</small></li>" for o in home[:-1])}</ul></div>
              <div {on(2)}><h4>Results</h4><ul class="tk-tiles">{"".join(tile(e, 2 if e is sugar or e == sugar else 0) for e in screen.results)}</ul><h4>On these shelves</h4><ul class="tk-shelves">{"".join(map(shelf, screen.menus))}</ul></div>
              <div {on(3)}><div class="tk-item">{product(sugar.label)}<div><p class="tk-path">{" › ".join(map(escape, shop.path(sugar.id)))}</p><h3>{escape(sugar.label)}</h3><p class="tk-path tk-also">Also in <u data-tap="3">{purposes.label} › {baking.label}</u></p></div></div>
                <h4>{baking.label}</h4><ul class="tk-tiles">{"".join(map(tile, near[baking.label]))}</ul><h4>Similar</h4><p class="tk-line">{escape(" · ".join(e.label for e in near["Similar"]))}</p></div>
              <div {on(4)}><p class="tk-path">{purposes.label} › {baking.label}</p><h3>Baking <small>{size(baking)} things</small></h3><ul class="tk-tiles tk-many">{"".join(map(tile, baking.options))}</ul></div>'''
    store = window("shop", "Grocery store", "sugar", '<span class="tk-side">Cart</span>', scenes, [
        "They type <b>sugar</b>.",
        "The closest matches, and the shelves to look on. A sugar apple is a fruit, but fair enough.",
        "Open the sugar, and what you'd bake with is right beside it: baking soda, corn syrup, baking powder.",
        "One tap more and there's everything for baking, wherever else in the store it lives."])

    # ------------------------------------------------------------ the library, where a card decides what you may see
    catalog = lab.catalog("books")
    library = tekmor.fit(catalog.items, embedder=embedder)
    children = {e.id for s in catalog.human_menu.options if s.title == "Children & Young Adult Reading" for e in s.options}
    typed = "sea adventure"
    found, young = library.screen(typed).results, library.seen_by(children).screen(typed).results
    book = found[0]
    near = groups(library, book)
    title, _, author = book.label.rpartition(": ")
    writer = " ".join(reversed(author.split(", ")))
    count, few = f"{size(library.top):,}", len(children)
    scenes = f'''<div {on(1)}><h4>{count} books</h4><p class="tk-big">What do you feel like reading?</p></div>
              <div {on(2)}><h4>Results</h4><ul class="tk-books">{"".join(cover(e, 2 if e is book or e == book else 0) for e in found)}</ul></div>
              <div {on(3)}><div class="tk-book"><ul class="tk-books">{cover(book)}</ul><div><h3>{escape(title)}</h3><p class="tk-path">{escape(writer)}</p><h4>Similar books</h4><ul class="tk-books tk-small">{"".join(map(cover, near["Similar"]))}</ul></div></div>
                <h4>More by {escape(writer)}</h4><ul class="tk-books tk-small">{"".join(map(cover, near[author]))}</ul></div>
              <div {on(4)}><h4>Results from {few} children's books</h4><ul class="tk-books">{"".join(map(cover, young))}</ul></div>'''
    side = f'<span class="tk-side tk-card" data-tap="3"><span {on(1, 2, 3)}>Adult card</span><span {on(4)}>Child\'s card</span></span>'
    books = window("library", "Library", typed, side, scenes, [
        f"They type <b>{typed}</b>.",
        "Five books, from more than a thousand on Project Gutenberg.",
        f"Pull one up. Similar books sit next to it, and so does everything else here by {escape(writer)}.",
        "Now it's a child's card. The same search sees only the children's books, and the others never show up."])

    # ------------------------------------------------------------ the data finder
    screen = census.screen("homework")
    better = ("Age by Computer Ownership", "Enrollment by Computer Ownership")
    online = next(h for h in screen.menus if h.label == "Internet & Computers")
    assert set(better) <= {o.label for o in online.options} and not set(better) & {e.label for e in screen.results}
    table = next(o for o in online.options if o.label == better[1])
    near = groups(census, table)
    row = lambda o, tap=0: f'<li{f" data-tap={tap}" if tap else ""}{" class=tk-hit" if o.label in better else ""}><code>{escape(o.id)}</code>{escape(o.label)}</li>'
    tree = lambda open_: "".join(f'<li{" class=tk-open" if open_ and h is online else ""}{" data-tap=2" if h is online and not open_ else ""}><b>{escape(h.label)}</b><small>{size(h)}</small></li>' for h in screen.menus)
    about = next(s for s in re.split(r"\.+ ", table.text) if s.startswith("Counts people")) + "."
    scenes = f'''<div {on(1)}><h4>{size(census.top)} tables from the American Community Survey</h4><ul class="tk-aisles">{"".join(f"<li>{escape(o.label)}<small>{size(o)}</small></li>" for o in census.top.options if is_menu(o))}</ul></div>
              <div {on(2)}><div class="tk-split"><div><h4>Where to look</h4><ul class="tk-tree2">{tree(False)}</ul></div><div><h4>Tables</h4><ul class="tk-rows">{"".join(map(row, screen.results))}</ul></div></div></div>
              <div {on(3)}><div class="tk-split"><div><h4>Where to look</h4><ul class="tk-tree2">{tree(True)}</ul></div><div><h4>{escape(online.label)}</h4><ul class="tk-rows tk-two">{"".join(row(o, 3 if o is table else 0) for o in online.options)}</ul></div></div></div>
              <div {on(4)}><p class="tk-path">{" › ".join(map(escape, census.path(table.id)))}</p><h3>{escape(table.label)} <code>{escape(table.id)}</code></h3><p class="tk-about">{escape(about)}</p><h4>Similar tables</h4><ul class="tk-rows">{"".join(map(row, near["Similar"]))}</ul></div>'''
    data = window("data", "Data finder", "homework", "", scenes, [
        "They type <b>homework</b>. What they want to know is which kids can't get online at night.",
        "None of the five tables is about that. But one of the headings is.",
        f"Under {escape(online.label)}, there it is, twice.",
        "And the next useful tables are already beside it."])
    for label, value in (("sugar", [e.label for e in shop.screen("sugar").results]), ("books", [e.label for e in found]), ("child", [e.label for e in young]), ("about", about)):
        print(label, value)

    # ------------------------------------------------------------ what visits and a retrain change
    five = [sugar, sugar, named(shop, "Marshmallows"), sugar, sugar]  # one of them opens the wrong thing
    unseen = "bag of sugar"
    lunch, packed = "kids lunch box", [named(shop, name) for name in ("Cereal Bars", "Cheese", "Pretzels")]
    row = lambda o: f'<li{" class=tk-hit" if o in (sugar, *packed) else ""}>{product(o.label)}{escape(o.label)}</li>'
    rows = lambda typed: f'<h4>They type “{typed}”</h4><ol class="tk-ranks">{"".join(map(row, shop.screen(typed).results[:3]))}</ol>'
    signs = lambda: f'<h4>Shelves beside “sugar”</h4><p class="tk-line">{escape(" · ".join(o.label for o in shop.screen("sugar").menus))}</p>'
    day = lambda title, inside: f'<div class="tk-win tk-shop tk-day"><div class="tk-bar"><b>{title}</b></div><div class="tk-pad">{inside}</div></div>'
    before, lunch_before = day("Day one", rows("sugar") + signs() + rows(unseen)), day("Day one", rows(lunch))
    for opened in five:
        shop.record(tekmor.Visit(chosen=(), found=opened.id, context="sugar"))
    after = day("Five people later", rows("sugar") + signs() + rows(unseen))
    assert shop.screen("sugar").results[0] == shop.screen(unseen).results[0] == sugar
    for opened in packed * 20:  # 60 people, split evenly over three good answers
        shop.record(tekmor.Visit(chosen=(), found=opened.id, context=lunch))
    assert set(shop.screen(lunch).results[:3]) == set(packed)
    lunch_after = day("Sixty people later", rows(lunch))
    pantry, sauces, honey = (next(o for o in home if o.label == "Pantry"), next(o for o in home if o.label == "Condiments & Toppings"), named(shop, "Honey"))
    assert honey in pantry.options and honey not in sauces.options
    visits = [tekmor.Visit((sauces.id, pantry.id), honey.id)] * 8 + [tekmor.Visit((pantry.id,), honey.id)] * 32
    earned = Habits(visits, EffortModel()).moves(shop.top)  # the rule that a retrain applies
    assert [(move.entry, move.to) for move in earned] == [(honey.id, (sauces.id,))]
    note = lambda text: f'<p class="card__desc tk-small">{text}</p>'
    learns = (
        f'<div class="tk-days">{before}{after}</div>'
        + note("Five people typed “sugar.” Four opened the sugar and one opened the marshmallows. Nobody typed “bag of sugar,” but it learned that too, because it goes by meaning.")
        + f'<div class="tk-days">{lunch_before}{lunch_after}</div>'
        + note("Sometimes there isn't one right answer. Sixty people packed a lunch, and they split evenly between cereal bars, cheese, and pretzels. All three moved up, and the hat boxes went back to the closet.")
    )
    print("learns", [e.label for e in shop.screen("sugar").results])

    def branch(menu):
        inside = "".join(f"<li>{branch(o)}</li>" if is_menu(o) else f"<li>{escape(o.label)}</li>" for o in menu.options)
        return f"<details><summary>{escape(menu.title)} <span>{size(menu)}</span></summary><ul>{inside}</ul></details>"

    whole = "".join(branch(o) if is_menu(o) else f'<div class="tk-loose">{escape(o.label)}</div>' for o in shop.top.options)

tabs = "".join(f'<button type="button" data-ex="{k}" aria-pressed="false">{n}</button>' for k, n in (("shop", "Grocery store"), ("library", "Library"), ("data", "Data finder")))
tabs = f'<div class="tk-tabs" role="group" aria-label="Pick an app" hidden>{tabs}<button type="button" class="tk-play" data-play>Pause</button></div>'
page = PAGE.read_text()
for name, made in (("examples", tabs + store + books + data), ("learns", learns), ("menu", whole)):
    page, n = re.subn(rf"(<!-- {name} -->).*?(<!-- /{name} -->)", lambda m: f"{m[1]}\n        {made}\n        {m[2]}", page, flags=re.S)
    assert n == 1, name
PAGE.write_text(page)
print(f"tekmor.html {len(page) / 1024:.0f} KB")
