// How easily the roads in each US county get cut off, by Gravel.
import { dashboard } from "./scrutable/index.js";
import "./scrutable/map.js";
import { counties, risks } from "./gravel-counties.js";

export const show = (element, { level, mode }) => dashboard(element, {
  level,
  look: { mode, accent: "#b3261e" },
  title: "How easily each county's roads get cut off",
  table: {
    source: "Gravel, with roads from OpenStreetMap", asOf: "2026-12-24",
    columns: {
      county: { type: "category", label: "County" },
      risk: { type: "number", label: "Isolation risk", format: ".3f" },
    },
    data: counties.places.map(({ name }, i) => ({ county: name, risk: risks[i] })),
  },
  views: [{ kind: "map", title: "Isolation risk in every county", value: "risk", by: "county", places: counties, scale: { from: 0, to: 0.75 }, width: "full", height: "tall" }],
});
