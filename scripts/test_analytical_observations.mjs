/* Regression tests for analytical-report observation rules (v1.2.3).
   Run: node scripts/test_analytical_observations.mjs
   Extracts the helper block from index.html and exercises it against
   synthetic rows plus the published panel's coverage facts. */
import { readFileSync } from "node:fs";
import assert from "node:assert";

const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const start = html.indexOf("function getExactObservation");
const end = html.indexOf("function anaBench");
const aggStart = html.indexOf("function anaAgg");
const aggEnd = html.indexOf("function anaBarChart");
assert(start > 0 && end > start && aggStart > end && aggEnd > aggStart,
  "helper block not found in index.html");
const block = html.slice(start, end) + html.slice(aggStart, aggEnd);

/* Stubs mirroring index.html globals used by the helpers. */
const valid = (v) => v != null && String(v).trim() !== "" && Number.isFinite(Number(v));
const latest = (rows, k) => [...rows].reverse().find((r) => valid(r[k]));
const atYear = (rows, k, year) =>
  year ? [...rows].filter((r) => Number(r.year) <= year && valid(r[k])).at(-1) : latest(rows, k);

/* Synthetic districts: population to 2026, wage/unemployment to 2025. */
const mk = (pop26, wage25, unemp25, emp25) => [
  { year: 2024, population: pop26 - 20000, wage: wage25 * 0.9, unemployment: unemp25 + 0.5, employed: emp25 * 0.98 },
  { year: 2025, population: pop26 - 10000, wage: wage25, unemployment: unemp25, employed: emp25 },
  { year: 2026, population: pop26, wage: "", unemployment: "", employed: "" },
];
const groups = new Map([
  ["A", mk(300000, 6000000, 4.0, 120000)],
  ["B", mk(100000, 3000000, 8.0, 30000)],
]);

const api = new Function(
  "groups", "valid", "atYear",
  block + ";return {getExactObservation,getLatestAvailableObservation,getHistoricalSeries," +
    "getObservationCoverage,getCommonObservationYear,getComparableObservations,anaAgg,anaPopSum,ANA_AGG_RULES};"
)(groups, valid, atYear);

/* Exact year: no 2026 wage/unemployment observation exists. */
assert.equal(api.getExactObservation("A", "wage", 2026), null);
assert.equal(api.getExactObservation("A", "wage", 2025).v, 6000000);
/* Latest available is labelled with its actual year, never the request. */
const latestWage = api.getLatestAvailableObservation("A", "wage", 2026);
assert.equal(latestWage.year, 2025);
assert.equal(latestWage.exact, false);
/* Historical series stops at the last observed year. */
assert.deepEqual(api.getHistoricalSeries("A", "unemployment", 2026).map((p) => p.year), [2024, 2025]);
/* Coverage counts are exact-year. */
assert.deepEqual(api.getObservationCoverage(["A", "B"], "wage", 2026), { n: 0, total: 2, year: 2026, share: 0 });
assert.equal(api.getObservationCoverage(["A", "B"], "population", 2026).n, 2);
/* Common/comparable year falls back to the last observed year. */
assert.equal(api.getCommonObservationYear(["A", "B"], "wage", 2026), 2025);
assert.equal(api.getCommonObservationYear(["A", "B"], "population", null), 2026);
const cmp = api.getComparableObservations(["A", "B"], "wage", 2026);
assert.equal(cmp.year, 2025);
assert.equal(cmp.coverage.n, 2);

/* Historical (exactOnly) aggregate: no artificial 2026 point. */
assert.equal(api.anaAgg(["A", "B"], "wage", 2026, true), null);
assert.equal(api.anaAgg(["A", "B"], "unemployment", 2026, true), null);
/* Summary aggregate: latest available, labelled 2025, coverage shown. */
const wageAgg = api.anaAgg(["A", "B"], "wage", 2026);
assert.equal(wageAgg.year, 2025);
assert.equal(wageAgg.coverage, 2);
assert.equal(wageAgg.total, 2);
/* Phase 2 weights: wage by employed, unemployment by labour force. */
assert.equal(api.ANA_AGG_RULES.wage, "employed");
assert.equal(api.ANA_AGG_RULES.unemployment, "labour_force");
const expectedWage = (6000000 * 120000 + 3000000 * 30000) / 150000;
assert.ok(Math.abs(wageAgg.v - expectedWage) < 1e-6, "wage must be employment-weighted");
const lfA = 120000 / (1 - 4.0 / 100), lfB = 30000 / (1 - 8.0 / 100);
const expectedUnemp = (4.0 * lfA + 8.0 * lfB) / (lfA + lfB);
const unempAgg = api.anaAgg(["A", "B"], "unemployment", null);
assert.equal(unempAgg.year, 2025);
assert.ok(Math.abs(unempAgg.v - expectedUnemp) < 1e-9, "unemployment must be labour-force-weighted");
/* Population sum uses the exact/common year and reports coverage. */
const pop26 = api.anaPopSum(["A", "B"], 2026, true);
assert.deepEqual([pop26.v, pop26.year, pop26.n], [400000, 2026, 2]);
assert.equal(api.anaPopSum(["A", "B"], 2027).year, 2026);

console.log("analytical observation rules: all tests passed");
