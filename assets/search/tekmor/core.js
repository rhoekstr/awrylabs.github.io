/** The compiled core, and the way to put questions to it. `crates/js` is the other side. */

import { chosen } from "./checks.js";
import { TekmorError, errorOf } from "./errors.js";

const written = new TextEncoder();
const read = new TextDecoder();
const NOTHING = new Uint8Array();

/** One version of the compiled core. There are two: one does everything, and one only searches. */
export class Core {
  /** The numbers it gave to the embedders it knows. */
  embedders = new WeakMap();
  #inside;
  #loading;
  #exports;
  #forgotten;

  /** `inside` imports the script that this version is packed in. */
  constructor(inside) {
    this.#inside = inside;
    if (typeof FinalizationRegistry === "undefined") return;
    this.#forgotten = new FinalizationRegistry((number) => {
      try {
        this.ask("drop", number);
      } catch {
        // The core has stopped. The next call says so, and nobody could catch it here.
      }
    });
  }

  /** Loads it, once. Everything that needs it does so by itself. */
  ready(options) {
    const { wasm } = chosen(options, ["wasm"]);
    this.#loading ??= this.#load(wasm).catch((error) => {
      this.#loading = undefined; // So that it can be tried again.
      throw error;
    });
    return this.#loading;
  }

  async #load(given) {
    let source = (await given) ?? unpacked((await this.#inside()).default);
    if (typeof source === "string" || source instanceof URL) source = await fetch(source);
    if (typeof Response !== "undefined" && source instanceof Response) {
      if (!source.ok) throw new Error(`The core could not be loaded: ${source.status} from ${source.url}`);
      source = await source.arrayBuffer();
    }
    const made = await WebAssembly.instantiate(source, {});
    this.#exports = (made.instance ?? made).exports;
  }

  /** The answer to one question. It must be loaded. */
  ask(name, ...given) {
    return this.askWith(NOTHING, name, ...given);
  }

  /** The same, with bytes that are too many for JSON. */
  askWith(extra, name, ...given) {
    const question = written.encode(whole(JSON.stringify([name, ...given])));
    try {
      return this.#answered(question, extra);
    } catch (error) {
      if (!(error instanceof WebAssembly.RuntimeError)) throw error;
      throw new TekmorError(
        "Tekmor's core has stopped, most likely for want of memory. Start the page or the program again.",
        { cause: error },
      );
    }
  }

  #answered(question, extra) {
    const core = this.#exports;
    const [asked, more] = [this.#put(question), this.#put(extra)];
    const at = core.call(asked, question.length, more, extra.length) >>> 0;
    core.clear(asked, question.length);
    core.clear(more, extra.length);
    const size = new DataView(core.memory.buffer).getUint32(at, true);
    const answer = read.decode(new Uint8Array(core.memory.buffer, at + 4, size));
    core.clear(at, size + 4);
    const { made, error } = JSON.parse(answer);
    if (error) throw errorOf(error);
    return made;
  }

  #put(bytes) {
    const at = this.#exports.room(bytes.length) >>> 0;
    new Uint8Array(this.#exports.memory.buffer).set(bytes, at);
    return at;
  }

  /** Lets go of what has this number when nothing uses `owner` any more. */
  held(owner, number) {
    this.#forgotten?.register(owner, number, owner);
    return number;
  }

  /** Lets go of it now. */
  letGo(owner, number) {
    this.#forgotten?.unregister(owner);
    this.ask("drop", number);
  }
}

/** The core out of a script. It is packed there, because text would take a third more to download. */
function unpacked(inside) {
  if (typeof DecompressionStream === "undefined") {
    throw new TekmorError('This browser cannot unpack the core. Pass the file to "ready" as `wasm`.');
  }
  const bytes = Uint8Array.from(atob(inside), (letter) => letter.charCodeAt(0));
  return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")));
}

const HALF = /\\ud[89a-f]/;
const ESCAPED = /\\(?:(ud[89a-f][0-9a-f]{2})|[^])/g;

/** This JSON without half characters, as of a cut emoji, which the core cannot read. */
function whole(json) {
  return HALF.test(json) ? json.replace(ESCAPED, (found, half) => (half ? "" : found)) : json;
}
