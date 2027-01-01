/**
 * Opens search over the page, from the top bar or with Ctrl or Cmd and K. Nothing is loaded before the first
 * press. Without this script, the same link goes to /search/.
 */
const at = (name) => `/assets/search/${name}`;
const SLOW = 5000; // milliseconds

let early;
/** Asks for every file at once. Otherwise the browser finds them one after another. */
function fetchAll() {
  const ask = (name, attributes) => document.head.append(Object.assign(document.createElement("link"), { href: at(name), ...attributes }));
  ask("search.css", { rel: "preload", as: "style" });
  // The same files as RUNS in scripts/build-search.mjs.
  for (const name of ["search", "readable", "core", "checks", "embedders", "errors", "host"]) ask(`tekmor/${name}.js`, { rel: "modulepreload" });
  const [menu, wasm] = ["menu.json", "tekmor/tekmor-search.wasm"].map((name) => fetch(at(name)));
  for (const file of [menu, wasm]) file.catch(() => {}); // panel.js says so, and tries again
  return { menu, wasm };
}

async function open(event) {
  if (event.type === "click" && (event.metaKey || event.ctrlKey || event.shiftKey)) return; // a new tab or window
  event.preventDefault();
  const here = document.querySelector("[data-search-here] input");
  if (here) return here.focus();
  early ??= fetchAll();
  try {
    const late = new Promise((_, stop) => setTimeout(stop, SLOW));
    const { openSearch } = await Promise.race([import(at("panel.js")), late]);
    await openSearch(early);
  } catch {
    location.href = "/search/"; // has a list of every page
  }
}

if ("HTMLDialogElement" in window) {
  for (const link of document.querySelectorAll(".nav-search, [data-search]")) link.addEventListener("click", open);
  addEventListener("keydown", (event) => {
    if (event.key?.toLowerCase() === "k" && (event.metaKey || event.ctrlKey) && !event.altKey && !event.shiftKey) open(event);
  });
}
