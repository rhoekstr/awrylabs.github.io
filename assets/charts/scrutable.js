// A made-up tool library: what people borrow, where, and how much of it comes back on time.
import { dashboard } from "./scrutable/index.js";
import "./scrutable/gauge.js";

// Loans in a usual month, how much more people borrow in summer, how much it grows in a year, and the share back on time.
const kinds = { "Power tools": [210, 0.15, 0.05, 0.93], "Garden tools": [150, 0.8, 0.1, 0.96], "Camping gear": [90, 1.3, 0.35, 0.84], "Kitchen gear": [120, -0.25, 0.02, 0.97] };
const branches = { "Main Street": [1, 0.01], "Riverside": [0.7, -0.05], "Hilltop": [0.45, 0.02] };
const rows = [];
for (let month = 0; month < 24; month++) for (const [kind, [usual, summer, growth, back]] of Object.entries(kinds)) for (const [branch, [size, care]] of Object.entries(branches)) {
  const season = 1 + summer * Math.max(0, Math.sin((month % 12 - 2) / 8 * Math.PI)), wobble = 1 + 0.08 * Math.sin(month * 7 + usual + size * 40);
  const loans = Math.round(usual * size * season * wobble * (1 + growth * month / 12));
  rows.push({ month: `${2025 + Math.floor(month / 12)}-${String(month % 12 + 1).padStart(2, "0")}`, kind, branch, loans, back: Math.round(loans * Math.min(0.99, back + care)) });
}

export const show = (element, { level, mode }) => dashboard(element, {
  level,
  look: { mode },
  title: "What people borrow from the tool library",
  table: {
    source: "Made-up library data", asOf: "2026-12-31", date: "month",
    columns: {
      month: { type: "date", label: "Month" },
      kind: { type: "category", label: "Kind" },
      branch: { type: "category", label: "Branch" },
      loans: { type: "number", label: "Loans", format: ",.0f", overTime: "sum" },
      back: { type: "number", label: "Back on time", format: ",.0f", overTime: "sum" },
    },
    rates: { punctual: { label: "Back on time", format: ".0%", divide: ["back", "loans"] } },
    data: rows,
  },
  views: [
    { kind: "trend", title: "Loans each month", value: "loans", by: "kind", width: "full" },
    { kind: "bars", title: "Loans at each branch", value: "loans", by: "branch", width: "half" },
    { kind: "gauge", title: "Back on time", value: "punctual", target: { min: 0.9 }, width: "half" },
  ],
});
