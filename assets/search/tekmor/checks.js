/** Make what comes from outside safe to use, and say what is wrong with what is not. */

import { CatalogError, TekmorError } from "./errors.js";

/** The longest a timer can run, in milliseconds. */
export const LONGEST = 2 ** 31 - 1;
/** The highest count that the core can read, which is more than anything holds. */
const MOST = 2 ** 32 - 1;
const HALVES = /\p{Surrogate}/gu;
const ITEM = ["id", "text", "name", "fields", "variantOf"];

/** The text without half characters, which a program leaves that cuts an emoji in two. */
export function whole(text) {
  return text.replace(HALVES, "");
}

/** What someone typed, or nothing for null, as an empty profile field often is. */
export function typed(text) {
  if (text === null || text === undefined) return "";
  if (typeof text !== "string") throw new TypeError(`This must be text, not ${shown(text)}.`);
  return whole(text);
}

function shown(value) {
  return String(JSON.stringify(value) ?? typeof value).slice(0, 60);
}

/** The options of a call. One with a wrong name would do nothing, and nobody would notice. */
export function chosen(options, names) {
  if (options === null || options === undefined) return {};
  if (typeof options !== "object") throw new TypeError(`Options must be an object, not ${shown(options)}.`);
  const strange = Object.keys(options).find((name) => !names.includes(name));
  if (strange !== undefined) {
    throw new TypeError(`There is no option "${strange}" here. There is ${names.join(", ")}.`);
  }
  return options;
}

function refusePromise(value, what) {
  if (typeof value?.then === "function") throw new TypeError(`${what} is a promise. Await it first.`);
}

/** The name and words of every layer of a context that says something. */
export function layersOf(context) {
  refusePromise(context, "The context");
  const layers = context !== null && typeof context === "object" ? context : { context };
  return (layers instanceof Map ? [...layers] : Object.entries(layers))
    .map(([name, words]) => [name, typed(words)])
    .filter(([, words]) => words.trim());
}

export function checkedItems(items) {
  if (typeof items?.[Symbol.iterator] !== "function" || typeof items === "string") {
    throw new TypeError("The items must come as a list.");
  }
  return Array.from(items, checkedItem);
}

function checkedItem(item, number) {
  const problem = (text) => new CatalogError(`Item ${number}${text}`);
  if (item === null || typeof item !== "object") {
    throw problem(" must be an object with an id and a text.");
  }
  const { id, text, name = "", fields = {}, variantOf } = item;
  const strange = Object.keys(item).find((key) => !ITEM.includes(key));
  if (strange !== undefined) {
    throw problem(
      ` has "${strange}", which is not part of an item. Keep it in your own data and look it up by the ` +
        `item's id. Or put it in "fields", as text, if people would look for things by it. ` +
        `An item may have ${ITEM.join(", ")}.`,
    );
  }
  for (const [key, value] of Object.entries({ id, text })) {
    if (value === undefined) throw problem(` has no ${key}. Every item needs an id and a text.`);
  }
  for (const [key, value] of Object.entries({ id, text, name })) {
    if (typeof value !== "string") throw problem(`: ${key} must be text, not ${shown(value)}.`);
  }
  if (variantOf !== undefined && variantOf !== null && typeof variantOf !== "string") {
    throw problem(": variantOf must be the ID of an item.");
  }
  if (fields === null || typeof fields !== "object" || Array.isArray(fields)) {
    throw problem(": fields must be names with values.");
  }
  for (const [key, value] of Object.entries(fields)) {
    if (typeof value !== "string") throw problem(`: the field "${key}" must be text, not ${shown(value)}.`);
  }
  const texts = [id, text, name, variantOf ?? "", ...Object.entries(fields).flat()];
  if (texts.some((one) => whole(one) !== one)) {
    throw problem(" has half a character in it, such as a cut emoji.");
  }
  return { id, text, name, fields, variantOf: variantOf ?? null };
}

/** These IDs, or an error for anything else. Every letter of a single text would pass for one. */
export function idList(ids) {
  if (typeof ids === "string" || typeof ids?.[Symbol.iterator] !== "function") {
    throw new TypeError("Item IDs must come as a list, not as one text.");
  }
  const found = Array.from(ids);
  const at = found.findIndex((id) => typeof id !== "string");
  if (at >= 0) throw new TypeError(`Item IDs must be text, not ${shown(found[at])}.`);
  return found;
}

/** A score for each item: from scores by ID, from a Map of them, or from IDs, best first. */
export function scored(likes) {
  if (likes === null || likes === undefined) return [];
  if (typeof likes !== "object") {
    throw new TypeError("likes must be a score for each item ID, or item IDs, best first.");
  }
  refusePromise(likes, "likes");
  const isList = !(likes instanceof Map) && typeof likes[Symbol.iterator] === "function";
  if (isList) return [...new Set(idList(likes))].map((id, place) => [id, -place]);
  const rows = likes instanceof Map ? [...likes] : Object.entries(likes);
  for (const [id, score] of rows) {
    if (typeof id !== "string") throw new TypeError(`likes must name items by their ID, not ${shown(id)}.`);
    if (typeof score !== "number" || Number.isNaN(score)) {
      throw new TypeError(`The score of item ${shown(id)} must be a number.`);
    }
  }
  // JSON has no word for infinity. An item without a score is ruled out as well.
  return rows
    .filter(([, score]) => score !== -Infinity)
    .map(([id, score]) => [id, Math.min(score, Number.MAX_VALUE)]);
}

export function checkedCount(count, name, least = 0) {
  if (!Number.isInteger(count) || count < least) {
    throw new RangeError(`${name} must be a whole number of ${least} or more.`);
  }
  return Math.min(count, MOST);
}

/** The name of a field, or nothing. */
export function checkedField(name, setting = "typeField") {
  if (name === undefined || name === null) return null;
  if (typeof name !== "string") throw new TypeError(`${setting} must be the name of a field, not ${shown(name)}.`);
  return name;
}

/** Yes or no. Anything else is a mistake, such as a whole set of options. */
export function checkedSwitch(value, name) {
  if (typeof value !== "boolean") throw new TypeError(`${name} must be true or false, not ${shown(value)}.`);
  return value;
}

/** A layout with every count checked, and apart from it, from how many things on a screen has groups. */
export function checkedLayout(layout) {
  const { groupFrom, ...lines } = checkedNumbers(layout, "a layout") ?? {};
  for (const [name, least] of Object.entries({ results: 0, fewest: 0, more: 0, menus: 0, above: 1 })) {
    if (lines[name] !== undefined && lines[name] !== null) {
      lines[name] = checkedCount(lines[name], `In a layout, ${name}`, least);
    }
  }
  const unset = groupFrom === undefined || groupFrom === null;
  return [lines, unset ? Infinity : checkedCount(groupFrom, "In a layout, groupFrom", 1)];
}

/** Settings by name. JSON would turn a number that is none into nothing, and nobody would notice. */
export function checkedNumbers(settings, what) {
  for (const [name, value] of Object.entries(settings ?? {})) {
    if (value !== undefined && !Number.isFinite(value)) {
      throw new TypeError(`In ${what}, ${name} must be a number.`);
    }
  }
  return settings ?? null;
}

/** One question for each item. Anything but a clear yes or no is an error, never a yes. */
export function checkedSight(canSee) {
  if (typeof canSee === "function") {
    return (id) => {
      const answer = canSee(id);
      if (typeof answer !== "boolean") {
        throw new TypeError(`canSee must answer true or false, not ${shown(answer)}.`);
      }
      return answer;
    };
  }
  const seen = new Set(idList(canSee));
  return (id) => seen.has(id);
}

/** The width of these rows, and all of their numbers in one piece. */
export function packed(rows, count) {
  const width = rows?.[0]?.length;
  const fits = rows?.length === count && width > 0 && Array.from(rows).every((row) => row?.length === width);
  if (!fits) {
    throw new TekmorError(
      `The embedder must return one row of numbers for each of the ${count} texts, all equally long.`,
    );
  }
  const numbers = new Float32Array(count * width);
  Array.from(rows).forEach((row, n) => numbers.set(row, n * width));
  return [width, new Uint8Array(numbers.buffer)];
}
