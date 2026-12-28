"""Backtest the comparable-player finder.

Settings (number of comparables and yearly growth) are chosen on the 2025
class, using only 2023 and 2024 cases as comparables. They are then frozen and
tested on the 2026 class, using 2023 to 2025 cases. For 2026 the result is set
beside MLB Trade Rumors' published projections for the same players.

Only one-year salaries count: settlements, hearing awards and settlements
after filing. Multi-year deals, extensions, split contracts and exercised
options are left out because their one-year value is not comparable.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

import comps

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'output')


def score(df, col):
    d = df[df[col].notna()]
    ape = (d[col] - d['salary']).abs() / d['salary']
    return dict(n=int(len(d)), median_abs_pct_error=round(float(ape.median() * 100), 1),
                within_10pct=round(float((ape <= 0.10).mean() * 100), 1),
                within_25pct=round(float((ape <= 0.25).mean() * 100), 1),
                mean_abs_error_mm=round(float((d[col] - d['salary']).abs().mean()), 3))


def targets(cases, season):
    t = cases[(cases['season'] == season) & cases['one_year'].astype(bool) & cases['role'].notna()]
    return t[t['salary'] > 0]


def main():
    os.makedirs(OUT, exist_ok=True)
    cases, _ = comps.load()

    # 1. choose settings on 2025
    grid = []
    t25 = targets(cases, 2025)
    pool25 = cases[cases['season'] < 2025]
    for k in (3, 4, 5, 6, 8, 10):
        for g in (1.00, 1.02, 1.04, 1.06, 1.08):
            est = comps.estimate_all(t25, pool25, k, g)
            s = score(est, 'comp_estimate')
            grid.append(dict(k=k, growth=g, **s))
    grid = pd.DataFrame(grid).sort_values(['median_abs_pct_error', 'mean_abs_error_mm'])
    best = grid.iloc[0]
    grid.to_csv(os.path.join(OUT, 'tuning_2025.csv'), index=False)
    if (int(best['k']), float(best['growth'])) != (comps.K, comps.GROWTH):
        print(f'note: best 2025 settings are k={int(best.k)}, growth={best.growth}; comps.py uses '
              f'k={comps.K}, growth={comps.GROWTH}', file=sys.stderr)

    # 2. test on 2026 with the frozen settings
    t26 = targets(cases, 2026)
    est26 = comps.estimate_all(t26, cases[cases['season'] < 2026])
    both = est26[est26['comp_estimate'].notna() & est26['mlbtr_projection'].notna()]
    res = dict(settings=dict(k=comps.K, growth=comps.GROWTH),
               tuning_best=dict(k=int(best['k']), growth=float(best['growth'])),
               test_2026_comps=score(both, 'comp_estimate'),
               test_2026_mlbtr=score(both, 'mlbtr_projection'),
               test_2026_average_of_both=score(both.assign(avg=(both['comp_estimate'] + both['mlbtr_projection']) / 2), 'avg'))
    for role in ('H', 'SP', 'RP'):
        r = both[both['role'] == role]
        res[f'test_2026_{role}'] = dict(comps=score(r, 'comp_estimate'), mlbtr=score(r, 'mlbtr_projection'))
    est26[['season', 'team', 'player', 'service', 'role', 'kind', 'salary', 'prior_arb_salary', 'comp_estimate',
           'mlbtr_projection']].to_csv(os.path.join(OUT, 'backtest_2026.csv'), index=False)
    with open(os.path.join(OUT, 'backtest.json'), 'w') as f:
        json.dump(res, f, indent=2)
    print(json.dumps(res, indent=2))


if __name__ == '__main__':
    main()
