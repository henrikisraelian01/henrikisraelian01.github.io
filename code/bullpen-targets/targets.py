"""Rank the 2027 arbitration-eligible relievers as trade targets for the Mets.

    python targets.py          # needs output/model_test.json from reliever_model.py

Value is the chosen model's 2027 projection, turned into runs saved over a 250-batter season against an
average reliever. Cost is the player's 2027 salary from the arbitration database (the blend of comparable
players and MLB Trade Rumors, or the agreed salary for a player who has already settled), times what each
added dollar costs the Mets under the tax: $2.10 if the 2026 tax lines carry into 2027, from the payroll
model. The pool is the relievers still on one-year 2027 terms as of Dec. 27, 2026: tendered and unsigned,
or settled. Players who signed extensions, were non-tendered or were removed from 40-man rosters are left
out, and so are players now on the Mets.

With --snapshot, it also writes each candidate's 2026 pitch mix from the Statcast copy, for the
development notes in the memo. Without it, the shipped data/pitch_mix_2026.csv is used.
"""
import argparse, json, sys
from pathlib import Path

import numpy as np
import pandas as pd

import reliever_model as M

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SEASON_PA = 250                 # batters a high-leverage reliever faces in a season (about 60 innings)
MIN_PA_2026 = 100
CLUB = 'Mets'
CLUB_CODE = 'NYM'
TEAM_NAME = {'ANA': 'Angels', 'HOU': 'Astros', 'ATH': 'Athletics', 'TOR': 'Blue Jays', 'ATL': 'Braves', 'MIL': 'Brewers',
             'SLN': 'Cardinals', 'CHN': 'Cubs', 'ARI': 'Diamondbacks', 'LAN': 'Dodgers', 'SFN': 'Giants', 'CLE': 'Guardians',
             'MIA': 'Marlins', 'SEA': 'Mariners', 'NYN': 'Mets', 'WAS': 'Nationals', 'BAL': 'Orioles', 'SDN': 'Padres',
             'PHI': 'Phillies', 'PIT': 'Pirates', 'TEX': 'Rangers', 'TBA': 'Rays', 'BOS': 'Red Sox', 'CIN': 'Reds',
             'COL': 'Rockies', 'KCA': 'Royals', 'DET': 'Tigers', 'MIN': 'Twins', 'CHA': 'White Sox', 'NYA': 'Yankees'}


def mets_cost_per_dollar():
    sys.path.insert(0, str(ROOT / 'payroll'))
    import cbt
    p = json.load(open(ROOT / 'payroll' / 'output' / 'payroll_model.json'))
    d = p['detail'][CLUB_CODE]
    f = d['scenarios']['freeze'][0]
    return round(1 + cbt.RATES[d['status_2027']][min(int(f['over'] // 20), 3)], 2), f


def pitch_mix(statcast_file, pitchers):
    import features as Fe
    d = pd.read_csv(statcast_file, low_memory=False)
    d = d[d.pitcher.isin(pitchers) & d.pitch_type.notna()].copy()
    d['swing'] = d.description.isin(Fe.SWINGS)
    d['whiff'] = d.description.isin(Fe.WHIFFS)
    g = d.groupby(['pitcher', 'pitch_type'])
    t = pd.DataFrame({'pitches': g.size(), 'velo': g.release_speed.mean(), 'whiff_pct': g.whiff.sum() / g.swing.sum().clip(lower=1),
                      'run_value_per_100': g.delta_run_exp.sum() / g.size() * 100}).reset_index()
    t['usage'] = t.pitches / t.groupby('pitcher').pitches.transform('sum')
    return t


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--snapshot', help='folder with statcast_2026.csv.gz, to rebuild data/pitch_mix_2026.csv')
    a = ap.parse_args(argv)
    mt = json.load(open(HERE / 'output' / 'model_test.json'))
    coef, rpw = mt['coefficients'], mt['runs_per_pa_per_woba']
    F = M.load_features()
    f26 = F[2026]
    rel = f26[(f26.relief_share >= M.RELIEF) & (f26.pa >= MIN_PA_2026)].copy()
    rel['proj_woba'] = coef['const'] + sum(coef[c] * rel[c] for c in M.MODELS[M.CHOSEN])
    base = float(np.average(rel.proj_woba, weights=rel.pa))                    # an average reliever's 2027 projection
    rel['runs_saved'] = (base - rel.proj_woba) * rpw * SEASON_PA

    elig = pd.read_csv(ROOT / 'arbitration' / 'data' / 'eligible_2027.csv')
    est = pd.read_csv(ROOT / 'arbitration' / 'output' / 'estimates_2027.csv')[['player', 'team', 'comp_estimate', 'blended']]
    elig = elig.merge(est, on=['player', 'team'], how='left')
    c = elig.merge(rel, on='retro_id', how='inner')
    c = c[c.status.isin(['tendered', 'settled']) & (c.current_team_code != 'NYN')].copy()
    c['team'] = c.current_team_code.map(TEAM_NAME)
    per_dollar, mets = mets_cost_per_dollar()
    c['salary_2027'] = c.agreed_salary.fillna(c.blended)
    c['mets_cost'] = c.salary_2027 * per_dollar
    c['runs_per_10m'] = c.runs_saved / c.mets_cost * 10
    # what the 2026 ERA "says" against what the model expects, both as runs over 250 batters
    lg_era = float(np.average(rel.era, weights=rel.ip))
    c['era_runs_saved'] = (lg_era - c.era) / 9 * (SEASON_PA / 4.3)            # about 4.3 batters an inning
    c['gap_runs'] = c.runs_saved - c.era_runs_saved
    from scipy.stats import norm                                               # chance he beats an average reliever, from the test's error
    c['p_better_than_average'] = norm.cdf((base - c.proj_woba) / mt['residual_sd'])
    cols = ['player', 'team', 'status', 'service', 'throws', 'pa', 'ip', 'era', 'fip', 'P_SV', 'P_HLD', 'k_pct', 'bb_pct', 'whiff_pct', 'gb_pct', 'xwoba', 'woba',
            'fb_velo', 'babip', 'proj_woba', 'runs_saved', 'p_better_than_average', 'era_runs_saved', 'gap_runs', 'mlbtr_projection', 'comp_estimate', 'salary_2027', 'mets_cost', 'runs_per_10m',
            'pitcher', 'retro_id']
    c = c[cols].sort_values('runs_saved', ascending=False).reset_index(drop=True)
    c['rank_value'] = np.arange(1, len(c) + 1)
    top = c[c.runs_saved >= c.runs_saved.quantile(0.75)].sort_values('runs_per_10m', ascending=False)
    if a.snapshot:
        pitch_mix(Path(a.snapshot) / 'statcast_2026.csv.gz', set(c.pitcher)).to_csv(HERE / 'data' / 'pitch_mix_2026.csv', index=False)
    mix = pd.read_csv(HERE / 'data' / 'pitch_mix_2026.csv')
    # how arbitration prices relievers: correlation of the 2027 salary estimate with each 2026 number, inside each service class
    pool = elig[elig.role == 'RP'].merge(rel, on='retro_id')
    def within(col):
        z = pool.groupby('service_class')[[col, 'blended']].apply(lambda g: g.rank()).dropna()
        return round(float(np.corrcoef(z[col], z['blended'])[0, 1]), 3)
    pricing = {k: within(k) for k in ['P_SV', 'era', 'k_pct', 'proj_woba']}
    out = dict(club=CLUB, cost_per_dollar=per_dollar, mets_2027=mets, base_proj_woba=round(base, 4), league_relief_era=round(lg_era, 2),
               season_pa=SEASON_PA, candidates=len(c), relievers_projected=len(rel), pricing_rank_corr=pricing,
               top_value=top.head(8)[['player', 'team', 'runs_saved', 'salary_2027', 'mets_cost', 'runs_per_10m']].round(2).to_dict('records'))
    c.round(4).to_csv(HERE / 'output' / 'targets_2027.csv', index=False)
    json.dump(out, open(HERE / 'output' / 'targets_summary.json', 'w'), indent=1)
    print(c.head(15)[['player', 'team', 'era', 'k_pct', 'bb_pct', 'proj_woba', 'runs_saved', 'gap_runs', 'salary_2027', 'runs_per_10m']].round(3).to_string())
    print(json.dumps({k: v for k, v in out.items() if k != 'mets_2027'}, indent=1))
    return c, out


if __name__ == '__main__':
    main()
