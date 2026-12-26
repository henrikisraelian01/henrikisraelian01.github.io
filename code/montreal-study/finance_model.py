"""Part IV: a ten-season financial model of a Montreal expansion club (2032-2041).

Every input is listed in INPUTS with its basis. The Excel workbook implements the same
formulas, and this script is used to check it. Outputs: finance_results.json
"""
import json
import numpy as np, pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent
curves = json.load(open(HERE / 'curves.json'))
CURVE_RAW = [curves['expansion_modern_curve'][str(i)] for i in range(1, 11)]   # median of the 1993 and 1998 clubs, seasons 1-10
# Seasons 2-9 use a three-season average so one-off spikes (Coors Field's 1995 opening, Arizona's 2002 title defense)
# do not drive single years of the projection. Seasons 1 and 10 keep their raw values.
CURVE = [CURVE_RAW[0]] + [sum(CURVE_RAW[i - 1:i + 2]) / 3 for i in range(1, 9)] + [CURVE_RAW[9]]

BM = json.load(open(HERE / 'benchmarks.json'))       # reported benchmarks, see benchmarks.py

# Demand scenarios come from the spread among the four modern expansion clubs: the bear case draws like
# the 1993 Marlins relative to the median club over ten seasons, the bull case like the 1998 Diamondbacks.
_m = pd.read_csv(HERE / 'curves.csv'); _m = _m[_m.club.str.contains('199')].groupby('club').rel.mean() / (sum(CURVE_RAW) / 10)
DEMAND_BEAR = round(float(_m['Florida Marlins (1993)']), 2)
DEMAND_BULL = round(float(_m['Arizona Diamondbacks (1998)']), 2)

INPUTS = dict(                     # base case. Money in US$ millions unless noted. Benchmarks are 2025-season levels.
    first_season=2032, base_year=2025, mlb_avg_att=29_471, capacity=33_000, home_games=81,
    demand_factor=1.00,                                # scenario scaler on the expansion curve
    fx=0.6911,                                         # US$ per C$ used in the projection (Bank of Canada, Dec. 16, 2026)
    fx_set=BM['fx_set'],                               # rate used once to turn U.S. benchmarks into Canadian-dollar prices
    seat_usd=BM['seat_per_fan_usd'],                   # seating and suites per fan (Sportico mix, 2025)
    other_usd=BM['other_per_fan_usd'],                 # concessions, parking and other per fan
    sponsor_usd=BM['sponsorship_usd'],                 # team sponsorship per club
    local_media_usd=BM['local_media_mlbmedia'],        # local media, MLB Media level (Cardinals, 2026)
    central_usd=BM['central_usd_32'],                  # central revenue per club, 2025 pie split 32 ways
    holdback=BM['holdback_usd'], holdback_seasons=BM['holdback_seasons'],   # 1998 expansion terms
    rev_growth=BM['rev_growth'],                       # Forbes league revenue, 2015 to 2025 seasons
    payroll_floor=BM['payroll_floor'], payroll_year=BM['payroll_year'],     # grows with league revenue
    nonplayer_usd=BM['nonplayer_usd'],                 # median of the ten least valuable clubs, 2025
    fee=2500.0, stadium=BM['stadium'], public_share=BM['public_share_as'], exit_multiple=4.98, disc=0.07)
SCEN = {'Bear': dict(demand_factor=DEMAND_BEAR, local_media_usd=10.0, central_usd=BM['central_usd_32'], public_share=0.0, exit_multiple=4.69),
        'Base': {},
        'Bull': dict(demand_factor=DEMAND_BULL, local_media_usd=BM['local_media_pooled'], central_usd=BM['central_usd_30'], public_share=BM['public_share_rays'], exit_multiple=6.32)}

def run(over=None, fx=None):
    p = dict(INPUTS, **(over or {}))
    if fx is not None: p['fx'] = fx
    rows = []
    for i in range(10):
        year = p['first_season'] + i
        g_r = (1 + p['rev_growth']) ** (year - p['base_year'])          # benchmark level grown to the season
        g_p = (1 + p['rev_growth']) ** (year - p['payroll_year'])       # payroll floor grown from 2028
        demand = p['mlb_avg_att'] * CURVE[i] * p['demand_factor']
        att = min(p['capacity'], demand)
        fans = att * p['home_games'] / 1e6
        gate = fans * (p['seat_usd'] + p['other_usd']) / p['fx_set'] * g_r                # C$M
        cad_rev = gate + (p['sponsor_usd'] + p['local_media_usd']) / p['fx_set'] * g_r
        central = p['central_usd'] * g_r - (p['holdback'] if i < p['holdback_seasons'] else 0.0)
        rev_usd = cad_rev * p['fx'] + central
        nonplayer_cad = p['nonplayer_usd'] / p['fx_set'] * g_r
        payroll = p['payroll_floor'] * g_p
        cost_usd = payroll + nonplayer_cad * p['fx']
        rows.append(dict(season=year, att=round(att), fans_m=fans, cad_rev=cad_rev, central=central, rev_usd=rev_usd,
                         payroll=payroll, nonplayer_cad=nonplayer_cad, nonplayer_usd=nonplayer_cad * p['fx'], op_inc=rev_usd - cost_usd))
    d = pd.DataFrame(rows)
    outlay = p['fee'] + p['stadium'] * (1 - p['public_share'])
    exit_v = d.rev_usd.iloc[-1] * p['exit_multiple']
    cf = [-outlay] + d.op_inc.tolist(); cf[-1] += exit_v
    irr = np.nan
    lo, hi = -0.5, 0.5
    f = lambda r: sum(c / (1 + r) ** t for t, c in enumerate(cf))
    if f(lo) * f(hi) < 0:
        for _ in range(200):
            mid = (lo + hi) / 2
            if f(lo) * f(mid) <= 0: hi = mid
            else: lo = mid
        irr = mid
    npv = f(p['disc'])
    return d, dict(outlay=outlay, exit_value=exit_v, irr=irr, npv=npv, rev_y1=d.rev_usd.iloc[0], rev_y4=d.rev_usd.iloc[3], rev_y10=d.rev_usd.iloc[-1],
                   oi_y1=d.op_inc.iloc[0], oi_y4=d.op_inc.iloc[3], oi_y10=d.op_inc.iloc[-1], oi_sum=d.op_inc.sum(),
                   att_y1=int(d.att.iloc[0]), att_y4=int(d.att.iloc[3]), att_y10=int(d.att.iloc[-1]),
                   cad_share_y4=d.cad_rev.iloc[3] * p['fx'] / d.rev_usd.iloc[3])

R = {'inputs': INPUTS, 'scenarios': SCEN, 'curve': CURVE, 'curve_raw': CURVE_RAW, 'demand_ratios': {k: round(float(v), 3) for k, v in _m.items()}}
for k, v in SCEN.items():
    d, s = run(v)
    R[k] = {a: (round(float(b), 3) if isinstance(b, (float, np.floating)) else b) for a, b in s.items()}
    if k == 'Base': R['base_table'] = d.round(2).to_dict('records')
# FX: operating income in season 4 at different exchange rates
R['fx_grid'] = {f'{x:.2f}': round(float(run(None, x)[1]['oi_y4']), 1) for x in [0.62, 0.66, 0.6911, 0.72, 0.75, 0.80]}
b0, b1 = run(None, 0.6911)[1]['oi_y4'], run(None, 0.7011)[1]['oi_y4']
R['fx_per_cent'] = round(float(b1 - b0), 2)
# break-even exchange rate in season 4
lo, hi = 0.2, 1.5
for _ in range(100):
    mid = (lo + hi) / 2
    if run(None, mid)[1]['oi_y4'] < 0: lo = mid
    else: hi = mid
R['fx_breakeven_y4'] = round(mid, 4)
# Value test: revenue needed for the franchise to be worth the fee
R['rev_needed_small_mult'] = round(INPUTS['fee'] / 4.98)
R['rev_needed_all_mult'] = round(INPUTS['fee'] / 6.32)
# IRR grid: fee x exit multiple
R['irr_grid'] = {f'{fee:.0f}': {f'{m:.2f}': round(float(run(dict(fee=fee, exit_multiple=m))[1]['irr']) * 100, 1) for m in [4.69, 4.98, 5.5, 6.32, 7.0]} for fee in [2000, 2250, 2500, 2750, 3000]}
# Attendance needed at base prices for operating break-even in season 4
for a in range(10000, 40001, 250):
    if run(dict(capacity=a, demand_factor=5))[1]['oi_y4'] >= 0:
        R['att_breakeven_y4'] = a; break
# ---- Value view: the bet an expansion owner makes ----
# Forbes average team value: $1.3B in 2016 (AP, March 23, 2016) and $2.908B in 2026 (mean of the 30 Forbes 2026 values)
R['value_cagr_2016_2026'] = round(((2.908 / 1.3) ** 0.1 - 1) * 100, 2)
R['mult_2016'] = round(1300 / (8400 / 30), 2)       # 2015-season league revenue $8.4B (Forbes, 2016)
R['mult_2026'] = round(2908 / 411.7, 2)             # mean value / mean revenue, Forbes 2026
def irr_of(cf):
    f = lambda r: sum(c / (1 + r) ** t for t, c in enumerate(cf))
    lo, hi = -0.9, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(lo) * f(mid) <= 0: hi = mid
        else: lo = mid
    return mid
for name, over in [('Base', {}), ('Bear', SCEN['Bear']), ('Bull', SCEN['Bull'])]:
    d, s_ = run(over)
    p = dict(INPUTS, **over)
    outlay = s_['outlay']; ois = d.op_inc.tolist()
    pv_oi = sum(o / 1.07 ** (t + 1) for t, o in enumerate(ois))
    need = (outlay - pv_oi) * 1.07 ** 10                     # exit value needed for a 7% return
    g = (2.908 / 1.3) ** 0.1 - 1
    v_path = p['fee'] * (1 + g) ** 10                         # fee compounding at the 2016-26 pace
    cf = [-outlay] + ois; cf[-1] += v_path
    R[name]['exit_needed_7pct'] = round(need)
    R[name]['exit_if_value_grows'] = round(v_path)
    R[name]['irr_if_value_grows'] = round(irr_of(cf) * 100, 1)
    R[name]['growth_needed_7pct'] = round(((need / p['fee']) ** 0.1 - 1) * 100, 1)
    R[name]['mult_needed_7pct'] = round(need / d.rev_usd.iloc[-1], 2)
json.dump(R, open(HERE / 'finance_results.json', 'w'), indent=1, default=float)
print(json.dumps({k: v for k, v in R.items() if k not in ('base_table',)}, indent=1, default=float))
print(pd.DataFrame(R['base_table']).to_string())
