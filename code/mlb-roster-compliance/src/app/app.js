import { ruleset, SOURCES, inLockout } from '../engine/ruleset.js';
import { parseService, formatService, serviceTier } from '../engine/service-time.js';
import { STATUS, countRoster, isPitcher, clubSeasons, serviceDays } from '../engine/roster.js';
import { rule5Status } from '../engine/rule-five.js';
import { cbtTax, addedTax } from '../engine/competitive-balance-tax.js';
import { RULES, AUDIT_RULES, card } from '../engine/rules.js';
import { TX_TYPES, eligiblePlayers, evaluateMove, advanceDays } from '../engine/transactions.js';
import { auditClub } from '../engine/audit.js';
import { PLAYER_FIELDS, validateRows, validateRosterLogic } from '../validation/schema.js';

const rs = ruleset();
const D = window.APP_DATA;
const MODES = {
  today: { date: '2026-12-29', phase: 'offseason', lockout: true, label: 'Today, Dec. 29, 2026' },
  spring: { date: '2027-03-01', phase: 'spring', lockout: false, label: 'Spring training 2027' },
  regular: { date: '2027-05-15', phase: 'regular', lockout: false, label: 'Regular season 2027' },
  september: { date: '2027-09-10', phase: 'september', lockout: false, label: 'September 2027' },
};
const LEVELS = ['ALL', 'MLB', 'AAA', 'AA', 'A+', 'A', 'Rk', 'Inj', 'DFA'];
const S = {
  club: 'NYM', mode: 'today', tab: 'roster', lvl: 'ALL', prof: 'ALL', q: '', only: null,
  players: {}, original: {}, clubs: Object.fromEntries(D.clubs.map(c => [c.code, { ...c }])), log: {},
};
for (const p of D.players) (S.players[p.club] ||= []).push(p);
S.original = JSON.parse(JSON.stringify(S.players));
if (!S.players[S.club]) S.club = (D.clubs.find(c => S.players[c.code]) || D.clubs[0]).code;

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const money = n => `$${(n / 1e6).toFixed(1)}M`;
const mode = () => MODES[S.mode];
const roster = () => S.players[S.club] || [];
const toast = msg => { const t = $('toast'); t.textContent = msg; t.style.opacity = 1; clearTimeout(t._h); t._h = setTimeout(() => { t.style.opacity = 0; }, 2200); };

function tierOf(p) {
  return serviceTier(rs, serviceDays(p), { superTwoClass: p.superTwo === true ? true : (p.superTwo === false ? false : (p.on40 && serviceDays(p) >= 344 && serviceDays(p) < 516 ? null : false)), cutoff: rs.service.superTwo.cutoff2027Class });
}
function tagsFor(p) {
  const t = [];
  const d = serviceDays(p);
  if (p.on40 && p.optionsLeft === 0) t.push(['Out of options', 'red']);
  if (p.on40 && d !== null && d >= 860) t.push(['Consent to option', 'amb']);
  const cs = clubSeasons(p.how);
  if (p.on40 && d !== null && d >= 1720 && cs !== null && cs >= 5) t.push(['10-and-5', 'red']);
  if (p.superTwo) t.push(['Super Two', 'blu']);
  if (p.arbStatus) t.push([`Arb: ${p.arbStatus}`, 'gry']);
  if (p.rule5Pick) t.push(['Rule 5 pick', 'red']);
  return t;
}
function r5Cell(p) {
  if (p.on40) return '<span class="tag t-grn">Protected</span>';
  if (p.status === STATUS.DFA) return '<span class="tag t-gry">DFA</span>';
  const s = rule5Status(rs, p);
  if (s.exposed === null) return '<span class="muted">-</span>';
  const label = s.exposed ? 'Exposed now' : `Dec. ${s.fgDraft ?? s.calcDraft}`;
  const chk = s.agrees === false ? ' <span class="tag t-amb" title="The engine\'s year differs from FanGraphs\'">check</span>' : '';
  return `<span class="tag ${s.exposed ? 't-red' : 't-gry'}">${label}</span>${chk}`;
}
function statusLabel(p) {
  return { ACTIVE: 'Active (projected)', OPTIONED: '40-man, minors', INJURED: '40-man, injured', MILB: 'Minor leaguer', DFA: 'Designated', IL10: '10-day IL', IL15: '15-day IL', IL60: '60-day IL' }[p.status] || p.status;
}

// ---------- sidebar and header ----------
function renderClubs() {
  const q = $('clubSearch').value.toLowerCase();
  $('clubList').innerHTML = D.clubs.filter(c => !q || `${c.code} ${c.name} ${c.league} ${c.division}`.toLowerCase().includes(q)).map(c => {
    const pl = S.players[c.code];
    const n40 = pl ? countRoster(pl, 'offseason').forty : null;
    return `<button class="cl ${S.club === c.code ? 'on' : ''}" data-c="${c.code}"><span><b>${c.code} · ${esc(c.name)}</b><small>${c.league} ${c.division} · AAA ${esc(c.affiliates.AAA)}</small></span>
      <span class="r mono">${pl ? `${n40}/40<br><span class="muted">${pl.length} in org</span>` : '<span class="muted">not loaded</span>'}</span></button>`;
  }).join('');
}
function renderHeader(audit) {
  const c = S.clubs[S.club];
  $('hdrClub').textContent = `${c.name} (${c.league} ${c.division})`;
  $('hdrAffs').textContent = `Triple-A ${c.affiliates.AAA} · Double-A ${c.affiliates.AA} · High-A ${c.affiliates['A+']} · Single-A ${c.affiliates.A}`;
  const v = audit.findings.filter(f => f.severity === 'violation').length;
  const dec = audit.findings.filter(f => f.severity === 'decision').length;
  const b = $('statusBadge');
  if (mode().lockout) { b.textContent = 'LOCKOUT: 40-MAN MOVES FROZEN'; b.className = 'badge bad'; }
  else if (v) { b.textContent = `${v} VIOLATION${v > 1 ? 'S' : ''}`; b.className = 'badge bad'; }
  else { b.textContent = dec ? `COMPLIANT · ${dec} DECISION${dec > 1 ? 'S' : ''}` : 'COMPLIANT'; b.className = dec ? 'badge warn' : 'badge ok'; }
  const loaded = D.clubs.filter(x => S.players[x.code]).length;
  $('sideSub').textContent = `${loaded} OF 30 ORGS · ${Object.values(S.players).reduce((a, x) => a + x.length, 0).toLocaleString()} PLAYERS`;
}
function renderKpis(audit) {
  const c = S.clubs[S.club], k = audit.counts;
  const r5 = audit.findings.find(f => f.rule === 'R5-01' && f.severity !== 'data-check');
  const t = c.cbtPayroll ? cbtTax(rs, c.cbtPayroll, c.payorStatus) : null;
  const k5 = [
    ['40-man roster', `${k.forty} / 40`], ['Projected active', `${k.active} / ${S.mode === 'september' ? 28 : 26} · ${k.activePitchers} P`],
    ['In the organization', `${roster().length} players`], ['Rule 5 exposed', `${r5 ? r5.players.length : 0} players`],
    ['2027 tax payroll', t ? `${money(c.cbtPayroll)} · tax ${money(t.tax)}` : 'not on file'],
  ];
  $('kpis').innerHTML = k5.map(([l, v]) => `<div class="card kpi"><div class="l">${l}</div><div class="v mono">${v}</div></div>`).join('');
}
function renderFindings(audit) {
  $('findings').innerHTML = audit.findings.filter(f => f.severity !== 'pass').map((f, i) => `
    <div class="finding s-${f.severity}"><span class="id">${f.rule}</span><span>${esc(f.message)}</span>
    ${f.players.length ? `<button class="btn sm" data-f="${i}">Show ${f.players.length}</button>` : ''}</div>`).join('');
  $('findings').querySelectorAll('button[data-f]').forEach(b => b.onclick = () => {
    const f = audit.findings.filter(x => x.severity !== 'pass')[Number(b.dataset.f)];
    S.only = { ids: new Set(f.players), label: `${f.rule}: ${f.message}` }; S.lvl = 'ALL'; setTab('roster'); renderRoster();
  });
}

// ---------- tab 1: roster ----------
function renderRoster() {
  const c = S.clubs[S.club], pl = roster();
  $('affs').innerHTML = ['MLB', 'AAA', 'AA', 'A+', 'A', 'Rk'].map(l => `<button class="aff ${S.lvl === l ? 'on' : ''}" data-l="${l}"><div class="l">${l === 'Rk' ? 'Rookie / complex' : l} · ${pl.filter(p => p.level === l).length}</div><div class="v">${esc(l === 'MLB' ? c.name : c.affiliates[l])}</div></button>`).join('');
  $('affs').querySelectorAll('.aff').forEach(b => b.onclick = () => { S.lvl = b.dataset.l; S.only = null; renderRoster(); });
  $('lvlChips').innerHTML = LEVELS.map(l => `<button class="chip ${S.lvl === l ? 'on' : ''}" data-l="${l}">${l === 'ALL' ? 'All levels' : l}</button>`).join('');
  $('lvlChips').querySelectorAll('.chip').forEach(b => b.onclick = () => { S.lvl = b.dataset.l; S.only = null; renderRoster(); });
  const q = S.q.toLowerCase();
  const rows = pl.filter(p => {
    if (S.only && !S.only.ids.has(p.id)) return false;
    if (S.lvl !== 'ALL' && p.level !== S.lvl) return false;
    const d = serviceDays(p), cs = clubSeasons(p.how);
    switch (S.prof) {
      case 'F40': if (!p.on40) return false; break;
      case 'NOOPT': if (!(p.on40 && p.optionsLeft === 0)) return false; break;
      case 'CONSENT': if (!(p.on40 && d !== null && d >= 860)) return false; break;
      case 'TENFIVE': if (!(p.on40 && d >= 1720 && cs >= 5)) return false; break;
      case 'S2': if (!p.superTwo) return false; break;
      case 'ARB': if (!p.arbStatus) return false; break;
      case 'R5': if (!(p.status === STATUS.MILB && rule5Status(rs, p).exposed)) return false; break;
      case 'R5NEXT': { const s = rule5Status(rs, p); if (!(p.status === STATUS.MILB && (s.fgDraft === 2027 || (s.fgDraft === null && s.calcDraft === 2027)))) return false; break; }
      case 'NRI': if (!(!p.on40 && p.mls)) return false; break;
      default: break;
    }
    return !q || `${p.name} ${p.pos} ${p.how}`.toLowerCase().includes(q);
  });
  $('rosterBody').innerHTML = rows.map(p => {
    const tier = tierOf(p).tier;
    const opt = p.optionsLeft === null || p.optionsLeft === undefined ? (p.on40 ? '?' : '-') : p.optionsLeft;
    return `<tr><td><b>${esc(p.name)}</b>${p.number ? ` <span class="muted small">#${esc(p.number)}</span>` : ''}<br>${tagsFor(p).map(([t, c]) => `<span class="tag t-${c}">${esc(t)}</span>`).join('')}</td>
      <td class="mono">${esc(p.pos)}</td><td class="mono">${esc(p.bt)}</td><td class="num">${p.age ?? ''}</td>
      <td>${esc(p.level)}${p.level !== 'MLB' && S.clubs[S.club].affiliates[p.level] ? `<br><span class="muted small">${esc(S.clubs[S.club].affiliates[p.level])}</span>` : ''}</td>
      <td>${statusLabel(p)}${p.on40 ? '' : ''}</td><td class="num">${esc(p.mls || '')}</td><td class="small">${esc(p.mls ? tier : '')}</td>
      <td class="num ${p.on40 && p.optionsLeft === 0 ? 's-fail' : ''}">${esc(opt)}</td><td>${r5Cell(p)}</td>
      <td class="small">${esc(p.how)}</td><td class="small">${esc(p.signed)}${p.signTeam ? ` · ${esc(p.signTeam)}` : ''}${p.rd ? ` · Rd ${esc(p.rd)}` : ''}</td></tr>`;
  }).join('') || '<tr><td colspan="12" class="muted">No players match.</td></tr>';
  const c2 = S.clubs[S.club];
  $('rosterNote').innerHTML = `${S.only ? `Showing: ${esc(S.only.label)} <button class="btn sm" id="clrOnly">Show everyone</button> · ` : ''}${rows.length} of ${pl.length} players. ` +
    `Sources: ${esc(c2.fgSource || 'FanGraphs RosterResource')}; 40-man from ${esc(c2.fortySource || 'MLB.com')}. "Active (projected)" is FanGraphs' projected Opening Day roster. Service time and options are FanGraphs estimates, since MLB does not publish either.`;
  if ($('clrOnly')) $('clrOnly').onclick = () => { S.only = null; renderRoster(); };
}

// ---------- tab 2: transaction check ----------
function syncSim() {
  const type = $('simAct').value;
  const list = eligiblePlayers(roster(), type).sort((a, b) => a.name.localeCompare(b.name));
  const prev = $('simPly').value;
  $('simPly').innerHTML = list.map(p => `<option value="${p.id}">${esc(p.name)} · ${esc(p.pos)} · ${statusLabel(p)}${p.mls ? ` · ${p.mls}` : ''}</option>`).join('') || '<option value="">No player qualifies for this move</option>';
  if (list.some(p => p.id === prev)) $('simPly').value = prev;
  const o = [];
  if (type === 'OPTION') o.push(['consent', 'Player has consented in writing (5+ years of service)'], ['doubleheaderReturn', 'Returning him after serving as the 27th man']);
  if (type === 'RECALL') o.push(['ilReplacement', 'Replacing a player placed on the injured list'], ['doubleheader', 'Recalled as the 27th man for a doubleheader']);
  $('simOpts').innerHTML = (type === 'IL' ? `<label class="ck">List <select id="ilType" class="f"><option value="IL10">10-day</option><option value="IL15">15-day</option><option value="IL60">60-day</option></select></label>` : '') +
    (o.length ? o.map(([k, l]) => `<label class="ck"><input type="checkbox" data-o="${k}"> ${l}</label>`).join('') : (type === 'IL' ? '' : '<span class="small muted">No special conditions for this move.</span>'));
  $('simOpts').querySelectorAll('input,select').forEach(e => e.onchange = evalSim);
  $('btnClock').disabled = !['regular', 'september'].includes(mode().phase);
  $('simNote').textContent = mode().lockout ? 'Today falls inside the lockout, so every 40-man move fails LCK-01. Switch the date at the top to test a move under a new deal that keeps these rules.' : `Testing moves for ${mode().label}, assuming a new agreement keeps the 2022-26 rules.`;
  evalSim();
}
function currentTx() {
  const tx = { type: $('simAct').value, playerId: $('simPly').value };
  $('simOpts').querySelectorAll('input[data-o]').forEach(e => { tx[e.dataset.o] = e.checked; });
  if ($('ilType')) tx.ilType = $('ilType').value;
  return tx;
}
let lastEval = null;
function evalSim() {
  const tx = currentTx();
  if (!tx.playerId) { $('simVerdict').textContent = 'Pick a player'; $('simVerdict').className = 'verdict s-info'; $('simRows').innerHTML = ''; $('btnExec').disabled = true; return; }
  lastEval = evaluateMove(rs, roster(), tx, { phase: mode().phase, date: mode().date, lockout: mode().lockout });
  const v = $('simVerdict');
  v.textContent = `${lastEval.verdict}: ${TX_TYPES[tx.type].label.toLowerCase()}, ${lastEval.player.name}`;
  v.className = `verdict ${lastEval.allowed ? (lastEval.verdict.includes('decisions') ? 's-flag' : 's-pass') : 's-fail'}`;
  $('simRows').innerHTML = lastEval.results.map(r => {
    const rule = [...RULES].find(x => x.id === r.id);
    const lbl = { pass: 'Passed', fail: r.severity === 'violation' ? 'Failed' : 'Flag', flag: 'Decision', info: 'Note', 'n/a': 'Does not apply' }[r.status];
    return `<tr><td class="mono" style="white-space:nowrap"><b>${r.id}</b></td><td>${esc(r.title)}<br><span class="small muted">${esc(rule.sources.map(k => SOURCES[k].replace(/,? https?:\/\/\S+/, '')).join('; '))}</span></td>
      <td><span class="tag ${r.status === 'fail' ? 't-red' : r.status === 'flag' ? 't-amb' : r.status === 'pass' ? 't-grn' : 't-blu'}">${lbl}</span></td><td class="small">${esc(r.message)}</td></tr>`;
  }).join('');
  $('btnExec').disabled = !lastEval.allowed;
}
function execSim() {
  if (!lastEval || !lastEval.allowed) return;
  S.players[S.club] = lastEval.afterPlayers;
  (S.log[S.club] ||= []).unshift(`${mode().label}: ${TX_TYPES[lastEval.tx.type].label}, ${lastEval.player.name}`);
  toast('Move made. The audit and rosters are updated.');
  renderAll(); syncSim();
}
function renderLog() { const l = S.log[S.club] || []; $('txLog').innerHTML = l.length ? l.map(x => `<div>· ${esc(x)}</div>`).join('') : 'None yet.'; }

// ---------- tab 3: service, arbitration, Rule 5 ----------
function renderSvc() {
  const pl = roster();
  const arb = pl.filter(p => p.arbStatus).sort((a, b) => (serviceDays(b) || 0) - (serviceDays(a) || 0));
  const exposed = pl.filter(p => p.status === STATUS.MILB && rule5Status(rs, p).exposed);
  const next = pl.filter(p => { if (p.status !== STATUS.MILB) return false; const s = rule5Status(rs, p); return s.fgDraft === 2027 || (s.fgDraft === null && s.calcDraft === 2027); });
  const ladder = {};
  pl.filter(p => p.on40).forEach(p => { const t = tierOf(p).tier.replace(/ \(.*/, ''); ladder[t] = (ladder[t] || 0) + 1; });
  const r5row = p => { const s = rule5Status(rs, p); return `<tr><td>${esc(p.name)}</td><td class="mono">${esc(p.pos)}</td><td>${esc(p.level)}</td><td class="small">${esc(p.signed)}${s.signAge !== null ? ` at ${s.signAge}` : ''}</td><td class="small">${s.agrees === false ? '<span class="tag t-amb">differs</span>' : '<span class="tag t-grn">matches</span>'}</td></tr>`; };
  $('svcGrid').innerHTML = `
    <div class="card pad"><h2>2027 arbitration class</h2><p class="small muted">From the Arbitration Comparables Database. Estimates are the blended figure, or the agreed salary once settled.</p>
      <table><thead><tr><th>Player</th><th>Service</th><th>Status</th><th class="num">2027 ($M)</th></tr></thead><tbody>${arb.map(p => `<tr><td>${esc(p.name)} ${p.superTwo ? '<span class="tag t-blu">Super Two</span>' : ''}</td><td class="num">${p.mls}</td><td>${esc(p.arbStatus)}</td><td class="num">${p.arbEstimate ?? ''}</td></tr>`).join('') || '<tr><td colspan="4" class="muted">None on file.</td></tr>'}</tbody></table>
      <h3 style="margin-top:12px">40-man by service tier</h3><table><tbody>${Object.entries(ladder).map(([k, v]) => `<tr><td>${esc(k)}</td><td class="num">${v}</td></tr>`).join('')}</tbody></table>
      <p class="note">Super Two line for the 2027 class: ${rs.service.superTwo.cutoff2027Class}, the lowest service among MLB Trade Rumors' Super Two projections.</p></div>
    <div class="card pad"><h2>Exposed to the Rule 5 draft now (${exposed.length})</h2><p class="small muted">The Major League phase of the 2026 draft was postponed by the lockout, so these players stay exposed until it is held. "Matches" means the engine's own calculation agrees with FanGraphs.</p>
      <div class="tw" style="max-height:52vh"><table><thead><tr><th>Player</th><th>Pos</th><th>Level</th><th>Signed (age)</th><th>Check</th></tr></thead><tbody>${exposed.map(r5row).join('')}</tbody></table></div></div>
    <div class="card pad"><h2>First eligible in Dec. 2027 (${next.length})</h2><p class="small muted">Next winter's protection decisions.</p>
      <div class="tw" style="max-height:52vh"><table><thead><tr><th>Player</th><th>Pos</th><th>Level</th><th>Signed (age)</th><th>Check</th></tr></thead><tbody>${next.map(r5row).join('')}</tbody></table></div></div>`;
}

// ---------- tab 4: tax ----------
function renderCbt() {
  const c = S.clubs[S.club];
  const payroll = c.cbtPayroll || 0;
  const addM = Number(($('cbtAdd') && $('cbtAdd').value) || 20);
  const scen = ($('cbtScen') && $('cbtScen').value) || 'freeze';
  const t = cbtTax(rs, payroll, c.payorStatus, { scenario: scen });
  const add = addedTax(rs, payroll, addM * 1e6, c.payorStatus, { scenario: scen });
  $('cbtLeft').innerHTML = `<h2>2027 tax payroll</h2>
    <label class="ck">Tax payroll ($M) <input id="cbtPay" class="f mono" style="width:100px" value="${(payroll / 1e6).toFixed(1)}"></label>
    <label class="ck">Years over in a row if over in 2027 <select id="cbtPayor" class="f">${[1, 2, 3].map(n => `<option value="${n}" ${c.payorStatus === n ? 'selected' : ''}>${['First year (20% base)', 'Second straight (30%)', 'Third or more (50%)'][n - 1]}</option>`).join('')}</select></label>
    <label class="ck">Threshold <select id="cbtScen" class="f"><option value="freeze" ${scen === 'freeze' ? 'selected' : ''}>2026 lines held ($244M base)</option><option value="trend" ${scen === 'trend' ? 'selected' : ''}>Base rises $3.5M ($247.5M)</option></select></label>
    <div class="grid" style="grid-template-columns:1fr 1fr;margin-top:8px">
      <div class="card kpi"><div class="l">Tax</div><div class="v mono">${money(t.tax)}</div></div>
      <div class="card kpi"><div class="l">Cost of $1 more</div><div class="v mono">$${(1 + t.marginalRate).toFixed(2)}</div></div>
      <div class="card kpi"><div class="l">${t.overBase ? 'Over the base' : 'Room under the base'}</div><div class="v mono">${money(t.overBase || t.room)}</div></div>
      <div class="card kpi"><div class="l">Draft pick penalty</div><div class="v">${t.pickDrop ? 'Top pick moves back 10' : 'No'}</div></div>
    </div>
    <h3 style="margin-top:12px">Price a signing</h3>
    <label class="ck">Average annual value ($M) <input id="cbtAdd" class="f mono" style="width:80px" value="${addM}"></label>
    <p>A $${addM}M signing adds <b>${money(add)}</b> in tax, so it costs <b>${money(addM * 1e6 + add)}</b> in all for 2027. Each tier is taxed at its own rate.</p>
    <p class="note">Tax payroll from FanGraphs' payroll breakdown, Dec. 27, 2026. Repeat-payor status from MLB Trade Rumors. No agreement sets a 2027 threshold yet. These are December projections, and the bill is set on the final payroll.</p>`;
  $('cbtBody').innerHTML = t.tiers.map(x => `<tr><td>${x.name}</td><td class="mono">${x.max === Infinity ? `over ${money(x.min)}` : `${money(x.min)} to ${money(x.max)}`}</td><td class="num">${money(x.inside)}</td><td class="num">${(x.rate * 100).toFixed(1)}%</td><td class="num"><b>${money(x.tax)}</b></td></tr>`).join('') +
    `<tr><td colspan="4"><b>Total</b></td><td class="num"><b>${money(t.tax)}</b></td></tr>`;
  $('cbtNote').textContent = `Rates for ${['a first-time payor', 'a second straight year over', 'three or more straight years over'][c.payorStatus - 1]}. Rule cards CBT-01 and CBT-02.`;
  $('cbtPay').onchange = () => { c.cbtPayroll = Number($('cbtPay').value) * 1e6; renderAll(); };
  $('cbtPayor').onchange = () => { c.payorStatus = Number($('cbtPayor').value); renderAll(); };
  $('cbtScen').onchange = renderCbt; $('cbtAdd').onchange = renderCbt;
}

// ---------- tab 5: rule cards ----------
function renderRules() {
  const all = [...RULES, ...AUDIT_RULES].map(card);
  $('rulesIntro').textContent = `${all.length} rules from the ${rs.label}. ${rs.note} Each card shows the provision it comes from, the dates it covers, the exceptions and its severity: violations stop a move, decisions need a call, and notes are consequences worth knowing. Every rule is covered by the automated tests in the project's tests folder.`;
  $('ruleCards').innerHTML = all.map(r => `<div class="card rulecard"><div class="hd"><span class="mono" style="font-weight:800">${r.id}</span><b>${esc(r.title)}</b>
    <span class="tag ${r.severity === 'violation' ? 't-red' : r.severity === 'decision' ? 't-amb' : 't-blu'}" style="margin-left:auto">${r.severity}</span></div>
    <div>${esc(r.explain)}</div>${r.exceptions ? `<div class="small" style="margin-top:4px"><b>Exceptions:</b> ${esc(r.exceptions)}</div>` : ''}
    <div class="src">In effect ${esc(r.effective.from)} to ${esc(r.effective.to)} · ${r.sources.map(esc).join(' · ')}</div></div>`).join('');
}
function buildPrompt() {
  const c = S.clubs[S.club], a = auditClub(rs, c, roster(), { phase: mode().phase, date: mode().date });
  const cards = [...RULES, ...AUDIT_RULES].map(card).map(r => `${r.id} ${r.title}: ${r.explain}`).join('\n');
  $('promptOut').value = `You are helping with MLB roster compliance under the ${rs.label} (${rs.note}). Use the club audit and rule cards below, keep the data separate from verified official records, cite the rule ID for each point, and say so when something is uncertain instead of guessing.\n\nClub: ${c.name}, ${mode().label}\n${a.findings.map(f => `[${f.rule}] ${f.message}`).join('\n')}\n\nRule cards:\n${cards}\n\nPasted CBA text:\n${$('cbaText').value || '(none)'}\n\nQuestion: ${$('promptQ').value || '(none)'}`;
}

// ---------- tab 6: Excel ----------
function loadXlsx() {
  return new Promise((res, rej) => {
    if (window.XLSX) return res(window.XLSX);
    const s = document.createElement('script');
    s.src = 'https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js';
    s.onload = () => res(window.XLSX); s.onerror = () => rej(new Error('Could not load the Excel library. Check your connection.'));
    document.head.appendChild(s);
  });
}
const FIELD_BY_HEADER = Object.fromEntries(PLAYER_FIELDS.map(f => [f.header.toLowerCase(), f]));
function toRow(p) {
  const r = {};
  for (const f of PLAYER_FIELDS) {
    let v = p[f.key];
    if (['on40', 'rule5Pick', 'twoWay'].includes(f.key)) v = v ? 'Y' : 'N';
    if (f.key === 'superTwo') v = v === null || v === undefined ? '' : (v ? 'Y' : 'N');
    r[f.header] = v ?? '';
  }
  return r;
}
async function downloadWorkbook(kind) {
  try {
    const X = await loadXlsx();
    const wb = X.utils.book_new();
    const start = [['MLB Roster & Transaction Compliance Tool: data workbook'], [''], ['1. Download this workbook.'], ['2. Edit the Players sheet in Excel. Keep the headers as they are.'], ['3. Upload it on the Excel 1-2-3 tab. Every row is checked before anything loads.'], [''], ['Columns'], ...PLAYER_FIELDS.map(f => [`${f.header}${f.required ? ' (required)' : ''}: ${f.hint || ''}`])];
    X.utils.book_append_sheet(wb, X.utils.aoa_to_sheet(start), 'Start here');
    const src = kind === 'template' ? [] : kind === 'session' ? Object.values(S.players).flat() : Object.values(S.original).flat();
    const rows = src.map(toRow);
    if (kind === 'template') rows.push(toRow({ club: 'NYM', name: 'Example Player', pos: 'SS', bt: 'R', age: 23.4, level: 'AA', on40: false, status: 'MILB', fgRule5: "Dec'27", signed: '2024', signTeam: 'NYM', rd: '3', pick: '91', how: "Drafted 3rd Rd (91) '24", timesOptioned: 0, source: 'example row, delete' }));
    X.utils.book_append_sheet(wb, X.utils.json_to_sheet(rows, { header: PLAYER_FIELDS.map(f => f.header) }), 'Players');
    X.utils.book_append_sheet(wb, X.utils.json_to_sheet(D.clubs.map(c => ({ Club: c.code, Name: c.name, League: c.league, Division: c.division, 'Triple-A': c.affiliates.AAA, 'Double-A': c.affiliates.AA, 'High-A': c.affiliates['A+'], 'Single-A': c.affiliates.A, Complex: c.affiliates.Rk, '2027 tax payroll ($M)': S.clubs[c.code].cbtPayroll ? +(S.clubs[c.code].cbtPayroll / 1e6).toFixed(1) : '', 'Tax payor status if over in 2027': S.clubs[c.code].payorStatus }))), 'Clubs');
    X.utils.book_append_sheet(wb, X.utils.json_to_sheet([...RULES, ...AUDIT_RULES].map(card).map(r => ({ ID: r.id, Rule: r.title, Severity: r.severity, From: r.effective.from, To: r.effective.to, Explanation: r.explain, Exceptions: r.exceptions, Sources: r.sources.join(' | ') }))), 'Rule cards');
    if (kind === 'session') X.utils.book_append_sheet(wb, X.utils.aoa_to_sheet([['Club', 'Move'], ...Object.entries(S.log).flatMap(([c, l]) => l.map(m => [c, m]))]), 'Session moves');
    X.writeFile(wb, { template: 'MLB_Roster_Compliance_Template.xlsx', all: 'MLB_Roster_Compliance_Data.xlsx', session: 'MLB_Roster_Compliance_Session.xlsx' }[kind]);
  } catch (e) { toast(e.message); }
}
async function importWorkbook(file) {
  const rep = $('xlReport');
  try {
    const X = await loadXlsx();
    const wb = X.read(await file.arrayBuffer(), { type: 'array' });
    const sheet = wb.Sheets.Players || wb.Sheets[wb.SheetNames.find(n => n !== 'Start here')];
    const raw = X.utils.sheet_to_json(sheet, { defval: '', raw: false });
    if (!raw.length) { rep.innerHTML = '<b>No rows found on the Players sheet.</b>'; return; }
    const headers = Object.keys(raw[0]).map(h => h.trim().toLowerCase());
    const missingReq = PLAYER_FIELDS.filter(f => f.required && !headers.includes(f.header.toLowerCase())).map(f => f.header);
    if (missingReq.length) { rep.innerHTML = `<b>Missing required columns:</b> ${missingReq.map(esc).join(', ')}. Keep the headers from the template.`; return; }
    const rows = raw.map(r => { const o = {}; for (const [h, v] of Object.entries(r)) { const f = FIELD_BY_HEADER[h.trim().toLowerCase()]; if (f) o[f.key] = String(v).trim(); } return o; })
      .filter(r => r.name && r.source !== 'example row, delete');
    if (!rows.length) { rep.innerHTML = '<b>No player rows found.</b> Add players on the Players sheet (the example row is skipped) and upload again.'; return; }
    const errs = validateRows(rows);
    const fatal = errs.filter(e => PLAYER_FIELDS.find(f => f.header === e.field)?.required);
    const players = rows.map(r => ({
      id: `${r.club}-${r.name.normalize('NFKD').replace(/[^\w]/g, '').toLowerCase()}`, club: r.club, name: r.name, pos: r.pos, bt: r.bt || '', age: r.age ? Number(r.age) : null, dob: r.dob || '',
      number: '', level: r.level, on40: r.on40 === 'Y', status: r.status,
      optionsLeft: r.optionsLeft === 'n/a' ? 'n/a' : (r.optionsLeft === '' || r.optionsLeft === undefined ? null : Number(r.optionsLeft)),
      mls: r.mls || '', fgRule5: r.fgRule5 || '', signed: r.signed || '', signTeam: r.signTeam || '', rd: r.rd || '', pick: r.pick || '', how: r.how || '',
      timesOptioned: Number(r.timesOptioned || 0), rule5Pick: r.rule5Pick === 'Y', twoWay: r.twoWay === 'Y', superTwo: r.superTwo === 'Y' ? true : (r.superTwo === 'N' ? false : null),
      arbStatus: r.arbStatus || '', arbEstimate: r.arbEstimate ? Number(r.arbEstimate) : null, source: r.source || `Uploaded from ${file.name}`,
    }));
    const logic = validateRosterLogic(players);
    const unknownClub = [...new Set(players.map(p => p.club))].filter(c => !S.clubs[c]);
    const errTable = list => `<table style="margin-top:6px"><thead><tr><th>Row</th><th>Column</th><th>Value</th><th>Problem</th></tr></thead><tbody>${list.slice(0, 60).map(e => `<tr><td class="num">${e.row ?? ''}</td><td>${esc(e.field)}</td><td class="mono">${esc(e.value)}</td><td>${esc(e.problem)}</td></tr>`).join('')}</tbody></table>${list.length > 60 ? `<p>...and ${list.length - 60} more.</p>` : ''}`;
    if (fatal.length || logic.length || unknownClub.length) {
      rep.innerHTML = `<b style="color:var(--fail)">Not loaded.</b> ${fatal.length + logic.length} problem(s) in required fields or 40-man logic${unknownClub.length ? `, and unknown club code(s): ${unknownClub.map(esc).join(', ')}` : ''}. Fix these rows and upload again.${errTable([...fatal, ...logic])}`;
      return;
    }
    const clubsIn = [...new Set(players.map(p => p.club))];
    for (const c of clubsIn) {
      const incoming = players.filter(p => p.club === c);
      S.players[c] = $('xlReplace').checked ? incoming : [...(S.players[c] || []).filter(p => !incoming.some(q => q.id === p.id)), ...incoming];
    }
    rep.innerHTML = `<b style="color:var(--pass)">Loaded ${players.length.toLocaleString()} players for ${clubsIn.length} club(s):</b> ${clubsIn.join(', ')}.` +
      (errs.length ? ` ${errs.length} optional value(s) did not pass the checks and were kept as written:${errTable(errs)}` : ' Every row passed.');
    if (clubsIn.length && !clubsIn.includes(S.club)) S.club = clubsIn[0];
    renderAll();
  } catch (e) { rep.innerHTML = `<b>Could not read the file:</b> ${esc(e.message)}`; }
}

// ---------- wiring ----------
function setTab(t) {
  S.tab = t;
  document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.t === t));
  ['roster', 'sim', 'svc', 'cbt', 'rules', 'excel'].forEach(x => $(`v-${x}`).classList.toggle('hidden', x !== t));
  $('findings').classList.toggle('hidden', t !== 'roster');
  if (t === 'sim') syncSim();
}
function renderAll() {
  const c = S.clubs[S.club];
  const audit = auditClub(rs, c, roster(), { phase: mode().phase, date: mode().lockout ? mode().date : '2027-01-01' });
  if (!mode().lockout) audit.findings = audit.findings.filter(f => f.rule !== 'LCK-01');
  renderClubs(); renderHeader(audit); renderKpis(audit); renderFindings(audit); renderRoster(); renderSvc(); renderCbt(); renderLog();
  if (S.tab === 'sim') syncSim();
}
function init() {
  $('simAct').innerHTML = Object.entries(TX_TYPES).map(([k, v]) => `<option value="${k}">${v.label}</option>`).join('');
  $('simAct').onchange = syncSim; $('simPly').onchange = evalSim;
  $('btnExec').onclick = execSim;
  $('btnClock').onclick = () => { S.players[S.club] = advanceDays(roster(), 15, mode().phase); (S.log[S.club] ||= []).unshift(`${mode().label}: advanced 15 days`); toast('Advanced 15 days: service time, option days and minimum stays updated.'); renderAll(); };
  $('btnReset').onclick = () => { S.players[S.club] = JSON.parse(JSON.stringify(S.original[S.club] || [])); S.log[S.club] = []; renderAll(); toast('Club reset to the loaded data.'); };
  $('clubList').onclick = e => { const b = e.target.closest('.cl'); if (b) { S.club = b.dataset.c; S.only = null; renderAll(); } };
  $('clubSearch').oninput = renderClubs;
  $('modeSel').onchange = () => { S.mode = $('modeSel').value; renderAll(); };
  $('tabs').onclick = e => { const b = e.target.closest('button'); if (b) setTab(b.dataset.t); };
  $('profSel').onchange = () => { S.prof = $('profSel').value; S.only = null; renderRoster(); };
  $('q').oninput = () => { S.q = $('q').value; renderRoster(); };
  $('btnPrompt').onclick = buildPrompt;
  $('btnCopy').onclick = () => { navigator.clipboard?.writeText($('promptOut').value).then(() => toast('Copied.'), () => toast('Select the text and copy it.')); };
  $('xlAll').onclick = () => downloadWorkbook('all'); $('xlTpl').onclick = () => downloadWorkbook('template'); $('xlExport').onclick = () => downloadWorkbook('session');
  $('xlFile').onchange = e => { if (e.target.files[0]) importWorkbook(e.target.files[0]); };
  renderRules(); renderAll();
}
init();
