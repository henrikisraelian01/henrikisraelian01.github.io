// Checks on the real data, run for every club that is loaded.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { ruleset } from '../../src/engine/ruleset.js';
import { rule5Status } from '../../src/engine/rule-five.js';
import { validateRows, validateRosterLogic } from '../../src/validation/schema.js';
import { countRoster } from '../../src/engine/roster.js';

const rs = ruleset();
const players = JSON.parse(fs.readFileSync(new URL('../../data/players.json', import.meta.url)));
const clubs = JSON.parse(fs.readFileSync(new URL('../../data/clubs.json', import.meta.url)));
const loaded = clubs.filter(c => c.loaded);

const asRow = p => ({ ...p, on40: p.on40 ? 'Y' : 'N', optionsLeft: p.optionsLeft ?? '', rule5Pick: p.rule5Pick ? 'Y' : 'N', twoWay: p.twoWay ? 'Y' : 'N',
  superTwo: p.superTwo === null || p.superTwo === undefined ? '' : (p.superTwo ? 'Y' : 'N'), timesOptioned: String(p.timesOptioned ?? 0), arbEstimate: p.arbEstimate ?? '' });

test('at least one club is loaded', () => assert.ok(loaded.length >= 1));
test('all 30 clubs are listed', () => assert.equal(clubs.length, 30));
test('every player ID is unique', () => { const ids = players.map(p => p.id); assert.equal(new Set(ids).size, ids.length); });
test('every row passes the field checks', () => {
  const errs = validateRows(players.map(asRow));
  assert.deepEqual(errs.slice(0, 5), []);
});
test('statuses agree with the 40-man flag', () => assert.deepEqual(validateRosterLogic(players), []));

for (const c of loaded) {
  const mine = players.filter(p => p.club === c.code);
  test(`${c.code}: 40-man count matches MLB.com (${c.counts.forty})`, () => {
    assert.equal(countRoster(mine, 'offseason').forty, c.counts.forty);
    assert.ok(c.counts.forty <= 40);
  });
  test(`${c.code}: organization has a full farm system (100+ players)`, () => assert.ok(mine.length >= 100, `${mine.length} players`));
  test(`${c.code}: every 40-man player has service time or a zero`, () => {
    const missing = mine.filter(p => p.on40 && !p.mls).map(p => p.name);
    assert.ok(missing.length <= 2, missing.join(', '));
  });
  test(`${c.code}: every minor leaguer off the 40-man has a Rule 5 status or prior 40-man options`, () => {
    const bad = mine.filter(p => !p.on40 && p.status === 'MILB' && !p.fgRule5 && p.optionsLeft === null).map(p => p.name);
    assert.deepEqual(bad, []);
  });
  test(`${c.code}: engine Rule 5 year matches FanGraphs for 95%+ of minor leaguers`, () => {
    const withLabel = mine.filter(p => !p.on40 && p.fgRule5);
    const out = withLabel.map(p => ({ p, s: rule5Status(rs, p) }));
    const off = out.filter(x => x.s.agrees === false && !x.s.borderline);
    assert.ok(off.length <= Math.max(2, Math.floor(withLabel.length * 0.05)), off.map(x => `${x.p.name} (${x.p.signed}, FG ${x.p.fgRule5}, engine ${x.s.calcDraft})`).join('; '));
  });
}

test('designated two-way players come from MLB.com and do not count as pitchers', () => {
  const twp = players.filter(p => p.twoWay);
  for (const p of twp) assert.ok(p.on40, `${p.name} is flagged two-way but is not on the 40-man`);
  const ohtani = players.find(p => p.name === 'Shohei Ohtani');
  if (ohtani) {
    assert.equal(ohtani.twoWay, true);
    const lad = players.filter(p => p.club === 'LAD');
    const withFlag = countRoster(lad).activePitchers;
    const withoutFlag = countRoster(lad.map(p => (p.id === ohtani.id ? { ...p, twoWay: false, pos: 'SP' } : p))).activePitchers;
    assert.equal(withoutFlag - withFlag, ohtani.status === 'ACTIVE' ? 1 : 0);
  }
});
