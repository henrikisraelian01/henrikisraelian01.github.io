// Rule 5 eligibility (Major League Rule 5(c)(1)): a player who was 18 or younger on the
// June 5 immediately before he signed is subject to selection at the fifth Rule 5 draft after
// signing; one who was 19 or older, at the fourth.
// A player who signs after the season ends (October to December) counts from the next
// year's draft. FanGraphs' labels follow the same convention, and the regression tests
// compare the two for every minor leaguer in the data.

const MONTHS = { JAN: 1, FEB: 2, MAR: 3, APR: 4, MAY: 5, JUN: 6, JUL: 7, AUG: 8, SEP: 9, OCT: 10, NOV: 11, DEC: 12 };

// FanGraphs writes the original signing as "2024" (draft year) or "JUL 2015".
export function parseSigning(s) {
  if (!s) return null;
  const str = String(s).trim().toUpperCase();
  let m = /^([A-Z]{3})\s+(\d{4})$/.exec(str);
  if (m && MONTHS[m[1]]) return { year: Number(m[2]), month: MONTHS[m[1]], exact: 'month' };
  m = /^(\d{4})$/.exec(str);
  if (m) {
    const y = Number(m[1]);
    // the June draft moved to July from 2021 on
    return { year: y, month: y >= 2021 ? 7 : 6, exact: 'draft-year' };
  }
  return null;
}

// Age on the June 5 immediately before signing, from a birth date or from FanGraphs'
// decimal age on a known date.
export function ageAtSigning({ dob = null, age = null, ageAsOf = '2026-12-28' }, signing) {
  if (!signing) return null;
  const juneYear = signing.month >= 6 ? signing.year : signing.year - 1;
  const refT = juneYear + 5 / 12 + 4 / 365.25; // June 5
  let birthT = null;
  if (dob) {
    const [mm, dd, yyyy] = dob.includes('/') ? dob.split('/').map(Number) : [null, null, null];
    if (yyyy) birthT = yyyy + (mm - 1) / 12 + (dd - 1) / 365.25;
  }
  if (birthT === null && age !== null && age !== '' && !Number.isNaN(Number(age))) {
    const [y, mo, d] = ageAsOf.split('-').map(Number);
    birthT = y + (mo - 1) / 12 + (d - 1) / 365.25 - Number(age);
  }
  if (birthT === null) return null;
  return refT - birthT;
}

export function rule5FirstEligibleDraft(rs, signing, signAge) {
  if (!signing || signAge === null) return null;
  const firstDraft = signing.month >= 10 ? signing.year + 1 : signing.year;
  const young = signAge < rs.rule5.youngSigningAge + 1; // 18 or younger
  const seasons = young ? rs.rule5.youngSeasons : rs.rule5.olderSeasons;
  // borderline: within about two months of 19 on that June 5 (FanGraphs ages carry one decimal)
  const borderline = Math.abs(signAge - (rs.rule5.youngSigningAge + 1)) < 0.17;
  return { draft: firstDraft + seasons - 1, young, seasons, borderline };
}

// FanGraphs' label for a player off the 40-man: "R5" (exposed now) or "Dec'27".
export function parseFgRule5(label) {
  if (!label) return null;
  const s = String(label).trim();
  if (s === 'R5') return { draft: 'now' };
  const m = /^Dec'(\d{2})$/.exec(s);
  if (m) return { draft: 2000 + Number(m[1]) };
  return null;
}

export function rule5Status(rs, player, { draftYear = 2026 } = {}) {
  if (player.on40) return { exposed: false, reason: 'On the 40-man roster' };
  const fg = parseFgRule5(player.fgRule5);
  const signing = parseSigning(player.signed);
  const age = ageAtSigning({ dob: player.dob, age: player.age }, signing);
  const calc = rule5FirstEligibleDraft(rs, signing, age);
  const exposedByFg = fg ? (fg.draft === 'now' || fg.draft <= draftYear) : null;
  const exposedByCalc = calc ? calc.draft <= draftYear : null;
  const exposed = exposedByFg !== null ? exposedByFg : exposedByCalc;
  const agrees = fg && calc ? ((fg.draft === 'now' ? calc.draft <= draftYear : fg.draft === calc.draft)) : null;
  return {
    exposed,
    fgDraft: fg ? fg.draft : null,
    calcDraft: calc ? calc.draft : null,
    signAge: age === null ? null : Math.round(age * 10) / 10,
    borderline: calc ? calc.borderline : null,
    agrees,
  };
}
