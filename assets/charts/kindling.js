// How good each way of recommending gets as it sees more of a grocery store's history, from Kindling's benchmark.
import { dashboard } from "./scrutable/index.js";
import "./scrutable/curve.js";

const history = [0.01, 0.02, 0.04, 0.08, 0.15, 0.3, 0.5, 0.75, 1];
const scores = {
  "Kindling": [0.157, 0.1787, 0.1729, 0.3197, 0.3733, 0.4262, 0.4501, 0.4669, 0.478],
  "Popularity": [0.2268, 0.2108, 0.1787, 0.1396, 0.1102, 0.0734, 0.0546, 0.0439, 0.0359],
  "Implicit ALS": [0.0703, 0.0801, 0.0909, 0.0953, 0.0979, 0.0914, 0.0731, 0.0609, 0.052],
  "Item-kNN": [0.0026, 0.0051, 0.0464, 0.1269, 0.1261, 0.0923, 0.071, 0.0552, 0.0458],
  "Cooccurrence": [0.0657, 0.0976, 0.126, 0.1285, 0.1077, 0.0729, 0.0594, 0.0438, 0.0345],
};

export const show = (element, { level, mode }) => dashboard(element, {
  level,
  look: { mode, colors: { method: { Kindling: "#e8590c", Popularity: "#777777" } } },
  title: "Accuracy as the history fills in",
  table: {
    source: "Kindling's benchmark", asOf: "2026-06-27",
    columns: {
      method: { type: "category", label: "Method" },
      history: { type: "number", label: "Share of purchase history", format: ".0%", across: "none" },
      score: { type: "number", label: "NDCG@10", format: ".2f", across: "none" },
    },
    data: Object.entries(scores).flatMap(([method, all]) => all.map((score, i) => ({ method, history: history[i], score }))),
  },
  views: [{ kind: "curve", title: "NDCG@10, on Dunnhumby grocery data", value: "score", along: "history", by: "method", alongScale: { log: true }, width: "full" }],
});
