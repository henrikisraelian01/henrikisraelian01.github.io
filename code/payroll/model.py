"""Multi-year payroll and Competitive Balance Tax model for all 30 clubs.

Inputs (data/raw/)
- fangraphs_breakdown_2027.txt  FanGraphs RosterResource projections for all 30 clubs:
  2027 payroll, 2027 CBT payroll and guaranteed commitments for 2028-2030.
- fangraphs_clubs.txt            contract detail and CBT payroll by year, 2027-2031,
  for the Mets, Yankees, Phillies, Blue Jays and Red Sox.
- cbt_2026_payors.txt            which clubs paid the tax in 2024-2026, which sets
  each club's rate in 2027 under the expired rules.

There is no CBA for 2027 yet, so the thresholds are scenarios, not facts:
- freeze: the 2026 lines ($244M base, then +20, +40, +60) stay in place.
- trend: the base line keeps rising $3.5M a year, its average from 2022 to 2026.
- mlb_proposal: the tax applies in 2027 at 2026 levels, then MLB's proposed
  $258.2M cap and $180.2M floor start in 2028. MLB has not said how either
  would grow, so both are held flat.
"""
import json
import os

import cbt

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, 'data', 'raw')
OUT = os.path.join(HERE, 'output')
YEARS = [2027, 2028, 2029, 2030, 2031]
CAP, FLOOR = 258.2, 180.2

NAMES = {'LAD': 'Dodgers', 'NYM': 'Mets', 'NYY': 'Yankees', 'PHI': 'Phillies', 'TOR': 'Blue Jays',
         'SDP': 'Padres', 'ATL': 'Braves', 'HOU': 'Astros', 'BOS': 'Red Sox', 'SFG': 'Giants', 'DET': 'Tigers',
         'TEX': 'Rangers', 'CHC': 'Cubs', 'ARI': 'Diamondbacks', 'MIN': 'Twins', 'BAL': 'Orioles',
         'SEA': 'Mariners', 'MIL': 'Brewers', 'COL': 'Rockies', 'KCR': 'Royals', 'CLE': 'Guardians',
         'CHW': 'White Sox', 'TBR': 'Rays', 'LAA': 'Angels', 'CIN': 'Reds', 'PIT': 'Pirates',
         'ATH': 'Athletics', 'MIA': 'Marlins', 'STL': 'Cardinals', 'WSN': 'Nationals'}


def rows(name):
    return [l.rstrip('\n').split('|') for l in open(os.path.join(RAW, name), encoding='utf-8')
            if l.strip() and not l.startswith('#')]


def base_line(scenario, year):
    if scenario == 'trend':
        return 244.0 + 3.5 * (year - 2026)
    return 244.0


def marginal_rate(payroll, threshold, status):
    over = payroll - threshold
    if over <= 0:
        return 0.0
    tier = min(int(over // 20), 3)
    return cbt.RATES[status][tier]


def main():
    os.makedirs(OUT, exist_ok=True)
    status = {r[0]: int(r[4]) for r in rows('cbt_2026_payors.txt')}
    paid_2026 = {r[0] for r in rows('cbt_2026_payors.txt') if r[3] == '1'}

    clubs = []
    for t, pay, tax_pay, g, a, p, c28, c29, c30 in rows('fangraphs_breakdown_2027.txt'):
        st = status.get(t, 1)
        row = dict(code=t, club=NAMES[t], payroll_2027=float(pay), cbt_2027=float(tax_pay),
                   guaranteed_pct=float(g), arb_pct=float(a), prearb_pct=float(p),
                   commit_2028=float(c28), commit_2029=float(c29), commit_2030=float(c30),
                   paid_2026=t in paid_2026, status_2027=st)
        for sc in ('freeze', 'trend'):
            line = base_line(sc, 2027)
            row[f'tax_2027_{sc}'] = round(cbt.tax(row['cbt_2027'] * 1e6, line * 1e6, st) / 1e6, 1)
            row[f'room_2027_{sc}'] = round(line - row['cbt_2027'], 1)
            row[f'cost_per_dollar_2027_{sc}'] = round(1 + marginal_rate(row['cbt_2027'], line, st), 3)
        row['cap_room_2028_committed'] = round(CAP - row['commit_2028'], 1)
        row['floor_gap_2028_committed'] = round(max(FLOOR - row['commit_2028'], 0), 1)
        clubs.append(row)

    # five clubs with contract detail
    detail = {}
    for r in rows('fangraphs_clubs.txt'):
        kind, code = r[0], r[1]
        d = detail.setdefault(code, dict(contracts=[], payroll={}, cbt={}))
        if kind == 'G':
            d['contracts'].append(dict(player=r[2], aav=float(r[3]), years={str(y): v for y, v in zip(YEARS, r[4:9])}))
        elif kind == 'T':
            d[r[2]] = {str(y): float(v) for y, v in zip(YEARS, r[3:8])}
    for code, d in detail.items():
        st = status.get(code, 1)
        path = {}
        for sc in ('freeze', 'trend', 'mlb_proposal'):
            s, out = st, []
            for y in YEARS:
                pay = d['cbt'][str(y)]
                if sc == 'mlb_proposal' and y >= 2028:
                    out.append(dict(year=y, line=CAP, over=round(pay - CAP, 1), tax=None,
                                    note='hard cap: payroll above it is not allowed'))
                    continue
                line = base_line(sc, y)
                tx = cbt.tax(pay * 1e6, line * 1e6, s) / 1e6
                out.append(dict(year=y, line=line, over=round(pay - line, 1), tax=round(tx, 1), status=s))
                s = cbt.next_status(s, tx > 0)
            path[sc] = out
        d['scenarios'] = path
        d['status_2027'] = st

    totals = dict(tax_2027_freeze=round(sum(c['tax_2027_freeze'] for c in clubs), 1),
                  payors_2027_freeze=sum(c['tax_2027_freeze'] > 0 for c in clubs),
                  tax_2027_trend=round(sum(c['tax_2027_trend'] for c in clubs), 1),
                  payors_2027_trend=sum(c['tax_2027_trend'] > 0 for c in clubs),
                  over_cap_2028_committed=[c['club'] for c in clubs if c['commit_2028'] > CAP],
                  under_floor_2028_committed=sum(c['commit_2028'] < FLOOR for c in clubs))
    res = dict(clubs=clubs, detail=detail, totals=totals, cap=CAP, floor=FLOOR,
               lines_2026=cbt.tiers(cbt.THRESHOLDS[2026]))
    with open(os.path.join(OUT, 'payroll_model.json'), 'w') as f:
        json.dump(res, f, indent=1)
    import csv
    with open(os.path.join(OUT, 'clubs_2027.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(clubs[0]))
        w.writeheader()
        w.writerows(clubs)
    print(json.dumps(totals))
    for c in clubs[:10]:
        print(c['club'], c['cbt_2027'], c['status_2027'], c['tax_2027_freeze'], c['cost_per_dollar_2027_freeze'])


if __name__ == '__main__':
    main()
