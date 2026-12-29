// Club audit: the checks a front office would run on today's roster, each tied to a rule card.

import { STATUS, countRoster, limits, isPitcher, clubSeasons, serviceDays } from './roster.js';
import { serviceTier } from './service-time.js';
import { rule5Status } from './rule-five.js';
import { cbtTax, addedTax } from './competitive-balance-tax.js';
import { inLockout } from './ruleset.js';

export function auditClub(rs, club, players, { phase = 'offseason', date = '2026-12-29', draftYear = 2026 } = {}) {
  const counts = countRoster(players, phase);
  const lim = limits(rs, phase);
  const findings = [];
  const add = (rule, severity, message, list = []) => findings.push({ rule, severity, message, players: list });

  if (inLockout(date)) add('LCK-01', 'violation-context', 'The lockout is in effect. No 40-man transactions can be made until a new agreement.');

  add('ROS-03', counts.forty > lim.forty ? 'violation' : 'pass', `40-man roster: ${counts.forty} of ${lim.forty}.`);
  const projActive = players.filter(p => p.status === STATUS.ACTIVE);
  const projPitchers = projActive.filter(isPitcher);
  add('ROS-01', projActive.length > lim.active ? 'decision' : 'pass',
    `Projected Opening Day active roster: ${projActive.length} of ${rs.roster.active} (FanGraphs projection).`);
  add('ROS-02', projPitchers.length > rs.roster.pitchers ? 'decision' : 'pass',
    `Projected active pitchers: ${projPitchers.length} of ${rs.roster.pitchers}.`);

  const outOfOptionsDown = players.filter(p => p.on40 && p.status === STATUS.OPTIONED && p.optionsLeft === 0);
  if (outOfOptionsDown.length) add('OPT-06', 'decision',
    `${outOfOptionsDown.length} out-of-options player(s) projected to open in the minors. Each has to make the team or clear outright waivers.`, outOfOptionsDown.map(p => p.id));

  const r5 = players.filter(p => !p.on40 && p.status === STATUS.MILB).map(p => ({ p, s: rule5Status(rs, p, { draftYear }) }));
  const exposed = r5.filter(x => x.s.exposed);
  add('R5-01', exposed.length ? 'decision' : 'pass',
    `${exposed.length} Rule 5-eligible player(s) not on the 40-man. The Major League phase of the 2026 draft was postponed, so they stay exposed until it is held.`, exposed.map(x => x.p.id));
  const mismatch = r5.filter(x => x.s.agrees === false);
  if (mismatch.length) add('R5-01', 'data-check', `${mismatch.length} player(s) where the engine's Rule 5 year differs from FanGraphs' (usually a signing-age borderline). Check these by hand.`, mismatch.map(x => x.p.id));

  const tenFive = players.filter(p => { const d = serviceDays(p); const s = clubSeasons(p.how); return p.on40 && d !== null && d >= 1720 && s !== null && s >= 5; });
  if (tenFive.length) add('VET-01', 'decision', `${tenFive.length} player(s) with 10-and-5 rights. Any trade needs their consent.`, tenFive.map(p => p.id));
  const consent = players.filter(p => p.on40 && (serviceDays(p) ?? 0) >= 860);
  if (consent.length) add('OPT-03', 'info', `${consent.length} 40-man player(s) with five or more years of service. None can be optioned without consent.`, consent.map(p => p.id));

  const s2 = players.filter(p => p.on40 && serviceTier(rs, serviceDays(p), { superTwoClass: p.superTwo ?? null, cutoff: rs.service.superTwo.cutoff2027Class }).code === 'S2');
  if (s2.length) add('SVC-01', 'info', `${s2.length} Super Two player(s) in the 2027 arbitration class.`, s2.map(p => p.id));
  const arbOpen = players.filter(p => p.arbStatus === 'tendered');
  if (arbOpen.length) add('SVC-02', 'info', `${arbOpen.length} arbitration-eligible player(s) still unsigned for 2027.`, arbOpen.map(p => p.id));

  if (club.cbtPayroll !== null && club.cbtPayroll !== undefined) {
    const t = cbtTax(rs, club.cbtPayroll, club.payorStatus || 1);
    add('CBT-01', t.tax > 0 ? 'info' : 'pass', t.tax > 0
      ? `2027 tax payroll ${money(club.cbtPayroll)}: ${money(t.tax)} tax if the 2026 lines hold. Each added dollar costs $${(1 + t.marginalRate).toFixed(2)}.`
      : `2027 tax payroll ${money(club.cbtPayroll)}, ${money(t.room)} under the base line.`);
    if (t.pickDrop) add('CBT-02', 'decision', 'Payroll is $40 million or more over the base. The top draft pick would move back 10 spots.');
  }
  return { counts, findings };
}

export function money(n) { return `$${(n / 1e6).toFixed(1)}M`; }
export { addedTax };
