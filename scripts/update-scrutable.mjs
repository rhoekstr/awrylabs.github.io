// Puts the parts of Scrutable that our charts use in assets/charts/scrutable.
//   node scripts/update-scrutable.mjs ../Scrutable/dist/npm           (make that folder with `npm run package` in Scrutable)
//   node scripts/update-scrutable.mjs ../Scrutable/dist/npm --check   (says whether ours are the same)
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const [from, check] = process.argv.slice(2), to = fileURLToPath(new URL("../assets/charts/scrutable/", import.meta.url));
if (!from || !existsSync(join(from, "index.js"))) throw new Error("Give the folder of Scrutable's package, such as ../Scrutable/dist/npm");

// index.js has the main charts. Add a kind here when a chart needs it, such as "sankey.js".
const files = new Set(["index.js", "map.js", "curve.js", "gauge.js", "LICENSE"]);
for (const file of files) for (const [, path] of readFileSync(join(from, file), "utf8").matchAll(/(?:from|import)\s*\(?"(\.[^"]+\.js)"/g)) files.add(normalize(join(dirname(file), path)));

const have = existsSync(to) ? readdirSync(to, { recursive: true }).filter(f => /\.js$|LICENSE/.test(f)) : [];
const different = [...files].filter(f => !have.includes(f) || !readFileSync(join(from, f)).equals(readFileSync(join(to, f)))), extra = have.filter(f => !files.has(f));
if (check) {
  console.log(different.length + extra.length ? `Behind: ${[...different, ...extra].join(", ")}` : "The same.");
  process.exit(different.length + extra.length ? 1 : 0);
}
rmSync(to, { recursive: true, force: true });
for (const file of files) { mkdirSync(dirname(join(to, file)), { recursive: true }); writeFileSync(join(to, file), readFileSync(join(from, file))); }
console.log(`${files.size} files, ${readFileSync(join(to, "index.js"), "utf8").match(/Scrutable [\d.]+\d/)[0]}`);
