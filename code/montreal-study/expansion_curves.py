"""Attendance paths for expansion clubs and for clubs that opened new ballparks.

Every figure is attendance per home game divided by the MLB average per game that season,
so league-wide swings (strikes, the 2020-21 seasons) wash out.
Outputs: curves.csv, curves.json
"""
import json, sqlite3
import numpy as np, pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent
con = sqlite3.connect(HERE / 'lahman.sqlite')
t = pd.read_sql("SELECT yearID AS year, teamID AS team, franchID AS franch, Ghome, W, L, attendance FROM teams WHERE yearID BETWEEN 1960 AND 2019", con)
t['apg'] = t.attendance / t.Ghome
t['mlb'] = t.groupby('year').apg.transform(lambda s: s.mean())
t['rel'] = t.apg / t.groupby('year').apply(lambda g: g.attendance.sum() / g.Ghome.sum()).reindex(t.year).values
out = {}

# 1) Expansion clubs, seasons 1 to 10
EXP = {'Colorado Rockies (1993)': ('COL', 1993), 'Florida Marlins (1993)': ('FLA', 1993),
       'Arizona Diamondbacks (1998)': ('ARI', 1998), 'Tampa Bay Devil Rays (1998)': ('TBD', 1998),
       'Seattle Mariners (1977)': ('SEA', 1977), 'Toronto Blue Jays (1977)': ('TOR', 1977)}
rows = []
for name, (fr, y0) in EXP.items():
    d = t[(t.franch == fr) & t.year.between(y0, y0 + 9)].sort_values('year')
    for i, r in enumerate(d.itertuples(), 1):
        rows.append(dict(club=name, season=i, year=r.year, apg=round(r.apg), rel=round(r.rel, 3), wpct=round(r.W / (r.W + r.L), 3)))
ec = pd.DataFrame(rows)
modern = ec[ec.club.str.contains('199')]
curve = modern.groupby('season').rel.median().round(3)
out['expansion_modern_curve'] = curve.to_dict()
out['expansion_first_year'] = ec[ec.season == 1][['club', 'year', 'apg', 'rel']].to_dict('records')
out['expansion_y1_y10_drop_pct'] = round(float((curve.loc[10] / curve.loc[1] - 1) * 100), 1)

# 2) New ballparks opened 1991-2012: attendance relative to MLB, years -2 to +7
#    (Opening years from each club's park change in the Lahman homegames table.)
hg = pd.read_sql("SELECT yearkey AS year, teamkey AS team, parkkey AS park, games FROM homegames WHERE yearkey BETWEEN 1985 AND 2019", con)
main = hg.sort_values('games').groupby(['year', 'team']).tail(1)        # park with most home games
first_use = hg.groupby('park').year.min()
opens = []
for team, g in main.sort_values('year').groupby('team'):
    prev = None
    for r in g.itertuples():
        if prev is not None and r.park != prev and first_use[r.park] == r.year and 1991 <= r.year <= 2012:
            opens.append((team, r.year, r.park))
        prev = r.park
op = pd.DataFrame(opens, columns=['team', 'year', 'park'])
# drop expansion clubs' first parks (no "before" years) and temporary parks
op = op[~op.team.isin(['ARI', 'TBA', 'FLO', 'COL']) | op.year.isin([1995])]
rows = []
for r in op.itertuples():
    fr = t[(t.team == r.team) & (t.year == r.year)].franch.iloc[0]
    base = t[(t.franch == fr) & t.year.between(r.year - 3, r.year - 1)]
    if len(base) < 2: continue
    b = base.rel.mean()
    for k in range(-3, 8):
        x = t[(t.franch == fr) & (t.year == r.year + k)]
        if len(x): rows.append(dict(team=r.team, open=r.year, k=k, rel=float(x.rel.iloc[0]), idx=float(x.rel.iloc[0] / b)))
pk = pd.DataFrame(rows)
out['new_parks'] = op[op.team.isin(pk.team)].values.tolist()
out['new_park_index'] = pk.groupby('k').idx.median().round(3).to_dict()
out['new_park_n'] = int(pk.team.nunique())
ec.to_csv(HERE / 'curves.csv', index=False)
pk.to_csv(HERE / 'new_parks.csv', index=False)
json.dump(out, open(HERE / 'curves.json', 'w'), indent=1, default=int)
print(json.dumps(out, indent=1, default=int))
print(ec.pivot(index='season', columns='club', values='rel').round(2))
