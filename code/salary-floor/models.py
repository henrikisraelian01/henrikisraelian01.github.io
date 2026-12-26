"""Independent reproduction of the three models behind
"What MLB Clubs Spend Off the Field: A High Salary Floor, No Salary Cap".

1. Payroll and wins regression, 2006-2025 (paper Section 38)
2. Championship roster retention with bootstrap intervals (Section 42, supplement 358)
3. Salary floor financing model (Sections 23 to 32)
"""
import json
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from pathlib import Path
HERE = Path(__file__).resolve().parent
DATA = str(HERE / 'data') + '/'     # input CSVs (see README)
OUT = str(HERE / 'output') + '/'    # results are written here
Path(OUT).mkdir(exist_ok=True)
EXT = PKG = DATA
res = {}

# ---------- 1. Payroll and wins ----------
pay = pd.read_csv(EXT + 'payrolls_opening_day.csv')
win = pd.read_csv(EXT + 'wins_by_season.csv')
d = pay.merge(win, on=['season', 'team'])
d = d[d.season.between(2006, 2025)].copy()
d['rel'] = d.opening_day_payroll_usd / d.groupby('season').opening_day_payroll_usd.transform('mean')
d['lnrel'] = np.log(d.rel)
d['w162'] = d.wins / (d.wins + d.losses) * 162
main = d[d.season != 2020].copy()
cl = {'cov_type': 'cluster', 'cov_kwds': {'groups': None}}


def fit(formula, data):
    m = smf.ols(formula, data=data).fit(cov_type='cluster', cov_kwds={'groups': pd.factorize(data.team)[0]})
    b = m.params['lnrel']; lo, hi = m.conf_int().loc['lnrel']
    return dict(beta=b, lo=lo, hi=hi, n=int(m.nobs), dbl=b * np.log(2), dbl_lo=lo * np.log(2), dbl_hi=hi * np.log(2),
                ten=b * np.log(1.1), ten_lo=lo * np.log(1.1), ten_hi=hi * np.log(1.1))


reg = {
    'pooled': fit('w162 ~ lnrel', main),
    'season_fe': fit('w162 ~ lnrel + C(season)', main),
    'two_way_fe': fit('w162 ~ lnrel + C(season) + C(team)', main),
    'two_way_incl_2020': fit('w162 ~ lnrel + C(season) + C(team)', d),
    'pre_2016': fit('w162 ~ lnrel + C(season) + C(team)', main[main.season <= 2015]),
    'post_2016': fit('w162 ~ lnrel + C(season) + C(team)', main[main.season >= 2016]),
}
res['regression'] = reg
res['regression_n_main'] = len(main)
res['payroll_totals_bn'] = {int(y): round(v / 1e9, 3) for y, v in d.groupby('season').opening_day_payroll_usd.sum().items()}
# annual correlations
corr = {int(y): round(g.rel.corr(g.wins / (g.wins + g.losses)), 2) for y, g in d.groupby('season')}
res['annual_corr'] = corr
# payroll groups of ten (average rank for ties)
main['rank'] = main.groupby('season').opening_day_payroll_usd.rank(ascending=False, method='average')
main['grp'] = pd.cut(main['rank'], [0, 10.5, 20.5, 30.5], labels=['top', 'middle', 'bottom'])
po = pd.read_csv(EXT + 'playoff_teams.csv')
res['groups'] = {k: dict(n=int(len(g)), wins=round(g.w162.mean(), 1)) for k, g in main.groupby('grp', observed=True)}
main[['season', 'team', 'rel', 'w162']].to_csv(OUT + 'payroll_wins_points.csv', index=False)

# ---------- 2. Championship retention ----------
c = pd.read_csv(PKG + 'championship_cohorts.csv')
rng = np.random.default_rng(20261206)
ret = []
for window, dd in [('All available', c), ('Common 1996-2016', c[c.season.between(1996, 2016)])]:
    for lg, z in dd.groupby('league'):
        for h in (1, 2, 3, 5):
            v = z[f'h{h}_rate'].dropna().to_numpy()
            if not len(v):
                continue
            boot = rng.choice(v, (10000, len(v)), replace=True).mean(1)
            wv = z[f'h{h}_weighted_rate'].dropna()
            ret.append(dict(window=window, league=lg, horizon=h, n=len(v), mean=v.mean(),
                            weighted=wv.mean() if len(wv) else None,
                            lo=np.quantile(boot, .025), hi=np.quantile(boot, .975)))
ret = pd.DataFrame(ret)
ret.to_csv(OUT + 'retention_repro.csv', index=False)
res['baseline_roster_mean'] = c.groupby('league').baseline_n.mean().round(1).to_dict()

# ---------- 3. Floor financing ----------
clubs = pd.read_csv(DATA + 'club_inputs_2026.csv')[['club', 'payroll', 'revenue']]


def finance(F, own=0.30, gross=3700.0, deduct=0.10, earmark=0.15, assess_threshold=400.0):
    gap = (F - clubs.payroll).clip(lower=0)
    G = gap.sum(); N = int((gap > 0).sum())
    own_funds = own * G; H = (1 - own) * G
    net = gross * (1 - deduct)
    M = min(earmark * net, H / (1 - N / 30)) if N < 30 else earmark * net
    E = M * (1 - N / 30)
    A = max(H - E, 0)
    weights = (clubs.revenue - assess_threshold).clip(lower=0).where(gap == 0, 0)
    assess = A * weights / weights.sum() if weights.sum() > 0 else weights * 0
    return dict(floor=F, clubs_below=N, gap=G, own=own_funds, media_gross=M, media_net=E, assessment=A,
                equal_share=(net - M) / 30, assess_by_club={k: round(v, 1) for k, v in zip(clubs.club, assess) if v > 0})


res['finance'] = [finance(F) for F in [170, 175, 180, 180.2, 185, 190, 195, 200, 205, 210, 215, 220, 225]]
res['finance_baseline'] = dict(total=round(clubs.payroll.sum(), 1), mean=round(clubs.payroll.mean(), 2))
json.dump(res, open(OUT + 'repro.json', 'w'), indent=1, default=float)
print(json.dumps({k: res[k] for k in ['regression', 'regression_n_main', 'groups', 'baseline_roster_mean', 'finance_baseline']}, indent=1, default=lambda x: round(float(x), 3)))
print('corr 2022', corr[2022], 'corr 2023', corr[2023], 'min', min(corr.values()), 'max', max(corr.values()))
print(ret[ret.window == 'All available'].round(3).to_string())
print(ret[(ret.window != 'All available') & (ret.horizon.isin([1, 5]))].round(3).to_string())
for f in res['finance']:
    print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in f.items() if k != 'assess_by_club'})
print(res['finance'][-1]['assess_by_club'])
