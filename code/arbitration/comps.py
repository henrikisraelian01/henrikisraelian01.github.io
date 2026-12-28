"""Comparable-player finder for salary arbitration.

The 2022-26 Basic Agreement (Article VI(E)(10)) tells panels to weigh the
player's platform season, the length and consistency of his career, his past
pay and the salaries of comparable players. For players with fewer than five
years of service, panels look at players no more than one service class
above. Only publicly available statistics are admissible, and Statcast data
is excluded. This finder follows those rules.

1. Comparables come from the same role (hitter, starter or reliever) and the
   same service class. A player's class is his full years of service.
2. Players with a prior arbitration salary are matched to other repeat cases and
   valued as a raise over last year. First-time cases are matched to other
   first-time cases and valued on salary.
3. Similarity uses traditional platform and career statistics, scaled within
   each role. The nearest comparables get the most weight.
4. Older salaries are moved forward at a yearly growth rate. The rate and the
   number of comparables were chosen on the 2025 class and tested on 2026.
"""
import os
import sqlite3

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, 'data', 'arbitration.sqlite')

# settings chosen on the 2025 backtest (see backtest.py and README)
K = 3
GROWTH = 1.02

FEATURES = {
    'H': {'p_PA': 1.0, 'p_HR': 1.5, 'p_RBI': 1.0, 'p_R': 0.8, 'p_SB': 0.6, 'p_AVG': 0.8, 'p_OBP': 0.8,
          'p_SLG': 1.0, 'c_PA': 0.8, 'c_HR': 0.8, 'c_RBI': 0.6, 'c_SB': 0.3},
    'SP': {'p_IP': 1.5, 'p_GS': 1.0, 'p_W': 1.0, 'p_ERA': 1.0, 'p_SO': 1.2, 'p_WHIP': 0.6,
           'c_IP': 0.8, 'c_W': 0.6, 'c_SO': 0.6},
    'RP': {'p_IP': 0.8, 'p_G': 0.6, 'p_SV': 2.0, 'p_HLD': 1.2, 'p_ERA': 0.8, 'p_SO': 0.8,
           'c_SV': 1.5, 'c_HLD': 0.8, 'c_IP': 0.5},
}
POS_GROUP = {'C': 'C', '1B': 'CI', '3B': 'CI', 'DH': 'CI', '2B': 'MI', 'SS': 'MI', 'LF': 'OF', 'CF': 'OF', 'RF': 'OF'}


def add_lines(df, platform, career):
    p = platform.add_prefix('p_').rename(columns={'p_retro_id': 'retro_id', 'p_season': 'season'})
    c = career.add_prefix('c_').rename(columns={'c_retro_id': 'retro_id', 'c_season': 'season'})
    d = df.merge(p, on=['retro_id', 'season'], how='left').merge(c, on=['retro_id', 'season'], how='left')
    for pre in ('p_', 'c_'):
        ab, h = d[pre + 'B_AB'], d[pre + 'B_H']
        tb = h + d[pre + 'B_2B'] + 2 * d[pre + 'B_3B'] + 3 * d[pre + 'B_HR']
        obp_den = ab + d[pre + 'B_BB'] + d[pre + 'B_HP'] + d[pre + 'B_SF']
        d[pre + 'AVG'] = np.where(ab > 0, h / ab.clip(lower=1), 0)
        d[pre + 'OBP'] = np.where(obp_den > 0, (h + d[pre + 'B_BB'] + d[pre + 'B_HP']) / obp_den.clip(lower=1), 0)
        d[pre + 'SLG'] = np.where(ab > 0, tb / ab.clip(lower=1), 0)
        ip = d[pre + 'P_OUT'] / 3
        d[pre + 'IP'] = ip
        # rates need innings behind them; under 10 innings they are set to a league-average 4.20 and 1.30
        d[pre + 'ERA'] = np.where(ip >= 10, (9 * d[pre + 'P_ER'] / ip.clip(lower=1)).clip(upper=12), 4.2)
        d[pre + 'WHIP'] = np.where(ip >= 10, ((d[pre + 'P_BB'] + d[pre + 'P_H']) / ip.clip(lower=1)).clip(upper=3), 1.3)
        for a, b in [('PA', 'B_PA'), ('HR', 'B_HR'), ('RBI', 'B_RBI'), ('R', 'B_R'), ('SB', 'B_SB'),
                     ('GS', 'P_GS'), ('W', 'P_W'), ('SO', 'P_SO'), ('G', 'P_G'), ('SV', 'P_SV'), ('HLD', 'P_HLD')]:
            d[pre + a] = d[pre + b]
    d['pos_group'] = d['position'].map(POS_GROUP).fillna(d['role'])
    return d


def load():
    con = sqlite3.connect(DB)
    cases = pd.read_sql('select * from cases', con)
    elig = pd.read_sql('select * from eligible_2027', con)
    platform = pd.read_sql('select * from platform_stats', con)
    career = pd.read_sql('select * from career_stats', con)
    con.close()
    cases['first_time'] = cases['first_time'].map(lambda v: None if v is None or (isinstance(v, float) and np.isnan(v)) else bool(int(v)))
    elig['first_time'] = elig['first_time'].astype(bool)
    return add_lines(cases, platform, career), add_lines(elig, platform, career)


def comps_for(target, pool, k=K, growth=GROWTH):
    """The k closest comparables for one player, with each one's weight and adjusted value."""
    repeat = pd.notna(target['prior_arb_salary'])
    cand = pool[(pool['role'] == target['role']) & (pool['service_class'] == target['service_class'])
                & pool['one_year'].astype(bool) & (pool['season'] < target['season'])]
    if repeat:
        cand = cand[cand['prior_arb_salary'].notna()]
    else:
        # first-time cases; 2023 cases count when the player was a Super Two (always a first trip)
        cand = cand[(cand['first_time'] == True) | ((cand['season'] == 2023) & (cand['service_class'] == 2))]
    if cand.empty:
        return cand
    feats = FEATURES[target['role']]
    cols = list(feats)
    x = cand[cols].astype(float)
    t = pd.Series({c: float(target[c]) for c in cols})
    mu, sd = x.mean(), x.std().replace(0, 1).fillna(1)
    z = (x - mu) / sd
    zt = (t - mu) / sd
    w = np.array([feats[c] for c in cols])
    dist = np.sqrt((((z - zt) ** 2) * w).sum(axis=1) / w.sum())
    if target['role'] == 'H':
        dist = dist + 0.35 * (cand['pos_group'] != target['pos_group'])
    out = cand.assign(distance=dist).nsmallest(k, 'distance').copy()
    years = target['season'] - out['season']
    factor = growth ** years
    if repeat:
        out['value'] = (out['salary'] - out['prior_arb_salary']) * factor      # the raise, moved forward
    else:
        out['value'] = out['salary'] * factor
    out['weight'] = 1 / (out['distance'] + 0.25)
    out['weight'] /= out['weight'].sum()
    return out


def estimate(target, pool, k=K, growth=GROWTH):
    c = comps_for(target, pool, k, growth)
    if c.empty:
        return np.nan, c
    v = float((c['value'] * c['weight']).sum())
    if pd.notna(target['prior_arb_salary']):
        v = float(target['prior_arb_salary']) + max(v, 0)                  # arbitration salaries rarely fall
    return v, c


def estimate_all(targets, pool, k=K, growth=GROWTH):
    vals = [estimate(r, pool, k, growth)[0] for _, r in targets.iterrows()]
    return targets.assign(comp_estimate=vals)
