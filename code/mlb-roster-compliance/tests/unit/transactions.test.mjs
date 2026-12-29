import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ruleset } from '../../src/engine/ruleset.js';
import { evaluateMove, advanceDays, eligiblePlayers } from '../../src/engine/transactions.js';
import { clubSeasons, countRoster, isPitcher } from '../../src/engine/roster.js';
import { RULES, AUDIT_RULES, card } from '../../src/engine/rules.js';

const rs = ruleset();
const IN_SEASON = '2027-05-15'; // modeled as played under a new agreement that keeps the same rules
const LOCKED = '2026-12-29';

let n = 0;
const P = (o) => ({ id: `p${++n}`, club: 'TST', name: o.name || `Player ${n}`, pos: 'SS', on40: true, status: 'ACTIVE', optionsLeft: 2, mls: '1.050', timesOptioned: 0, ...o });

function club({ active = 26, pitchers = 13, forty = 40 } = {}) {
  const list = [];
  for (let i = 0; i < active; i++) list.push(P({ pos: i < pitchers ? 'RP' : 'SS' }));
  for (let i = active; i < forty; i++) list.push(P({ status: 'OPTIONED', level: 'AAA', pos: i % 2 ? 'RP' : '2B' }));
  list.push(P({ on40: false, status: 'MILB', level: 'AA', optionsLeft: null, mls: '', fgRule5: 'R5' }));
  return list;
}
const res = (out, id) => out.results.find(r => r.id === id);
const run = (players, tx, phase = 'regular', date = IN_SEASON) => evaluateMove(rs, players, tx, { phase, date, lockout: date === LOCKED });

// ---- every rule card is complete ----
for (const r of [...RULES, ...AUDIT_RULES]) {
  test(`rule card ${r.id} has an ID, provision, dates, severity and explanation`, () => {
    const c = card(r.check ? r : { ...r, sources: r.sources });
    assert.match(c.id, /^[A-Z0-9]+-\d{2}$/);
    assert.ok(c.sources.length > 0 && c.sources.every(s => s.length > 10));
    assert.ok(c.effective && c.effective.from);
    assert.ok(['violation', 'decision', 'info'].includes(c.severity));
    assert.ok(c.explain.length > 40);
  });
}
test('rule IDs are unique', () => {
  const ids = [...RULES, ...AUDIT_RULES].map(r => r.id);
  assert.equal(new Set(ids).size, ids.length);
});

// ---- lockout ----
test('LCK-01 blocks a 40-man move during the lockout', () => {
  const c = club(); const out = run(c, { type: 'OPTION', playerId: c[20].id }, 'offseason', LOCKED);
  assert.equal(res(out, 'LCK-01').status, 'fail'); assert.equal(out.allowed, false);
});
test('LCK-01 allows trading a minor leaguer during the lockout', () => {
  const c = club(); const milb = c.find(p => p.status === 'MILB');
  assert.equal(res(run(c, { type: 'TRADE', playerId: milb.id }, 'offseason', LOCKED), 'LCK-01').status, 'pass');
});
test('LCK-01 blocks adding a minor leaguer to the 40-man during the lockout', () => {
  const c = club({ forty: 39 }); const milb = c.find(p => p.status === 'MILB');
  assert.equal(res(run(c, { type: 'ADD40', playerId: milb.id }, 'offseason', LOCKED), 'LCK-01').status, 'fail');
});
test('LCK-01 passes outside the lockout', () => {
  const c = club(); assert.equal(res(run(c, { type: 'OPTION', playerId: c[20].id }), 'LCK-01').status, 'pass');
});

// ---- options ----
test('OPT-01 blocks optioning a player with no options', () => {
  const c = club(); c[20].optionsLeft = 0;
  const out = run(c, { type: 'OPTION', playerId: c[20].id });
  assert.equal(res(out, 'OPT-01').status, 'fail'); assert.equal(out.allowed, false);
});
test('OPT-01 allows a player with options', () => { const c = club(); assert.equal(res(run(c, { type: 'OPTION', playerId: c[20].id }), 'OPT-01').status, 'pass'); });
test('OPT-01 allows an out-of-options player whose option year is already open this season', () => {
  const c = club(); c[20].optionsLeft = 0; c[20].optionYearOpen = true;
  assert.equal(res(run(c, { type: 'OPTION', playerId: c[20].id }), 'OPT-01').status, 'pass');
});
test('OPT-01 flags a player with no options data', () => { const c = club(); c[20].optionsLeft = null; assert.equal(res(run(c, { type: 'OPTION', playerId: c[20].id }), 'OPT-01').status, 'flag'); });
test('OPT-02 blocks a sixth option in a season', () => {
  const c = club(); c[20].timesOptioned = 5;
  assert.equal(res(run(c, { type: 'OPTION', playerId: c[20].id }), 'OPT-02').status, 'fail');
});
test('OPT-02 allows a fifth option', () => { const c = club(); c[20].timesOptioned = 4; assert.equal(res(run(c, { type: 'OPTION', playerId: c[20].id }), 'OPT-02').status, 'pass'); });
test('OPT-02 does not count a return after serving as the 27th man', () => {
  const c = club(); c[20].timesOptioned = 5;
  const out = run(c, { type: 'OPTION', playerId: c[20].id, doubleheaderReturn: true });
  assert.equal(res(out, 'OPT-02').status, 'pass');
  assert.equal(out.afterPlayers.find(p => p.id === c[20].id).timesOptioned, 5);
});
test('OPT-02 does not count offseason options', () => { const c = club(); c[20].timesOptioned = 5; assert.equal(res(run(c, { type: 'OPTION', playerId: c[20].id }, 'offseason', '2027-03-01'), 'OPT-02').status, 'n/a'); });
test('OPT-03 blocks optioning a 5-year player without consent', () => {
  const c = club(); c[20].mls = '5.031'; c[20].optionsLeft = 'n/a';
  assert.equal(res(run(c, { type: 'OPTION', playerId: c[20].id }), 'OPT-03').status, 'fail');
});
test('OPT-03 allows it with consent', () => {
  const c = club(); c[20].mls = '5.031'; c[20].optionsLeft = 'n/a';
  assert.equal(res(run(c, { type: 'OPTION', playerId: c[20].id, consent: true }), 'OPT-03').status, 'pass');
});
test('OPT-03 does not apply at 4.171', () => { const c = club(); c[20].mls = '4.171'; assert.equal(res(run(c, { type: 'OPTION', playerId: c[20].id }), 'OPT-03').status, 'pass'); });
test('optioning a pitcher sets a 15-day minimum stay', () => {
  const c = club(); const out = run(c, { type: 'OPTION', playerId: c[0].id });
  assert.equal(out.afterPlayers.find(p => p.id === c[0].id).stayLeft, 15);
});
test('optioning a position player sets a 10-day minimum stay', () => {
  const c = club(); const out = run(c, { type: 'OPTION', playerId: c[20].id });
  assert.equal(out.afterPlayers.find(p => p.id === c[20].id).stayLeft, 10);
});
test('OPT-04 blocks an early recall', () => {
  const c = club({ active: 25 }); const o = c.find(p => p.status === 'OPTIONED'); o.stayLeft = 6;
  assert.equal(res(run(c, { type: 'RECALL', playerId: o.id }), 'OPT-04').status, 'fail');
});
test('OPT-04 allows an early recall to replace an injured player', () => {
  const c = club({ active: 25 }); const o = c.find(p => p.status === 'OPTIONED'); o.stayLeft = 6;
  assert.equal(res(run(c, { type: 'RECALL', playerId: o.id, ilReplacement: true }), 'OPT-04').status, 'pass');
});
test('OPT-04 allows an early recall as the 27th man', () => {
  const c = club(); const o = c.find(p => p.status === 'OPTIONED'); o.stayLeft = 6;
  const out = run(c, { type: 'RECALL', playerId: o.id, doubleheader: true });
  assert.equal(res(out, 'OPT-04').status, 'pass'); assert.equal(res(out, 'ROS-01').status, 'pass');
});
test('20 days optioned uses an option year once', () => {
  let c = club(); c[30].optionsLeft = 2; c[30].daysOptioned = 0;
  c = advanceDays(c, 19); assert.equal(c[30].optionsLeft, 2);
  c = advanceDays(c, 1); assert.equal(c[30].optionsLeft, 1); assert.equal(c[30].optionYearOpen, true);
  c = advanceDays(c, 40); assert.equal(c[30].optionsLeft, 1);
});
test('active days add service, capped at 172 a season', () => {
  let c = club(); c[0].mls = '1.000';
  c = advanceDays(c, 100); assert.equal(c[0].mls, '1.100');
  c = advanceDays(c, 100); assert.equal(c[0].mls, '2.000');
});
test('the clock does nothing in the offseason', () => { const c = advanceDays(club(), 30, 'offseason'); assert.equal(c[0].mls, '1.050'); });

// ---- roster limits ----
test('ROS-01 blocks a 27th active player', () => {
  const c = club(); const o = c.find(p => p.status === 'OPTIONED');
  assert.equal(res(run(c, { type: 'RECALL', playerId: o.id }), 'ROS-01').status, 'fail');
});
test('ROS-01 allows 28 in September', () => {
  const c = club({ active: 27, pitchers: 13 }); const o = c.find(p => p.status === 'OPTIONED' && !isPitcher(p));
  assert.equal(res(run(c, { type: 'RECALL', playerId: o.id }, 'september'), 'ROS-01').status, 'pass');
});
test('ROS-01 does not apply in the offseason', () => {
  const c = club(); const o = c.find(p => p.status === 'OPTIONED');
  assert.equal(res(run(c, { type: 'RECALL', playerId: o.id }, 'offseason', '2027-02-20'), 'ROS-01').status, 'n/a');
});
test('ROS-02 blocks a 14th pitcher', () => {
  const c = club({ active: 25, pitchers: 13 }); const o = c.find(p => p.status === 'OPTIONED' && isPitcher(p));
  assert.equal(res(run(c, { type: 'RECALL', playerId: o.id }), 'ROS-02').status, 'fail');
});
test('ROS-02 does not count a two-way player', () => {
  const c = club({ active: 25, pitchers: 13 }); const o = c.find(p => p.status === 'OPTIONED' && isPitcher(p)); o.twoWay = true;
  assert.equal(res(run(c, { type: 'RECALL', playerId: o.id }), 'ROS-02').status, 'n/a');
});
test('ROS-03 blocks adding a 41st player', () => {
  const c = club(); const milb = c.find(p => p.status === 'MILB');
  const out = run(c, { type: 'ADD40', playerId: milb.id });
  assert.equal(res(out, 'ROS-03').status, 'fail'); assert.equal(out.allowed, false);
});
test('ROS-03 allows the add after a DFA opens a spot', () => {
  const c = club(); const d = run(c, { type: 'DFA', playerId: c[39].id });
  const milb = d.afterPlayers.find(p => p.status === 'MILB');
  assert.equal(res(run(d.afterPlayers, { type: 'ADD40', playerId: milb.id }), 'ROS-03').status, 'pass');
});
test('the 60-day IL frees a 40-man spot in season', () => {
  const c = club(); const out = run(c, { type: 'IL', playerId: c[0].id, ilType: 'IL60' });
  assert.equal(out.after.forty, 39);
});
test('in the offseason a 60-day player still counts on the 40-man', () => {
  const c = club(); c[0].status = 'IL60'; assert.equal(countRoster(c, 'offseason').forty, 40);
});
test('IL-01 blocks the injured list in the offseason', () => { const c = club(); assert.equal(res(run(c, { type: 'IL', playerId: c[0].id, ilType: 'IL15' }, 'offseason', '2027-01-15'), 'IL-01').status, 'fail'); });
test('IL-01 blocks a pitcher on the 10-day list', () => { const c = club(); assert.equal(res(run(c, { type: 'IL', playerId: c[0].id, ilType: 'IL10' }), 'IL-01').status, 'fail'); });
test('IL-01 blocks a position player on the 15-day list', () => { const c = club(); assert.equal(res(run(c, { type: 'IL', playerId: c[20].id, ilType: 'IL15' }), 'IL-01').status, 'fail'); });

// ---- outrights, Rule 5 picks, trades ----
test('R5-02 blocks optioning a Rule 5 pick', () => { const c = club(); c[20].rule5Pick = true; assert.equal(res(run(c, { type: 'OPTION', playerId: c[20].id }), 'R5-02').status, 'fail'); });
test('OUT-02 flags a 3-year player who can elect free agency', () => {
  const c = club(); c[20].mls = '3.102';
  assert.equal(res(run(c, { type: 'OUTRIGHT', playerId: c[20].id }), 'OUT-02').status, 'flag');
});
test('OUT-01 reports the seven-day window on a DFA', () => { const c = club(); assert.equal(res(run(c, { type: 'DFA', playerId: c[20].id }), 'OUT-01').status, 'info'); });
test('a DFA takes the player off the 40-man', () => { const c = club(); assert.equal(run(c, { type: 'DFA', playerId: c[20].id }).after.forty, 39); });
test('VET-01 flags a 10-and-5 player in a trade', () => {
  const c = club(); c[20].mls = '11.113'; c[20].how = "Trade (CLE) Jan'21";
  assert.equal(res(run(c, { type: 'TRADE', playerId: c[20].id }), 'VET-01').status, 'flag');
});
test('VET-01 passes a 10-year player new to the club', () => {
  const c = club(); c[20].mls = '15.059'; c[20].how = "Free Agent (NYY) Nov'26";
  assert.equal(res(run(c, { type: 'TRADE', playerId: c[20].id }), 'VET-01').status, 'pass');
});
for (const [how, seasons] of [["Trade (CLE) Jan'21", 6], ["Free Agent (NYY) Nov'26", 0], ["Drafted 1st Rd (12) '19", 8], ["Trade (MIA) Jul'23", 3], ["Amateur FA (VEN) Jul'18", 9]]) {
  test(`club seasons from "${how}" = ${seasons}`, () => assert.equal(clubSeasons(how), seasons));
}
test('eligiblePlayers lists only optioned players for a recall', () => {
  const c = club(); assert.ok(eligiblePlayers(c, 'RECALL').every(p => p.status === 'OPTIONED'));
});
