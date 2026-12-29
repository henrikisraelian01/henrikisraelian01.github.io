import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ruleset } from '../../src/engine/ruleset.js';
import { parseService, formatService, serviceTier } from '../../src/engine/service-time.js';
import { parseSigning, ageAtSigning, rule5FirstEligibleDraft, parseFgRule5, rule5Status } from '../../src/engine/rule-five.js';

const rs = ruleset();

// ---- service time ----
for (const [s, days] of [['0.000', 0], ['1.000', 172], ['3.102', 618], ['11.113', 2005], ['6', 1032]]) {
  test(`parseService ${s} = ${days} days`, () => assert.equal(parseService(s), days));
}
test('parseService rejects 172 or more days in the year part', () => assert.throws(() => parseService('2.172')));
test('parseService rejects text', () => assert.throws(() => parseService('two years')));
test('parseService treats blank as unknown', () => assert.equal(parseService(''), null));
test('formatService round-trips', () => { for (const s of ['0.001', '4.171', '10.000', '15.059']) assert.equal(formatService(parseService(s)), s); });

const tierCases = [
  ['0.139', {}, 'PRE'], ['1.044', {}, 'PRE'], ['2.098', { superTwoClass: false }, 'PRE'],
  ['2.140', { superTwoClass: true }, 'S2'], ['2.140', { cutoff: '2.133', priorSeasonDays: 120 }, 'S2'],
  ['2.140', { cutoff: '2.133', priorSeasonDays: 50 }, 'PRE'], ['2.100', { cutoff: '2.133', priorSeasonDays: 172 }, 'PRE'],
  ['2.140', { cutoff: '2.133' }, 'S2?'], ['3.000', {}, 'ARB1'], ['3.164', {}, 'ARB1'], ['4.000', {}, 'ARB2'],
  ['5.139', {}, 'ARB3'], ['6.000', {}, 'FA'], ['15.059', {}, 'FA'],
];
for (const [s, opts, code] of tierCases) {
  test(`service tier ${s} ${JSON.stringify(opts)} -> ${code}`, () => assert.equal(serviceTier(rs, parseService(s), opts).code, code));
}

// ---- Rule 5 ----
test('parseSigning reads a month and year', () => assert.deepEqual(parseSigning('JUL 2015'), { year: 2015, month: 7, exact: 'month' }));
test('parseSigning reads a draft year as July from 2021 on', () => assert.equal(parseSigning('2024').month, 7));
test('parseSigning reads a 2020 draft as June', () => assert.equal(parseSigning('2020').month, 6));
test('parseFgRule5 reads R5 and Dec labels', () => {
  assert.deepEqual(parseFgRule5('R5'), { draft: 'now' });
  assert.deepEqual(parseFgRule5("Dec'29"), { draft: 2029 });
  assert.equal(parseFgRule5('2'), null);
});

const r5Cases = [
  // [label, signed, age on 2026-12-28, expected first eligible draft]
  ['college draftee 2026', '2026', 21.6, 2029],
  ['college draftee 2022', '2022', 25.4, 2025],
  ['high school draftee 2025 at 18', '2025', 19.4, 2029],
  ['international signee Jan 2024 at 16', 'JAN 2024', 20.1, 2028],
  ['international signee Jan 2026', 'JAN 2026', 18.1, 2030],
  ['non-drafted free agent July 2026 at 22', 'JUL 2026', 22.9, 2029],
  ['December signee counts from the next draft', 'DEC 2026', 25.1, 2030],
];
for (const [label, signed, age, draft] of r5Cases) {
  test(`Rule 5 year: ${label} -> Dec ${draft}`, () => {
    const s = parseSigning(signed);
    assert.equal(rule5FirstEligibleDraft(rs, s, ageAtSigning({ age }, s)).draft, draft);
  });
}
test('a birth date beats the decimal age (age on June 5 before a July signing)', () => {
  const s = parseSigning('JUL 2018');
  const a = ageAtSigning({ dob: '11/19/2001' }, s);
  assert.ok(a > 16.4 && a < 16.6);
});
test('an April signing measures age on the previous June 5', () => {
  // Irving Cota, signed April 2023, 22.9 on Dec. 28, 2026: 18 on June 5, 2022, so five seasons
  const s = parseSigning('APR 2023');
  const a = ageAtSigning({ age: 22.9 }, s);
  assert.ok(a < 19); assert.equal(rule5FirstEligibleDraft(rs, s, a).draft, 2027);
});
test('an October signing counts from the next year\'s draft', () => {
  // Justin Ramirez, signed October 2022 at 17: first counted draft is 2023, eligible Dec. 2027
  const s = parseSigning('OCT 2022');
  assert.equal(rule5FirstEligibleDraft(rs, s, ageAtSigning({ age: 21.9 }, s)).draft, 2027);
});
test('a September signing still counts that year\'s draft', () => {
  const s = parseSigning('SEP 2022');
  assert.equal(rule5FirstEligibleDraft(rs, s, ageAtSigning({ age: 21.7 }, s)).draft, 2026);
});
test('signing age near 19 is marked borderline', () => {
  const s = parseSigning('2025');
  const r = rule5FirstEligibleDraft(rs, s, 18.95);
  assert.equal(r.borderline, true);
});
test('a 40-man player is never exposed', () => assert.equal(rule5Status(rs, { on40: true }).exposed, false));
test('R5 label means exposed in the 2026 draft', () => assert.equal(rule5Status(rs, { on40: false, fgRule5: 'R5', signed: '2022', age: 25.4 }).exposed, true));
test("Dec'27 label means not exposed yet", () => assert.equal(rule5Status(rs, { on40: false, fgRule5: "Dec'27", signed: '2024', age: 24.1 }).exposed, false));
test('engine and FanGraphs agree on a clean case', () => assert.equal(rule5Status(rs, { on40: false, fgRule5: "Dec'29", signed: '2026', age: 21.6 }).agrees, true));
test('engine flags a disagreement', () => assert.equal(rule5Status(rs, { on40: false, fgRule5: "Dec'28", signed: '2026', age: 21.6 }).agrees, false));
