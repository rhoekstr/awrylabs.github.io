#!/usr/bin/env python3
"""Write sitemap.xml from the pages themselves.

Every tracked page with a canonical link is listed, except redirects and pages marked "noindex". The date is
the last time its words changed, not its styles or the project list, because search engines ignore dates they
can't trust. Run it before committing page changes:

    python3 scripts/build-sitemap.py
"""
import re
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent.parent


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def words(html):
    """What a reader sees, without the top bar, the project list and the footer."""
    main = html.split("<main")[-1].split("</main>")[0].split('<nav class="more"')[0].split("More from awryLabs")[0]
    main = re.sub(r"(<[^>]*data-stat=[^>]*>)[^<]*", r"\1", main)  # the daily refresh fills these in
    return " ".join(re.sub(r"<[^>]+>", " ", main).split())


def last_change(name):
    """Today if the words have changed since the last commit, or else the day of the commit that last changed them."""
    log = git("log", "--format=%h %cs", "--invert-grep", "--grep=^stats:", "--", name).splitlines()
    now, day = words((ROOT / name).read_text(encoding="utf-8")), date.today().isoformat()
    for commit, when in map(str.split, log):
        if words(git("show", f"{commit}:{name}")) != now:
            break
        day = when
    return day


pages = []
for name in git("ls-files", "*.html").splitlines():
    if not (ROOT / name).exists():
        continue
    head = (ROOT / name).read_text(encoding="utf-8").split("</head>")[0]
    link = re.search(r'<link rel="canonical" href="([^"]+)"', head)
    if not link or "noindex" in head or 'http-equiv="refresh"' in head:
        continue
    pages.append((link[1], last_change(name)))

pages.sort(key=lambda p: (p[0].count("/") > 3, p[0]))
body = "".join(f"  <url><loc>{loc}</loc><lastmod>{day}</lastmod></url>\n" for loc, day in pages)
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<!-- Written by scripts/build-sitemap.py. -->\n'
    f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}</urlset>\n', encoding="utf-8")
print(f"sitemap.xml: {len(pages)} pages")
