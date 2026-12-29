import { cbtBase } from './ruleset.js';

// Each tier's rate applies only to the payroll dollars inside that tier.
export function cbtTax(rs, payroll, payorStatus = 1, { season = 2027, scenario = 'freeze' } = {}) {
  const base = cbtBase(rs, season, scenario);
  const step = rs.cbt.tierStep;
  const rates = rs.cbt.rates[Math.min(3, Math.max(1, payorStatus))];
  const lines = [base, base + step, base + 2 * step, base + 3 * step];
  const tiers = lines.map((min, i) => {
    const max = i < 3 ? lines[i + 1] : Infinity;
    const inside = Math.max(0, Math.min(payroll, max) - min);
    return { tier: i, name: ['Base', 'First surcharge', 'Second surcharge', 'Third surcharge'][i], min, max, rate: rates[i], inside, tax: inside * rates[i] };
  });
  const tax = tiers.reduce((a, t) => a + t.tax, 0);
  const top = tiers.filter(t => payroll > t.min).pop();
  return {
    payroll, base, lines, tiers, tax,
    marginalRate: top ? top.rate : 0,
    overBase: Math.max(0, payroll - base),
    pickDrop: payroll - base >= rs.cbt.pickDropOver,
    room: Math.max(0, base - payroll),
  };
}

export function addedTax(rs, payroll, added, payorStatus, opts) {
  return cbtTax(rs, payroll + added, payorStatus, opts).tax - cbtTax(rs, payroll, payorStatus, opts).tax;
}
