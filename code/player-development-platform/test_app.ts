import assert from "node:assert/strict";
import {
  EMBEDDED_COHORT_60_CSV, parseCohortCsv, evaluateConversionBenchmarks, runRegressionSuite54,
  PLAYERS_2026, CLEAN_FAULTS, derivePlayerAnalytics, ARSENAL_RECONCILIATION,
} from "./src/PlayerDevelopmentPlatform_v3_3";
import { PROFILE_AUDIT } from "./src/profileAudit";

const cohort = parseCohortCsv(EMBEDDED_COHORT_60_CSV);
const benchmark = evaluateConversionBenchmarks(cohort);
const suite = runRegressionSuite54(cohort, benchmark);
assert.equal(suite.length, 54);
assert.deepEqual(suite.filter(t => !t.passed), []);
console.log("Player platform tests passed", suite.length);

// 3.3.1 profile audit and report flags.
const mix = (id: string) => PLAYERS_2026[id].arsenal.map(a => ({ pitchName: a.name, observedUsagePct: a.usage, proposedUsagePct: a.usage, observedRvPer100: a.rv100 }));
const run = (id: string, audit = PROFILE_AUDIT) => derivePlayerAnalytics({
  player: PLAYERS_2026[id], faults: CLEAN_FAULTS, proposedPitches: mix(id) as any, targetPitchesPerApp: PLAYERS_2026[id].pitchesPerApp ?? 85.4,
  eraMode: "SENSOR_2024_PLUS", exposureDecayLambda: 0.035, benchmark, profileAudit: audit,
});
let n = 0;
const check = (cond: boolean, msg: string) => { assert.ok(cond, msg); n++; };
for (const id of ["scott", "slaten"]) {
  const sum = PLAYERS_2026[id].arsenal.reduce((s, a) => s + a.usage, 0);
  check(Math.abs(sum - 100) < 0.05, `${id} stored usage sums to 100 (${sum})`);
  check(ARSENAL_RECONCILIATION[id].open === 0, `${id} has no open differences`);
  const a = PROFILE_AUDIT.players[id];
  for (const r of a.rows) {
    const p = PLAYERS_2026[id];
    const fieldTs = ({ usage: "usage", usage_vs_l: "usageVsL", usage_vs_r: "usageVsR", velo: "velo", ivb: "ivb", hb: "hb", rv100: "rv100", whiff: "whiffPct" } as Record<string, string>)[r.field] ?? r.field;
    const now = r.pitch ? (p.arsenal.find(x => x.name === r.pitch) as any)[fieldTs] : (p as any)[fieldTs];
    check(now === r.current, `${id} ${r.pitch ?? ""} ${r.field} in the source matches the audit (${now} vs ${r.current})`);
    if (r.corrected !== null) check(now === r.corrected, `${id} ${r.pitch ?? ""} ${r.field} carries its correction`);
  }
  const d = run(id);
  check(d.report.allowVerifiedDownload, `${id} reports export`);
  check(d.report.coachingMarkdown.includes("**Data checks:**") && d.report.executiveMarkdown.includes("**Data checks:**"), `${id} reports carry data checks`);
  check(!d.report.coachingMarkdown.includes("DATA DIFFERENCES OPEN"), `${id} reports show no open differences`);
}
// An open difference must surface at the top of both reports.
const injected = JSON.parse(JSON.stringify(PROFILE_AUDIT));
injected.players.scott.rows[0].open = true;
const dOpen = run("scott", injected);
check(dOpen.report.openDataDifferences.length === 1, "injected open difference is reported");
for (const md of [dOpen.report.coachingMarkdown, dOpen.report.executiveMarkdown]) {
  const lines = md.split("\n");
  check(lines.findIndex(l => l.startsWith("## DATA DIFFERENCES OPEN (1)")) === 2, "open differences come right after the title and scope note");
}
// Hitters are not covered by the audit and say so.
for (const id of ["delauter", "bazzana"]) {
  const d = run(id);
  check(d.report.dataNotes.some(x => x.includes("have not been checked against pitch-level data")), `${id} reports say they were not checked`);
}
console.log("Profile audit and report checks passed", n);
