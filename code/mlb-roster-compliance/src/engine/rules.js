// Rule cards. Each rule has an ID, the provision it comes from, the dates it covers,
// a severity, a plain-English explanation, and a check that records the data it used.
//
// Severity:  violation = the move cannot go ahead
//            decision  = allowed, but someone has to make a call (consent, waivers, exposure)
//            info      = a consequence worth knowing

import { SOURCES, LOCKOUT } from './ruleset.js';
import { isPitcher, clubSeasons, serviceDays, STATUS } from './roster.js';

const CBA = { from: '2022-03-10', to: '2026-12-01' };
const FORTY_MAN_MOVES = new Set(['OPTION', 'RECALL', 'SELECT', 'ADD40', 'DFA', 'OUTRIGHT', 'IL', 'ACTIVATE', 'TRADE', 'SIGN_MLB', 'RELEASE40']);

export const RULES = [
  {
    id: 'LCK-01', title: 'Lockout transaction freeze', severity: 'violation', effective: { from: LOCKOUT.from, to: 'until a new agreement' },
    sources: ['ba_lockout'],
    explain: 'Since the lockout began on Dec. 2, 2026, clubs cannot sign, trade, option, release or otherwise move players on 40-man rosters. Minor leaguers who are not on a 40-man roster are not affected.',
    exceptions: 'Moves involving only players off the 40-man roster.',
    appliesTo: [...FORTY_MAN_MOVES],
    check: c => {
      if (!c.lockout) return pass('No lockout on this date.');
      const adds40 = ['SELECT', 'ADD40', 'SIGN_MLB'].includes(c.tx.type);
      const touches40 = FORTY_MAN_MOVES.has(c.tx.type) && (adds40 || c.player.on40 || c.player.status === STATUS.DFA);
      return touches40 ? fail(`${c.tx.date || 'This date'} falls inside the lockout, and this move involves a 40-man roster spot.`, { date: c.tx.date })
        : pass('Minor league move, not affected by the lockout.');
    },
  },
  {
    id: 'ROS-01', title: 'Active roster limit', severity: 'violation', effective: CBA, sources: ['glossary_26man', 'mlb_cba_2022'],
    explain: '26 active players from Opening Day through Aug. 31, and 28 from Sept. 1. A club may add one player from its 40-man roster as the 27th man for a doubleheader.',
    exceptions: '27th man for a doubleheader.',
    appliesTo: ['RECALL', 'SELECT', 'ACTIVATE', 'SIGN_MLB'],
    check: c => {
      if (!c.limits.activeApplies) return na('Active roster limits apply from Opening Day.');
      const cap = c.limits.active + (c.tx.doubleheader ? 1 : 0);
      const { active } = c.after.counts;
      return active > cap && active > c.before.counts.active
        ? fail(`Active roster would be ${active}, over the limit of ${cap}.`, { active, cap })
        : pass(`Active roster ${active} of ${cap}.`, { active, cap });
    },
  },
  {
    id: 'ROS-02', title: 'Active pitcher limit', severity: 'violation', effective: CBA, sources: ['glossary_26man'],
    explain: 'No more than 13 pitchers on the active roster, or 14 from Sept. 1. Designated two-way players do not count.',
    exceptions: 'Designated two-way players.',
    appliesTo: ['RECALL', 'SELECT', 'ACTIVATE', 'SIGN_MLB'],
    check: c => {
      if (!c.limits.activeApplies) return na('Active roster limits apply from Opening Day.');
      if (!isPitcher(c.player)) return na('Not a pitcher.');
      const n = c.after.counts.activePitchers;
      return n > c.limits.pitchers && n > c.before.counts.activePitchers
        ? fail(`Active pitchers would be ${n}, over the limit of ${c.limits.pitchers}.`, { pitchers: n })
        : pass(`Active pitchers ${n} of ${c.limits.pitchers}.`, { pitchers: n });
    },
  },
  {
    id: 'ROS-03', title: '40-man roster limit', severity: 'violation', effective: CBA, sources: ['glossary_26man'],
    explain: 'A club may carry no more than 40 players on its reserve list. In season, the 60-day injured list does not count against it.',
    exceptions: 'Players on the 60-day injured list, in season only.',
    appliesTo: ['SELECT', 'ADD40', 'SIGN_MLB', 'ACTIVATE'],
    check: c => {
      const n = c.after.counts.forty;
      return n > c.limits.forty && n > c.before.counts.forty
        ? fail(`40-man roster would be ${n}. Open a spot first (DFA, release, trade or the 60-day IL in season).`, { forty: n })
        : pass(`40-man roster ${n} of ${c.limits.forty}.`, { forty: n });
    },
  },
  {
    id: 'OPT-01', title: 'Option years remaining', severity: 'violation', effective: CBA, sources: ['glossary_options'],
    explain: 'A 40-man player gets three option years, plus a fourth if he has fewer than five full pro seasons. A player out of options must be designated and clear outright waivers before he can go to the minors.',
    exceptions: 'None. An out-of-options player goes through outright waivers.',
    appliesTo: ['OPTION'],
    check: c => {
      const o = c.player.optionsLeft;
      if (o === null || o === undefined) return flag('Options remaining not on file. Check before optioning.', { optionsLeft: null });
      if (o === 'n/a') return na('Options do not apply (5+ years of service). See OPT-03.');
      if (o === 0 && !c.player.optionYearOpen) return fail(`${c.player.name} is out of options. He has to be designated and clear outright waivers.`, { optionsLeft: 0 });
      return pass(`${o} option year(s) left${c.player.optionYearOpen ? ', and this season\'s year is already in use' : ''}.`, { optionsLeft: o });
    },
  },
  {
    id: 'OPT-02', title: 'Five optional assignments per season', severity: 'violation', effective: { from: '2022-05-02', to: CBA.to }, sources: ['mlb_cba_2022', 'cubreporter_options'],
    explain: 'A player can be optioned no more than five times in a season. After that he has to clear outright waivers to go down.',
    exceptions: 'Options during spring training, and returning a player after he served as the 27th man in a doubleheader, do not count.',
    appliesTo: ['OPTION'],
    check: c => {
      if (c.tx.doubleheaderReturn) return pass('Return after serving as the 27th man does not count toward the five.');
      if (c.phase === 'offseason' || c.phase === 'spring') return na('Spring training and offseason options do not count toward the five.');
      const n = c.player.timesOptioned || 0;
      return n >= 5 ? fail(`Already optioned ${n} times this season.`, { timesOptioned: n })
        : pass(`Optioned ${n} time(s) so far this season. This would be number ${n + 1}.`, { timesOptioned: n });
    },
  },
  {
    id: 'OPT-03', title: 'Consent to an option (5+ years of service)', severity: 'violation', effective: CBA, sources: ['glossary_options'],
    explain: 'A player with five or more years of Major League service cannot be optioned without his consent.',
    exceptions: 'The player agrees in writing.',
    appliesTo: ['OPTION'],
    check: c => {
      const d = serviceDays(c.player);
      if (d === null) return flag('No service time on file.');
      if (d < 5 * 172) return pass(`Service ${c.player.mls}, under five years.`, { service: c.player.mls });
      return c.tx.consent ? pass(`Service ${c.player.mls}. Consent recorded.`, { service: c.player.mls })
        : fail(`Service ${c.player.mls}. He has to consent to the option.`, { service: c.player.mls });
    },
  },
  {
    id: 'OPT-04', title: 'Minimum stay after an option', severity: 'violation', effective: CBA, sources: ['glossary_options', 'glossary_27th'],
    explain: 'An optioned position player has to stay down 10 days, and a pitcher or two-way player 15, before he can be recalled.',
    exceptions: 'Recalled to replace a player placed on the injured list, or as the 27th man for a doubleheader.',
    appliesTo: ['RECALL'],
    check: c => {
      const left = c.player.stayLeft || 0;
      if (left <= 0) return pass('Minimum stay complete.');
      if (c.tx.ilReplacement) return pass(`${left} day(s) left, but he is replacing a player placed on the IL.`);
      if (c.tx.doubleheader) return pass(`${left} day(s) left, but he is the 27th man for a doubleheader.`);
      return fail(`${left} day(s) left on his minimum stay.`, { stayLeft: left });
    },
  },
  {
    id: 'OPT-05', title: 'When an option year is used', severity: 'info', effective: CBA, sources: ['glossary_options'],
    explain: 'An option year is used once the player spends 20 or more days on optional assignment in a season. Each season counts once, however many times he goes down.',
    exceptions: '',
    appliesTo: ['OPTION'],
    check: c => {
      if (c.phase === 'offseason' || c.phase === 'spring') return info('If he spends 20+ days in the minors once the season starts, it uses an option year.');
      return c.player.optionYearOpen ? info('This season\'s option year is already in use, so no new year is used.')
        : info(`If he stays down 20 days (${c.player.daysOptioned || 0} so far), it uses an option year.`);
    },
  },
  {
    id: 'R5-02', title: 'Rule 5 pick stays in the majors', severity: 'violation', effective: CBA, sources: ['glossary_rule5'],
    explain: 'A Rule 5 pick has to stay on the 26-man roster all season and be active at least 90 days. Otherwise he goes on outright waivers and is offered back to his old club for $50,000.',
    exceptions: 'Time on the injured list counts toward the season, but he must be active at least 90 days.',
    appliesTo: ['OPTION', 'OUTRIGHT'],
    check: c => c.player.rule5Pick ? fail('He is a Rule 5 pick. He has to clear waivers and be offered back for $50,000 instead.')
      : pass('Not a Rule 5 pick.'),
  },
  {
    id: 'OUT-01', title: 'Designation window', severity: 'info', effective: CBA, sources: ['glossary_dfa'],
    explain: 'A designated player comes off the 40-man roster at once. Within seven days the club must trade him or place him on outright or release waivers.',
    exceptions: '',
    appliesTo: ['DFA'],
    check: c => info('He comes off the 40-man now. The club has seven days to trade him or put him on waivers.'),
  },
  {
    id: 'OUT-02', title: 'Right to refuse an outright assignment', severity: 'decision', effective: CBA, sources: ['glossary_dfa', 'glossary_outright'],
    explain: 'A player with three or more years of service, or one outrighted before, can refuse an outright assignment and elect free agency. Any club can claim him on outright waivers first.',
    exceptions: '',
    appliesTo: ['OUTRIGHT'],
    check: c => {
      const d = serviceDays(c.player);
      if (d !== null && d >= 3 * 172) return flag(`Service ${c.player.mls}. If he clears waivers he can elect free agency instead.`, { service: c.player.mls });
      return flag('Any club can claim him. If he was outrighted before, he can elect free agency (prior outrights are not on file).');
    },
  },
  {
    id: 'VET-01', title: '10-and-5 trade veto', severity: 'decision', effective: CBA, sources: ['glossary_10and5'],
    explain: 'A player with 10 years of Major League service, the last five with the same club, can veto any trade.',
    exceptions: 'Contractual no-trade clauses are separate and are not on file.',
    appliesTo: ['TRADE'],
    check: c => {
      const d = serviceDays(c.player);
      const seasons = clubSeasons(c.player.how);
      if (d === null) return flag('No service time on file.');
      if (d >= 10 * 172 && seasons !== null && seasons >= 5) return flag(`Service ${c.player.mls} and ${seasons} straight seasons with the club. He has to approve the trade.`, { service: c.player.mls, seasons });
      return pass(`Service ${c.player.mls}${seasons === null ? '' : `, ${seasons} season(s) with the club`}. No 10-and-5 rights.`, { service: c.player.mls, seasons });
    },
  },
  {
    id: 'IL-01', title: 'Injured list placement', severity: 'violation', effective: CBA, sources: ['glossary_il'],
    explain: 'The injured list is in use from spring training through the end of the season. Position players go on the 10-day list, pitchers and two-way players the 15-day list, and anyone can go on the 60-day list, which frees a 40-man spot.',
    exceptions: '',
    appliesTo: ['IL'],
    check: c => {
      if (c.phase === 'offseason') return fail('There is no injured list in the offseason.');
      if (c.tx.ilType === 'IL10' && isPitcher(c.player)) return fail('Pitchers go on the 15-day injured list, not the 10-day.');
      if (c.tx.ilType === 'IL15' && !isPitcher(c.player) && !c.player.twoWay) return fail('Position players go on the 10-day injured list.');
      return pass(`${c.tx.ilType === 'IL60' ? '60-day list frees a 40-man spot.' : 'Placement allowed.'}`);
    },
  },
];

export const RULE_BY_ID = Object.fromEntries(RULES.map(r => [r.id, r]));

// audit-only cards (no transaction): shown on the rule card tab and used by auditClub
export const AUDIT_RULES = [
  { id: 'R5-01', title: 'Rule 5 protection', severity: 'decision', effective: CBA, sources: ['glossary_rule5', 'mlb_r5history', 'dodgerblue_r5'],
    explain: 'A player who was 18 or younger on the June 5 before he signed must be added to the 40-man roster before his fifth Rule 5 draft, and one who was 19 or older before his fourth, or another club can take him for $100,000. A player who signs after the season ends counts from the next year\'s draft. The Major League phase of the 2026 draft was postponed by the lockout, so unprotected eligible players stay exposed until it is held.',
    exceptions: '' },
  { id: 'SVC-01', title: 'Super Two', severity: 'info', effective: CBA, sources: ['glossary_super2', 'mlbtr_arb2027'],
    explain: 'Players with two to three years of service, at least 86 days the prior season, and in the top 22 percent of that group by service get a fourth year of arbitration. For the 2027 class the lowest qualifier had 2.133.',
    exceptions: '' },
  { id: 'SVC-02', title: 'Arbitration and free agency', severity: 'info', effective: CBA, sources: ['glossary_arb'],
    explain: 'Players with three to six years of service are eligible for salary arbitration if not already signed for the next season. Six full years makes a player a free agent.',
    exceptions: '' },
  { id: 'OPT-06', title: 'Out of options in the minors', severity: 'decision', effective: CBA, sources: ['glossary_options'],
    explain: 'A 40-man player with no options left who is projected to open in the minors cannot simply be sent down. He has to make the team or clear outright waivers.',
    exceptions: '' },
  { id: 'CBT-01', title: 'Competitive balance tax', severity: 'info', effective: CBA, sources: ['glossary_cbt', 'mlbtr_cbt2026'],
    explain: 'Payroll over the base threshold is taxed in four $20 million tiers. The rate rises with each tier and with each straight year over. 2027 has no agreed threshold, so the 2026 lines are carried forward.',
    exceptions: '' },
  { id: 'CBT-02', title: 'Draft pick penalty', severity: 'decision', effective: CBA, sources: ['glossary_cbt'],
    explain: 'A club $40 million or more over the base threshold has its top draft pick moved back 10 spots, unless it is in the top six.',
    exceptions: 'Picks in the top six.' },
];

SOURCES.glossary_il = 'MLB.com Glossary, "Injured List."';
SOURCES.glossary_10and5 = 'MLB.com Glossary, "10-and-5 Rights."';
SOURCES.mlb_r5history = 'MLB.com, "A History of the Rule 5 Draft," https://www.mlb.com/news/complete-history-of-the-mlb-rule-5-draft-c210225288';

function pass(message, data = {}) { return { status: 'pass', message, data }; }
function fail(message, data = {}) { return { status: 'fail', message, data }; }
function flag(message, data = {}) { return { status: 'flag', message, data }; }
function info(message, data = {}) { return { status: 'info', message, data }; }
function na(message) { return { status: 'n/a', message, data: {} }; }

export function card(rule) {
  return { id: rule.id, title: rule.title, severity: rule.severity, effective: rule.effective,
    explain: rule.explain, exceptions: rule.exceptions, sources: rule.sources.map(k => SOURCES[k] || k) };
}

export { STATUS };
