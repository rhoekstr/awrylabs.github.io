#!/usr/bin/env python3
"""Write sitemap.xml from the pages themselves.

Every tracked page with a canonical link and no "noindex" is listed. The date is
the page's last commit, skipping the automatic "stats:" ones, or today if the
page has uncommitted changes. Run it before committing page changes:

    python3 scripts/build-sitemap.py
"""
import re
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent.parent


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


changed = set(git("diff", "--name-only", "HEAD").splitlines())
pages = []
for name in git("ls-files", "*.html").splitlines():
    if not (ROOT / name).exists():
        continue
    head = (ROOT / name).read_text(encoding="utf-8").split("</head>")[0]
    link = re.search(r'<link rel="canonical" href="([^"]+)"', head)
    if not link or "noindex" in head:
        continue
    day = date.today().isoformat() if name in changed else git("log", "-1", "--format=%cs", "--invert-grep", "--grep=^stats:", "--", name)
    pages.append((link[1], day))

pages.sort(key=lambda p: (p[0].count("/") > 3, p[0]))
body = "".join(f"  <url><loc>{loc}</loc><lastmod>{day}</lastmod></url>\n" for loc, day in pages)
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<!-- Written by scripts/build-sitemap.py. -->\n'
    f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}</urlset>\n', encoding="utf-8")
print(f"sitemap.xml: {len(pages)} pages")
