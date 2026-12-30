"""Reproducible numbers for the four player development case studies (December 2026).

Run from the PlayerDevelopmentPlatform_v3_5 folder:
    python case_studies.py            -> prints every figure and writes case_studies.json

Inputs are the platform's own files:
    data/prospects/payload.json                      prospect lab payload (3.5 build)
    data/milb/MLB_pitching_2006-2026.csv.gz          MLB Stats API season totals
    data/arsenal/savant/seven_pitchers_2024_2026.csv.gz  Baseball Savant pitch-level file
    data/arsenal/league.json                         league Statcast rates by season
"""
import json
import numpy as np
import pandas as pd

P = json.load(open('data/prospects/payload.json'))
LV = P['meta']['levels']
TEAMS = P['team_names']
COMPS = P['comps']
BY_NAME = {r['n']: r for r in P['players']}
PCT = {k: [d[1] for d in v] for k, v in P['pct_defs'].items()}
BIN_LAB = ['2+ younger', '1-2 younger', '0-1 younger', '0-1 older', '1-2 older', '2+ older']
TIER_LAB = ['bottom third', 'middle third', 'top third']
STATE = ['out of affiliated ball', 'same or lower level', 'up one level', 'up two or more', 'MLB']
OUT = {}


def hitter_rows(r):
    out = []
    for h in r['h']:
        season, lv, team, age, n, k, bb, iso, babip, obp, slg, opsp, hr, sb, ar = h
        out.append(dict(season=season, level=LV[str(lv)], team=TEAMS[team], age=age, pa=n,
                        k=k / 10, bb=bb / 10, iso=iso / 1000, babip=None if babip is None else babip / 1000,
                        avg=None if slg is None or iso is None else round((slg - iso) / 1000, 3),
                        obp=obp / 1000, slg=slg / 1000, ops_plus=opsp, hr=hr, sb=sb, age_rel=ar / 10))
    return out


def probs(r):
    return {k: dict(p=v[0] / 10, lo=v[1] / 10, hi=v[2] / 10) for k, v in r.get('pr', {}).items()}


def risk(r):
    return dict(zip(['exit', 'decline', 'breakout'], [None if v is None else v / 10 for v in r['rk']]))


def pct(r):
    return dict(zip(PCT[r['k']], r['pc']))


def comps(r):
    rows = []
    for ci, sim in r['cp']:
        c = COMPS[ci]
        rows.append(dict(name=c[0], season=c[1], level=LV[str(c[2])], age=c[3], pa=c[4], k=c[5] / 10, bb=c[6] / 10,
                         iso=c[7] / 1000, ops_plus=c[8], first_mlb=c[9], mlb_pa=c[10], similarity=sim,
                         next=c[12], mlb2=c[13], sustain=c[14], path=c[15]))
    return rows


def mle(r):
    m = r.get('ml')
    if not m:
        return None
    return dict(level=LV[str(m[0])], k=m[2] / 10, bb=m[3] / 10, iso=m[4] / 1000, avg=m[5] / 1000, obp=m[6] / 1000, slg=m[7] / 1000)


def pathway(r):
    kind = r['k']
    ab, tr = r['tg']
    key = f"{r['lv']}|{ab}|{tr}"
    pw = P['dev']['pathways'][kind].get(key)
    if not pw:
        return None
    n = pw[0]
    return dict(key=key, level=LV[str(r['lv'])], age_bin=BIN_LAB[ab], tier=TIER_LAB[tr], n=n,
                offsets={off + 1: dict(zip(STATE, [round(100 * c / sum(cnt), 1) for c in cnt]))
                         for off, cnt in enumerate(pw[1:])})


def baseline(r):
    ab = r['tg'][0]
    for row in P['hist_rates'][r['k']]:
        if row['level'] == LV[str(r['lv'])] and row['bin'] == BIN_LAB[ab]:
            return row
    return None


def bench(kind, metric, level):
    """60th percentile of the 2026 distribution at a level (index 11 of the 5..95 list)."""
    q = P['dev']['bench'][kind][metric][str(level)]
    return dict(p40=q[7], p50=q[9], p60=q[11], p75=q[14])


def player_card(name):
    r = BY_NAME[name]
    return dict(id=r['id'], org=r['o'], level=LV[str(r['lv'])], age=r['a'], age_rel=r['ar'] / 100, pos=r['pos'],
                pa_top=r['nt'], pa_all=r['na'], flags=r['f'], probs=probs(r), risk=risk(r), pct=pct(r),
                history=hitter_rows(r) if r['k'] == 'h' else r['h'], mlb=r['m'], comps=comps(r), mle=mle(r),
                pathway=pathway(r), baseline=baseline(r), priorities=r['fl'])


# ----------------------------------------------------------------------------- case 1: Cesarini (CLE)
c1 = player_card('Ryan Cesarini')
rel = P['meta']['reliability']['h']
c1['weights_184'] = {m: round(184 / (184 + rel[m]['k0']), 2) for m in ('k', 'bb', 'iso', 'babip', 'ops')}
c1['bench_AAA'] = {m: bench('h', m, 5) for m in ('k', 'bb', 'iso')}
c1['bench_AA'] = {m: bench('h', m, 4) for m in ('k', 'bb', 'iso')}
h26 = [x for x in c1['history'] if x['season'] == 2026]
pa = sum(x['pa'] for x in h26)
c1['k_2026_combined'] = round(sum(x['k'] * x['pa'] for x in h26) / pa, 1)
c1['career_pa'] = sum(x['pa'] for x in c1['history'])
ev = json.load(open('data/prospects/model_evaluation.json'))
c1['eval_next'] = ev['h']['next']['test']['auc'] | {'n': ev['h']['next']['test']['n']}
c1['eval_mlb2'] = ev['h']['mlb2']['test']['auc'] | {'n': ev['h']['mlb2']['test']['n']}
OUT['case1'] = c1

# ----------------------------------------------------------------------------- case 2: Wilken (MIL)
c2 = player_card('Brock Wilken')
elig = [r for r in P['players'] if r['k'] == 'h' and r['rk'][2] is not None]
brk = np.array([r['rk'][2] / 10 for r in elig])
c2['breakout_rank'] = int((brk > c2['risk']['breakout']).sum() + 1)
c2['breakout_n'] = len(elig)
c2['breakout_median'] = float(np.median(brk))
c2['breakout_p90'] = float(np.percentile(brk, 90))
hist = np.histogram(brk, bins=[0, 2, 4, 6, 8, 10, 12, 15, 20, 25, 30])
c2['breakout_hist'] = dict(edges=hist[1].tolist(), counts=hist[0].tolist())
c2['breakout_eval'] = P['dev']['eval']['h']['breakout']['test']
c2['top10'] = [(r['n'], r['o'], LV[str(r['lv'])], r['rk'][2] / 10) for r in sorted(elig, key=lambda r: -r['rk'][2])[:10]]
# BABIP: how much of a 543 PA BABIP is signal
w = 543 / (543 + rel['babip']['k0'])
lg = [x for x in P['level_league']['h'] if x[0] == 2026 and x[1] == 5] if isinstance(P['level_league']['h'], list) else None
c2['babip_weight'] = round(w, 2)
OUT['case2'] = c2

# ----------------------------------------------------------------------------- case 3: Mets middle infield
group = ['Jefferson Rojas', 'Émilien Pitre', 'Marco Vargas', 'Mitch Voit', 'Sammy Stafura', 'Ronny Mauricio']
OUT['case3'] = {n: player_card(n) for n in group}
dep = P['dev']['depth']
OUT['case3_mlb'] = [x for x in dep['hitters'] if x[0] == 'NYM' and x[3] in ('MI', 'CI')]
OUT['case3_pos_ops'] = dep['pos_ops']

# ----------------------------------------------------------------------------- case 4: Ashcraft (CIN)
m = pd.read_csv('data/milb/MLB_pitching_2006-2026.csv.gz')
assert not m.duplicated(['player_id', 'season']).any()
m = m.assign(era=27 * m.earnedRuns / m.outs.where(m.outs > 0), k=m.strikeOuts / m.battersFaced, bb=m.baseOnBalls / m.battersFaced, rp=(m.gamesStarted / m.gamesPitched) < 0.2)
a = m[m.player_id == 668933][['season', 'battersFaced', 'inningsPitched', 'k', 'bb', 'era', 'gamesStarted', 'gamesPitched']]
OUT['case4_mlb'] = a.round(4).to_dict('records')
nx = m[['player_id', 'season', 'battersFaced', 'k', 'bb', 'era']].copy()
prev = nx.assign(season=nx.season + 1)
nxt = nx.assign(season=nx.season - 1)
t = m.merge(prev, on=['player_id', 'season'], suffixes=('', '_p')).merge(nxt, on=['player_id', 'season'], how='left', suffixes=('', '_n'))
t = t[(t.season <= 2025) & ~t.season.isin([2020, 2021]) & t.rp & (t.battersFaced >= 130) & (t.battersFaced_p >= 200)]
spike = t[((t.bb - t.bb_p) >= 0.05) & (t.k >= 0.24)]
pitched = spike[spike.battersFaced_n >= 100]
OUT['case4_hist'] = dict(
    n=int(len(spike)), seasons=[int(spike.season.min()), int(spike.season.max())],
    pitched_next=int(len(pitched)), under100_next=int((spike.battersFaced_n.fillna(0) < 100).sum()),
    bb_t=round(float(spike.bb.median()) * 100, 1), bb_prev=round(float(spike.bb_p.median()) * 100, 1),
    bb_next_median=round(float(pitched.bb_n.median()) * 100, 1),
    back_within_2=int(((pitched.bb_n - pitched.bb_p) <= 0.02).sum()),
    still_up_4=int(((pitched.bb_n - pitched.bb_p) >= 0.04).sum()),
    era_t=round(float(spike.era.median()), 2), era_next=round(float(pitched.era_n.median()), 2),
    era_t_pitched=round(float(pitched.era.median()), 2), bb_t_pitched=round(float(pitched.bb.median()) * 100, 1),
    bb_prev_pitched=round(float(pitched.bb_p.median()) * 100, 1),
    buckets=dict(back_to_normal=int(((pitched.bb_n - pitched.bb_p) <= 0.02).sum()),
                 partly_back=int((((pitched.bb_n - pitched.bb_p) > 0.02) & ((pitched.bb_n - pitched.bb_p) < 0.04)).sum()),
                 still_high=int(((pitched.bb_n - pitched.bb_p) >= 0.04).sum()),
                 under_100=int((spike.battersFaced_n.fillna(0) < 100).sum())))
OUT['case4_hist_rows'] = spike[['player_id', 'player_name', 'season', 'bb_p', 'bb', 'bb_n', 'battersFaced_n']].round(3).to_dict('records')

s = pd.read_csv('data/arsenal/savant/seven_pitchers_2024_2026.csv.gz')
s = s[s.pitcher == 668933].copy()
s['date'] = pd.to_datetime(s.game_date)
s['period'] = np.where(s.game_year < 2026, s.game_year.astype(str), np.where(s.date.dt.month <= 5, '2026 Mar-May', '2026 Sep'))
SWING = {'swinging_strike', 'swinging_strike_blocked', 'foul', 'foul_tip', 'hit_into_play', 'foul_bunt', 'missed_bunt', 'bunt_foul_tip'}
WHIFF = {'swinging_strike', 'swinging_strike_blocked', 'missed_bunt'}
s['inzone'] = s.zone.between(1, 9)
s['swing'] = s.description.isin(SWING)
s['whiff'] = s.description.isin(WHIFF)
s['pa_end'] = s.events.notna() & (s.events != 'truncated_pa')
s['walk'] = s.events.isin(['walk'])
s['so'] = s.events.isin(['strikeout', 'strikeout_double_play'])
s['first'] = (s.balls == 0) & (s.strikes == 0)
s['first_strike'] = s['first'] & (s.description != 'ball') & (s.description != 'blocked_ball') & (s.description != 'hit_by_pitch')


def summarize(g):
    pa = g.pa_end.sum()
    out = dict(pitches=int(len(g)), pa=int(pa), bb=round(100 * g.walk.sum() / pa, 1), k=round(100 * g.so.sum() / pa, 1),
               zone=round(100 * g.inzone.mean(), 1), first_strike=round(100 * g.first_strike.sum() / g['first'].sum(), 1),
               chase=round(100 * g[~g.inzone].swing.mean(), 1), whiff=round(100 * g[g.swing].whiff.sum() / g.swing.sum(), 1),
               xwoba_con=round(float(g.estimated_woba_using_speedangle.mean()), 3))
    for pt in ('FC', 'SL'):
        q = g[g.pitch_type == pt]
        out[pt] = dict(n=int(len(q)), velo=round(float(q.release_speed.mean()), 1), zone=round(100 * q.inzone.mean(), 1),
                       usage=round(100 * len(q) / len(g), 1))
    out['rel_x'] = round(float(g.release_pos_x.mean()), 2)
    out['rel_z'] = round(float(g.release_pos_z.mean()), 2)
    out['rel_z_sd'] = round(float(g.release_pos_z.std()), 3)
    out['rel_x_sd'] = round(float(g.release_pos_x.std()), 3)
    out['ext'] = round(float(g.release_extension.mean()), 2)
    out['arm'] = round(float(g.arm_angle.mean()), 1) if g.arm_angle.notna().any() else None
    return out


OUT['case4_periods'] = {p: summarize(g) for p, g in s.groupby('period')}
s['ym'] = s.date.dt.strftime('%Y-%m')
mon = []
for ym, g in s.groupby('ym'):
    fc, sl = g[g.pitch_type == 'FC'], g[g.pitch_type == 'SL']
    mon.append(dict(month=ym, pitches=int(len(g)), fc=round(float(fc.release_speed.mean()), 1) if len(fc) else None,
                    sl=round(float(sl.release_speed.mean()), 1) if len(sl) else None, zone=round(100 * g.inzone.mean(), 1),
                    bb=round(100 * g.walk.sum() / max(g.pa_end.sum(), 1), 1), pa=int(g.pa_end.sum())))
OUT['case4_months'] = mon
L = json.load(open('data/arsenal/league.json'))
OUT['case4_league_rates'] = L['rates']
c4p = BY_NAME['Graham Ashcraft']
OUT['case4_milb'] = c4p['h']

json.dump(OUT, open('case_studies.json', 'w'), indent=1, default=str, ensure_ascii=False)


# ----------------------------------------------------------------------------- case 2 add-on: what a normal BABIP would have done
d = pd.read_csv('data/milb/MiLB_hitting_2006-2026.csv.gz')


def babip_of(g):
    return (g.hits.sum() - g.homeRuns.sum()) / (g.atBats.sum() - g.strikeOuts.sum() - g.homeRuns.sum() + g.sacFlies.sum())


w26 = d[(d.player_id == 694385) & (d.season == 2026) & (d.level == 'AAA')].iloc[0]
lg_babip = babip_of(d[(d.level == 'AAA') & (d.season == 2026)])
career = babip_of(d[d.player_id == 694385])
bip = w26.atBats - w26.strikeOuts - w26.homeRuns + w26.sacFlies
wt = OUT['case2']['babip_weight']
adj = {}
for label, target in (('career', career), ('shrunk_to_league', lg_babip + wt * (((w26.hits - w26.homeRuns) / bip) - lg_babip))):
    extra = (target - (w26.hits - w26.homeRuns) / bip) * bip      # extra singles
    h, ab, pa = w26.hits + extra, w26.atBats, w26.plateAppearances
    obp = (h + w26.baseOnBalls + w26.hitByPitch) / (ab + w26.baseOnBalls + w26.hitByPitch + w26.sacFlies)
    slg = (w26.totalBases + extra) / ab
    adj[label] = dict(babip=round(float(target), 3), extra_hits=round(float(extra), 1), avg=round(float(h / ab), 3), obp=round(float(obp), 3), slg=round(float(slg), 3))
OUT['case2_babip'] = dict(lg_babip=round(float(lg_babip), 3), career=round(float(career), 3), bip=int(bip),
                          actual=dict(avg=float(w26.avg), obp=float(w26.obp), slg=float(w26.slg)), adjusted=adj)
json.dump(OUT, open('case_studies.json', 'w'), indent=1, default=str, ensure_ascii=False)
print(json.dumps(OUT['case2_babip'], indent=1))
