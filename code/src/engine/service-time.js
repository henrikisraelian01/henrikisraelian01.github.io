// Major League service time is written Y.DDD, where DDD counts days out of 172.

export function parseService(s) {
  if (s === null || s === undefined || s === '') return null;
  const str = String(s).trim();
  const m = /^(\d+)(?:\.(\d{1,3}))?$/.exec(str);
  if (!m) throw new Error(`Bad service time "${s}"`);
  const years = Number(m[1]);
  const days = m[2] === undefined ? 0 : Number(m[2].padEnd(3, '0'));
  if (days >= 172) throw new Error(`Service days must be under 172, got "${s}"`);
  return years * 172 + days;
}

export function formatService(totalDays) {
  if (totalDays === null || totalDays === undefined) return '';
  const y = Math.floor(totalDays / 172);
  const d = totalDays % 172;
  return `${y}.${String(d).padStart(3, '0')}`;
}

export function addServiceDays(totalDays, add) {
  return (totalDays || 0) + add;
}

// Where a player sits on the service ladder, for the coming season.
// superTwoClass: true / false when known from the arbitration class, null if unknown.
export function serviceTier(rs, totalDays, { superTwoClass = null, priorSeasonDays = null, cutoff = null } = {}) {
  if (totalDays === null || totalDays === undefined) return { tier: 'No MLB service', code: 'NONE' };
  const yrs = Math.floor(totalDays / 172);
  if (yrs >= rs.service.freeAgencyYears) return { tier: 'Free agency eligible (6.000+)', code: 'FA' };
  if (yrs >= rs.service.arbitrationYears) return { tier: `Arbitration year ${yrs - 2}`, code: `ARB${yrs - 2}` };
  if (yrs === 2) {
    if (superTwoClass === true) return { tier: 'Arbitration year 1 (Super Two)', code: 'S2' };
    if (superTwoClass === false) return { tier: 'Pre-arbitration', code: 'PRE' };
    const cut = cutoff === null ? null : parseService(cutoff);
    const aboveCut = cut === null ? null : totalDays >= cut;
    if (aboveCut === false) return { tier: 'Pre-arbitration', code: 'PRE' };
    if (priorSeasonDays !== null && priorSeasonDays < rs.service.superTwo.minPriorSeasonDays)
      return { tier: 'Pre-arbitration', code: 'PRE' };
    if (aboveCut === true && priorSeasonDays !== null) return { tier: 'Arbitration year 1 (Super Two)', code: 'S2' };
    return { tier: 'Pre-arbitration (Super Two possible, check prior-season days)', code: 'S2?' };
  }
  return { tier: 'Pre-arbitration', code: 'PRE' };
}
