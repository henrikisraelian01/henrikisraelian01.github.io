"""Christian Scott 2027 breakout case, built on the cleaned Statcast file."""
import json
import numpy as np
import pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent
OUT = str(HERE / 'output') + '/'

c = pd.read_csv(OUT + 'scott_statcast_reconciled.csv', low_memory=False, parse_dates=['game_date'])
c = c.copy()
c['hb'] = c.api_break_x_arm * 12; c['ivb'] = c.pfx_z * 12
p = c[c.dq_pitch_metrics_ok]
SW = ['swinging_strike', 'swinging_strike_blocked', 'foul', 'foul_tip', 'hit_into_play', 'foul_bunt', 'missed_bunt']
WH1 = ['swinging_strike', 'swinging_strike_blocked']
WH2 = WH1 + ['foul_tip']
AB_X = ['walk', 'hit_by_pitch', 'sac_fly', 'sac_bunt', 'catcher_interf', 'intent_walk']
HITS = {'single': 1, 'double': 2, 'triple': 3, 'home_run': 4}


def stats(z):
    sw = z.description.isin(SW); out = z.zone.between(11, 14)
    pa = z[z.events.notna()]
    ab = pa[~pa.events.isin(AB_X)]
    h = ab.events.isin(HITS).sum(); tb = ab.events.map(HITS).fillna(0).sum()
    bbe = z[z.dq_bbe]
    xw_num = pa.estimated_woba_using_speedangle.fillna(pa.woba_value).where(pa.description.eq('hit_into_play'), pa.woba_value).sum()
    mv = z[~z.get('dq_movement_low_confidence', pd.Series(False, index=z.index)).astype(bool)]
    return dict(n=len(z), velo=z.release_speed.mean(), vmax=z.release_speed.max(), spin=z.release_spin_rate.mean(), hb=mv.hb.mean(), ivb=mv.ivb.mean(),
                ext=z.release_extension.mean(), whiff1=z.description.isin(WH1).sum() / max(sw.sum(), 1) * 100,
                whiff2=z.description.isin(WH2).sum() / max(sw.sum(), 1) * 100, chase=(sw & out).sum() / max(out.sum(), 1) * 100,
                zone=z.zone.between(1, 9).mean() * 100, csw=z.description.isin(WH2 + ['called_strike']).mean() * 100,
                pa=len(pa), ab=len(ab), h=int(h), k=int(pa.events.isin(['strikeout', 'strikeout_double_play']).sum()),
                ba=h / max(len(ab), 1), slg=tb / max(len(ab), 1), xwoba=xw_num / max(pa.woba_denom.sum(), 1),
                bbe=len(bbe), ev=bbe[~bbe.dq_bunt].launch_speed.mean(), hard=(bbe.launch_speed >= 95).mean() * 100,
                barrel=(bbe.launch_speed_angle == 6).mean() * 100, gb=(bbe.bb_type == 'ground_ball').mean() * 100,
                hr=int(pa.events.eq('home_run').sum()))


S = {}
for yr, z in p.groupby('game_year'):
    S[int(yr)] = {'all': stats(z), 'mix': {t: stats(g) for t, g in z.groupby('pitch_type')}}
    S[int(yr)]['usage'] = (z.pitch_type.value_counts(normalize=True) * 100).round(1).to_dict()

# first-pitch strikes and early-count control
def fps(z):
    f = z[z.pitch_number == 1]
    return (~f.description.isin(['ball', 'blocked_ball', 'hit_by_pitch', 'automatic_ball', 'pitchout'])).mean() * 100

for yr, z in c.groupby('game_year'):
    S[int(yr)]['fps'] = fps(z)
    S[int(yr)]['p_per_pa'] = len(z[z.dq_pitch_metrics_ok]) / z.events.notna().sum()

# 2026 by month: walks, strikeouts, usage, velo
z26 = c[c.game_year == 2026].copy()
z26['m'] = z26.game_date.dt.month
mon = []
for m, z in z26.groupby('m'):
    pa = z[z.events.notna()]; pz = z[z.dq_pitch_metrics_ok]
    mon.append(dict(month=int(m), starts=int(z.game_pk.nunique()), pa=len(pa), k=round(pa.events.isin(['strikeout', 'strikeout_double_play']).mean() * 100, 1),
                    bb=round(pa.events.isin(['walk', 'intent_walk']).mean() * 100, 1), fps=round(fps(z), 1),
                    ff_velo=round(pz[pz.pitch_type == 'FF'].release_speed.mean(), 1), p_per_pa=round(len(pz) / len(pa), 2),
                    fc=round((pz.pitch_type == 'FC').mean() * 100, 1), st=round((pz.pitch_type == 'ST').mean() * 100, 1),
                    cu=round((pz.pitch_type == 'CU').mean() * 100, 1)))
S['month'] = mon
# walk rate without the April 23 debut
deb = z26.game_date.min()
pa_nd = z26[(z26.game_date > deb) & z26.events.notna()]
S['bb_ex_debut'] = round(pa_nd.events.isin(['walk', 'intent_walk']).mean() * 100, 1)
S['k_ex_debut'] = round(pa_nd.events.isin(['strikeout', 'strikeout_double_play']).mean() * 100, 1)
# per start workload
gs = z26.groupby('game_pk').agg(p=('dq_pitch_metrics_ok', 'sum'), pa=('events', lambda s: s.notna().sum()))
S['per_start'] = dict(pitches=round(gs.p.mean(), 1), pa=round(gs.pa.mean(), 1), max_p=int(gs.p.max()))
outs_per_pa = 330 / 474
S['scenario'] = []
for ppa in [4.14, 4.0, 3.9, 3.8]:
    for pitches in [85, 90, 95]:
        bf = pitches / ppa; ip = bf * outs_per_pa / 3
        S['scenario'].append(dict(ppa=ppa, pitches=pitches, ip_start=round(ip, 2), ip_30=round(ip * 30, 0), ip_32=round(ip * 32, 0)))
# movement points for charts
pts = p[p.pitch_type.isin(['FF', 'SI', 'FC', 'SL', 'ST', 'CU', 'FS'])][['game_year', 'pitch_type', 'hb', 'ivb', 'release_speed']].round(1)
pts.to_csv(OUT + 'movement_points.csv', index=False)
json.dump(S, open(OUT + 'breakout.json', 'w'), indent=1, default=float)

fmt = lambda x: round(x, 3) if isinstance(x, float) else x
for yr in (2024, 2026):
    print(yr, {k: fmt(v) for k, v in S[yr]['all'].items()}, 'fps', round(S[yr]['fps'], 1), 'P/PA', round(S[yr]['p_per_pa'], 2))
    print(pd.DataFrame(S[yr]['mix']).T[['n', 'velo', 'vmax', 'spin', 'hb', 'ivb', 'whiff2', 'chase', 'ab', 'h', 'k', 'ba', 'slg', 'xwoba']].round(3).to_string())
    print('usage', S[yr]['usage'])
print(pd.DataFrame(mon).to_string())
print('ex debut BB', S['bb_ex_debut'], 'K', S['k_ex_debut'], 'per start', S['per_start'])
print(pd.DataFrame(S['scenario']).to_string())
