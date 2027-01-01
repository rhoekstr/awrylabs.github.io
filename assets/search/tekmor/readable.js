/** A menu that is there already: search it, open it, and learn from what people do. */

import {
  checkedCount,
  checkedField,
  checkedLayout,
  checkedNumbers,
  checkedSight,
  checkedSwitch,
  chosen,
  idList,
  layersOf,
  scored,
  typed,
  whole,
} from "./checks.js";
import { embedderNamed, numberOf } from "./embedders.js";
import { Host } from "./host.js";

/** Only code of this package can make a menu, a view or a draft. */
export const OURS = Symbol("ours");

/**
 * These items in groups of one type, each where its first item stood. So the best result is still the
 * first. Use it for what `search` and `open` give. `screen` does it when its layout says so.
 */
export function byType(entries) {
  const found = new Map();
  for (const entry of entries) {
    if (!found.has(entry.type)) found.set(entry.type, { title: entry.type, entries: [] });
    found.get(entry.type).entries.push(entry);
  }
  return [...found.values()];
}

/** The questions, for the whole menu and for what one person may see. */
class Readable {
  _core;
  /** The number of what answers, in the core. */
  _number;
  _host;

  /** The whole menu. Branches for the other ways people look, such as "Authors", come last. */
  top() {
    return this.#asked("top");
  }

  /** Search results with the menus around them, each part as long as `layout` says. */
  async screen(context, options) {
    const { layout, typing = false, also, likes } = chosen(options, ["layout", "typing", "also", "likes"]);
    const [lines, groupFrom] = checkedLayout(layout);
    const half = checkedSwitch(typing, "typing");
    const found = also === undefined || also === null ? null : idList(also);
    const made = await this.#liked("screen", likes, null, layersOf(context), half, lines, found);
    const picks = [...made.results, ...made.more];
    const groups = picks.length >= groupFrom ? byType(picks) : [];
    return { ...made, groups, options: [...picks, ...made.menus] };
  }

  /** Where to open the menu for this person: likely items first, then the best branches. */
  async place(context, options) {
    const { seconds = 0, likes } = chosen(options, ["seconds", "likes"]);
    if (seconds !== null && !(seconds >= 0)) throw new RangeError("seconds must be 0 or more, or null.");
    return this.#liked("place", likes, seconds, layersOf(context), seconds === null || seconds > 0);
  }

  /** What is in one category, the likeliest things first and at most `limit` of them. */
  async open(id, options) {
    const { context, limit, likes } = chosen(options, ["context", "limit", "likes"]);
    const count = limit === undefined || limit === null ? null : checkedCount(limit, "limit");
    const made = await this.#liked("open", likes, null, id, layersOf(context), count);
    return { ...made, options: [...made.items, ...made.headings] };
  }

  /** What to show next to one item: similar ones, and its fellows in every way people look. */
  async beside(itemId, options) {
    const { limit = 5 } = chosen(options, ["limit"]);
    return this.#asked("beside", itemId, checkedCount(limit, "limit"));
  }

  /** The things closest to these words, in meaning and in wording. */
  async search(text, options) {
    const { limit = 20, typing = false, likes } = chosen(options, ["limit", "typing", "likes"]);
    const half = checkedSwitch(typing, "typing");
    return this.#liked("search", likes, null, typed(text), half, checkedCount(limit, "limit"));
  }

  /** The titles above an item. */
  path(itemId) {
    return this._core.ask("ask.path", this._number, itemId);
  }

  async #asked(name, ...given) {
    return this._host.run(this._core.ask(`ask.${name}`, this._number, ...given));
  }

  /** The answer to a question that a recommender may have a say in. */
  async #liked(name, likes, seconds, ...given) {
    const asks = typeof likes === "function";
    const said = asks || (likes === undefined || likes === null ? false : scored(likes));
    const job = this._core.ask(`ask.${name}`, this._number, ...given, said);
    return this._host.run(job, { likes, seconds });
  }
}

/** A menu to search and open. Its categories stay as they are. */
export class SearchMenu extends Readable {
  /** The last change, which the next one waits for, so that both are kept. */
  #changing = Promise.resolve();

  constructor(ours, number, host, core) {
    if (ours !== OURS) throw new TypeError("Use fit or load to make a menu.");
    super();
    this._core = core;
    this._number = core.held(this, number);
    this._host = host;
  }

  get items() {
    return this._core.ask("ask.items", this._number);
  }

  /** The latest recorded visits, as many as the menu remembers. */
  get visits() {
    return this._core.ask("menu.visits", this._number);
  }

  /** How this menu ranks things, opens and learns. Change it with `tune`. */
  get tuning() {
    return this._core.ask("menu.tuning", this._number);
  }

  /** The menu as one person may see it, with everything in it that only reads. */
  seenBy(canSee) {
    return new View(OURS, this, checkedSight(canSee));
  }

  /** Rank, open and learn by these settings from now on. Those left out stay as they are. */
  async tune(settings) {
    checkedNumbers(settings, "the tuning");
    await this._change(() => this._core.ask("menu.tune", this._number, settings));
  }

  /** Remember one person's path. It counts from the next search on. */
  record(visited) {
    const { chosen: opened, found, context } = chosen(visited, ["chosen", "found", "context"]);
    const visit = { chosen: idList(opened ?? []).map(whole), found: typed(found), context: typed(context) };
    this._core.ask("menu.record", this._number, { ...visit, found: visit.found || null, context: visit.context || null });
  }

  /** Frees its memory now, or with the last of its views. Without this, that happens some time later. */
  close() {
    this._core.letGo(this, this._number);
  }

  _change(work) {
    const done = this.#changing.then(work);
    this.#changing = done.catch(() => undefined);
    return done;
  }
}

/** A menu as one person sees it. It follows the menu when that changes. */
class View extends Readable {
  #menu;
  #sees;
  #made;

  constructor(ours, menu, sees) {
    if (ours !== OURS) throw new TypeError("Use menu.seenBy to make a view.");
    super();
    this.#menu = menu;
    this.#sees = sees;
    this._core = menu._core;
    this._host = menu._host;
    Object.defineProperty(this, "_number", { get: () => this.#now() });
    this.#now(); // So that what is wrong with canSee is said at once.
  }

  #now() {
    if (this.#made === undefined || !this._core.ask("menu.isFresh", this.#made)) {
      const seen = this._core.ask("menu.itemIds", this.#menu._number).filter((id) => this.#sees(id));
      const made = this._core.ask("menu.seenBy", this.#menu._number, seen);
      if (this.#made !== undefined) this._core.letGo(this, this.#made);
      this.#made = this._core.held(this, made);
    }
    return this.#made;
  }

  /** Frees its memory now. Without this, that happens some time after the last use. */
  close() {
    this._core.letGo(this, this.#made);
  }
}

/** Opens a saved menu as one of this kind, with what the app brings along. */
export async function opened(core, Kind, text, options) {
  if (typeof text !== "string") throw new TypeError("Pass the text of a saved menu.");
  const settings = checkedNumbers(options.tuning, "the tuning");
  const typeField = checkedField(options.typeField);
  await core.ready();
  const [saved, name] = core.ask("menu.read", text, "This file");
  try {
    const [host, tools] = brought(core, options, options.embedder ?? embedderNamed(name));
    return new Kind(OURS, core.ask("menu.open", saved, ...tools, settings, typeField), host, core);
  } finally {
    core.ask("drop", saved);
  }
}

/** What answers for the app, and what the core needs to know about that. */
export function brought(core, { llm, planner, search, language, warn }, embedder) {
  const own = typeof language?.words === "function" ? language.words : undefined;
  const spoken = language ? { ...language, ...(own && { words: "own" }) } : null;
  const host = new Host(core, { embedder, llm, planner, search, words: own, warn });
  return [host, [numberOf(core, embedder), spoken, Boolean(llm), Boolean(search)]];
}
