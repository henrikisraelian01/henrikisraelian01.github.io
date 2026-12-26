"""Charts for the Montreal report (PNG, 200 dpi)."""
import json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
HERE = Path(__file__).resolve().parent; OUT = HERE / 'charts'; OUT.mkdir(exist_ok=True)
plt.rcParams.update({'font.family': 'Liberation Serif', 'font.size': 10.5, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.edgecolor': '#9CA3AF', 'axes.labelcolor': '#374151', 'xtick.color': '#374151', 'ytick.color': '#374151'})
BLUE, RED, GRAY, INK, MUTE = '#1F4E9C', '#C8102E', '#C9CED6', '#1F2937', '#6B7280'
CAT = ['#257de0', '#f47230', '#00b894', '#d29b00', '#e24d8b', '#6a4ce2']
ex = pd.read_csv(HERE / 'expos_seasons.csv'); mon = ex[ex.team == 'MON']
pay = pd.read_csv(HERE / 'payroll_ranks.csv'); pay = pay[pay.team == 'MON']
fin = json.load(open(HERE / 'finance_results.json')); mk = json.load(open(HERE / 'market_results.json'))
cur = pd.read_csv(HERE / 'curves.csv'); cj = json.load(open(HERE / 'curves.json'))

def save(fig, name):
    fig.savefig(OUT / name, dpi=200, bbox_inches='tight'); plt.close(fig)

# 1. Attendance per game vs NL average
fig, ax = plt.subplots(figsize=(7.2, 3.3))
cols = [RED if y == 1994 else (BLUE if y <= 1993 else '#7F9CC9') for y in mon.year]
ax.bar(mon.year, mon.apg / 1000, color=cols, width=0.78)
ax.plot(mon.year, mon.nl_apg / 1000, color=INK, lw=1.6, label='NL average per game')
ax.set_ylabel('Attendance per home game (thousands)'); ax.set_xlim(1968, 2005)
ax.axvline(1976.5, color=MUTE, lw=0.8, ls=':'); ax.text(1972.5, 21.5, 'Jarry Park', ha='center', color=MUTE, fontsize=9)
ax.text(1981, 33.5, 'Olympic Stadium', ha='center', color=MUTE, fontsize=9)
ax.annotate('1994: best record\nin baseball, 11th in\nNL attendance', xy=(1994, 24.5), xytext=(1997.3, 22.5), fontsize=8.5, color=RED,
            arrowprops=dict(arrowstyle='-', color=RED, lw=0.8))
ax.legend(frameon=False, loc='upper left', fontsize=9, bbox_to_anchor=(0, 0.93)); ax.set_ylim(0, 36)
save(fig, 'mtl_att.png')

# 2. Payroll relative to MLB average
fig, ax = plt.subplots(figsize=(7.2, 2.9))
ax.bar(pay.year, pay.rel * 100, color=[RED if y == 1994 else BLUE for y in pay.year], width=0.75)
ax.axhline(100, color=INK, lw=1); ax.text(1984.6, 103, 'MLB average', fontsize=9, color=INK)
for y, r, rk, n in zip(pay.year, pay.rel, pay['rank'], pay.teams):
    if rk == n: ax.text(y, r * 100 + 3, 'last', ha='center', fontsize=7.5, color=RED)
ax.set_ylabel('Expos payroll as % of\nMLB average'); ax.set_ylim(0, 120); ax.set_xlim(1984.3, 2004.7); ax.set_xticks(range(1985, 2005, 2))
save(fig, 'mtl_pay.png')

# 3. Exhibition crowds
exh = [(2014, 96350, 'Mets'), (2015, 96545, 'Reds'), (2016, 106102, 'Red Sox'), (2017, 95382, 'Pirates'), (2018, 50971, 'Cardinals')]
fig, ax = plt.subplots(figsize=(7.2, 2.6))
ax.bar([e[0] for e in exh], [e[1] / 2000 for e in exh], color=BLUE, width=0.6)
for y, t, o in exh: ax.text(y, t / 2000 + 1, f'{t/2000:,.0f}K\nvs. {o}', ha='center', fontsize=8.5, color=INK)
ax.bar([2019], [24.482], color='#7F9CC9', width=0.6); ax.text(2019, 25.5, '24K\nGame 1 only', ha='center', fontsize=8.5, color=INK)
ax.set_ylabel('Average per game (thousands)'); ax.set_ylim(0, 66); ax.set_xticks(range(2014, 2020))
save(fig, 'mtl_exh.png')

# 4. Montreal against MLB metros and the other candidates
mm = pd.read_csv(HERE / 'mlb_markets.csv'); cand = pd.read_csv(HERE / 'markets.csv')
rows = [(r.market, r['pop'], 'mlb') for _, r in mm.iterrows() if r['pop'] < 7_200_000] + [(r.market + ' *', r['pop'], 'cand' if r.market != 'Montreal' else 'mtl') for _, r in cand.iterrows()]
rows.sort(key=lambda x: x[1])
fig, ax = plt.subplots(figsize=(7.2, 6.4))
ax.barh(range(len(rows)), [r[1] / 1e6 for r in rows], color=[RED if r[2] == 'mtl' else ('#7F9CC9' if r[2] == 'cand' else GRAY) for r in rows], height=0.7)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=8.6)
for i, r in enumerate(rows): ax.text(r[1] / 1e6 + 0.05, i, f'{r[1]/1e6:.2f}M', va='center', fontsize=7.6, color=INK)
ax.set_xlabel('Metro population, July 1, 2025 (millions)'); ax.set_xlim(0, 8.2)
ax.text(8.1, 0.2, '* expansion candidate\nGray: current MLB market', ha='right', fontsize=8.5, color=MUTE)
save(fig, 'mtl_pop.png')

# 5. Expansion attendance curves
fig, ax = plt.subplots(figsize=(7.2, 3.2))
for i, (club, g) in enumerate(cur[cur.club.str.contains('199')].groupby('club')):
    ax.plot(g.season, g.rel, color=CAT[i], lw=1.4, marker='o', ms=3, label=club)
fr_ = json.load(open(HERE / 'finance_results.json'))
ax.plot(range(1, 11), fr_['curve_raw'], color=INK, lw=1.2, ls='--', label='Median of the four')
ax.plot(range(1, 11), fr_['curve'], color=INK, lw=2.6, label='Smoothed path used in the model')
ax.axhline(1, color=MUTE, lw=0.8, ls=':'); ax.text(10.1, 1.0, 'MLB\naverage', fontsize=8.5, color=MUTE, va='center')
ax.set_xlabel('Season of play'); ax.set_ylabel('Attendance per game ÷\nMLB average'); ax.set_xticks(range(1, 11))
ax.legend(frameon=False, fontsize=8.2, ncol=3, loc='upper center', bbox_to_anchor=(0.5, -0.2)); ax.set_ylim(0.3, 2.0)
save(fig, 'mtl_curves.png')

# 6. Base, bear and bull operating income
fig, ax = plt.subplots(figsize=(7.2, 3.0))
yrs = list(range(2032, 2042))
import importlib.util, sys
spec = importlib.util.spec_from_file_location('fm', HERE / 'finance_model.py')
src = open(HERE / 'finance_model.py').read().split('R = {')[0]
ns = {'__file__': str(HERE / 'finance_model.py')}; exec(src, ns)
for i, (nm, ov) in enumerate([('Bear', ns['SCEN']['Bear']), ('Base', {}), ('Bull', ns['SCEN']['Bull'])]):
    d, _ = ns['run'](ov)
    ax.plot(yrs, d.op_inc, color=[RED, INK, BLUE][i], lw=2 if nm == 'Base' else 1.4, marker='o', ms=3, label=f'{nm} case')
ax.axhline(0, color=MUTE, lw=0.8); ax.set_ylabel('Operating income (US$M)'); ax.set_xticks(yrs)
ax.legend(frameon=False, fontsize=9, ncol=3, loc='upper center', bbox_to_anchor=(0.5, -0.12))
save(fig, 'mtl_oi.png')

# 7. Currency sensitivity
fig, ax = plt.subplots(figsize=(7.2, 2.7))
xs = np.arange(0.60, 0.851, 0.01); ys = [ns['run'](None, x)[1]['oi_y4'] for x in xs]
ax.plot(xs, ys, color=BLUE, lw=2)
for x, lab in [(0.6911, 'Dec. 2026\n0.69'), (0.63, 'When Brochu sold\nin 1999, about 0.63'), (0.80, '0.80')]:
    y = ns['run'](None, x)[1]['oi_y4']; ax.plot(x, y, 'o', color=RED if x < 0.65 else INK, ms=5); ax.text(x, y + (max(ys) - min(ys)) * (0.12 if x < 0.65 else 0.07), lab, ha='center', fontsize=8.3)
ax.set_xlabel('US dollars per Canadian dollar'); ax.set_ylabel('Season 4 operating\nincome (US$M)'); ax.set_ylim(min(ys) - (max(ys) - min(ys)) * 0.1, max(ys) + (max(ys) - min(ys)) * 0.32)
save(fig, 'mtl_fx.png')

# 8. Monte Carlo rank shares
mc = mk['monte_carlo']; order = sorted(mc, key=lambda m: -mc[m]['top2'])
fig, ax = plt.subplots(figsize=(7.2, 2.8))
first = [mc[m]['first'] for m in order]; second = [mc[m]['top2'] - mc[m]['first'] for m in order]
ax.barh(range(len(order)), first, color=BLUE, height=0.6, label='Ranked first')
ax.barh(range(len(order)), second, left=first, color='#7F9CC9', height=0.6, label='Ranked second')
for i, m in enumerate(order): ax.text(mc[m]['top2'] + 1, i, f"{mc[m]['top2']:.0f}%", va='center', fontsize=9, color=INK)
ax.set_yticks(range(len(order))); ax.set_yticklabels(order); ax.invert_yaxis(); ax.set_xlim(0, 100)
ax.set_xlabel('Share of 100,000 random weightings'); ax.legend(frameon=False, fontsize=9, loc='lower right')
save(fig, 'mtl_mc.png')

# 9. Value test
b = fin['Base']
fig, ax = plt.subplots(figsize=(7.2, 2.5))
items = [('Owner outlay\n(fee + private stadium)', b['outlay']), ('Value in 2041 at today\'s\nsmall-market multiple', b['exit_value']),
         ('Value in 2041 if it grows\nat the 2016-26 pace', b['exit_if_value_grows']), ('Value needed for a\n7% annual return', b['exit_needed_7pct'])]
ax.barh(range(4), [v / 1000 for _, v in items], color=[INK, GRAY, '#7F9CC9', RED], height=0.6)
for i, (_, v) in enumerate(items): ax.text(v / 1000 + 0.1, i, f'${v/1000:.1f}B', va='center', fontsize=9.5)
ax.set_yticks(range(4)); ax.set_yticklabels([n for n, _ in items], fontsize=9); ax.invert_yaxis(); ax.set_xlim(0, 9.5)
ax.set_xlabel('US$ billions (base case)')
save(fig, 'mtl_value.png')
print('charts done')
