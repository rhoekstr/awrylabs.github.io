// Makes assets/charts/gravel-counties.js: the shape of every US county, and how easily its roads get cut off.
//   node scripts/build-gravel-counties.mjs ../Scrutable ../Gravel cb_2013_us_county_5m.zip
// Gravel's results use the county codes of 2013, so the shapes are from that year too. They're public domain, from
// https://www2.census.gov/geo/tiger/GENZ2013/cb_2013_us_county_5m.zip
// Scrutable's own script for its county map makes the shapes small. This runs it with our file, in a folder of its own.
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [scrutable, gravel, zip] = process.argv.slice(2).map(p => resolve(p));
if (!zip) throw new Error("Give Scrutable's folder, Gravel's folder and the zip of county shapes");

const [head, ...lines] = readFileSync(join(gravel, "data/sample-results/county_isolation_fragility.csv"), "utf8").trim().split("\n").map(l => l.split(","));
// Two were renamed in 2015. The results shorten some words, and "CA" would read as California.
const RENAMED = { 46113: ["Oglala Lakota", "County"], "02270": ["Kusilvak", "Census Area"] };
const WORDS = { CA: "Census Area", "Cty&Bor": "City and Borough", Muny: "Municipality", Muno: "Municipio" };
const nameOf = (code, county, state) => {
  const full = RENAMED[code]?.join(" ") ?? county.trim().replace(/ (CA|Cty&Bor|Muny|Muno)$/, (_, word) => ` ${WORDS[word]}`);
  return full === state ? full : `${full}, ${state}`; // the District of Columbia is both
};
const at = name => head.indexOf(name), counties = lines.map(l => { const code = l[at("fips")].padStart(5, "0"); return { code, name: nameOf(code, l[at("county_name")], l[at("state_name")]), risk: Number(l[at("isolation_risk")]) }; });
if (counties.some(c => !(c.risk >= 0 && c.risk <= 1))) throw new Error("A county has no usable number");

const folder = mkdtempSync(join(tmpdir(), "counties-"));
mkdirSync(join(folder, "proof")); mkdirSync(join(folder, "src/places"), { recursive: true });
copyFileSync(zip, join(folder, "cb_2013_us_county_5m.zip"));
writeFileSync(join(folder, "names.json"), JSON.stringify(Object.fromEntries(counties.map(c => [c.code, c.name]))));
let maker = readFileSync(join(scrutable, "proof/make-places.mjs"), "utf8");
const swap = (was, now) => { const next = maker.replace(was, () => now); if (next === maker) throw new Error(`Scrutable's make-places.mjs changed: ${was} isn't in it`); maker = next; };
swap(`"../src/data/shapefile.ts"`, JSON.stringify(pathToFileURL(join(scrutable, "src/data/shapefile.ts")).href));
swap("const YEAR = 2025,", "const YEAR = 2013,");
swap(/const FILES = \[[\s\S]*?\n\];/, `import { readFileSync } from "node:fs";
const LABELS = ${JSON.stringify(Object.fromEntries(Object.entries(RENAMED).map(([code, [label]]) => [code, label])))};
const NAMES = JSON.parse(readFileSync(new URL("../names.json", import.meta.url), "utf8")), STATES_BY_NUMBER = { "02": "AK", 15: "HI", 72: "PR" };
const FILES = [{ zip: "county_5m", file: "us-counties", constant: "counties", what: "county", about: "", keep: 1 / 3000, most: 0.0004, round: 500,
  read: p => ({ name: NAMES[p.GEOID] ?? "", code: LABELS[p.GEOID] ?? p.NAME, also: [p.GEOID], state: STATES_BY_NUMBER[p.STATEFP] }) }];`);
swap("}).sort((a, b) => a.name.localeCompare", "}).filter(p => p.name).sort((a, b) => a.name.localeCompare");
writeFileSync(join(folder, "proof/make-places.mjs"), maker);
console.log(execFileSync("node", [join(folder, "proof/make-places.mjs"), folder], { encoding: "utf8" }).trim());

const { counties: shapes } = await import(pathToFileURL(join(folder, "src/places/us-counties.ts")).href), risk = new Map(counties.map(c => [c.name, c.risk.toFixed(3)]));
if (shapes.places.length !== counties.length) throw new Error(`${counties.length} counties in the results, and ${shapes.places.length} on the map`);
writeFileSync(new URL("../assets/charts/gravel-counties.js", import.meta.url), `// Made by scripts/build-gravel-counties.mjs. Shapes: US Census Bureau, 2013. Numbers: Gravel's county results, in the order of the places.
export const counties = ${JSON.stringify(shapes)};
export const risks = [${shapes.places.map(p => risk.get(p.name)).join()}];
`);
rmSync(folder, { recursive: true });
