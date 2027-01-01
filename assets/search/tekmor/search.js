/** `tekmor/search`: the small version, for a page that opens a saved menu and searches it. */

import { chosen } from "./checks.js";
import { Core } from "./core.js";
import { smallEmbedderIn } from "./embedders.js";
import { SearchMenu, opened } from "./readable.js";

export { wordsEmbedder } from "./embedders.js";
export { CatalogError, SavedMenuError, TekmorError } from "./errors.js";
export { byType } from "./readable.js";

const core = new Core(() => import("./search-wasm.js"));
const BROUGHT = ["embedder", "search", "language", "warn", "tuning", "typeField"];

/** Loads the core early, or from a place of your own. Everything that needs it does so by itself. */
export function ready(options) {
  return core.ready(options);
}

/** Read a saved menu. `tuning` and `typeField` take the place of what it was saved with. */
export async function load(text, given) {
  return opened(core, SearchMenu, text, chosen(given, BROUGHT));
}

/** Small and fast, and knows what words mean. */
export function smallEmbedder(options) {
  return smallEmbedderIn(core, options);
}
