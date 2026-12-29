// End-to-end checks on the Mets, read against public reporting.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { ruleset } from '../../src/engine/ruleset.js';
import { auditClub } from '../../src/engine/audit.js';
import { evaluateMove } from '../../src/engine/transactions.js';

const rs = ruleset();
const players = JSON.parse(fs.readFileSync(new URL('../../data/players.json', import.meta.url)));
const clubs = JSON.parse(fs.readFileSync(new URL('../../data/clubs.json', import.meta.url)));
const nym = clubs.find(c => c.code === 'NYM');
const mets = players.filter(p => p.club === 'NYM');
const byName = n => mets.find(p => p.name === n);
const audit = auditClub(rs, nym, mets, { phase: 'offseason', date: '2026-12-29' });
const finding = id => audit.findings.filter(f => f.rule === id);

test('the Mets 40-man is full at 40', () => assert.equal(audit.counts.forty, 40));
test('Jefferson Rojas is on the 40-man (added Nov. 2026)', () => assert.equal(byName('Jefferson Rojas').on40, true));
test('Hayden Senger is in the system but off the 40-man', () => { assert.equal(byName('Hayden Senger').on40, false); assert.equal(byName('Hayden Senger').status, 'MILB'); });
test('Austin Warren and Yunior Tur are in DFA limbo, off the 40-man', () => { assert.equal(byName('Austin Warren').status, 'DFA'); assert.equal(byName('Yunior Tur').status, 'DFA'); });
test('the lockout finding is first', () => assert.equal(audit.findings[0].rule, 'LCK-01'));
test('out-of-options players projected for Syracuse are flagged', () => {
  const ids = finding('OPT-06')[0].players;
  for (const n of ['Mark Vientos', 'Ronny Mauricio', 'Gus Varland']) assert.ok(ids.includes(byName(n).id), n);
});
test('Lindor has 10-and-5 rights', () => assert.ok(finding('VET-01')[0].players.includes(byName('Francisco Lindor').id)));
test('Kevin Parada is exposed to the Rule 5 draft', () => assert.ok(finding('R5-01')[0].players.includes(byName('Kevin Parada').id)));
test("Carson Wiggins (2026 first-rounder) is not exposed until Dec. 2029", () => assert.ok(!finding('R5-01')[0].players.includes(byName('Carson Wiggins').id)));
test('the Mets owe about $129M in 2027 tax with the lines held flat', () => assert.match(finding('CBT-01')[0].message, /\$129\.\dM tax/));
test('Christian Scott (2.098) is not a Super Two', () => assert.equal(byName('Christian Scott').superTwo, null));
test('arbitration-eligible Mets still unsigned include Alvarez and Vientos', () => {
  const ids = finding('SVC-02')[0].players;
  assert.ok(ids.includes(byName('Francisco Alvarez').id) && ids.includes(byName('Mark Vientos').id));
});
test('optioning Vientos today is blocked twice: the lockout and no options', () => {
  const out = evaluateMove(rs, mets.map(p => p.name === 'Mark Vientos' ? { ...p, status: 'ACTIVE', level: 'MLB' } : p),
    { type: 'OPTION', playerId: byName('Mark Vientos').id }, { phase: 'offseason', date: '2026-12-29' });
  const failed = out.results.filter(r => r.status === 'fail').map(r => r.id);
  assert.deepEqual(failed.sort(), ['LCK-01', 'OPT-01']);
});
test('optioning Soto needs his consent (5+ years)', () => {
  const out = evaluateMove(rs, mets, { type: 'OPTION', playerId: byName('Juan Soto').id }, { phase: 'regular', date: '2027-05-01', lockout: false });
  assert.equal(out.results.find(r => r.id === 'OPT-03').status, 'fail');
});
test('protecting a minor leaguer means opening a 40-man spot first', () => {
  const out = evaluateMove(rs, mets, { type: 'ADD40', playerId: byName('Ryan Clifford').id }, { phase: 'offseason', date: '2027-03-01', lockout: false });
  assert.equal(out.results.find(r => r.id === 'ROS-03').status, 'fail');
});
