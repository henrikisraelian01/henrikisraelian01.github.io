"""Part II of the Montreal study: what the Expos record shows.

Uses the Lahman Baseball Database (teams, salaries, homegames tables).
Outputs: expos_seasons.csv, payroll_ranks.csv, expos_results.json
"""
import json, sqlite3
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
from pathlib import Path
HERE = Path(__file__).resolve().parent
con = sqlite3.connect(HERE / 'lahman.sqlite')
R = {}

t = pd.read_sql("""SELECT yearID AS year, lgID AS lg, teamID AS team, franchID AS franch,
                          G, Ghome, W, L, attendance, park
                   FROM teams WHERE yearID BETWEEN 1969 AND 2019""", con)
t['wpct'] = t.W / (t.W + t.L)
t['apg'] = t.attendance / t.Ghome                      # attendance per home game
mlb = t.groupby('year').apply(lambda g: g.attendance.sum() / g.Ghome.sum()).rename('mlb_apg')
nl = t[t.lg == 'NL'].groupby('year').apply(lambda g: g.attendance.sum() / g.Ghome.sum()).rename('nl_apg')
t = t.join(mlb, on='year').join(nl, on='year')
t['rel_mlb'] = t.apg / t.mlb_apg
t['nl_rank'] = t[t.lg == 'NL'].groupby('year').apg.rank(ascending=False, method='min')
t['nl_teams'] = t[t.lg == 'NL'].groupby('year').team.transform('count')

ex = t[t.franch == 'WSN'].copy()
ex['rel_nl'] = ex.apg / ex.nl_apg
ex[['year', 'team', 'W', 'L', 'wpct', 'Ghome', 'attendance', 'apg', 'nl_apg', 'rel_nl', 'nl_rank', 'nl_teams', 'park']].to_csv(HERE / 'expos_seasons.csv', index=False)
mon = ex[ex.team == 'MON']

def era(a, b):
    e = mon[mon.year.between(a, b)]
    return dict(seasons=int(len(e)), wpct=round(float((e.W.sum()) / (e.W.sum() + e.L.sum())), 3),
                apg=round(float(e.attendance.sum() / e.Ghome.sum())), rel_nl=round(float(e.attendance.sum() / e.Ghome.sum() / (e.nl_apg * e.Ghome).sum() * e.Ghome.sum()), 3),
                avg_rank=round(float(e.nl_rank.mean()), 1))
R['eras'] = {'Jarry Park 1969-76': era(1969, 1976), 'Olympic Stadium 1977-93': era(1977, 1993), 'Peak 1979-83': era(1979, 1983),
             'After the strike 1995-2004': era(1995, 2004), 'Final four 2001-04': era(2001, 2004)}
R['two_million'] = mon[mon.attendance >= 2_000_000].year.tolist()
R['best_rank_years'] = mon[mon.nl_rank <= 3][['year', 'nl_rank']].astype(int).values.tolist()
R['last_place_years'] = mon[mon.nl_rank == mon.nl_teams][['year']].astype(int).year.tolist()
r94 = mon[mon.year == 1994].iloc[0]
R['y1994'] = dict(W=int(r94.W), L=int(r94.L), wpct=round(float(r94.wpct), 3), apg=round(float(r94.apg)), nl_rank=int(r94.nl_rank))
w = ex[ex.team == 'WAS']
R['washington_2005_2019'] = dict(apg=round(float(w.attendance.sum() / w.Ghome.sum())), rel_nl=round(float((w.apg / w.nl_apg).mean()), 3))
R['mon_1969_2004_total_att'] = int(mon.attendance.sum())

# ---- Did Montreal stop showing up, or stop being given a reason to? ----
# Panel of NL clubs 1977-2004 (Olympic Stadium era and the same league)
p = t[(t.lg == 'NL') & t.year.between(1977, 2004)].copy().sort_values(['franch', 'year'])
p['ln_rel'] = np.log(p.apg / p.nl_apg)
p['lag_wpct'] = p.groupby('franch').wpct.shift()
p['mon_post94'] = ((p.franch == 'WSN') & (p.year >= 1995)).astype(int)
p = p.dropna(subset=['lag_wpct'])
m = smf.ols('ln_rel ~ wpct + lag_wpct + mon_post94 + C(franch) + C(year)', data=p).fit(cov_type='cluster', cov_kwds={'groups': pd.factorize(p.franch)[0]})
b = m.params['mon_post94']; lo, hi = m.conf_int().loc['mon_post94']
R['post94_model'] = dict(n=int(m.nobs), coef=round(float(b), 3), pct=round(float(np.expm1(b) * 100), 1), lo_pct=round(float(np.expm1(lo) * 100), 1),
                         hi_pct=round(float(np.expm1(hi) * 100), 1), wpct=round(float(m.params['wpct']), 3), lag_wpct=round(float(m.params['lag_wpct']), 3),
                         ten_wins=round(float(np.expm1((m.params['wpct'] + m.params['lag_wpct']) * 10 / 162) * 100), 1), r2=round(float(m.rsquared), 3))
# Expos-only: attendance vs winning before the strike
pre = p[(p.franch == 'WSN') & (p.year <= 1993)]
mp = smf.ols('ln_rel ~ wpct + lag_wpct', data=pre).fit()
R['expos_pre94_fit'] = dict(n=int(mp.nobs), wpct=round(float(mp.params['wpct']), 2), lag=round(float(mp.params['lag_wpct']), 2), r2=round(float(mp.rsquared), 2))

# ---- Payroll (Lahman salaries cover 1985-2016) ----
s = pd.read_sql("SELECT yearID AS year, teamID AS team, SUM(salary) AS payroll FROM salaries GROUP BY yearID, teamID", con)
s['rank'] = s.groupby('year').payroll.rank(ascending=False, method='min')
s['teams'] = s.groupby('year').team.transform('count')
s['rel'] = s.payroll / s.groupby('year').payroll.transform('mean')
sm = s[s.team.isin(['MON', 'WAS'])].sort_values('year')
sm.to_csv(HERE / 'payroll_ranks.csv', index=False)
mp_ = sm[sm.team == 'MON']
R['payroll'] = dict(years=f"{int(mp_.year.min())}-{int(mp_.year.max())}", bottom5=int((mp_['rank'] > mp_.teams - 5).sum()), seasons=int(len(mp_)),
                    last_or_next=int((mp_['rank'] >= mp_.teams - 1).sum()), avg_rel=round(float(mp_.rel.mean()), 2),
                    rel_1995_2004=round(float(mp_[mp_.year >= 1995].rel.mean()), 2),
                    y1994=dict(payroll=int(mp_[mp_.year == 1994].payroll.iloc[0]), rank=int(mp_[mp_.year == 1994]['rank'].iloc[0]), teams=int(mp_[mp_.year == 1994].teams.iloc[0])),
                    y2004=dict(payroll=int(mp_[mp_.year == 2004].payroll.iloc[0]), rank=int(mp_[mp_.year == 2004]['rank'].iloc[0])))

# ---- San Juan ----
hg = pd.read_sql("SELECT yearkey AS year, parkkey AS park, games, attendance FROM homegames WHERE teamkey='MON' AND yearkey IN (2003, 2004)", con)
R['homegames_2003_04'] = hg.to_dict('records')
json.dump(R, open(HERE / 'expos_results.json', 'w'), indent=1)
print(json.dumps(R, indent=1))
