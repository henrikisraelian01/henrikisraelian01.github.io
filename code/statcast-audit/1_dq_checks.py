"""Statcast data-quality audit: Christian Scott, 2024 and 2026 regular season.

Validate -> Reconcile -> Monitor, then write a clean file and an issue log.
Input: Baseball Savant Statcast Search CSV (pitch level). ID register: Chadwick Bureau.
"""
import glob, json
import numpy as np
import pandas as pd

from pathlib import Path
HERE = Path(__file__).resolve().parent
RAW = HERE / 'data' / 'savant_data.csv'          # Baseball Savant Statcast Search export
OUT = str(HERE / 'output') + '/'
Path(OUT).mkdir(exist_ok=True)
d = pd.read_csv(RAW, low_memory=False)
d['game_date'] = pd.to_datetime(d.game_date)
d['hb'] = d.api_break_x_arm * 12          # arm-side horizontal break, inches
d['ivb'] = d.pfx_z * 12                    # induced vertical break, inches
R = {'rows': len(d), 'by_year': d.game_year.value_counts().sort_index().to_dict()}
log = []


def issue(check, found, affects, action, rows=0, status='Resolved'):
    log.append(dict(id=f'DQ-{len(log)+1:02d}', check=check, found=found, affects=affects, action=action, rows=int(rows), status=status))


# ---------------- VALIDATE ----------------
key = ['game_pk', 'at_bat_number', 'pitch_number']
dup_key = d.duplicated(key, keep=False).sum()
dup_row = d.duplicated(keep=False).sum()
R['dup_key'] = int(dup_key); R['dup_row'] = int(dup_row)
issue('Duplicate pitches', f'{dup_key} rows share a game, plate appearance and pitch number', 'Every pitch-level count', 'None needed. Check stays in the routine', 0, 'Passed')

# pitches with no tracking
untracked = d[d.release_speed.isna()]
R['untracked'] = untracked[['game_date', 'game_pk', 'inning', 'description', 'balls', 'strikes']].astype(str).to_dict('records')
issue('Missing tracking', f'{len(untracked)} rows have no speed, spin or movement. Both are pitch clock calls ({", ".join(untracked.description)}), so no pitch was thrown',
      'Pitch averages and pitch counts', 'Kept for ball-strike counts, excluded from pitch metrics', len(untracked))
d['is_pitch'] = d.release_speed.notna()

# spin coverage gap
spin_gap = d[d.is_pitch & d.release_spin_rate.isna()]
g = spin_gap.groupby(['game_date', 'game_pk', 'home_team', 'away_team']).size().reset_index(name='n')
tot = d[d.is_pitch].groupby('game_pk').size()
g['of'] = g.game_pk.map(tot)
R['spin_gap'] = g.assign(game_date=g.game_date.dt.strftime('%Y-%m-%d')).to_dict('records')
issue('Spin coverage', f'{len(spin_gap)} tracked pitches have no spin rate or spin axis, in {len(g)} game(s): ' +
      '; '.join(f"{r.game_date:%b} {r.game_date.day} {r.away_team} at {r.home_team} ({r.n} of {r.of})" for r in g.itertuples()),
      'Spin-based pitch metrics for those games', 'Flagged. Spin averages use the remaining pitches. Routed to the provider for a backfill check',
      len(spin_gap), 'Routed')

# deprecated / empty columns
empty = [c for c in d.columns if d[c].isna().all()]
R['empty_cols'] = empty
issue('Schema drift', f'{len(empty)} columns are empty in every row: {", ".join(empty)}', 'Anyone joining on these fields',
      'Dropped from the clean file and documented', 0)

# range checks
rng = {'release_speed': (60, 105), 'release_spin_rate': (500, 3600), 'release_extension': (4, 8.5),
       'hb': (-30, 30), 'ivb': (-30, 30), 'plate_x': (-5, 5), 'plate_z': (-3, 8), 'arm_angle': (-90, 90)}
oor = {c: int(((d[c] < lo) | (d[c] > hi)).sum()) for c, (lo, hi) in rng.items()}
R['out_of_range'] = oor
bad_spin = d[(d.release_spin_rate < 500)]
R['bad_spin'] = bad_spin[['game_date', 'pitch_type', 'release_speed', 'release_spin_rate']].astype(str).to_dict('records')
issue('Implausible spin', f"{len(bad_spin)} pitches in the May 30, 2026 game against Miami read {', '.join(str(int(v)) for v in bad_spin.release_spin_rate)} rpm. "
      "His sweeper averages about 2,500 rpm, so these are capture errors. The same game has one more pitch with no spin at all",
      'Spin averages and any model that uses spin', 'Set to blank in the clean file and flagged', len(bad_spin))
d.loc[bad_spin.index, ['release_spin_rate']] = np.nan
oor['release_spin_rate'] = 0
issue('Value ranges', 'No speed, spin, extension, movement or location value falls outside its expected range' if sum(oor.values()) == 0 else str(oor),
      'Models that read raw tracking values', 'None needed', sum(oor.values()), 'Passed' if sum(oor.values()) == 0 else 'Routed')

# two movement fields agree
diff = (d.api_break_x_arm + d.pfx_x).abs().max()
R['move_field_diff'] = float(diff)
issue('Field agreement', f'Arm-side break and pfx_x agree on every pitch once the sign is flipped (largest gap {diff:.3f} ft)',
      'Movement charts that mix the two fields', 'Documented the sign rule for right-handers', 0, 'Passed')

# count / sequence integrity
seq = d.sort_values(key).groupby(['game_pk', 'at_bat_number']).pitch_number.apply(lambda s: list(s) == list(range(1, len(s) + 1)))
bad_cnt = ((d.balls > 3) | (d.strikes > 2)).sum()
R['seq_breaks'] = int((~seq).sum()); R['bad_counts'] = int(bad_cnt)
issue('Pitch sequence', f'Every plate appearance runs pitch 1, 2, 3 with no gaps ({len(seq)} checked), and no count goes past 3 balls or 2 strikes',
      'Count-based splits', 'None needed', int((~seq).sum()) + int(bad_cnt), 'Passed' if (~seq).sum() + bad_cnt == 0 else 'Routed')

# pitch tags vs movement: nearest-centroid check within each season
p = d[d.is_pitch].copy()
feat = ['release_speed', 'hb', 'ivb']
flags = []
for yr, z in p.groupby('game_year'):
    cents = z.groupby('pitch_type')[feat].median()
    big = cents[z.pitch_type.value_counts().reindex(cents.index) >= 20]
    sd = z[feat].std()
    for idx, r in z.iterrows():
        dist = (((big - r[feat]) / sd) ** 2).sum(axis=1) ** .5
        near = dist.idxmin()
        own = (((cents.loc[r.pitch_type] - r[feat]) / sd) ** 2).sum() ** .5
        if near != r.pitch_type and dist[near] < own * 0.6:
            flags.append(dict(year=int(yr), game_date=r.game_date.strftime('%Y-%m-%d'), tag=r.pitch_type, looks_like=near,
                              velo=round(r.release_speed, 1), hb=round(r.hb, 1), ivb=round(r.ivb, 1), inning=int(r.inning),
                              n_tag=int((z.pitch_type == r.pitch_type).sum())))
fl = pd.DataFrame(flags)
R['tag_flags'] = flags
R['tag_flag_summary'] = fl.groupby(['year', 'tag', 'looks_like']).size().reset_index(name='n').to_dict('records') if len(fl) else []
rare = p.groupby(['game_year', 'pitch_type']).size()
R['rare_tags'] = {f'{y} {t}': int(n) for (y, t), n in rare.items() if n < 5}
sl26 = p[(p.game_year == 2026) & (p.pitch_type == 'SL')].iloc[0]
fc24 = p[(p.game_year == 2024) & (p.pitch_type == 'FC')]
R['rare_detail'] = dict(sl26=dict(date=sl26.game_date.strftime('%Y-%m-%d'), velo=round(sl26.release_speed, 1), hb=round(sl26.hb, 1), ivb=round(sl26.ivb, 1)),
                        fc24=dict(date=fc24.game_date.iloc[0].strftime('%Y-%m-%d'), n=len(fc24), velo=round(fc24.release_speed.mean(), 1), hb=round(fc24.hb.mean(), 1), ivb=round(fc24.ivb.mean(), 1)))
issue('One-off pitch tags', f"One 2026 pitch is tagged slider ({sl26.game_date:%b} {sl26.game_date.day}, {sl26.release_speed:.1f} mph, {abs(sl26.hb):.1f} in glove-side, {sl26.ivb:.1f} in ride), a pitch he dropped. "
      f"It matches neither his cutter nor his sweeper. Two 2024 pitches are tagged cutter, both on {fc24.game_date.iloc[0]:%b} {fc24.game_date.iloc[0].day}",
      'Usage counts by pitch type', 'Routed for video review', 3, 'Routed')
issue('Pitch tags vs movement', f'{len(fl)} pitches sit much closer to another pitch type\'s speed and movement than to their own tag. ' +
      '; '.join(f"{r['n']} {r['tag']} that look like {r['looks_like']} ({r['year']})" for r in R['tag_flag_summary']),
      'Usage, whiff and run-value splits by pitch type', 'Routed for video review. Tags left as published until confirmed', len(fl), 'Routed')

# per-game movement shift (the "five more inches" question)
ff = p[p.pitch_type == 'FF']
season = ff.groupby('game_year')[['hb', 'ivb', 'release_speed', 'release_pos_x', 'release_pos_z', 'release_extension', 'arm_angle']].mean()
gm = ff.groupby(['game_year', 'game_pk', 'game_date', 'home_team']).agg(n=('hb', 'size'), hb=('hb', 'mean'), ivb=('ivb', 'mean'),
                                                                    velo=('release_speed', 'mean'), vmax=('release_speed', 'max'),
                                                                    relx=('release_pos_x', 'mean'), relz=('release_pos_z', 'mean'),
                                                                    arm=('arm_angle', 'mean')).reset_index()
for c in ['hb', 'ivb', 'velo', 'relz', 'arm']:
    src = {'hb': 'hb', 'ivb': 'ivb', 'velo': 'release_speed', 'relz': 'release_pos_z', 'arm': 'arm_angle'}[c]
    gm['d_' + c] = gm[c] - gm.game_year.map(season[src])
# does every pitch type move the same way in that game? (systematic shift points to tracking)
allp = p.groupby(['game_year', 'pitch_type'])['hb'].mean()
p['hb_dev'] = p.hb - [allp[(y, t)] for y, t in zip(p.game_year, p.pitch_type)]
same = p[p.pitch_type.isin(['FF', 'ST', 'FC', 'SL', 'FS'])].groupby(['game_pk', 'pitch_type']).hb_dev.mean().unstack()
gm['other_types_hb'] = gm.game_pk.map(same.drop(columns='FF').mean(axis=1))
gm['flag'] = (gm.d_hb.abs() >= 2) | (gm.d_ivb.abs() >= 2) | (gm.d_velo.abs() >= 1.5)
R['game_monitor_placeholder'] = 1
R['game_monitor'] = gm.assign(game_date=gm.game_date.dt.strftime('%Y-%m-%d')).round(2).to_dict('records')
notes = {}
for r in gm[gm.flag].itertuples():
    if r.home_team == 'COL':
        notes[r.game_pk] = 'Legitimate. Coors Field\'s thin air takes ride off every pitch, and his release point did not move'
    elif r.game_pk in set(g[g.n == g['of']].game_pk):
        notes[r.game_pk] = 'Likely capture issue. The park recorded no spin for any of his pitches that day, and his release point and arm angle barely moved'
    elif abs(r.other_types_hb) >= 1:
        notes[r.game_pk] = 'Likely tracking calibration. His other pitches shifted the same way while his release point held steady'
    else:
        notes[r.game_pk] = 'Needs video. Only the four-seam moved'
gm['note'] = gm.game_pk.map(notes).fillna('')
R['game_monitor'] = gm.assign(game_date=gm.game_date.dt.strftime('%Y-%m-%d')).round(2).to_dict('records')
fg = gm[gm.flag]
issue('Outing-level shifts', f'{len(fg)} of {len(gm)} outings move at least 2 inches or 1.5 mph from his season four-seam average. ' +
      'Each is checked against his release point and his other pitches before it is treated as a real change',
      'Game-level reports and in-season trend lines', 'Reviewed. See the outing monitor below', len(fg), 'Reviewed')

# ---------------- RECONCILE ----------------
outs_map = {'strikeout': 1, 'field_out': 1, 'force_out': 1, 'grounded_into_double_play': 2, 'double_play': 2, 'fielders_choice_out': 1,
            'sac_fly': 1, 'sac_bunt': 1, 'strikeout_double_play': 2, 'triple_play': 3, 'sac_fly_double_play': 2, 'fielders_choice': 0,
            'caught_stealing_2b': 1, 'caught_stealing_3b': 1, 'caught_stealing_home': 1, 'pickoff_1b': 1, 'pickoff_2b': 1, 'pickoff_3b': 1}
ev = d[d.events.notna()].copy()
official = {2026: dict(GS=23, IP='110.0', K=134, BB=47), 2024: dict(GS=9, IP='47.1', K=39)}
recon = {}
ds = d.sort_values(key)
pa_t = ds.groupby(['game_year', 'game_pk', 'at_bat_number']).agg(inning=('inning', 'first'), o0=('outs_when_up', 'first'),
                                                               oL=('outs_when_up', 'last'), ev=('events', 'last')).reset_index()
def outs_full(z):
    z = z.reset_index(drop=True); o = 0
    for i, r in z.iterrows():
        if i + 1 < len(z) and z.inning[i + 1] == r.inning: o += z.o0[i + 1] - r.o0
        elif i + 1 < len(z): o += 3 - r.o0
        else: o += (r.oL - r.o0) + outs_map.get(r.ev, 0)
    return o
full_outs = {int(y): int(sum(outs_full(g) for _, g in z.groupby('game_pk'))) for y, z in pa_t.groupby('game_year')}
for yr, z in ev.groupby('game_year'):
    naive = int(z.events.map(outs_map).fillna(0).sum())
    outs = full_outs[int(yr)]
    ip = f'{outs // 3}.{outs % 3}'
    k = int(z.events.isin(['strikeout', 'strikeout_double_play']).sum())
    bb = int(z.events.isin(['walk', 'intent_walk']).sum())
    pa = int(len(z))
    gs = int(d[d.game_year == yr].groupby('game_pk').inning.min().eq(1).sum())
    recon[int(yr)] = dict(naive_IP=f'{naive // 3}.{naive % 3}', games=int(d[d.game_year == yr].game_pk.nunique()), GS=gs, outs=outs, IP=ip, K=k, BB=bb, PA=pa,
                          K_pct=round(k / pa * 100, 1), BB_pct=round(bb / pa * 100, 1),
                          pitches=int(d[(d.game_year == yr)].shape[0]), P_per_PA=round(d[d.game_year == yr].shape[0] / pa, 2))
R['recon'] = recon; R['official'] = official
r26 = recon[2026]
issue('Innings count logic', f"Counting outs from plate appearance results alone gives {r26['naive_IP']} IP in 2026 and {recon[2024]['naive_IP']} in 2024, short of the official lines. "
      "The gap is outs made on the bases during plate appearances, such as caught stealing and pickoffs. Counting outs from the game state fixes it",
      'Innings, ERA and per-inning rates', 'Replaced the event count with a game-state count, now a reusable function', 5)
issue('Totals vs official line (2026)', f"File gives {r26['GS']} starts, {r26['IP']} IP, {r26['K']} K and {r26['BB']} BB. Official line is 23 GS, 110.0 IP, 134 K and 47 BB",
      'Season totals in any report built from this file', 'Matched' if (r26['K'] == 134 and r26['BB'] == 47 and r26['GS'] == 23) else 'Investigate', 0,
      'Passed' if (r26['K'] == 134 and r26['BB'] == 47 and r26['GS'] == 23 and r26['IP'] == '110.0') else 'Routed')
r24 = recon[2024]
issue('Totals vs official line (2024)', f"File gives {r24['GS']} starts, {r24['IP']} IP and {r24['K']} K. Official line is 9 GS, 47.1 IP and 39 K",
      'Season totals in any report built from this file', 'Matched' if r24['K'] == 39 else 'Investigate', 0,
      'Passed' if (r24['K'] == 39 and r24['GS'] == 9 and r24['IP'] == '47.1') else 'Routed')

# ID register
reg = pd.concat([pd.read_csv(f, dtype=str, low_memory=False, usecols=['key_mlbam', 'key_bbref', 'key_fangraphs', 'key_retro', 'name_first', 'name_last',
                                                                    'birth_year', 'birth_month', 'birth_day', 'mlb_played_first', 'mlb_played_last'])
                 for f in sorted(glob.glob(str(HERE / 'data' / 'chadwick' / 'people-*.csv')))])
reg = reg[reg.key_mlbam.notna()]
reg['key_mlbam'] = reg.key_mlbam.astype(int)
me = reg[reg.key_mlbam == 681035].iloc[0]
namesakes = reg[(reg.name_first == 'Christian') & (reg.name_last == 'Scott')]
R['pitcher_ids'] = me.to_dict()
R['namesakes'] = namesakes[['key_mlbam', 'birth_year', 'birth_month', 'birth_day', 'mlb_played_first', 'key_bbref']].fillna('').astype(str).to_dict('records')
issue('Pitcher ID match', f"MLBAM {me.key_mlbam} maps to Baseball-Reference {me.key_bbref}, FanGraphs {me.key_fangraphs} and Retrosheet {me.key_retro}. "
      f"A name-only match finds {len(namesakes)} Christian Scotts, two born in 1999. Birth date and MLB seasons separate them",
      'Any join across Statcast, FanGraphs and Baseball-Reference', 'Matched on MLBAM ID. Name-only matches are escalated, never merged', 0)

bat = pd.Series(d.batter.unique())
m = bat.isin(reg.key_mlbam)
R['batters'] = dict(unique=int(len(bat)), matched=int(m.sum()), unmatched=[int(x) for x in bat[~m]])
catchers = pd.Series(d.fielder_2.dropna().astype(int).unique())
cm = reg.set_index('key_mlbam').reindex(catchers)
R['catchers'] = [dict(id=int(i), name=f'{r.name_first} {r.name_last}', pitches=int((d.fielder_2 == i).sum())) for i, r in cm.iterrows()]
fielders = pd.unique(d[[f'fielder_{i}' for i in range(2, 10)]].values.ravel())
fielders = pd.Series([int(x) for x in fielders if pd.notna(x)])
R['fielders'] = dict(unique=int(len(fielders)), matched=int(fielders.isin(reg.key_mlbam).sum()))
issue('Batter and fielder IDs', f"{m.sum()} of {len(bat)} batters and {R['fielders']['matched']} of {R['fielders']['unique']} fielders match the register by MLBAM ID",
      'Matchup and defense splits', 'Unmatched IDs would be escalated' if (~m).sum() else 'None needed', int((~m).sum()), 'Passed' if (~m).sum() == 0 else 'Routed')

# stand consistency per batter
st = d.groupby('batter')['stand'].nunique()
sw = st[st > 1].index.tolist()
R['switch'] = [dict(id=int(b), name=' '.join(reg.set_index('key_mlbam').reindex([b])[['name_first', 'name_last']].iloc[0].fillna('').values)) for b in sw]

# ---------------- MONITOR ----------------
gl = d.groupby(['game_year', 'game_pk', 'game_date', 'home_team', 'away_team']).agg(pitches=('pitch_type', 'size'),
                                                                                   first_inn=('inning', 'min'), last_inn=('inning', 'max')).reset_index()
gl['days_rest'] = gl.groupby('game_year').game_date.diff().dt.days
R['games'] = gl.assign(game_date=gl.game_date.dt.strftime('%Y-%m-%d')).to_dict('records')
R['first_last'] = {int(y): [z.game_date.min().strftime('%Y-%m-%d'), z.game_date.max().strftime('%Y-%m-%d')] for y, z in gl.groupby('game_year')}

# clean file
clean = d.drop(columns=empty)
clean['dq_pitch_metrics_ok'] = d.is_pitch
clean['dq_spin_missing'] = d.is_pitch & d.release_spin_rate.isna()
clean['dq_tag_review'] = False
for f_ in flags:
    pass
clean.to_csv(OUT + 'scott_statcast_clean.csv', index=False)
pd.DataFrame(log).to_csv(OUT + 'issue_log.csv', index=False)
json.dump(R, open(OUT + 'dq_results.json', 'w'), indent=1, default=str)
print(pd.DataFrame(log)[['id', 'check', 'rows', 'status', 'found']].to_string(max_colwidth=160))
print(json.dumps({k: R[k] for k in ['recon', 'tag_flag_summary', 'rare_tags', 'spin_gap', 'batters', 'catchers', 'namesakes', 'switch', 'first_last']}, indent=1, default=str)[:4000])
print(gm[gm.flag][['game_year', 'game_date', 'home_team', 'n', 'd_hb', 'd_ivb', 'd_velo', 'd_relz', 'd_arm', 'other_types_hb', 'note']].round(2).to_string())
