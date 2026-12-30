"""Check the stored 2026 pitching profiles against Savant's pitch data, and correct them.

    python profile_audit.py            # check only: writes data/arsenal/profile_audit.json
    python profile_audit.py --apply    # also writes the corrections into the platform source

The values the 3.1 and 3.2 profiles stored for Christian Scott and Justin Slaten are frozen in
data/arsenal/profile_values_3_2.json. Each is compared with the same measure computed from his 2026
pitches in Savant's export. A value outside the tolerance is replaced with the pitch-data value, and
the old value is kept in the audit, which the platform reads (src/profileAudit.ts) so its reports can
say what changed. Fields with no pitch-level source (Stuff+) are listed as not checked.
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np

import build_arsenal as B

ROOT = Path(__file__).resolve().parent
TSX = ROOT / 'src' / 'PlayerDevelopmentPlatform_v3_3.tsx'
FROZEN = B.DATA / 'profile_values_3_2.json'
PLAYERS = {'scott': 681035, 'slaten': 686580}
NAME_TYPE = {'4-Seam Fastball': 'FF', 'Sweeper': 'ST', 'Cutter': 'FC', 'Curveball': 'CU', 'Split-Change': 'FS', 'Sinker': 'SI'}
ARSENAL_FIELDS = {'usage': 'usage', 'usageVsL': 'usage_vs_l', 'usageVsR': 'usage_vs_r', 'velo': 'velo', 'ivb': 'ivb', 'hb': 'hb', 'rv100': 'rv100', 'whiffPct': 'whiff'}
TOP_FIELDS = ['whiffPct', 'chasePct', 'gbPct', 'ffVelo', 'ivb', 'extension']
TOL = dict(usage=1.0, usage_vs_l=2.0, usage_vs_r=2.0, velo=0.3, ivb=1.0, hb=1.0, rv100=1.0, whiff=2.0,
           whiffPct=1.0, chasePct=2.0, gbPct=2.0, ffVelo=0.3, extension=0.2)
DEC = dict(rv100=2, extension=1)
BASIS = {
    'velo': "Savant's 2026 average velocity for this pitch, which the reference checks match",
    'hb': "Savant's 2026 horizontal movement for this pitch, which the reference checks match within an inch",
    'ivb': 'Induced vertical break from the pitch data, the method the Metsmerized checks confirm',
    'whiff': "Whiffs per swing from the pitch data, MLB's definition",
    'rv100': "Run value from Savant's export, per 100 pitches",
    'usage': "Pitch counts from Savant's export, rebased so the six listed pitches sum to 100%",
    'usage_vs_l': 'Pitch counts against left-handed batters',
    'usage_vs_r': 'Pitch counts against right-handed batters',
    'whiffPct': 'Whiffs per swing over the season (MLB.com lists 27.0% for Scott)',
    'chasePct': 'Swings at pitches outside the zone, per pitch outside the zone',
    'gbPct': "Ground balls per batted ball, Statcast's batted-ball type",
    'ffVelo': 'Four-seam average velocity',
    'extension': "Average release extension in Savant's export",
}
NOT_CHECKED = ['Stuff+ (a proprietary model with no public pitch-level source)', 'the written coaching notes, left as written']


def read_profiles(tsx):
    """The stored arsenal rows and top-level fields for each pitcher, as written in the source."""
    out = {}
    for key in PLAYERS:
        start = tsx.index(f'  {key}: {{')
        block = tsx[start:tsx.index('arsenal: [', start)]
        top = {f: float(re.search(rf'\n    {f}: ([-\d.]+),', block).group(1)) for f in TOP_FIELDS}
        a0 = tsx.index('arsenal: [', start)
        rows = {}
        for m in re.finditer(r'\{ name: "([^"]+)", usage: ([\d.]+), usageVsL: ([\d.]+), usageVsR: ([\d.]+), velo: ([\d.]+), ivb: ([-\d.]+), hb: ([-\d.]+), rv100: ([-\d.]+), whiffPct: ([\d.]+)',
                             tsx[a0:tsx.index('],', a0)]):
            rows[m.group(1)] = dict(zip(ARSENAL_FIELDS, map(float, m.groups()[1:])))
        out[key] = dict(top=top, arsenal=rows)
    return out


def observed(d, raw, pid):
    s = d[(d.pitcher == pid) & (d.season == 2026)]
    r = raw[(raw.pitcher == pid) & (raw.season == 2026)]
    vl, vr = s[s.stand == 'L'], s[s.stand == 'R']
    listed = s[s.pitch_type.isin(NAME_TYPE.values())]
    ars = {}
    for name, t in NAME_TYPE.items():
        x = s[s.pitch_type == t]
        if not len(x):
            continue
        ars[name] = dict(usage=100 * len(x) / len(s), usage_vs_l=100 * (vl.pitch_type == t).mean(), usage_vs_r=100 * (vr.pitch_type == t).mean(),
                         velo=x.velo.mean(), ivb=x.ivb.mean(), hb=x.hb.mean(), rv100=-100 * x.delta_run_exp.fillna(0).sum() / len(x),
                         whiff=100 * x.whiff.sum() / x.swing.sum(), n=int(len(x)), swings=int(x.swing.sum()), listed_n=int(len(listed)))
    outz = s.zone.between(11, 14)
    bb = r[r.bb_type.notna()]
    ff = s[s.pitch_type == 'FF']
    top = dict(whiffPct=100 * s.whiff.sum() / s.swing.sum(), chasePct=100 * (s.swing & outz).sum() / outz.sum(),
               gbPct=100 * (bb.bb_type == 'ground_ball').mean(), ffVelo=ff.velo.mean(), ivb=ff.ivb.mean(), extension=s.ext.mean())
    samples = dict(whiffPct=f"{int(s.swing.sum())} swings", chasePct=f"{int(outz.sum())} pitches outside the zone", gbPct=f"{len(bb)} batted balls",
                   ffVelo=f"{len(ff)} four-seamers", ivb=f"{len(ff)} four-seamers", extension=f"{int(s.ext.notna().sum())} pitches")
    return ars, top, samples


def rebase(counts, total=100.0, step=0.1):
    """Round shares to one decimal so they add to exactly 100.0 (largest remainder)."""
    raw = {k: total * v / sum(counts.values()) for k, v in counts.items()}
    units = {k: int(np.floor(v / step + 1e-9)) for k, v in raw.items()}
    left = int(round(total / step)) - sum(units.values())
    for k in sorted(raw, key=lambda k: raw[k] / step - units[k], reverse=True)[:left]:
        units[k] += 1
    return {k: round(u * step, 1) for k, u in units.items()}


def audit(apply=False):
    tsx = TSX.read_text()
    if not FROZEN.exists():
        FROZEN.write_text(json.dumps(read_profiles(tsx), indent=1))
    frozen = json.loads(FROZEN.read_text())
    raw = B.load_savant()
    d = B.derive_release(B.derive(raw))
    result = dict(source="Savant Statcast Search export, 2026 regular season (data/arsenal/savant)", fields_not_checked=NOT_CHECKED, players={})
    new_tsx = tsx
    for key, pid in PLAYERS.items():
        ars, top, samples = observed(d, raw, pid)
        prof = frozen[key]
        rows = []
        usage_off = any(abs(ars[n]['usage'] - v['usage']) > TOL['usage'] for n, v in prof['arsenal'].items())
        shares = rebase({n: ars[n]['n'] for n in prof['arsenal']}) if usage_off else {}
        for name, vals in prof['arsenal'].items():
            o = ars[name]
            for f_tsx, f in ARSENAL_FIELDS.items():
                prev, obs = vals[f_tsx], o[f]
                dec = DEC.get(f, 1)
                off = abs(obs - prev) > TOL[f]
                fix = None
                if f == 'usage' and usage_off:
                    fix = shares[name]
                elif off:
                    fix = round(float(obs), dec)
                sample = f"{o['swings']} swings" if f == 'whiff' else f"{o['n']} pitches"
                rows.append(dict(pitch=name, field=f, tsx_field=f_tsx, previous=prev, observed=round(float(obs), 2), tolerance=TOL[f],
                                 within=not off, corrected=fix if fix is not None and fix != prev else None,
                                 basis=BASIS[f], sample=sample, small_sample=(f == 'whiff' and o['swings'] < 30) or o['n'] < 50))
        for f in TOP_FIELDS:
            prev, obs = prof['top'][f], top[f]
            dec = DEC.get(f, 1)
            off = abs(obs - prev) > TOL[f]
            rows.append(dict(pitch=None, field=f, tsx_field=f, previous=prev, observed=round(float(obs), 2), tolerance=TOL[f], within=not off,
                             corrected=round(float(obs), dec) if off else None, basis=BASIS[f], sample=samples[f], small_sample=False))
        if apply:
            new_tsx = write_back(new_tsx, key, rows)
        # What the source holds now, and whether any value is still outside its tolerance.
        now = read_profiles(new_tsx)[key]
        for r in rows:
            r['current'] = now['top'][r['tsx_field']] if r['pitch'] is None else now['arsenal'][r['pitch']][r['tsx_field']]
            r['open'] = abs(r['current'] - r['observed']) > r['tolerance'] + 0.051
        result['players'][key] = dict(checked=len(rows), outside=sum(not r['within'] for r in rows),
                                      corrected=sum(r['corrected'] is not None for r in rows), open=sum(r['open'] for r in rows), rows=rows)
    (B.DATA / 'profile_audit.json').write_text(json.dumps(result, indent=1, ensure_ascii=False))
    if apply:
        TSX.write_text(new_tsx)
        ts = ('// Generated by profile_audit.py from data/arsenal/profile_audit.json. Do not edit by hand.\n'
              'export interface ProfileAuditRow { pitch: string | null; field: string; previous: number; current: number; observed: number; tolerance: number; '
              'within: boolean; corrected: number | null; open: boolean; basis: string; sample: string; small_sample: boolean }\n'
              'export interface ProfileAuditPlayer { checked: number; outside: number; corrected: number; open: number; rows: ProfileAuditRow[] }\n'
              'export const PROFILE_AUDIT: { source: string; fields_not_checked: string[]; players: Record<string, ProfileAuditPlayer> } = '
              + json.dumps({k: v for k, v in result.items()} | {'players': {k: {**p, 'rows': [{x: r[x] for x in ('pitch', 'field', 'previous', 'current', 'observed', 'tolerance', 'within', 'corrected', 'open', 'basis', 'sample', 'small_sample')} for r in p['rows']]} for k, p in result['players'].items()}},
                           indent=1, ensure_ascii=False) + ';\n')
        (ROOT / 'src' / 'profileAudit.ts').write_text(ts)
    return result


def write_back(tsx, key, rows):
    start = tsx.index(f'  {key}: {{')
    end = tsx.index('\n  },\n', start)
    block = tsx[start:end]
    for r in rows:
        if r['corrected'] is None:
            continue
        val = r['corrected']
        txt = (f"{val:.2f}" if r['field'] == 'rv100' else f"{val:.1f}")
        if r['pitch'] is None:
            block, n = re.subn(rf'(\n    {r["tsx_field"]}: )[-\d.]+,', rf'\g<1>{txt},', block, count=1)
        else:
            pat = rf'(\{{ name: "{re.escape(r["pitch"])}",[^}}]*?\b{r["tsx_field"]}: )[-\d.]+'
            block, n = re.subn(pat, rf'\g<1>{txt}', block, count=1)
        assert n == 1, (key, r['pitch'], r['field'])
    return tsx[:start] + block + tsx[end:]


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    res = audit(ap.parse_args().apply)
    for k, p in res['players'].items():
        print(k, f"{p['checked']} checked, {p['outside']} outside tolerance in 3.2, {p['corrected']} corrected, {p['open']} still open")
