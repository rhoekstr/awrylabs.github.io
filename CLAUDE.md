# CLAUDE.md

Canonical, in-repo guide for **awrylabs.com** — the Awry Labs studio site. (The `README.md` only points here.)

## What it is
A static site — plain HTML/CSS/JS, **no build** — hosted on **GitHub Pages** at the custom domain
**awrylabs.com** (bound via `CNAME`). The front door for the studio and its projects.

## Structure
- `index.html` (home), `about.html`, `me/` — studio / personal.
- Per-project pages: `gravel.html`, `kindling.html`, `tekmor.html`, `timbrel.html`, `asteria.html`, `lumi.html`, `thallo.html`, `wopr.html`, `tyche.html`, `embeddings.html`, `pisar.html`, `scrutable.html`, and Morass at `morass/index.html` (`morass.html` only redirects there).
- **Privacy pages**: `privacy.html` (the website, and the list of all project policies) plus `<project>/privacy/` for every project. Linked from the end of each project page and its footer. Keep them accurate when a project's data behavior changes; `morass-privacy.html` and `mire-privacy.html` only redirect.
- `<project>/index.html` only sends `/lumi/` and the like to `lumi.html`, for anyone who adds a slash. `/lumi` without one still serves `lumi.html`.
- `stories/` — the stories and `feed.xml`. `blog/` only redirects there. `assets/` — images/CSS/JS. `404.html`, `robots.txt`, `favicon.svg`.

## Project pages
Each project page looks like its own project (Kindling is on fire, Gravel is highway signs, WOPR is a green terminal…) and stays short, about 300 to 550 words. The details live in the project's own docs.
- The page's own `<style>` sets `:root` colors (`--page-bg`, `--page-text`, `--page-text-mute`, `--page-border`, `--page-rule`, `--ink-mix`), so the shared top bar and footer match. Dark-only pages also set `color-scheme: dark`.
- Pictures come from the real product. Fonts a project uses are self-hosted beside its pictures, with their license.
- Every page has one **tech specs card** (`<section class="specs" id="specs">`, shared style in `awry.css`) just before its last section, with a "Tech specs" link near the top: what it is, install command, version, what it needs, license, links. Check each row against the project's repo when it changes, and don't repeat those facts elsewhere on the page.
- The first screen, on a computer and on a phone, shows words first: the headline, what it is, and the button. A picture of the app looks like a picture (a postcard, a taped photo) and never fills the top, or people think they are already in the app.
- The first paragraph says plainly what the thing is ("a Python library that…"), because the headline usually doesn't.
- After a big change, run a review of each of these: robustness, documentation, code efficiency, links, performance, layout, narrative and SEO.

## Shared pieces
- One stylesheet, `assets/awry.css` (plus `assets/blog.css` for stories). **Bump the `?v=` on every page when it changes.** Coloured label text comes from `--ink-mix` / `--ink-keep`, which keep it readable in light and dark; don't set label colours by hand.
- Every page repeats the same top bar, skip link and footer by hand; change one, change all.
- Card pictures: `scripts/generate-card-art.py` writes `assets/cards/<name>.svg` (animated) and `<name>-still.svg` (reduced motion, small thumbnails).
- The examples and grocery menu on `tekmor.html` are real output, filled in by `scripts/generate-tekmor-examples.py`; don't edit them by hand.
- Asteria's pictures: `scripts/generate-asteria-art.py ../Asteria/web` draws the globe for its card and page from Asteria's own orbits, and `scripts/capture-asteria.py` retakes the views, the planet close-ups and the satellite drawings from the live site after a design change (add view names, such as `ride`, to retake only those).
- Timbrel's pictures: `scripts/generate-timbrel-art.py ../Timbrel` draws its card and sound strips from its real sound and takes the sticker rows we use, and `scripts/capture-timbrel.py` retakes its mixing desk and piano from the live site, makes the share image, and fills in the picture and download sizes on the page. Run both after each release: the desk's controls and look change, so the page doesn't list them. Check the counts of instruments and songs, and the browsers in the tech specs, by hand.
- Lumi's pictures: `scripts/capture-lumi.py` takes them from the live site, copies each place's travel sticker and makes the share image. For a new place, wait until it is live, add its id (from `P` in the game's `web/map/map.js`) to `PLACES`, run the script with that id, then add its sticker to the suitcase on `lumi.html` and run `node scripts/generate-lumi-map.mjs ../Lumi`, which puts the game's own map, its links and the list of places on the page (don't edit those by hand). They are travel stickers, not stamps. On the page, never give a number of places or name coming ones, don't claim music, sound, offline play, true-to-life scenes, or testing in Safari, Firefox or with a screen reader, and don't present figures from a place's past as today's sights. Its `docs/places/` has the facts. `lumi()` in `scripts/generate-card-art.py` puts Inari's sticker on the card.
- Embeddings' pictures: `scripts/capture-embeddings.py` takes them from the live tool.
- Pisar's page is heavy off-white paper (`scripts/generate-pisar-paper.py` makes the tile) with a typewriter's marks. The typed headings, rules, buttons and stamp get the worn ink; the name and the samples stay clean, so the font's real shapes show. When its letters change, copy the four files in its `fonts/webfonts` over `assets/pisar/`, then run `scripts/generate-card-art.py`, which draws its card from `../awry-gothic/svg/regular`, the project's folder, and `scripts/capture-share.py pisar`. The page is about access, readability and a font still in progress, not comparisons with other fonts. It says low vision is an aim, never that Pisar helps, because nobody has tested that, and doesn't invite people to use it until there is a release.
- Scrutable's pictures: `scripts/capture-scrutable.py ../Scrutable/dist/playground` saves its charts, in light and dark, for wide screens and phones. Then run `scripts/generate-card-art.py`, because its card draws the same lines. The “Check 508” report on the page is copied from a real one. It isn't released, so nothing links to its code or playground, and its facts are checked against `../Scrutable/src`, not only its docs.
- Morass screenshots: `scripts/optimize-screenshots.py` (PNG sources to WebP). Icons and share images: `scripts/generate-og-image.py`. Share pictures: `scripts/capture-share.py` takes most project pages' own first screen (rerun it when one changes), and `scripts/generate-page-og.py` makes the stories'.
- Gravel's pictures: `scripts/build-fragility-map.mjs` (county map, then `scripts/capture-share.py gravel` for its still on phones), `scripts/generate-gravel-access.py` (hospital map) and `scripts/generate-gravel-timeline.py` (releases), then `scripts/generate-gravel-stops.py` (the timeline's buttons, list and details windows, from Gravel's `HIGHLIGHTS.md`; don't edit them by hand).
- Home page cards all fill the same spots. Badge: status, and version if it has one. Three tags: what it is, what it runs on, one thing that sets it apart. The "runs on" tag has an icon (the `on-…` symbols at the top of `index.html`) and keeps its words, except a row of devices: "Apple", then device icons, with a text label for screen readers. Footer: where to get it, and what it costs. Languages, licenses and install commands belong on the project's page. Each card's `data-kind` says which filter buttons keep it: `library`, `game`, `web`, `learn` (Educational) or `ios`. A card can have several, and a new card needs at least one.
- `AGENT-DOCS.md` is the standard for our libraries' GitHub pages, package pages and documentation, so that people and AI agents can find and use them. After a library's release, and monthly, follow its "How we check it" (`scripts/check-agent-docs.py`, then the agent test) and send each library's session its list.
- Details windows (on Gravel, Kindling, Timbrel and Asteria): a button with `popovertarget` and a `.info` box, styled by `assets/details.css`, with the page's own `--info-bg`, `--info-text` and `--info-edge`. `assets/details.js` adds opening on hover for buttons marked `data-hover` (`data-hover="beside"` for a list). A plain text button gets the class `info-open`.
- Saying that something is free today is fine. Don't promise that it will stay free, or that there will never be subscriptions. The About page says what we do promise.
- `_config.yml` keeps this file, `AGENT-DOCS.md`, `scripts/` and `data/` off the public site.
- `python3 scripts/build-sitemap.py` after adding or removing a page.
- A story's title, date and read time also live in `stories/index.html`, `stories/feed.xml`, and (newest four) the home page's "The stories behind them".
- Story figures use shared classes in `assets/blog.css`: `article__figure--wide`, `article__figure--panel`, `fig-row` (side by side, stacks on phones), `fig-bars` (bars as a real table), `article__stats`. Prefer HTML text over small SVG labels, which become unreadable on a phone.
- Versions and dates in `data-stat` spans are filled in daily by the "Refresh project stats" workflow; GitHub switches it off after a long quiet spell, so check it's enabled.

## Run / deploy
No build. Run `python3 -m http.server` in this folder and open http://localhost:8000 (opening a file directly loses its styles). **Deploy = push to `main`** → GitHub Pages
publishes. **Don't delete `CNAME`** (it binds awrylabs.com). HTTPS enforced.

## Conventions
- Static, dependency-light, **privacy-first** (no trackers — Awry brand rule; see the `me-values` skill).
- Each shipped app needs a privacy page here, linked from the app / its App Store listing.
- New project → add a project page and its `<project>/index.html`, and link it from `index.html`; mirror the project's real description (cross-check `proj-registry`).
- Writing for the site/blog: load the `write-voice` skill.
