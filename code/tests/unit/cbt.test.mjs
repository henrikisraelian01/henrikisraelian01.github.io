import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ruleset, cbtBase } from '../../src/engine/ruleset.js';
import { cbtTax, addedTax } from '../../src/engine/competitive-balance-tax.js';

const rs = ruleset();
const near = (a, b, tol = 1) => assert.ok(Math.abs(a - b) <= tol, `${a} vs ${b}`);

test('2026 base line is $244M', () => assert.equal(cbtBase(rs, 2026), 244e6));
test('2027 carries the 2026 line forward under the freeze scenario', () => assert.equal(cbtBase(rs, 2027), 244e6));
test('2027 trend scenario adds $3.5M a year', () => assert.equal(cbtBase(rs, 2027, 'trend'), 247.5e6));
test('no tax under the base', () => assert.equal(cbtTax(rs, 243e6, 1).tax, 0));
test('room under the base', () => assert.equal(cbtTax(rs, 230e6, 1).room, 14e6));

// each tier taxed at its own rate (first-time payor)
for (const [payroll, tax] of [[250e6, 1.2e6], [264e6, 4e6], [270e6, 5.92e6], [290e6, 14.15e6], [310e6, 27.7e6]]) {
  test(`first-time payor at $${payroll / 1e6}M owes $${tax / 1e6}M`, () => near(cbtTax(rs, payroll, 1).tax, tax));
}
// the $20M free agent question from the original tool
for (const [payroll, added] of [[250e6, 4.72e6], [270e6, 8.23e6], [290e6, 13.55e6]]) {
  test(`$20M signing at $${payroll / 1e6}M adds $${added / 1e6}M`, () => near(addedTax(rs, payroll, 20e6, 1), added));
}
// matches the payroll dashboard (lines held flat)
for (const [club, payroll, status, tax] of [['Mets', 384.1e6, 3, 129.5e6], ['Yankees', 336.4e6, 3, 77.0e6], ['Phillies', 322.1e6, 3, 61.3e6], ['Blue Jays', 290.1e6, 3, 28.2e6], ['Red Sox', 260.6e6, 3, 8.3e6]]) {
  test(`${club} 2027 tax matches the payroll dashboard`, () => near(cbtTax(rs, payroll, status).tax, tax, 0.06e6));
}
test('marginal rate for a repeat payor in the top tier is 110%', () => assert.equal(cbtTax(rs, 384.1e6, 3).marginalRate, 1.1));
test('second-straight-year rates are 30/42/75/90', () => assert.deepEqual(rs.cbt.rates[2], [0.30, 0.42, 0.75, 0.90]));
test('pick penalty starts at $40M over', () => { assert.equal(cbtTax(rs, 283.9e6, 1).pickDrop, false); assert.equal(cbtTax(rs, 284e6, 1).pickDrop, true); });
test('tier dollars add up to payroll over the base', () => {
  const t = cbtTax(rs, 333.3e6, 2);
  near(t.tiers.reduce((a, x) => a + x.inside, 0), t.overBase);
});
