"""Year-to-year model: do payroll changes move wins, and how do owners respond to winning?
Also loads the championship cohorts into SQLite and summarizes them with SQL."""
import numpy as np, pandas as pd, sqlite3
import statsmodels.formula.api as smf
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = str(HERE / 'data') + '/'
pay=pd.read_csv(E+'payrolls_opening_day.csv'); win=pd.read_csv(E+'wins_by_season.csv'); po=pd.read_csv(E+'playoff_teams.csv')
d=pay.merge(win,on=['season','team']); d=d[d.season.between(2005,2025)].copy()
d['rel']=d.opening_day_payroll_usd/d.groupby('season').opening_day_payroll_usd.transform('mean'); d['lnrel']=np.log(d.rel)
d['wpct']=d.wins/(d.wins+d.losses); d['w162']=d.wpct*162
d=d.sort_values(['team','season'])
pc=[c for c in po.columns if c!='season'][0]
d['playoff']=d.set_index(['season','team']).index.isin(po.set_index(['season',pc]).index).astype(int)
g=d.groupby('team')
d['d_w']=d.w162-g.w162.shift(); d['d_ln']=d.lnrel-g.lnrel.shift(); d['prev_w']=g.wpct.shift(); d['prev_rel']=g.rel.shift(); d['prev_po']=g.playoff.shift(); d['prev_season']=g.season.shift(); d['prev_ln']=g.lnrel.shift()
ch=d[(d.season.between(2007,2025))&(~d.season.isin([2020,2021]))&(d.prev_season==d.season-1)].dropna(subset=['d_w','d_ln'])
m=smf.ols('d_w ~ d_ln + C(season)',ch).fit(cov_type='cluster',cov_kwds={'groups':pd.factorize(ch.team)[0]})
print('change n',int(m.nobs),'beta',round(m.params.d_ln,2),m.conf_int().loc['d_ln'].round(2).tolist())
for f in ['d_ln ~ prev_w + prev_ln + C(team) + C(season)','d_ln ~ prev_po + prev_ln + C(team) + C(season)']:
    m=smf.ols(f,ch).fit(cov_type='cluster',cov_kwds={'groups':pd.factorize(ch.team)[0]})
    k=f.split()[2]; print(f.split('+')[0], k, round(m.params[k],3), 'n',int(m.nobs))
con=sqlite3.connect(':memory:')
pd.read_csv(E+'championship_cohorts.csv').to_sql('championship_cohorts',con,index=False)
q="""SELECT league,
       COUNT(h1_rate)                     AS cohorts,
       ROUND(100.0 * AVG(h1_rate), 1)     AS one_year_pct,
       ROUND(100.0 * AVG(h5_rate), 1)     AS five_year_pct,
       ROUND(AVG(baseline_n), 1)          AS players_used
FROM championship_cohorts
WHERE baseline_n IS NOT NULL
GROUP BY league
ORDER BY one_year_pct;"""
print(pd.read_sql(q,con).to_string(index=False))
