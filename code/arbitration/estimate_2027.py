"""Comparable-player estimates for every player in the 2027 arbitration class.

For each player the script finds his three closest comparables from the
2023 to 2026 classes and writes a comp-based estimate next to MLB Trade
Rumors' projection. The blend is the simple average of the two, which beat
either one alone in the 2026 backtest. Hearings are on hold during the lockout,
but some players have already settled. Each row carries the player's status as of
Dec. 27, 2026 (data/raw/class_moves_2027.txt), and the class totals are given two
ways: for all 296 players MLB Trade Rumors projected on Oct. 2, and for the players
still unsigned. Players who settled at a reported salary give an early check of the
estimates (output/early_check_2027.json).
"""
import json
import os

import numpy as np
import pandas as pd

import comps

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'output')


def line(r):
    """A short platform-season line in the stats panels actually use."""
    if r['role'] == 'H' and r['p_PA'] == 0:
        return 'Did not play in the majors'
    if r['role'] == 'H':
        return (f"{int(r['p_PA'])} PA, {r['p_AVG']:.3f}/{r['p_OBP']:.3f}/{r['p_SLG']:.3f}, "
                f"{int(r['p_HR'])} HR, {int(r['p_RBI'])} RBI, {int(r['p_SB'])} SB")
    if r['p_P_OUT'] == 0:
        return 'Did not pitch in the majors'
    ip = r['p_P_OUT'] / 3
    ip_txt = f"{int(ip)}.{int(round((ip - int(ip)) * 3))}"
    base = f"{ip_txt} IP, {r['p_ERA']:.2f} ERA, {int(r['p_SO'])} K"
    if r['role'] == 'SP':
        return f"{int(r['p_GS'])} GS, {int(r['p_W'])}-{int(r['p_P_L'])}, " + base
    return f"{int(r['p_G'])} G, {int(r['p_SV'])} SV, {int(r['p_HLD'])} HLD, " + base


def main():
    os.makedirs(OUT, exist_ok=True)
    cases, elig = comps.load()
    rows, records = [], []
    for _, t in elig.iterrows():
        est, c = comps.estimate(t, cases)
        blend = np.nanmean([est, t['mlbtr_projection']]) if pd.notna(est) else t['mlbtr_projection']
        comp_list = [dict(player=x['player'], season=int(x['season']), team=x['team'], service=x['service'],
                          salary=round(float(x['salary']), 3),
                          prior=None if pd.isna(x['prior_arb_salary']) else round(float(x['prior_arb_salary']), 3),
                          kind=x['kind'], line=line(x), weight=round(float(x['weight']), 3))
                     for _, x in c.iterrows()]
        rows.append(dict(team=t['team'], player=t['player'], service=t['service'], role=t['role'],
                         position=t['position'], prior_arb_salary=t['prior_arb_salary'],
                         mlbtr_projection=t['mlbtr_projection'],
                         comp_estimate=None if pd.isna(est) else round(est, 2),
                         blended=round(float(blend), 2), platform_2026=line(t),
                         comps='; '.join(f"{x['player']} ({x['season']}, ${x['salary']:.2f}M)" for x in comp_list),
                         note=t['note'], status=t['status'], current_team_code=t['current_team_code'],
                         agreed_salary=None if pd.isna(t['agreed_salary']) else t['agreed_salary'],
                         terms=t['terms'], status_date=t['status_date'], status_source=t['status_source']))
        records.append({**rows[-1], 'comp_detail': comp_list})
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, 'estimates_2027.csv'), index=False)
    def clean(v):                                                     # NaN is not valid JSON, so write null
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items()}
        if isinstance(v, list):
            return [clean(x) for x in v]
        if isinstance(v, float) and np.isnan(v):
            return None
        return v
    with open(os.path.join(OUT, 'estimates_2027.json'), 'w') as f:
        json.dump(clean(records), f, indent=1, allow_nan=False)
    # early check: one-year settlements with a reported salary
    chk = df[(df['status'] == 'settled') & df['agreed_salary'].notna()].copy()
    res = dict(n=len(chk), players=chk[['player', 'agreed_salary', 'mlbtr_projection', 'comp_estimate', 'blended']].to_dict('records'))
    for c in ['mlbtr_projection', 'comp_estimate', 'blended']:
        err = chk[c] - chk['agreed_salary']
        res[c] = dict(mae=round(float(err.abs().mean()), 3), median_ape=round(float((err.abs() / chk['agreed_salary']).median() * 100), 1),
                      within_10=round(float(((err.abs() / chk['agreed_salary']) <= 0.10).mean() * 100), 1))
    open_ = df[df['status'] == 'tendered']
    res['totals'] = dict(all=dict(n=len(df), mlbtr=round(df['mlbtr_projection'].sum(), 1), comps=round(df['comp_estimate'].sum(), 1),
                                  blend=round(df['blended'].sum(), 1)),
                         open=dict(n=len(open_), mlbtr=round(open_['mlbtr_projection'].sum(), 1),
                                   comps=round(open_['comp_estimate'].sum(), 1), blend=round(open_['blended'].sum(), 1)),
                         status=df['status'].value_counts().to_dict())
    with open(os.path.join(OUT, 'early_check_2027.json'), 'w') as f:
        json.dump(clean(res), f, indent=1, allow_nan=False)
    print(f'{len(df)} players, {df["comp_estimate"].notna().sum()} with comparables; '
          f'class total MLBTR ${df["mlbtr_projection"].sum():.1f}M, comps ${df["comp_estimate"].sum():.1f}M, '
          f'blend ${df["blended"].sum():.1f}M')
    print(f'still unsigned Dec. 27: {len(open_)} players, MLBTR ${open_["mlbtr_projection"].sum():.1f}M, '
          f'comps ${open_["comp_estimate"].sum():.1f}M, blend ${open_["blended"].sum():.1f}M')
    print('early check', json.dumps({k: res[k] for k in ['n', 'mlbtr_projection', 'comp_estimate', 'blended']}))


if __name__ == '__main__':
    main()
