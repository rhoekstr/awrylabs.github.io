/**
 * The site's search. Tekmor finds the sections, and this shows them under their pages. Everything runs in the
 * browser, and what people type is not kept or sent.
 */
import { load, ready } from "./tekmor/search.js";

const PAGES = 6;
const SECTIONS = 3;
const LONG = 165; // letters under a result, enough for our page descriptions
const at = (name) => new URL(name, import.meta.url).href;
const PRIVACY = /\b(priva|polic|data|track|cooki|collect|analytic|personal|gdpr)/; // what someone types who wants a policy
const wordsOf = (text) => text.toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? [];

/** A tag with its attributes and what is in it. Text stays text. */
function tag(name, attributes = {}, ...inside) {
  const made = document.createElement(name);
  for (const [key, value] of Object.entries(attributes)) made.setAttribute(key, value);
  made.append(...inside);
  return made;
}

let loading, early = {};
/** The menu, its pages, and every word in it. Loaded once. */
function opened() {
  loading ??= (async () => {
    const { menu: file = fetch(at("menu.json")), wasm = at("tekmor/tekmor-search.wasm") } = early;
    early = {}; // the next try asks for them again
    const [saved] = await Promise.all([
      file.then((answer) => (answer.ok ? answer.text() : Promise.reject(new Error(answer.status)))),
      ready({ wasm }),
    ]);
    const menu = await load(saved);
    const { items } = menu;
    const pages = new Map(items.filter((item) => !item.id.includes("#")).map((item) => [item.id, item]));
    const known = new Map();
    for (const item of items) for (const word of wordsOf(`${item.name} ${item.text}`)) known.set(word, (known.get(word) ?? 0) + 1);
    return { menu, pages, known };
  })().catch((error) => {
    loading = undefined; // so that the next key tries again
    throw error;
  });
  return loading;
}

/** How many letters to change, add, drop or swap to turn `typed` into `word`. */
function slips(typed, word) {
  let before, row = Array.from({ length: word.length + 1 }, (_, i) => i);
  for (let i = 1; i <= typed.length; i++) {
    const next = [i];
    for (let j = 1; j <= word.length; j++) {
      next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (typed[i - 1] !== word[j - 1]));
      if (i > 1 && j > 1 && typed[i - 1] === word[j - 2] && typed[i - 2] === word[j - 1]) next[j] = Math.min(next[j], before[j - 2] + 1);
    }
    [before, row] = [row, next];
  }
  return row[word.length];
}

/** What was typed, with each word that is nowhere on the site changed to one that is only a slip away. */
export function spelled(text, known) {
  return wordsOf(text).map((word) => {
    if (word.length < 5 || known.has(word)) return word;
    let best = word, fewest = word.length < 10 ? 1 : 2, often = 0;
    for (const [other, times] of known) {
      if (other.startsWith(word)) return word; // still typing it
      if (other[0] !== word[0] || Math.abs(other.length - word.length) > fewest) continue;
      const count = slips(word, other);
      if (count < fewest || (count === fewest && times > often)) [best, fewest, often] = [other, count, times];
    }
    return best;
  }).join(" ");
}

/** The part of `text` around the first word that was typed, with those words marked. */
function excerpt(text, typed) {
  const first = text.split("\n")[0];
  const stems = typed.filter((word) => word.length > 2);
  const fits = (word) => stems.some((stem) => word.toLowerCase().startsWith(stem));
  const found = [...first.matchAll(/[\p{L}\p{N}]+/gu)].find(([word]) => fits(word))?.index ?? 0;
  const start = found < 90 ? 0 : first.lastIndexOf(" ", found - 50) + 1;
  let part = first.slice(start, start + LONG);
  if (start + LONG < first.length) part = `${part.replace(/[\s,;:.]+\S*$/, "")}…`;
  const made = tag("p", {}, start ? "…" : "");
  for (const piece of part.split(/([\p{L}\p{N}]+)/u)) made.append(fits(piece) ? tag("mark", {}, piece) : piece);
  return made;
}

/** What to show for what was typed: pages in order, each with its best sections. */
export async function find(text) {
  const { menu, pages, known } = await opened();
  const asked = spelled(text, known);
  const screen = await menu.screen(asked, { typing: true, layout: { results: 20, menus: 0 } });
  const guesses = new Set(screen.matched ? screen.guesses : screen.results.map((result) => result.id));
  let found = new Map();
  for (const result of screen.results) {
    if (guesses.has(result.id)) continue;
    const path = result.id.split("#")[0];
    if (!found.has(path)) found.set(path, { page: pages.get(path), sections: [] });
    if (result.id !== path) found.get(path).sections.push(result);
  }
  // A project comes before its own policy, unless they ask about privacy.
  if (!PRIVACY.test(asked)) {
    const policy = ([, { page }]) => page.fields.kind === "Privacy";
    found = new Map([...found].sort((a, b) => policy(a) - policy(b)));
  }
  // Someone who types the start of a page's name wants that page.
  for (const page of [...pages.values()].reverse()) {
    if (asked.length < 3 || !page.name.toLowerCase().startsWith(asked) || !found.has(page.id)) continue;
    const entry = found.get(page.id);
    found.delete(page.id);
    found = new Map([[page.id, entry], ...found]);
  }
  return { asked, changed: asked !== wordsOf(text).join(" "), found: [...found.values()].slice(0, PAGES), all: found.size };
}

/** Puts the search box and its results in `root`. */
function mount(root) {
  const input = tag("input", { type: "search", id: "find-words", autocomplete: "off", autocapitalize: "off", spellcheck: "false", enterkeyhint: "go", maxlength: "200", placeholder: "Try “rain” or “snow”" });
  const note = tag("p", { class: "find__note", role: "status" });
  const out = tag("div", { class: "find__out" });
  const form = tag("form", { class: "find__bar", role: "search" }, tag("label", { for: "find-words" }, "Search awryLabs"), input);
  root.append(form, note, out, tag("p", { class: "find__foot" }, "What you type stays in your browser. Search by ", tag("a", { href: "/tekmor.html" }, "Tekmor"), "."));

  function pageLine(page) {
    return tag("a", { class: "find__page", href: page.id }, tag("strong", {}, page.name), " ", tag("span", {}, page.fields.kind));
  }

  /** Buttons that list the pages of a topic. */
  function browse(title, topics, pages) {
    const row = tag("div", { class: "find__topics" }, tag("h2", {}, title));
    for (const topic of topics) {
      const button = tag("button", { type: "button" }, topic);
      button.addEventListener("click", () => {
        const inside = [...pages.values()].filter((page) => page.fields.topic === topic);
        out.replaceChildren(tag("ul", {}, ...inside.map((page) => tag("li", {}, pageLine(page), excerpt(page.text, [])))), browse("Browse", allTopics(pages), pages));
        say(`${topic}: ${inside.length} pages`);
        out.querySelector("a").focus();
      });
      row.append(button);
    }
    return row;
  }
  const allTopics = (pages) => [...new Set([...pages.values()].map((page) => page.fields.topic))];

  let turn = 0, saying;
  /** Waits for a pause, so that a screen reader isn't interrupted at every key. */
  function say(text) {
    clearTimeout(saying);
    saying = setTimeout(() => (note.textContent = text), 400);
  }

  /** True when it has shown what was found for what is in the box. */
  async function show() {
    const mine = ++turn, typed = input.value.trim();
    try {
      const { pages } = await opened();
      if (mine !== turn) return;
      if (!wordsOf(typed).length) {
        say("");
        out.replaceChildren(browse("Or browse", allTopics(pages), pages));
        return;
      }
      const { asked, changed, found, all } = await find(typed);
      if (mine !== turn) return;
      const count = all > found.length ? `The ${found.length} closest pages` : all === 1 ? "1 page" : `${all} pages`;
      say(!all ? `Nothing here fits “${typed}”.` : changed ? `${count} for “${asked}”` : count);
      const words = wordsOf(asked);
      const list = tag("ul", {}, ...found.map(({ page, sections }) => tag("li", {}, pageLine(page),
        ...(sections.length ? [tag("ul", {}, ...sections.slice(0, SECTIONS).map((section) => tag("li", {}, tag("a", { href: section.id }, section.label), excerpt(section.text, words))))] : [excerpt(page.text, words)]))));
      const near = found.length ? [...new Set(found.map(({ page }) => page.fields.topic))].slice(0, 3) : allTopics(pages);
      out.replaceChildren(...(found.length ? [list] : []), browse(found.length ? "More like this" : "Browse instead", near, pages));
      return true;
    } catch {
      if (mine !== turn) return;
      say("Search didn't load.");
      out.replaceChildren(tag("p", {}, tag("a", { href: "/search/#pages" }, "See every page"), " instead, or type again to retry."));
    }
  }

  input.addEventListener("input", show);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (await show()) out.querySelector("a")?.focus();
  });
  // The arrow keys go through the results, and back up to the box.
  root.addEventListener("keydown", (event) => {
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if (!step || event.isComposing) return; // or it is picking a character
    const stops = [input, ...out.querySelectorAll("a, button")];
    const next = stops[stops.indexOf(document.activeElement) + step];
    if (!next || !stops.includes(document.activeElement)) return;
    event.preventDefault();
    next.focus();
  });
  note.textContent = "Loading…";
  show();
  return input;
}

let dialog, box, styled;
/** `files` are the menu and the core, when the page has asked for them already. */
export async function openSearch(files = {}) {
  if (!dialog) {
    if (!loading) early = files;
    const style = tag("link", { rel: "stylesheet", href: at("search.css") });
    styled = new Promise((done) => (style.onload = style.onerror = done));
    document.head.append(style);
    const close = tag("button", { type: "button", class: "find__close" }, "Close");
    dialog = tag("dialog", { class: "find", "aria-label": "Search" }, close);
    document.body.append(dialog);
    box = mount(dialog);
    close.addEventListener("click", () => dialog.close());
    let outside = false;
    dialog.addEventListener("pointerdown", (event) => {
      const edge = dialog.getBoundingClientRect();
      outside = event.clientX < edge.left || event.clientX > edge.right || event.clientY < edge.top || event.clientY > edge.bottom;
    });
    dialog.addEventListener("click", (event) => {
      const leaving = event.target.closest("a") && !event.metaKey && !event.ctrlKey && !event.shiftKey;
      if (outside || leaving) dialog.close();
      outside = false;
    });
  }
  await styled;
  if (!dialog.open) dialog.showModal();
  box.focus();
  box.select();
}

const here = document.querySelector("[data-search-here]");
if (here) mount(here);
