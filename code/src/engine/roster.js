import { parseService } from './service-time.js';

export const PITCHER_POS = new Set(['SP', 'RP', 'P', 'SP/RP', 'RP/SP', 'CL', 'LHP', 'RHP']);
export const STATUS = {
  ACTIVE: 'ACTIVE',     // on the 26-man (projected, in the offseason)
  IL10: 'IL10', IL15: 'IL15', IL60: 'IL60',
  INJURED: 'INJURED',   // on the 40-man and hurt, offseason (no injured list until spring)
  OPTIONED: 'OPTIONED', // on the 40-man, in the minors
  MILB: 'MILB',         // minor leaguer, not on the 40-man
  DFA: 'DFA',           // designated, off the 40-man, in the 7-day window
};

export function isPitcher(p) {
  if (p.twoWay) return false; // designated two-way players don't count against the pitcher limit
  const first = String(p.pos || '').split('/')[0].toUpperCase();
  return PITCHER_POS.has(first) || PITCHER_POS.has(String(p.pos || '').toUpperCase());
}

export function onFortyMan(p, phase) {
  if (p.status === STATUS.DFA || p.status === STATUS.MILB) return false;
  if (p.status === STATUS.IL60) return phase === 'offseason'; // 60-day IL frees a spot in season only
  return true;
}

export function countRoster(players, phase) {
  const active = players.filter(p => p.status === STATUS.ACTIVE);
  return {
    active: active.length,
    activePitchers: active.filter(isPitcher).length,
    forty: players.filter(p => onFortyMan(p, phase)).length,
    il60: players.filter(p => p.status === STATUS.IL60).length,
    optioned: players.filter(p => p.status === STATUS.OPTIONED).length,
    dfa: players.filter(p => p.status === STATUS.DFA).length,
    minors: players.filter(p => p.status === STATUS.MILB).length,
  };
}

export function limits(rs, phase) {
  const sept = phase === 'september';
  return {
    active: sept ? rs.roster.activeSeptember : rs.roster.active,
    pitchers: sept ? rs.roster.pitchersSeptember : rs.roster.pitchers,
    forty: rs.roster.reserve,
    activeApplies: phase === 'regular' || phase === 'september',
  };
}

// Consecutive seasons with the current club, from FanGraphs' "how acquired" note,
// e.g. "Trade (CLE) Jan'21" or "Drafted 1st Rd (12) '19". A move before April counts that season.
export function clubSeasons(howAcquired, throughSeason = 2026) {
  if (!howAcquired) return null;
  const MON = { Jan: 1, Feb: 2, Mar: 3, Apr: 4, May: 5, Jun: 6, Jul: 7, Aug: 8, Sep: 9, Oct: 10, Nov: 11, Dec: 12 };
  let m = /([A-Z][a-z]{2})\s?'(\d{2})/.exec(howAcquired);
  let year, month;
  if (m && MON[m[1]]) { year = 2000 + Number(m[2]); month = MON[m[1]]; }
  else {
    m = /'(\d{2})\b/.exec(howAcquired);
    if (!m) return null;
    year = 2000 + Number(m[1]); month = 7;
  }
  const homegrown = /^(Drafted|Amateur FA|Non-Drafted)/.test(howAcquired);
  const firstSeason = homegrown || month <= 3 ? year : year + 1;
  return Math.max(0, throughSeason - firstSeason + 1);
}

export function serviceDays(p) {
  try { return parseService(p.mls); } catch { return null; }
}
