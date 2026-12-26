"""Reported benchmarks behind the Part IV financial model.

Every revenue and cost input in finance_model.py comes from this file. Each number carries
its source. Outputs: benchmarks.json and cost_benchmark.csv (used by the Excel workbook).
"""
import json, statistics
import pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent

B = {}
# ---- League revenue mix, 2025 season ----
# Sportico estimate of MLB team revenue, 2025 season: $13.2B, split 33% seating and suites,
# 25% central revenue (league media, sponsorship and merchandise, net of revenue sharing),
# 17% local media, 14% team sponsorship, 12% concessions, parking and other.
# Reported by George Priestman, GiveMeSport, November 17, 2026.
B['league_rev_2025'] = 13_200.0
B['share'] = dict(seating=0.33, central=0.25, local_media=0.17, sponsorship=0.14, other=0.12)
B['clubs_now'], B['clubs_after'] = 30, 32
# MLB 2025 paid attendance: 71,409,421 (MLB.com and AP, September 2025)
B['fans_2025'] = 71_409_421
B['seat_per_fan_usd'] = B['league_rev_2025'] * 1e6 * B['share']['seating'] / B['fans_2025']
B['other_per_fan_usd'] = B['league_rev_2025'] * 1e6 * B['share']['other'] / B['fans_2025']
B['sponsorship_usd'] = B['league_rev_2025'] * B['share']['sponsorship'] / B['clubs_now']
B['central_usd_30'] = B['league_rev_2025'] * B['share']['central'] / B['clubs_now']
B['central_usd_32'] = B['central_usd_30'] * B['clubs_now'] / B['clubs_after']   # same pie, 32 ways

# ---- Local media ----
# Cardinals expect to net about $20M from local TV in 2026 after moving to MLB Media
# (Drew Lerner, Awful Announcing, February 5, 2026).
# Ampere Analysis: MLB regional rights worth about $1.6B in 2026 (InsiderSport, October 19, 2026).
# MLB's bargaining proposal would pool all local media revenue and share it equally.
B['local_media_mlbmedia'] = 20.0
B['local_media_pooled'] = 1_600.0 / B['clubs_now']

# ---- Central-fund holdback ----
# The 1998 expansion clubs gave up $5M a year from the central fund for their first five seasons
# (SABR, Tampa Bay Rays team ownership history; Sports Business Daily, March 10, 1995).
B['holdback_usd'], B['holdback_seasons'] = 5.0, 5

# ---- League revenue growth ----
# Forbes league revenue: $8.4B for the 2015 season (Forbes, 2016) and $12.352B for the 2025 season
# (sum of the 30 Forbes 2026 revenues in forbes_2026.csv).
forbes = pd.read_csv(HERE / 'forbes_2026.csv')
B['forbes_rev_2015'] = 8_400.0
B['forbes_rev_2025'] = float(forbes.revenue_m.sum())
B['rev_growth'] = (B['forbes_rev_2025'] / B['forbes_rev_2015']) ** 0.1 - 1

# ---- Non-player costs ----
# For the ten least valuable clubs in Forbes 2026 (2025 season): revenue minus operating income
# minus final 2025 luxury-tax payroll (AP, December 2025). What is left is everything a club
# spends that is not major league payroll.
cost = pd.DataFrame([
    # team, Forbes revenue, Forbes operating income, AP 2025 luxury-tax payroll (US$M)
    ('Milwaukee Brewers', 354, 47, 143.503166), ('Detroit Tigers', 363, 27, 188.162067),
    ('Minnesota Twins', 315, 11, 141.653205), ('Tampa Bay Rays', 290, 31, 103.438452),
    ('Colorado Rockies', 319, 20, 146.730542), ('Cleveland Guardians', 337, 53, 128.186431),
    ('Kansas City Royals', 330, 25, 180.975889), ('Pittsburgh Pirates', 330, 48, 108.626221),
    ('Cincinnati Reds', 336, 26, 144.256289), ('Miami Marlins', 320, 53, 86.926975)],
    columns=['team', 'revenue', 'operating_income', 'payroll_2025'])
cost['nonplayer'] = cost.revenue - cost.operating_income - cost.payroll_2025
cost.to_csv(HERE / 'cost_benchmark.csv', index=False)
B['nonplayer_usd'] = float(statistics.median(cost.nonplayer))

# ---- Payroll ----
# Owners' November 2026 proposal: $180.2M floor in 2028 on a luxury-tax payroll basis (MLB.com,
# November 4, 2026). MLB says player pay would grow at the same rate as league revenue
# (Mark Feinsand, MLB.com, July 31, 2026).
B['payroll_floor'], B['payroll_year'] = 180.2, 2028

# ---- Ballpark ----
# Rays, Tampa: $2.36B with $876M public (MLB.com, Dec. 2026; Bay News 9, Aug. 28, 2026).
# Athletics, Las Vegas: about $2B with up to $380M public (AP, Dec. 2025).
B['parks'] = {'Rays': (2360.0, 876.0), 'Athletics': (2000.0, 380.0)}
B['stadium'] = statistics.mean(c for c, _ in B['parks'].values())
B['public_share_as'] = 380.0 / 2000.0
B['public_share_rays'] = 876.0 / 2360.0

# ---- Exchange rate used to set Canadian-dollar prices ----
B['fx_set'] = 0.6911          # Bank of Canada, December 16, 2026

json.dump(B, open(HERE / 'benchmarks.json', 'w'), indent=1)
if __name__ == '__main__':
    for k, v in B.items():
        print(f'{k:22} {v}')
    print(cost.round(1).to_string(index=False))
