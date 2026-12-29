// Rule versions. Every number the engine uses lives here, tagged by agreement,
// so a new CBA can be added as a second entry without touching the rule logic.

export const SOURCES = {
  glossary_26man: 'MLB.com Glossary, "26-man Roster."',
  glossary_27th: 'MLB.com Glossary, "27th Man," https://www.mlb.com/glossary/transactions/27th-man',
  glossary_options: 'MLB.com Glossary, "Minor League Options."',
  glossary_dfa: 'MLB.com Glossary, "Designate for Assignment (DFA)."',
  glossary_outright: 'MLB.com Glossary, "Outright Waivers."',
  glossary_rule5: 'MLB.com Glossary, "Rule 5 Draft."',
  glossary_super2: 'MLB.com Glossary, "Super Two."',
  glossary_arb: 'MLB.com Glossary, "Salary Arbitration and Arbitration Eligibility."',
  glossary_cbt: 'MLB.com Glossary, "Competitive Balance Tax."',
  mlb_cba_2022: 'MLB.com, "MLB, MLBPA Agree to New CBA; Season to Start April 7," March 11, 2022',
  cubreporter_options: 'The Cub Reporter, "Restrictions on Optioning/Recalling Players to/from the Minors" (Arizona Phil), https://www.thecubreporter.com/book/mlb-roster-rules-presented-arizona-phil-2',
  ba_lockout: 'Baseball America, "How an MLB Lockout Could Affect the Rule 5 Draft," https://www.baseballamerica.com/stories/how-an-mlb-lockout-could-affect-the-rule-5-draft/',
  dodgerblue_r5: 'Blake Williams, "MLB Phase of 2026 Rule 5 Draft Indefinitely Postponed," Dodger Blue, December 3, 2026',
  mlbtr_arb2027: 'MLB Trade Rumors, "Projected Arbitration Salaries For 2027," Oct. 2, 2026 (Matt Swartz model)',
  mlbtr_cbt2026: 'MLB Trade Rumors, "Nine Teams Combine For Record $502.9MM In Luxury Tax Bills," Dec. 2026',
  fg_rosterresource: 'FanGraphs RosterResource depth charts and payroll breakdown, read Dec. 27-29, 2026',
  mlb_40man: 'MLB.com club 40-man roster pages, read Dec. 29, 2026',
  mlb_minsalary: 'MLB.com, "MLB\'s Latest Proposal to Union Includes Jump in Minimum Salary, New Player Bonuses," Nov. 23, 2026',
};

export const RULESETS = {
  'cba-2022': {
    id: 'cba-2022',
    label: '2022-26 Basic Agreement',
    effective: { from: '2022-03-10', to: '2026-12-01' },
    note: 'Expired Dec. 1, 2026. No new agreement yet, so these are the last agreed rules.',
    service: { daysPerYear: 172, freeAgencyYears: 6, arbitrationYears: 3,
      superTwo: { minPriorSeasonDays: 86, topShare: 0.22, cutoff2027Class: '2.133' } },
    roster: { active: 26, activeSeptember: 28, pitchers: 13, pitchersSeptember: 14, reserve: 40,
      doubleheaderExtra: 1 },
    options: { years: 3, fourthIfFullProSeasonsUnder: 5, burnDays: 20, perSeasonCap: 5,
      minStayPosition: 10, minStayPitcher: 15, consentServiceYears: 5 },
    outright: { electFreeAgencyServiceYears: 3, dfaWindowDays: 7 },
    tradeVeto: { serviceYears: 10, clubYears: 5 },
    rule5: { youngSigningAge: 18, youngSeasons: 5, olderSeasons: 4, price: 100000, offerBack: 50000,
      activeDaysRequired: 90 },
    minimumSalary: { 2022: 700000, 2023: 720000, 2024: 740000, 2025: 760000, 2026: 780000 },
    cbt: {
      base: { 2022: 230e6, 2023: 233e6, 2024: 237e6, 2025: 241e6, 2026: 244e6 },
      tierStep: 20e6,
      // combined rate inside each tier by payor status (1 = first year over, 2 = second straight, 3 = third or more)
      rates: { 1: [0.20, 0.32, 0.625, 0.80], 2: [0.30, 0.42, 0.75, 0.90], 3: [0.50, 0.62, 0.95, 1.10] },
      pickDropOver: 40e6,
    },
  },
};

export const LOCKOUT = { from: '2026-12-02', to: null, source: 'ba_lockout' };

export function ruleset(id = 'cba-2022') {
  const r = RULESETS[id];
  if (!r) throw new Error(`Unknown ruleset ${id}`);
  return r;
}

// 2027 has no agreed threshold, so the engine carries the last one forward
// (the same "freeze" scenario as the payroll dashboard) unless told otherwise.
export function cbtBase(rs, season, scenario = 'freeze') {
  if (rs.cbt.base[season] !== undefined) return rs.cbt.base[season];
  const years = Object.keys(rs.cbt.base).map(Number).sort((a, b) => a - b);
  const last = years[years.length - 1];
  if (scenario === 'trend') return rs.cbt.base[last] + 3.5e6 * (season - last);
  return rs.cbt.base[last];
}

export function inLockout(date) {
  const d = String(date).slice(0, 10);
  return d >= LOCKOUT.from && (LOCKOUT.to === null || d <= LOCKOUT.to);
}
