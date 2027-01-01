#!/usr/bin/env node
/**
 * Builds the site's search: one entry for each page and for each section, saved as a Tekmor menu, and the list
 * of every page on /search/.
 *
 *     npm pack tekmor && tar xzf tekmor-*.tgz
 *     node scripts/build-search.mjs package          # the unpacked folder
 *     node scripts/build-search.mjs package --check  # fails when the saved menu is behind the pages
 *
 * Run it after changing a page's words, and after build-sitemap.py when a page is added or removed. It also
 * copies the files of Tekmor that the site runs. Each page's short name, topic and everyday search words are in
 * scripts/data/search-words.json, in the order the topics are shown.
 */
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
// assets/search.js asks for these early, by the same names.
const RUNS = ["search", "readable", "core", "checks", "embedders", "errors", "host"];
const SAME = />(Other sites|Changes to this policy|Contact|Children's privacy)\b/; // each project's policy repeats these
const ENTITIES = { amp: "&", lt: "<", gt: ">", quot: '"', nbsp: " ", middot: "·", rsquo: "’", lsquo: "‘", ldquo: "“", rdquo: "”", hellip: "…", mdash: "—", ndash: "–", times: "×", minus: "−", approx: "≈", deg: "°", copy: "©", bull: "•", rarr: "→", larr: "←", sup2: "²" };

const read = (name) => readFileSync(join(ROOT, name), "utf8");

/** The words a reader sees. */
function words(html) {
  return html
    .replace(/<(script|style|svg|nav|noscript|template)\b.*?<\/\1>/gs, " ")
    .replace(/<button\b[^>]*info__close.*?<\/button>/gs, " ")
    .replace(/<[^>]*\bdata-stat=[^>]*>[^<]*/g, " ") // changes by itself every day
    .replace(/\s+/g, " ")
    .replace(/<\/(p|li|dd|dt|h\d|td|th|div|figcaption|summary)>/g, " \n ")
    .replace(/<[^>]+>/g, " ")
    .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(n))
    .replace(/&#x([\da-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16)))
    .replace(/&(\w+);/g, (whole, name) => {
      if (!(name in ENTITIES)) throw new Error(`Add ${whole} to ENTITIES.`);
      return ENTITIES[name];
    })
    .split("\n").map((line) => line.replace(/\s+/g, " ").replace(/ (?=[.,;:!?)])/g, "").trim()).filter((line) => /\w/.test(line))
    .map((line) => (/[.!?:…]$/.test(line) ? line : `${line}.`)).join(" ");
}

/** One entry for the page, and one for each section that has an address. */
function entries(path, known) {
  const html = read(path.endsWith("/") ? `${path}index.html` : path);
  const about = words(html.match(/<meta name="description" content="([^"]*)/)[1]);
  const kind = path.includes("/privacy") ? "Privacy" : path.startsWith("/stories/") && path !== "/stories/" ? "Story"
    : ["/", "/about.html", "/me/", "/stories/"].includes(path) ? "About" : "Project";
  const fields = { kind, page: known.name, topic: known.topic ?? "Privacy" };
  const page = { id: path, name: known.name, text: `${about}\n${known.words}`, fields }; // only the first line is shown
  if (path === "/" || path === "/stories/") return [page]; // every card there has a page of its own
  const main = html.match(/<main\b.*?<\/main>/s)[0];
  const starts = [...main.matchAll(/(?:<section\b[^>]*>\s*)?<h2\b[^>]*>.*?<\/h2>/gs)];
  const sections = starts.flatMap((start, i) => {
    const heading = start[0].match(/<h2\b.*/s)[0];
    if (heading.includes("More from") || (kind === "Privacy" && path !== "/privacy.html" && SAME.test(heading))) return [];
    const id = (heading.match(/^<h2\b[^>]*\bid="([^"]+)"/) ?? start[0].match(/^<section\b[^>]*\bid="([^"]+)"/))?.[1];
    if (!id) throw new Error(`${path}: give this heading an id, so that search can open it: ${heading}`);
    const name = words(heading.replace(/<span class="chip.*?<\/span>/s, "")).replace(/\.$/, "");
    const text = words(main.slice(start.index + start[0].length, starts[i + 1]?.index));
    return [{ id: `${path}#${id}`, name, text: text.length > 700 ? text.slice(0, 700).replace(/\s\S*$/, "…") : text, fields }];
  });
  return [page, ...sections];
}

const [, , folder, check] = process.argv;
if (!folder) throw new Error("Pass the unpacked folder of the tekmor package.");
const from = resolve(folder);
const { fit } = await import(pathToFileURL(join(from, "src/index.js")));

const known = JSON.parse(read("scripts/data/search-words.json"));
const paths = [...read("sitemap.xml").matchAll(/<loc>https:\/\/awrylabs\.com([^<]*)/g)].map((found) => found[1]);
const odd = [...paths.filter((path) => !known[path]), ...Object.keys(known).filter((path) => !paths.includes(path))];
if (odd.length) throw new Error(`search-words.json and sitemap.xml differ: ${odd.join(", ")}`);

const all = Object.keys(known).flatMap((path) => entries(path, known[path]));
const menu = await fit(all, { typeField: "kind" });

const groups = Map.groupBy(all.filter((entry) => !entry.id.includes("#")), (entry) => entry.fields.topic);
const escaped = (text) => text.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const list = [...groups].map(([topic, pages]) => `    <h2>${topic}</h2>
    <ul>
${pages.map((page) => `      <li><a href="${page.id}">${escaped(page.name)}</a>${page.fields.kind === "Story" ? " (story)" : ""}</li>`).join("\n")}
    </ul>`).join("\n");
const files = {
  "assets/search/menu.json": menu.save(),
  "search/index.html": read("search/index.html").replace(/(<!-- pages -->\n).*?(\s*<!-- \/pages -->)/s, (_, start, end) => start + list + end),
};

for (const name of [...RUNS.map((run) => `src/${run}.js`), "tekmor-search.wasm", "LICENSE", "THIRD-PARTY-NOTICES"]) {
  files[`assets/search/tekmor/${basename(name)}`] = readFileSync(join(from, name));
}

if (check) {
  const behind = Object.keys(files).filter((name) => Buffer.compare(readFileSync(join(ROOT, name)), Buffer.from(files[name])));
  if (behind.length) throw new Error(`Behind the pages: ${behind.join(", ")}. Run this again without --check.`);
  console.log("Search is up to date.");
} else {
  mkdirSync(join(ROOT, "assets/search/tekmor"), { recursive: true });
  for (const [name, text] of Object.entries(files)) writeFileSync(join(ROOT, name), text);
  console.log(`${paths.length} pages, ${all.length} entries, Tekmor ${JSON.parse(readFileSync(join(from, "package.json"))).version}`);
}
