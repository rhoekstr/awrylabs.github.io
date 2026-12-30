#!/usr/bin/env python3
"""Check whether an AI agent, or a person in a hurry, could find our libraries and start using them. Reads GitHub and PyPI only, changes nothing.
What the checks are based on is in AGENT-DOCS.md. Run it after a library's release and once a month:

    python3 scripts/check-agent-docs.py            # all of them, about a minute
    python3 scripts/check-agent-docs.py gravel

It needs the GitHub command line tool, signed in. It can't tell whether the documentation works: that takes the agent test in AGENT-DOCS.md.
"""
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import urlopen

# The name on PyPI (None before it's there), and what someone who has never heard of the library would search for.
LIBRARIES = {
    "gravel": ("gravel-fragility", ["road network fragility", "road network resilience python", "flood hospital access", "network analysis openstreetmap python"]),
    "kindling": ("kindling-rec", ["recommendation engine rust", "recommender system python rust", "recommender no gpu", "collaborative filtering implicit feedback python"]),
    "tekmor": (None, ["semantic search navigation menu python", "category menus catalog", "product catalog search python", "taxonomy generation python"]),
    "timbrel": (None, ["procedural audio rust", "rain sound python", "nature sounds webassembly", "sound synthesis python rust"]),
}


def github(path, *more):
    done = subprocess.run(["gh", "api", path, *more], capture_output=True, text=True, timeout=30)
    if done.returncode:
        raise SystemExit(f"GitHub said no to {path}: {done.stderr.strip()}")
    return done.stdout


def pypi(name):
    try:
        with urlopen(f"https://pypi.org/pypi/{name}/json", timeout=20) as answer:
            return json.load(answer)["info"]
    except HTTPError as error:
        if error.code == 404:
            return None
        raise


def check(name):
    """What's wrong with one library, as a list of sentences."""
    package, searches = LIBRARIES[name]
    repo = json.loads(github(f"repos/rhoekstr/{name}"))
    readme = github(f"repos/rhoekstr/{name}/readme", "-H", "Accept: application/vnd.github.raw")
    files = json.loads(github(f"repos/rhoekstr/{name}/git/trees/HEAD?recursive=1"))["tree"]
    paths = {file["path"] for file in files}
    wrong = []

    # Finding it. GitHub's search reads only these three, and every word has to be there.
    words = f"{name} {repo['description']} {' '.join(repo['topics'])}".lower().replace("-", " ")
    for search in searches:
        missing = [word for word in search.split() if word not in words]
        if missing:
            wrong.append(f'"{search}" can\'t find it on GitHub: no {", ".join(missing)} in the description or topics')
    if not repo["homepage"]:
        wrong.append("no website on the GitHub page")
    if not repo["license"] or repo["license"]["spdx_id"] == "NOASSERTION":
        wrong.append("GitHub can't tell which license it has, so tools that filter by license skip it")

    # Starting. An agent often reads only the top of the README.
    top = "\n".join(readme.splitlines()[:60])
    if "pip install" not in top:
        wrong.append("no install command in the first 60 lines of the README")
    if not re.search(r"```python\n", "\n".join(readme.splitlines()[:90])):
        wrong.append("no Python example in the first 90 lines of the README")
    links = [link for link in re.findall(r"\]\(([^)\s]+)\)", readme) if not re.match(r"https?:|#|mailto:", link)]
    if links:
        wrong.append(f"{len(links)} README links are relative, so they break on PyPI: {', '.join(links[:3])}")
    if not any(re.match(r"examples/.*\.py$", path) for path in paths):
        wrong.append("no runnable example in examples/")
    if "CHANGELOG.md" not in paths:
        wrong.append("no CHANGELOG.md")

    # The package. The obvious name may belong to somebody else.
    if (package or name) != name and (other := pypi(name)) and not re.search(rf"not `?(pip install )?{name}`?|`{name}`\s+on\s+PyPI\s+is\s", readme):
        wrong.append(f"PyPI's {name} is somebody else's ({other['summary'] or 'no description'}), and the README doesn't say so")
    if package:
        info = pypi(package)
        for field in ("summary", "keywords", "project_urls", "requires_python"):
            if not info[field]:
                wrong.append(f"no {field.replace('_', ' ')} on PyPI")
        if not any("doc" in label.lower() for label in info["project_urls"] or {}):
            wrong.append("no documentation link on PyPI")
    return wrong


def ranks(names):
    """Where each comes up on GitHub. It allows 30 searches a minute, so this waits between them."""
    for name in names:
        for search in LIBRARIES[name][1]:
            found = json.loads(github("search/repositories", "-X", "GET", "-f", f"q={search}", "-f", "per_page=50"))["items"]
            place = next((i for i, repo in enumerate(found, 1) if repo["full_name"] == f"rhoekstr/{name}"), None)
            print(f"  {name}: {search!r} {f'number {place}' if place else 'not in the first 50'}")
            time.sleep(2.1)


if __name__ == "__main__":
    names = sys.argv[1:] or list(LIBRARIES)
    if unknown := set(names) - set(LIBRARIES):
        raise SystemExit(f"No library called {', '.join(unknown)}. There are {', '.join(LIBRARIES)}.")
    with ThreadPoolExecutor() as pool:
        for name, wrong in zip(names, pool.map(check, names)):
            print(f"{name}: {len(wrong) or 'nothing'} to fix")
            print("".join(f"  - {line}\n" for line in wrong), end="")
    print("GitHub search:")
    ranks(names)
