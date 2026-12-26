"""Part III and V: Montreal's market against MLB's other expansion candidates.

Inputs are typed in from public sources (listed in SOURCES below) so the script runs on its own.
Outputs: markets.csv, mlb_markets.csv, market_results.json
"""
import json, math
import numpy as np, pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent

SOURCES = {
 'us_pop': 'U.S. Census Bureau, Vintage 2025 metropolitan statistical area estimates (July 1, 2025) and 2020 Census base',
 'ca_pop': 'Statistics Canada, Table 17-10-0148-01 (July 1 estimates, 2021 boundaries), released January 14, 2026',
 'readiness': 'Jeff Passan, ESPN (republished by TSN), September 8, 2026: owner / stadium funding / stadium site',
 'teams': 'NFL, NBA, NHL clubs in each market as of 2026',
}
# market: (pop_now, pop_base, years_between, big4_teams, owner, funding, site, lat, lon, media_rank)
CAND = {
 'Montreal':       (4_597_837, 4_330_143, 4.0, 1, 0, 0, 0.0, 45.5019, -73.5674, None),
 'Orlando':        (2_957_672, 2_673_376, 5.25, 1, 0, 0, 0.5, 28.5384, -81.3789, 15),
 'Portland':       (2_542_282, 2_512_859, 5.25, 1, 0, 1, 1.0, 45.5152, -122.6784, 23),
 'Nashville':      (2_197_416, 2_014_444, 5.25, 2, 0, 0, 0.0, 36.1627, -86.7816, 25),
 'Raleigh':        (1_595_720, 1_413_982, 5.25, 1, 1, 0, 0.0, 35.7796, -78.6382, 22),
 'Salt Lake City': (1_308_377, 1_257_936, 5.25, 2, 1, 1, 1.0, 40.7608, -111.8910, 28),
}
# MLB ballparks for the 2028 map (A's in Las Vegas)
PARKS = {'Toronto': (43.6414, -79.3894), 'Boston': (42.3467, -71.0972), 'New York (AL)': (40.8296, -73.9262), 'New York (NL)': (40.7571, -73.8458),
 'Philadelphia': (39.9061, -75.1665), 'Baltimore': (39.2839, -76.6217), 'Washington': (38.8730, -77.0074), 'Pittsburgh': (40.4469, -80.0057),
 'Cleveland': (41.4962, -81.6852), 'Detroit': (42.3390, -83.0485), 'Cincinnati': (39.0979, -84.5082), 'Atlanta': (33.8908, -84.4678),
 'Miami': (25.7781, -80.2196), 'Tampa Bay': (27.7682, -82.6534), 'Chicago (NL)': (41.9484, -87.6553), 'Chicago (AL)': (41.8299, -87.6338),
 'Milwaukee': (43.0280, -87.9712), 'Minnesota': (44.9817, -93.2776), 'St. Louis': (38.6226, -90.1928), 'Kansas City': (39.0517, -94.4803),
 'Houston': (29.7573, -95.3555), 'Texas': (32.7473, -97.0847), 'Colorado': (39.7559, -104.9942), 'Arizona': (33.4455, -112.0667),
 'Las Vegas (Athletics, 2028)': (36.1027, -115.1734), 'San Diego': (32.7076, -117.1570), 'Los Angeles (NL)': (34.0739, -118.2400),
 'Los Angeles (AL)': (33.8003, -117.8827), 'San Francisco': (37.7786, -122.3893), 'Seattle': (47.5914, -122.3325)}

def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))

rows = []
for m, (p, p0, yrs, t4, o, f, s, la, lo, mr) in CAND.items():
    d = sorted(((km((la, lo), xy), n) for n, xy in PARKS.items()), key=lambda x: x[0])
    rows.append(dict(market=m, pop=p, cagr=round(((p / p0) ** (1 / yrs) - 1) * 100, 2), big4=t4, owner=o, funding=f, site=s,
                     readiness=o + f + s, nearest_park=d[0][1], nearest_km=round(d[0][0]), second_park=d[1][1], second_km=round(d[1][0]), media_rank=mr))
M = pd.DataFrame(rows)
M.to_csv(HERE / 'markets.csv', index=False)

# Montreal against the 27 existing MLB metro areas (two-team markets counted once)
MLB = {'New York': (20_112_448, 2), 'Los Angeles': (12_844_441, 2), 'Chicago': (9_434_123, 2), 'Dallas-Fort Worth': (8_477_157, 1),
 'Houston': (7_904_627, 1), 'Toronto': (7_108_874, 1), 'Atlanta': (6_482_182, 1), 'Washington': (6_465_724, 1), 'Miami': (6_391_072, 1),
 'Philadelphia': (6_329_118, 1), 'Phoenix': (5_228_938, 1), 'Boston': (5_034_221, 1), 'San Francisco-Oakland': (4_630_041, 1),
 'Detroit': (4_390_913, 1), 'Seattle': (4_161_883, 1), 'Minneapolis-St. Paul': (3_790_295, 1), 'Tampa-St. Petersburg': (3_418_895, 1),
 'San Diego': (3_282_248, 1), 'Denver': (3_092_037, 1), 'Baltimore': (2_857_781, 1), 'St. Louis': (2_814_421, 1), 'Pittsburgh': (2_421_992, 1),
 'Las Vegas': (2_407_226, 1), 'Cincinnati': (2_312_858, 1), 'Kansas City': (2_270_682, 1), 'Cleveland': (2_165_775, 1), 'Milwaukee': (1_575_010, 1)}
mk = pd.DataFrame([dict(market=k, pop=v[0], clubs=v[1], per_club=v[0] / v[1]) for k, v in MLB.items()])
mk.to_csv(HERE / 'mlb_markets.csv', index=False)
mtl = CAND['Montreal'][0]
R = {'sources': SOURCES, 'candidates': M.to_dict('records')}
R['mtl_rank_among_mlb_metros'] = int((mk['pop'] > mtl).sum() + 1)
R['mlb_metros'] = int(len(mk))
R['mlb_metros_smaller_than_mtl'] = int((mk['pop'] < mtl).sum())
R['mtl_vs_next_candidate'] = round(mtl / M[M.market != 'Montreal']['pop'].max(), 2)
R['mtl_vs_smallest_mlb'] = round(mtl / mk['pop'].min(), 2)
R['median_mlb_per_club'] = round(float(mk.per_club.median()))
R['mtl_vs_median_per_club'] = round(mtl / mk.per_club.median(), 2)

# ---- Scorecard ----
# Five measures, each standardized across the six candidates.
Mi = M.set_index('market')
X = pd.DataFrame({'size': np.log(Mi['pop']), 'growth': Mi.cagr, 'competition': -Mi.big4,
                  'room': np.log(Mi.nearest_km), 'readiness': Mi.readiness})
Z = (X - X.mean()) / X.std(ddof=0)
R['z'] = Z.round(2).to_dict('index')
def rank_with(w):
    s = Z.values @ np.array(w)
    return pd.Series(s, index=Z.index).rank(ascending=False, method='min')
R['rank_equal_weights'] = rank_with([.2] * 5).astype(int).to_dict()
R['rank_market_only'] = rank_with([.25, .25, .25, .25, 0]).astype(int).to_dict()
R['rank_mlb_style'] = rank_with([.15, .10, .05, .10, .60]).astype(int).to_dict()   # readiness-heavy, like the owners' stated test
rng = np.random.default_rng(20261225)
W = rng.dirichlet(np.ones(5), 100_000)
S = Z.values @ W.T                                   # markets x draws
ranks = (-S).argsort(axis=0).argsort(axis=0) + 1
R['monte_carlo'] = {m: dict(first=round(float((ranks[i] == 1).mean() * 100), 1), top2=round(float((ranks[i] <= 2).mean() * 100), 1),
                            median_rank=float(np.median(ranks[i]))) for i, m in enumerate(Z.index)}
# What readiness weight does Montreal need to fall out of the top two?
for wr in np.arange(0, 0.81, 0.05):
    rest = (1 - wr) / 4
    r = rank_with([rest, rest, rest, rest, wr])['Montreal']
    if r > 2:
        R['mtl_drops_below_top2_at_readiness_weight'] = round(float(wr), 2); break
# East slot only: Montreal, Nashville, Raleigh and Orlando (Manfred wants one East and one West club)
east = ['Montreal', 'Nashville', 'Raleigh', 'Orlando']
ZE = Z.loc[east]; SE = ZE.values @ W.T; rE = (-SE).argsort(axis=0).argsort(axis=0) + 1
R['monte_carlo_east'] = {m: dict(first=round(float((rE[i] == 1).mean() * 100), 1)) for i, m in enumerate(east)}
json.dump(R, open(HERE / 'market_results.json', 'w'), indent=1, default=str)
print(M.to_string()); print(json.dumps({k: v for k, v in R.items() if k not in ('candidates', 'sources')}, indent=1))
