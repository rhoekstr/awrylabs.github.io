/**
 * Run a job of the core, and give it what only the app has: its models, its search and more.
 *
 * The core never calls anything itself. It says what it needs, and goes on when that is there.
 */

import { LONGEST, idList, packed, scored, whole } from "./checks.js";
import { ModelError, kindOf } from "./errors.js";

/** Questions at work at once for people who wait for a screen. Past that, the core goes without. */
const WAITING = 8;

/** What an app brought along for its menu. */
export class Host {
  #core;
  #free = WAITING;
  #line = [];

  constructor(core, { embedder, llm, planner, search, words, warn } = {}) {
    this.#core = core;
    Object.assign(this, { embedder, llm, planner, search, words });
    this.warn = warn ?? ((message, error) => console.warn(message, error));
  }

  /** The result of a job. `seconds` is how long a person can wait for the language model. */
  async run(job, { likes, seconds = null } = {}) {
    const waiting = new Set();
    const failed = new Map();
    let over = false;
    let broken;
    const answer = (kind, ticket, ...given) => over || this.#core.ask(`job.${kind}`, job, ticket, ...given);
    try {
      for (;;) {
        const step = this.#core.ask("job.step", job);
        if (!step.needs) return step.done;
        for (const [ticket, kind, ...need] of step.needs) {
          const work = this.#meet({ job, ticket, kind, need, likes, seconds, failed, answer, isOver: () => over });
          const done = work
            .catch((error) => (broken ??= { error }))
            .finally(() => waiting.delete(done));
          waiting.add(done);
        }
        if (!waiting.size) throw new Error("A job needs nothing and is not done.");
        await Promise.race(waiting);
        if (broken) throw broken.error;
      }
    } catch (error) {
      // The app's own error says more, such as what caused it.
      throw (error instanceof ModelError && failed.get(error.message)) || error;
    } finally {
      over = true;
      this.#core.ask("drop", job);
    }
  }

  async #meet({ job, ticket, kind, need, likes, seconds, failed, answer, isOver }) {
    if (kind === "reply" || kind === "plan") {
      try {
        const model = (kind === "plan" && this.planner) || this.llm;
        answer("text", ticket, await completed(model, need));
      } catch (error) {
        if (!(error instanceof ModelError)) throw error;
        failed.set(error.message, error);
        answer("fail", ticket, kindOf(error), error.message);
      }
    } else if (kind === "vectors") {
      const [width, numbers] = packed(await this.embedder.vectors(need[0]), need[0].length);
      if (!isOver()) this.#core.askWith(numbers, "job.vectors", job, ticket, width);
    } else if (kind === "words") {
      answer("words", ticket, need[0].map((text) => Array.from(this.words(text))));
    } else if (kind === "quick") {
      await this.#meetQuickly(ticket, need, seconds, answer);
    } else {
      // The menu works without an app's search and recommender, so a failure is only reported.
      try {
        if (kind === "search") answer("ids", ticket, idList(await this.search(...need)));
        else answer("scores", ticket, scored(await likes(await this.#spot(job, need))));
      } catch (error) {
        const whose = kind === "search" ? "own search" : "recommender";
        this.warn(`The app's ${whose} failed, so the menu goes without.`, error);
        answer("fail", ticket, "TekmorError", String(error));
      }
    }
  }

  async #spot(job, [texts, path, items]) {
    const opened = path.length ? await this.run(this.#core.ask("job.trail", job, path.at(-1))) : [];
    return { texts, path: opened, items };
  }

  /** Ask the model for someone who waits. When it fails or is late, the menu goes without. */
  async #meetQuickly(ticket, need, seconds, answer) {
    let problem = "Too many questions are on their way.";
    if (this.#free > 0 || seconds === null) {
      if (this.#free > 0) this.#free -= 1;
      else await new Promise((turn) => this.#line.push(turn));
      let timer;
      try {
        const reply = completed(this.llm, need).finally(() => this.#next());
        const late = new Promise((_, fail) => {
          if (seconds === null) return;
          const wait = Math.min(seconds * 1000, LONGEST);
          timer = setTimeout(() => fail(new ModelError("The model took too long.")), wait);
        });
        answer("text", ticket, await Promise.race([reply, late]));
        return;
      } catch (error) {
        this.warn("The model could not read a context.", error);
        problem = String(error?.message ?? error);
      } finally {
        clearTimeout(timer);
      }
    }
    answer("fail", ticket, "ModelError", problem);
  }

  #next() {
    const turn = this.#line.shift();
    if (turn) turn();
    else this.#free += 1;
  }
}

async function completed(model, [system, prompt, shape]) {
  const reply = await model.complete(system, prompt, shape);
  if (typeof reply !== "string") throw new TypeError("A language model must reply with text.");
  return whole(reply);
}
