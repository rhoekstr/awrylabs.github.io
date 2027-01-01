# awrylabs.com

The [awryLabs](https://awrylabs.com/) website: independent software, a little off on purpose.

It's plain HTML, CSS and JavaScript, with no build step. To run it, start a small web server in this folder and open http://localhost:8000:

```bash
python3 -m http.server
```

Opening a file directly loses its styles. A push to `main` publishes the site through GitHub Pages.

The site's search runs in the browser on [Tekmor](https://github.com/rhoekstr/tekmor), from a file of our pages. After changing a page's words, bring that file up to date:

```bash
npm pack tekmor && tar xzf tekmor-*.tgz
node scripts/build-search.mjs package
```

Its charts are made with [Scrutable](https://github.com/rhoekstr/scrutable). Each one is a short file in `assets/charts/`.

Found a mistake? [Open an issue](https://github.com/rhoekstr/awrylabs.github.io/issues). If it's in one of the projects and its page links to a GitHub repository, open the issue there instead.
