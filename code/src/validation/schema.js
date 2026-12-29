// Field rules for player rows, shared by the build script checks, the Excel import and the tests.
// Each problem is reported with its row and field so a user can fix the sheet.

export const PLAYER_FIELDS = [
  { key: 'club', header: 'Club', required: true, test: v => /^[A-Z]{2,3}$/.test(v), hint: 'Three-letter club code, e.g. NYM' },
  { key: 'name', header: 'Player', required: true, test: v => String(v).trim().length > 1, hint: 'Player name' },
  { key: 'pos', header: 'Pos', required: true, test: v => /^[A-Z0-9/+]+$/.test(v), hint: 'Position, e.g. SS or SP/RP' },
  { key: 'bt', header: 'Bats/Throws', required: false, test: v => /^[LRS](\/[LR])?$/.test(v), hint: 'L, R or S' },
  { key: 'age', header: 'Age', required: false, test: v => !isNaN(Number(v)) && Number(v) > 14 && Number(v) < 50, hint: 'Age in years, e.g. 24.3' },
  { key: 'dob', header: 'Born', required: false, test: v => /^\d{2}\/\d{2}\/\d{4}$/.test(v), hint: 'MM/DD/YYYY' },
  { key: 'level', header: 'Level', required: true, test: v => ['MLB', 'AAA', 'AA', 'A+', 'A', 'Rk', 'CPX', 'DSL', 'Inj', 'DFA'].includes(v), hint: 'MLB, AAA, AA, A+, A, Rk, Inj or DFA' },
  { key: 'on40', header: 'On 40-man', required: true, test: v => ['Y', 'N'].includes(v), hint: 'Y or N' },
  { key: 'status', header: 'Status', required: true, test: v => ['ACTIVE', 'OPTIONED', 'INJURED', 'IL10', 'IL15', 'IL60', 'MILB', 'DFA'].includes(v), hint: 'ACTIVE, OPTIONED, INJURED, IL10, IL15, IL60, MILB or DFA' },
  { key: 'optionsLeft', header: 'Options left', required: false, test: v => ['0', '1', '2', '3', '4', 'n/a'].includes(String(v)), hint: '0-4 or n/a' },
  { key: 'mls', header: 'MLB service', required: false, test: v => /^\d{1,2}\.\d{3}$/.test(v) && Number(String(v).split('.')[1]) < 172, hint: 'Y.DDD with DDD under 172, e.g. 3.102' },
  { key: 'fgRule5', header: 'Rule 5 (FanGraphs)', required: false, test: v => /^(R5|Dec'\d{2})$/.test(v), hint: "R5 or Dec'27" },
  { key: 'signed', header: 'Signed', required: false, test: v => /^(\d{4}|[A-Z]{3} \d{4})$/.test(v), hint: 'Draft year (2024) or month and year (JUL 2015)' },
  { key: 'signTeam', header: 'Signing club', required: false, test: v => /^[A-Z]{2,4}$|^[A-Za-z .]+$/.test(v), hint: 'Club that first signed him' },
  { key: 'rd', header: 'Draft round', required: false, test: v => /^\d{1,2}$/.test(v), hint: 'Round number' },
  { key: 'pick', header: 'Draft pick', required: false, test: v => /^\d{1,4}$/.test(v), hint: 'Overall pick' },
  { key: 'how', header: 'How acquired', required: false, test: v => String(v).length < 80, hint: "e.g. Trade (CLE) Jan'21" },
  { key: 'timesOptioned', header: 'Times optioned this season', required: false, test: v => /^[0-5]$/.test(v), hint: '0-5' },
  { key: 'rule5Pick', header: 'Rule 5 pick', required: false, test: v => ['Y', 'N'].includes(v), hint: 'Y or N' },
  { key: 'twoWay', header: 'Two-way player', required: false, test: v => ['Y', 'N'].includes(v), hint: 'Y or N' },
  { key: 'superTwo', header: 'Super Two 2027', required: false, test: v => ['Y', 'N'].includes(v), hint: 'Y or N' },
  { key: 'arbStatus', header: 'Arbitration status', required: false, test: v => String(v).length < 30, hint: 'tendered, settled, extended...' },
  { key: 'arbEstimate', header: 'Arbitration estimate ($M)', required: false, test: v => !isNaN(Number(v)), hint: 'Millions, e.g. 3.4' },
  { key: 'source', header: 'Source', required: false, test: () => true, hint: 'Where the row came from' },
];

export const CLUB_FIELDS = [
  { key: 'code', header: 'Club', required: true, test: v => /^[A-Z]{2,3}$/.test(v) },
  { key: 'name', header: 'Name', required: true, test: v => String(v).length > 2 },
  { key: 'cbtPayroll', header: '2027 tax payroll ($M)', required: false, test: v => !isNaN(Number(v)) && Number(v) > 0 && Number(v) < 700 },
  { key: 'payorStatus', header: 'Tax payor status if over in 2027', required: false, test: v => ['1', '2', '3'].includes(String(v)) },
];

export function validateRows(rows, fields = PLAYER_FIELDS) {
  const errors = [];
  rows.forEach((row, i) => {
    for (const f of fields) {
      const v = row[f.key];
      const blank = v === undefined || v === null || String(v).trim() === '';
      if (blank) { if (f.required) errors.push({ row: i + 2, field: f.header, value: '', problem: `Required. ${f.hint || ''}`.trim() }); continue; }
      if (!f.test(String(v).trim())) errors.push({ row: i + 2, field: f.header, value: String(v), problem: f.hint || 'Invalid value' });
    }
  });
  return errors;
}

// 40-man consistency: status must agree with the On 40-man column, and no club over 40.
export function validateRosterLogic(players) {
  const errors = [];
  players.forEach((p, i) => {
    const off = p.status === 'MILB' || p.status === 'DFA';
    if (p.on40 === true && off) errors.push({ row: i + 2, field: 'Status', value: p.status, problem: 'On the 40-man but marked as a minor leaguer or DFA' });
    if (p.on40 === false && !off) errors.push({ row: i + 2, field: 'Status', value: p.status, problem: 'Not on the 40-man but given a 40-man status' });
  });
  const byClub = {};
  players.filter(p => p.on40).forEach(p => { byClub[p.club] = (byClub[p.club] || 0) + 1; });
  for (const [c, n] of Object.entries(byClub)) if (n > 40) errors.push({ row: null, field: 'On 40-man', value: c, problem: `${c} has ${n} players marked on the 40-man` });
  return errors;
}
