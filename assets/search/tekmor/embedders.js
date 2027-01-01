/** The models that turn text into vectors. Anything with a name and `vectors(texts)` works. */

import { chosen } from "./checks.js";
import { SavedMenuError, TekmorError } from "./errors.js";

const SMALL = "potion-base-8M";
const WORDS = "words";
const SOURCE =
  "https://huggingface.co/minishlab/potion-base-8M/resolve/bf8b056651a2c21b8d2565580b8569da283cab23/";
/** How long a file may take, in milliseconds. A slow phone needs minutes for the larger one. */
const PATIENCE = 600_000;
/** The files of the small model, and what they must add up to. */
const FILES = {
  "tokenizer.json": "e67e803f624fb4d67dea1c730d06e1067e1b14d830e2c2202569e3ef0f70bb50",
  "model.safetensors": "f65d0f325faadc1e121c319e2faa41170d3fa07d8c89abd48ca5358d9a223de2",
};

/** An embedder in Tekmor's core. */
class BuiltIn {
  #make;

  constructor(name, make) {
    this.name = name;
    this.#make = make;
  }

  static in(core, embedder) {
    return embedder.#make(core);
  }
}

/** The number of what this core holds of an embedder, with the vectors it remembers. */
export function numberOf(core, embedder) {
  const isOurs = embedder instanceof BuiltIn;
  if (!isOurs && (typeof embedder?.name !== "string" || typeof embedder.vectors !== "function")) {
    throw new TypeError("An embedder needs a name and a function called vectors.");
  }
  const known = core.embedders;
  if (!known.has(embedder)) {
    const number = isOurs ? BuiltIn.in(core, embedder) : core.ask("embedder", embedder.name)[0];
    known.set(embedder, core.held(embedder, number));
  }
  return known.get(embedder);
}

let words;

/** Goes by shared words alone. Needs no model, and nothing is downloaded. */
export function wordsEmbedder() {
  words ??= new BuiltIn(WORDS, (core) => core.ask("embedder.words")[0]);
  return words;
}

/**
 * Small and fast, and knows what words mean. Its two files are 30 MB, and are kept after the first
 * time. `source` is where they are, for an app that serves them itself.
 */
export async function smallEmbedderIn(core, options) {
  const { source = SOURCE } = chosen(options, ["source"]);
  await core.ready();
  const folder = String(source).endsWith("/") ? source : `${source}/`;
  const [tokenizer, weights] = await Promise.all(
    Object.entries(FILES).map(([name, sum]) => file(`${folder}${name}`, name, sum)),
  );
  const both = new Uint8Array(tokenizer.length + weights.length);
  both.set(tokenizer);
  both.set(weights, tokenizer.length);
  const [number] = core.askWith(both, "embedder.small", tokenizer.length);
  return new BuiltIn(SMALL, (asking) => {
    if (asking === core) return number;
    throw new TypeError("Import smallEmbedder from the same place as the function you pass it to.");
  });
}

/** The embedder a saved menu was made with, when it is one that needs nothing. */
export function embedderNamed(name) {
  if (name === WORDS) return wordsEmbedder();
  const hint = name === SMALL ? "await smallEmbedder()" : "that embedder";
  throw new SavedMenuError(
    `This menu was made with ${name}. Pass ${hint}, or wordsEmbedder() to go by words alone.`,
  );
}

/** A file of the model, from where it was kept or from its source. */
async function file(address, name, sum) {
  const store = await kept();
  const known = await store.get(address, name).catch(() => undefined);
  if (known && (await isRight(known, sum))) return known;
  const bytes = await downloaded(address);
  if (!(await isRight(bytes, sum))) throw new TekmorError(`${address} is not the file it should be.`);
  // A full disk or a private window is no reason to go without the model.
  await store.set(address, name, bytes).catch(() => undefined);
  return bytes;
}

async function downloaded(address) {
  let reply;
  try {
    reply = await fetch(address, { signal: AbortSignal.timeout(PATIENCE) });
    if (reply.ok) return new Uint8Array(await reply.arrayBuffer());
  } catch (error) {
    throw new TekmorError(`${address} could not be downloaded: ${error.message}`, { cause: error });
  }
  throw new TekmorError(`${address} could not be downloaded: ${reply.status}.`);
}

async function isRight(bytes, sum) {
  // Pages without https have no way to check. There the core still refuses what is no model.
  if (!globalThis.crypto?.subtle) return true;
  const made = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  return Array.from(made, (byte) => byte.toString(16).padStart(2, "0")).join("") === sum;
}

/** Where files are kept: on disk under Node, next to those of the Python package, or in the browser. */
async function kept() {
  // Asked for this way, no bundler looks for Node's own modules when it packs a page.
  const node = globalThis.process?.getBuiltinModule;
  if (node) {
    const [fs, path, os] = ["node:fs/promises", "node:path", "node:os"].map((name) => node(name));
    const base = process.env.XDG_CACHE_HOME || path.join(os.homedir(), ".cache");
    const folder = path.join(base, "tekmor", "models", SMALL);
    return {
      get: async (_, name) => new Uint8Array(await fs.readFile(path.join(folder, name))),
      set: async (_, name, bytes) => {
        await fs.mkdir(folder, { recursive: true });
        const draft = path.join(folder, `${name}.${process.pid}.part`);
        await fs.writeFile(draft, bytes);
        await fs.rename(draft, path.join(folder, name));
      },
    };
  }
  const cache = await browserCache().catch(() => undefined);
  if (!cache) return { get: async () => undefined, set: async () => undefined };
  return {
    get: async (address) => {
      const found = await cache.match(address);
      return found && new Uint8Array(await found.arrayBuffer());
    },
    set: (address, _, bytes) => cache.put(address, new Response(bytes)),
  };
}

/** Some frames may not even look at `caches`, which then throws. */
async function browserCache() {
  return globalThis.caches?.open("tekmor");
}
