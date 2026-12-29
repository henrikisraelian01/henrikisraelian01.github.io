// Proposed moves: copy the club's roster, apply the move, then run every rule card
// that applies to that move type against the before and after states.

import { RULES } from './rules.js';
import { STATUS, countRoster, limits, isPitcher } from './roster.js';
import { inLockout } from './ruleset.js';
import { parseService, formatService } from './service-time.js';

export const TX_TYPES = {
  OPTION: { label: 'Option to the minors', from: [STATUS.ACTIVE] },
  RECALL: { label: 'Recall an optioned player', from: [STATUS.OPTIONED] },
  SELECT: { label: 'Select a minor leaguer\'s contract (to the active roster)', from: [STATUS.MILB] },
  ADD40: { label: 'Add to the 40-man roster (Rule 5 protection)', from: [STATUS.MILB] },
  DFA: { label: 'Designate for assignment', from: [STATUS.ACTIVE, STATUS.OPTIONED, STATUS.INJURED] },
  OUTRIGHT: { label: 'Outright to the minors (after clearing waivers)', from: [STATUS.DFA, STATUS.ACTIVE, STATUS.OPTIONED] },
  IL: { label: 'Place on the injured list', from: [STATUS.ACTIVE] },
  ACTIVATE: { label: 'Activate from the injured list', from: [STATUS.IL10, STATUS.IL15, STATUS.IL60] },
  TRADE: { label: 'Trade', from: [STATUS.ACTIVE, STATUS.OPTIONED, STATUS.INJURED, STATUS.DFA, STATUS.MILB] },
};

export function eligiblePlayers(players, type) {
  const t = TX_TYPES[type];
  return t ? players.filter(p => t.from.includes(p.status)) : [];
}

function clone(players) { return players.map(p => ({ ...p })); }

export function applyMove(players, tx, phase) {
  const after = clone(players);
  const p = after.find(x => x.id === tx.playerId);
  if (!p) return { after, player: null };
  switch (tx.type) {
    case 'OPTION':
      p.status = STATUS.OPTIONED; p.level = 'AAA';
      if (!tx.doubleheaderReturn && phase !== 'offseason' && phase !== 'spring') p.timesOptioned = (p.timesOptioned || 0) + 1;
      p.stayLeft = tx.doubleheaderReturn ? 0 : (isPitcher(p) || p.twoWay ? 15 : 10);
      break;
    case 'RECALL': p.status = STATUS.ACTIVE; p.level = 'MLB'; p.stayLeft = 0; break;
    case 'SELECT': p.status = STATUS.ACTIVE; p.level = 'MLB'; p.on40 = true; if (p.optionsLeft === null || p.optionsLeft === undefined || typeof p.optionsLeft !== 'number') p.optionsLeft = 3; break;
    case 'ADD40': p.status = STATUS.OPTIONED; p.on40 = true; if (typeof p.optionsLeft !== 'number') p.optionsLeft = 3; break;
    case 'DFA': p.status = STATUS.DFA; p.on40 = false; break;
    case 'OUTRIGHT': p.status = STATUS.MILB; p.on40 = false; p.outrightedBefore = true; break;
    case 'IL': p.status = tx.ilType || STATUS.IL15; break;
    case 'ACTIVATE': p.status = STATUS.ACTIVE; p.level = 'MLB'; break;
    case 'TRADE': p.status = 'TRADED'; break;
    default: break;
  }
  return { after: tx.type === 'TRADE' ? after.filter(x => x.id !== p.id) : after, player: p };
}

// lockout: pass false to model a season played under a new agreement that keeps these rules.
export function evaluateMove(rs, players, tx, { phase = 'regular', date = null, lockout: lockoutOverride } = {}) {
  const before = { players, counts: countRoster(players, phase) };
  const original = players.find(x => x.id === tx.playerId);
  const { after, player } = applyMove(players, tx, phase);
  const afterState = { players: after, counts: countRoster(after, phase) };
  const lockout = lockoutOverride !== undefined ? lockoutOverride : (date ? inLockout(date) : false);
  const ctx = { rs, phase, lockout, limits: limits(rs, phase), tx: { ...tx, date }, player: original || player || {}, before, after: afterState };
  const results = RULES.filter(r => r.appliesTo.includes(tx.type)).map(r => {
    const out = r.check(ctx);
    return { id: r.id, title: r.title, severity: r.severity, ...out };
  });
  const blocked = results.some(r => r.severity === 'violation' && r.status === 'fail');
  const decisions = results.filter(r => r.status === 'flag');
  return {
    tx, player: original, allowed: !blocked,
    verdict: blocked ? 'Cannot proceed' : decisions.length ? 'Allowed, with decisions to make' : 'Allowed',
    results, before: before.counts, after: afterState.counts, afterPlayers: after,
  };
}

// Move the season clock forward. Active and injured-list days add Major League service;
// optioned days count toward the 20 that use an option year; minimum stays run down.
export function advanceDays(players, days, phase = 'regular') {
  return players.map(p => {
    const q = { ...p };
    if (phase === 'offseason' || phase === 'spring') return q;
    if ([STATUS.ACTIVE, STATUS.IL10, STATUS.IL15, STATUS.IL60].includes(q.status)) {
      let d = null; try { d = parseService(q.mls); } catch { d = null; }
      // a season is worth at most 172 days of service
      const earned = Math.min(days, 172 - (q.seasonService || 0));
      q.seasonService = (q.seasonService || 0) + Math.max(0, earned);
      q.mls = formatService((d || 0) + Math.max(0, earned));
    } else if (q.status === STATUS.OPTIONED) {
      q.daysOptioned = (q.daysOptioned || 0) + days;
      q.stayLeft = Math.max(0, (q.stayLeft || 0) - days);
      if (!q.optionYearOpen && q.daysOptioned >= 20 && typeof q.optionsLeft === 'number') {
        q.optionsLeft = Math.max(0, q.optionsLeft - 1); q.optionYearOpen = true;
      }
    }
    return q;
  });
}
