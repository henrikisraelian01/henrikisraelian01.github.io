"""Build Montreal_MLB_Expansion_Model.xlsx with live formulas."""
import json
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter as L
from pathlib import Path
HERE = Path(__file__).resolve().parent; OUT = HERE / 'output' / 'Montreal_MLB_Expansion_Model.xlsx'
fin = json.load(open(HERE / 'finance_results.json')); mk = json.load(open(HERE / 'market_results.json'))
cur = pd.read_csv(HERE / 'curves.csv'); ex = pd.read_csv(HERE / 'expos_seasons.csv'); pay = pd.read_csv(HERE / 'payroll_ranks.csv')
forbes = pd.read_csv(HERE / 'forbes_2026.csv'); markets = pd.read_csv(HERE / 'markets.csv'); mlbm = pd.read_csv(HERE / 'mlb_markets.csv')

F = 'Arial'
BLUE = Font(name=F, size=10, color='0000FF'); BLACK = Font(name=F, size=10); GREEN = Font(name=F, size=10, color='008000')
BOLD = Font(name=F, size=10, bold=True); TITLE = Font(name=F, size=14, bold=True, color='1F3A5F'); SUB = Font(name=F, size=10, italic=True, color='555555')
HDR = Font(name=F, size=10, bold=True, color='FFFFFF'); HFILL = PatternFill('solid', fgColor='1F3A5F'); YEL = PatternFill('solid', fgColor='FFFF00')
GRAYF = PatternFill('solid', fgColor='F2F4F7'); THIN = Border(bottom=Side(style='thin', color='D0D5DD'))
USD = '$#,##0.0;($#,##0.0);-'; USD0 = '$#,##0;($#,##0);-'; CAD = '"C$"#,##0.0;("C$"#,##0.0);-'; PCT = '0.0%;(0.0%);-'; X = '0.00"x"'; NUM = '#,##0;(#,##0);-'

wb = Workbook()
def sheet(name, title, sub, widths):
    ws = wb.create_sheet(name)
    ws['A1'] = title; ws['A1'].font = TITLE; ws['A2'] = sub; ws['A2'].font = SUB
    for i, w in enumerate(widths, 1): ws.column_dimensions[L(i)].width = w
    ws.sheet_view.showGridLines = False
    return ws
def header(ws, row, labels, col=1):
    for j, t in enumerate(labels):
        c = ws.cell(row=row, column=col + j, value=t); c.font = HDR; c.fill = HFILL; c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
def put(ws, ref, v, font=BLACK, fmt=None, fill=None):
    c = ws[ref]; c.value = v; c.font = font
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    return c
def chart_fix(ch):
    ch.roundedCorners = False
    if ch.legend is not None: ch.legend.overlay = False
    for t in (ch.title, ch.x_axis.title, ch.y_axis.title):
        if t is not None: t.overlay = False
    ch.x_axis.delete = False; ch.y_axis.delete = False

# ---------------- README ----------------
rd = wb.active; rd.title = 'README'; rd.sheet_view.showGridLines = False
rd.column_dimensions['A'].width = 24; rd.column_dimensions['B'].width = 100
rd['A1'] = 'Montreal and the Expos: MLB Expansion Model'; rd['A1'].font = TITLE
rd['A2'] = 'Henrik Israelian, independent research, December 2026. All money in millions unless a cell says otherwise.'; rd['A2'].font = SUB
rows = [('How to use', 'Pick Bear, Base or Bull in Inputs!B5. Change any blue cell on the Inputs sheet and every other sheet updates.'),
        ('Blue text', 'Typed-in inputs and data, each with its basis or source beside it.'),
        ('Black text', 'Formulas. Do not type over them.'),
        ('Green text', 'A formula that pulls a value from another sheet.'),
        ('Yellow fill', 'Key assumptions worth testing first.'),
        ('Inputs', 'Scenario selector, scenario levers, the reported benchmarks behind every revenue and cost line, and the few assumptions that remain (marked as mine).'),
        ('Attendance', 'Ten-season attendance path built from how the 1993 and 1998 expansion clubs drew (Lahman Baseball Database).'),
        ('Projection', 'Revenue, costs and operating income for 2032 to 2041 in each season\'s own dollars, split by currency.'),
        ('Returns', 'Owner outlay, exit value, IRR and the franchise-value test.'),
        ('FX', 'How season-four operating income moves with the Canadian dollar, plus the break-even rate.'),
        ('Scorecard', 'Montreal against the five other leading candidates. Edit the weights to test your own view.'),
        ('Expos_History', 'Every Expos season, 1969 to 2004, with attendance against the NL average and payroll rank.'),
        ('Comparables', 'Forbes 2026 values and multiples, the non-player cost benchmark, MLB metro populations, ballpark costs, past expansion fees and exhibition crowds.'),
        ('Sources', 'Full list of sources.'),
        ('Code', 'The Python and SQL that produced the history, curves and scorecard are on the portfolio site under Code.')]
for i, (a, b) in enumerate(rows, 4):
    rd.cell(row=i, column=1, value=a).font = BOLD; c = rd.cell(row=i, column=2, value=b); c.font = BLACK; c.alignment = Alignment(wrap_text=True)
rd['A5'].font = Font(name=F, size=10, bold=True, color='0000FF'); rd['A8'].fill = YEL; rd['A7'].font = Font(name=F, size=10, bold=True, color='008000')

# ---------------- Inputs ----------------
ip = sheet('Inputs', 'Inputs', 'Change blue cells only. Scenario levers switch with the selector in B5. Money in US$ millions unless a unit says otherwise.', [46, 14, 12, 12, 12, 78])
put(ip, 'A5', 'Scenario', BOLD); c = put(ip, 'B5', 'Base', BLUE, fill=YEL); c.alignment = Alignment(horizontal='center')
dv = DataValidation(type='list', formula1='"Bear,Base,Bull"', allow_blank=False); ip.add_data_validation(dv); dv.add('B5')
put(ip, 'A6', 'Scenario number (helper)', BLACK); put(ip, 'B6', '=MATCH(B5,$C$8:$E$8,0)', BLACK)
base = fin['inputs']; bm = json.load(open(HERE / 'benchmarks.json'))
LEV = ['demand_factor', 'local_media_usd', 'central_usd', 'public_share', 'exit_multiple']
ROW = {k: 9 + i for i, k in enumerate(LEV)}
# fixed and derived rows, laid out first so formulas can point at them
FIX = [('First season of play', 'first_season', base['first_season'], '0', 'year', 'Passan (ESPN, Sept. 8, 2026) and the Toronto Star (Dec. 2026) both expect new clubs around 2032.'),
       ('Benchmark season', 'base_year', base['base_year'], '0', 'year', 'Revenue and cost benchmarks are 2025-season levels. Each line grows from here to the season it is used in. 2026 figures are used as they are, which understates them by about one year of growth.'),
       ('MLB average attendance per game, 2025', 'mlb_avg_att', base['mlb_avg_att'], NUM, 'fans', 'MLB: 71,409,421 fans in 2,423 openings, 29,471 per game (MLB.com and AP, Sept. 2025).'),
       ('MLB paid attendance, 2025', 'fans_2025', bm['fans_2025'], NUM, 'fans', 'Same source.'),
       ('Ballpark capacity', 'capacity', base['capacity'], NUM, 'seats', "Athletics' Las Vegas park: 33,000. Bronfman's 2019 Montreal plan: 32,000. Rays' Tampa park: 31,000."),
       ('Home games', 'home_games', base['home_games'], NUM, 'games', 'Regular season.'),
       ('Exchange rate in the projection', 'fx', base['fx'], '0.0000', 'US$ per C$', 'Bank of Canada, Dec. 16, 2026: CAD/USD 0.6911. Change this to test currency risk.'),
       ('Rate used to set Canadian-dollar prices', 'fx_set', base['fx_set'], '0.0000', 'US$ per C$', 'U.S. benchmarks are turned into Canadian-dollar prices once, at this rate. After that, Canadian-dollar lines stay fixed in C$ and move with the rate above.'),
       ('MLB team revenue, 2025', 'league_rev', bm['league_rev_2025'], USD0, 'US$M', 'Sportico estimate, 2025 season (GiveMeSport, Nov. 17, 2026).'),
       ('Share: seating and suites', 'sh_seat', bm['share']['seating'], '0%', 'of revenue', 'Sportico revenue mix, 2025 season.'),
       ('Share: concessions, parking and other', 'sh_other', bm['share']['other'], '0%', 'of revenue', 'Sportico revenue mix, 2025 season.'),
       ('Share: team sponsorship', 'sh_spons', bm['share']['sponsorship'], '0%', 'of revenue', 'Sportico revenue mix, 2025 season. SponsorUnited put team sponsorship at $2.05B in 2025, a close match.'),
       ('Share: central revenue', 'sh_central', bm['share']['central'], '0%', 'of revenue', 'Sportico: league media, sponsorship and merchandise, net of revenue sharing.'),
       ('Clubs today', 'clubs_now', bm['clubs_now'], '0', 'clubs', ''),
       ('Clubs after expansion', 'clubs_after', bm['clubs_after'], '0', 'clubs', 'Central revenue is split 32 ways in the bear and base cases.'),
       ('Central-fund holdback per season', 'holdback', bm['holdback_usd'], USD, 'US$M', 'The 1998 expansion clubs gave up $5M a year from the central fund for five seasons (SABR; Sports Business Daily, Mar. 10, 1995).'),
       ('Holdback seasons', 'holdback_seasons', bm['holdback_seasons'], '0', 'seasons', 'Same terms as 1998.'),
       ('Forbes league revenue, 2015 season', 'rev2015', bm['forbes_rev_2015'], USD0, 'US$M', 'Forbes: $9.03B in 2016, up 7.5% on 2015 (CBS Sports, Apr. 11, 2017), so about $8.4B in 2015.'),
       ('Forbes league revenue, 2025 season', 'rev2025', '=SUM(Comparables!C5:C34)', USD0, 'US$M', 'Sum of the 30 Forbes 2026 revenues (Comparables).'),
       ('League revenue growth', 'rev_growth', None, PCT, 'per year', 'Ten-year growth in Forbes league revenue. Revenue lines, payroll and non-player costs all grow at this rate.'),
       ('Payroll floor', 'payroll_floor', bm['payroll_floor'], USD, 'US$M', "Owners' Nov. 2026 proposal: $180.2M floor in 2028, luxury-tax basis (MLB.com, Nov. 4, 2026). MLB says player pay would grow with league revenue (MLB.com, July 31, 2026)."),
       ('Payroll floor year', 'payroll_year', bm['payroll_year'], '0', 'year', ''),
       ('Non-player costs per club, 2025', 'nonplayer_usd', '=Comparables!N37', USD, 'US$M', 'Median of the ten least valuable clubs: Forbes revenue minus operating income minus 2025 luxury-tax payroll (Comparables).'),
       ('Expansion fee', 'fee', base['fee'], USD0, 'US$M', 'Passan (Sept. 2026): about $2.5B. Forbes (Apr. 2026): $2B to $2.5B.'),
       ('Ballpark cost', 'stadium', '=AVERAGE(Comparables!K5:K6)', USD0, 'US$M', "Average of the Rays' Tampa park ($2.36B) and the Athletics' Las Vegas park (about $2B)."),
       ('Target return (discount rate)', 'disc', base['disc'], PCT, 'per year', "My assumption for an owner's required return.")]
r0 = 17
for i, (lab, key, *_r) in enumerate(FIX): ROW[key] = r0 + 1 + i
DER = [('Seating and suites per fan, 2025', 'seat_usd', '=Inputs!B{league_rev}*Inputs!B{sh_seat}*1000000/Inputs!B{fans_2025}', '$0.00', 'US$', 'Seating and suites revenue divided by paid attendance.'),
       ('Seating and suites per fan, 2025', 'seat_cad', '=B{seat_usd}/B{fx_set}', '"C$"0.00', 'C$', ''),
       ('Concessions, parking and other per fan, 2025', 'other_usd', '=Inputs!B{league_rev}*Inputs!B{sh_other}*1000000/Inputs!B{fans_2025}', '$0.00', 'US$', 'Treated as spending per fan.'),
       ('Concessions, parking and other per fan, 2025', 'other_cad', '=B{other_usd}/B{fx_set}', '"C$"0.00', 'C$', ''),
       ('Team sponsorship per club, 2025', 'sponsor_usd', '=B{league_rev}*B{sh_spons}/B{clubs_now}', USD, 'US$M', 'League average.'),
       ('Team sponsorship per club, 2025', 'sponsor_cad', '=B{sponsor_usd}/B{fx_set}', CAD, 'C$M', ''),
       ('Central revenue per club, 30 clubs', 'central_30', '=B{league_rev}*B{sh_central}/B{clubs_now}', USD, 'US$M', 'Used in the bull case.'),
       ('Central revenue per club, 32 clubs', 'central_32', '=B{central_30}*B{clubs_now}/B{clubs_after}', USD, 'US$M', 'Used in the bear and base cases.'),
       ('Local media, live scenario', 'local_cad', '=B{local_media_usd}/B{fx_set}', CAD, 'C$M', ''),
       ('Non-player costs per club, 2025', 'nonplayer_cad', '=B{nonplayer_usd}/B{fx_set}', CAD, 'C$M', '')]
d0 = r0 + len(FIX) + 2
for i, (lab, key, *_r) in enumerate(DER): ROW[key] = d0 + 1 + i
def fill(s): return s.format(**ROW) if isinstance(s, str) else s
header(ip, 8, ['Scenario lever', 'Live value', 'Bear', 'Base', 'Bull', 'Basis'])
LEVDEF = [('Demand factor on the attendance path', '0.00', [fin['scenarios']['Bear']['demand_factor'], 1.0, fin['scenarios']['Bull']['demand_factor']],
           'Spread among the four modern expansion clubs. Bear draws like the 1993 Marlins against the median club over ten seasons, bull like the 1998 Diamondbacks (Attendance sheet).'),
          ('Local media, 2025 level (US$M)', USD, [10.0, bm['local_media_mlbmedia'], '=1600/B{clubs_now}'],
           'Base: the Cardinals expect about $20M in 2026 under MLB Media (Awful Announcing, Feb. 5, 2026). Bull: an equal share of $1.6B in 2026 regional rights (Ampere) if local rights are pooled, as MLB has proposed. Bear: my stress case, half the base, for a rights deal carved out of the Blue Jays\' territory.'),
          ('Central revenue per club, 2025 level (US$M)', USD, ['=B{central_32}', '=B{central_32}', '=B{central_30}'],
           'Sportico central revenue per club. Bear and base split the 2025 pie 32 ways. Bull assumes new national deals grow enough to cover two more clubs.'),
          ('Public share of ballpark cost', PCT, [0, '=Comparables!M6', '=Comparables!M5'],
           'Bear: none, as the National Assembly asked in 2019. Base: the Athletics\' share (about 19%). Bull: the Rays\' share (about 37%).'),
          ('Exit multiple (value / revenue)', X, [4.69, 4.98, 6.32], 'Forbes 2026: Marlins 4.69x (low), median of ten least valuable clubs 4.98x, league median 6.32x. See Comparables.')]
for k, (lab, fmt, vals, basis) in zip(LEV, LEVDEF):
    i = ROW[k]; put(ip, f'A{i}', lab); put(ip, f'B{i}', f'=INDEX(C{i}:E{i},$B$6)', BLACK, fmt)
    for j, v in enumerate(vals):
        isf = isinstance(v, str)
        put(ip, f'{"CDE"[j]}{i}', fill(v), (GREEN if 'Comparables' in v else BLACK) if isf else BLUE, fmt, YEL if j == 1 else None)
    put(ip, f'F{i}', basis).alignment = Alignment(wrap_text=True)
header(ip, r0, ['Benchmark or fixed input', 'Value', 'Unit', '', '', 'Basis or source'])
for lab, key, v, fmt, unit, basis in FIX:
    i = ROW[key]
    if key == 'rev_growth': v = f'=(B{ROW["rev2025"]}/B{ROW["rev2015"]})^(1/10)-1'
    font = GREEN if isinstance(v, str) and 'Comparables' in v else (BLACK if isinstance(v, str) else BLUE)
    put(ip, f'A{i}', lab); put(ip, f'B{i}', v, font, fmt, YEL if key in ('capacity', 'fx', 'fee', 'disc') else None)
    put(ip, f'C{i}', unit, SUB); put(ip, f'F{i}', basis).alignment = Alignment(wrap_text=True)
header(ip, d0, ['Derived from the benchmarks', 'Value', 'Unit', '', '', 'How'])
for lab, key, fml, fmt, unit, how in DER:
    i = ROW[key]; put(ip, f'A{i}', lab); put(ip, f'B{i}', fill(fml).replace('Inputs!', ''), BLACK, fmt); put(ip, f'C{i}', unit, SUB); put(ip, f'F{i}', how).alignment = Alignment(wrap_text=True)
r = d0 + len(DER) + 2
header(ip, r, ['Franchise value history', 'Value', 'Unit', '', '', 'Source']); r += 1
put(ip, f'A{r}', 'Forbes average MLB team value, 2016'); put(ip, f'B{r}', 1.3, BLUE, '$0.00'); put(ip, f'C{r}', 'US$B', SUB); put(ip, f'F{r}', 'AP via CBS News, March 23, 2016.'); ROW['v2016'] = r; r += 1
put(ip, f'A{r}', 'Forbes average MLB team value, 2026'); put(ip, f'B{r}', '=Comparables!C35', GREEN, '$0.00'); put(ip, f'C{r}', 'US$B', SUB); put(ip, f'F{r}', 'Mean of the 30 Forbes 2026 values (Comparables).'); ROW['v2026'] = r; r += 1
put(ip, f'A{r}', 'Average annual value growth, 2016 to 2026'); put(ip, f'B{r}', f'=(B{r-1}/B{r-2})^(1/10)-1', BLACK, PCT); ROW['vgrowth'] = r
import math
for rr in range(9, r + 1):
    txt = ip[f'F{rr}'].value or ''
    lines = max(1, math.ceil(len(str(txt)) / 80))
    ip.row_dimensions[rr].height = max(20, 13.5 * lines + 6)
def I(key): return f"Inputs!$B${ROW[key]}"

# ---------------- Attendance ----------------
at = sheet('Attendance', 'Attendance path', 'Attendance per game divided by the MLB average, seasons 1 to 10 of the 1993 and 1998 expansion clubs (Lahman Baseball Database).', [10, 10, 13, 13, 13, 13, 4, 14, 14, 14, 14, 14, 16, 14, 14])
header(at, 4, ['Season', 'Year', 'Colorado\n(1993)', 'Florida\n(1993)', 'Arizona\n(1998)', 'Tampa Bay\n(1998)', '', 'Median of\nthe four', 'Path used\n(3-season avg)', 'Demand per\ngame', 'Paid per\ngame', 'Fans\n(millions)'])
at.row_dimensions[4].height = 30
piv = cur[cur.club.str.contains('199')].pivot(index='season', columns='club', values='rel')
order = ['Colorado Rockies (1993)', 'Florida Marlins (1993)', 'Arizona Diamondbacks (1998)', 'Tampa Bay Devil Rays (1998)']
for s in range(1, 11):
    r = 4 + s
    put(at, f'A{r}', s); put(at, f'B{r}', f'={I("first_season")}+A{r}-1', GREEN, '0')
    for j, club in enumerate(order): put(at, f'{"CDEF"[j]}{r}', float(piv.loc[s, club]), BLUE, '0.000')
    put(at, f'H{r}', f'=MEDIAN(C{r}:F{r})', BLACK, '0.000')
    put(at, f'I{r}', f'=H{r}' if s in (1, 10) else f'=AVERAGE(H{r-1}:H{r+1})', BLACK, '0.000')
    put(at, f'J{r}', f'={I("mlb_avg_att")}*I{r}*{I("demand_factor")}', BLACK, NUM)
    put(at, f'K{r}', f'=MIN({I("capacity")},J{r})', BLACK, NUM)
    put(at, f'L{r}', f'=K{r}*{I("home_games")}/1000000', BLACK, '0.00')
put(at, 'A15', 'Ten-season average vs median', BOLD)
for j in range(4): put(at, f'{"CDEF"[j]}15', f'=AVERAGE({"CDEF"[j]}5:{"CDEF"[j]}14)/AVERAGE($H$5:$H$14)', BLACK, '0.000')
at['A17'] = 'Seasons 1 and 10 use the raw median. Seasons 2 to 9 average the season before, the season itself and the season after, so one-off spikes such as Coors Field\'s 1995 opening do not drive a single year. Row 15 gives each club\'s ten-season average against the median. The bear and bull demand factors come from Florida and Arizona.'; at['A17'].font = SUB
ch = LineChart(); ch.title = 'Expansion clubs: attendance vs MLB average'; ch.y_axis.title = 'Ratio to MLB average'; ch.x_axis.title = 'Season'
ch.add_data(Reference(at, min_col=3, max_col=6, min_row=4, max_row=14), titles_from_data=True); ch.add_data(Reference(at, min_col=9, min_row=4, max_row=14), titles_from_data=True)
ch.set_categories(Reference(at, min_col=1, min_row=5, max_row=14)); ch.height = 8; ch.width = 18; chart_fix(ch); at.add_chart(ch, 'A19')

# ---------------- Projection ----------------
pj = sheet('Projection', 'Ten-season projection', 'Revenue and costs by currency, in each season\'s own dollars. US$ and C$ in millions.', [46] + [12] * 10)
header(pj, 4, ['Season'] + [str(s) for s in range(1, 11)])
LINES = [(5, 'Year', lambda c, s: f'=INDEX(Attendance!$B$5:$B$14,{s})', '0', GREEN),
         (6, 'Growth factor from the 2025 benchmark', lambda c, s: f'=(1+{I("rev_growth")})^({c}5-{I("base_year")})', '0.000', BLACK),
         (7, 'Growth factor from the 2028 payroll floor', lambda c, s: f'=(1+{I("rev_growth")})^({c}5-{I("payroll_year")})', '0.000', BLACK),
         (8, 'Central-fund holdback (US$M)', lambda c, s: f'=IF({s}<={I("holdback_seasons")},{I("holdback")},0)', USD, BLACK),
         (10, 'Paid attendance per game', lambda c, s: f'=INDEX(Attendance!$K$5:$K$14,{s})', NUM, GREEN),
         (11, 'Fans (millions)', lambda c, s: f'=INDEX(Attendance!$L$5:$L$14,{s})', '0.00', GREEN),
         (12, 'Seating and suites (C$M)', lambda c, s: f'={c}11*{I("seat_cad")}*{c}6', CAD, BLACK),
         (13, 'Concessions, parking and other (C$M)', lambda c, s: f'={c}11*{I("other_cad")}*{c}6', CAD, BLACK),
         (14, 'Team sponsorship (C$M)', lambda c, s: f'={I("sponsor_cad")}*{c}6', CAD, BLACK),
         (15, 'Local media (C$M)', lambda c, s: f'={I("local_cad")}*{c}6', CAD, BLACK),
         (16, 'Canadian-dollar revenue (C$M)', lambda c, s: f'=SUM({c}12:{c}15)', CAD, BLACK),
         (17, 'Canadian-dollar revenue in US$M', lambda c, s: f'={c}16*{I("fx")}', USD, BLACK),
         (18, 'Central revenue less holdback (US$M)', lambda c, s: f'={I("central_usd")}*{c}6-{c}8', USD, BLACK),
         (19, 'Total revenue (US$M)', lambda c, s: f'={c}17+{c}18', USD, BOLD),
         (21, 'Player payroll at the floor (US$M)', lambda c, s: f'={I("payroll_floor")}*{c}7', USD, BLACK),
         (22, 'Non-player costs (C$M)', lambda c, s: f'={I("nonplayer_cad")}*{c}6', CAD, BLACK),
         (23, 'Non-player costs in US$M', lambda c, s: f'={c}22*{I("fx")}', USD, BLACK),
         (24, 'Total costs (US$M)', lambda c, s: f'={c}21+{c}23', USD, BOLD),
         (26, 'Operating income (US$M)', lambda c, s: f'={c}19-{c}24', USD, BOLD),
         (27, 'Operating margin', lambda c, s: f'=IF({c}19=0,0,{c}26/{c}19)', PCT, BLACK),
         (28, 'Share of revenue earned in C$', lambda c, s: f'=IF({c}19=0,0,{c}17/{c}19)', PCT, BLACK),
         (29, 'Total revenue in 2025 dollars (US$M)', lambda c, s: f'={c}19/{c}6', USD, BLACK)]
for r, lab, fn, fmt, font in LINES:
    put(pj, f'A{r}', lab, BOLD if font is BOLD else BLACK)
    for s in range(1, 11):
        c = L(s + 1); put(pj, f'{c}{r}', fn(c, s), font, fmt)
    if r in (19, 24, 26):
        for s in range(1, 12): pj.cell(row=r, column=s).fill = GRAYF
pj.freeze_panes = 'B5'
ch = BarChart(); ch.type = 'col'; ch.title = 'Operating income (US$M)'; ch.add_data(Reference(pj, min_col=2, max_col=11, min_row=26), from_rows=True, titles_from_data=False)
ch.set_categories(Reference(pj, min_col=2, max_col=11, min_row=5)); ch.legend = None; ch.height = 7.5; ch.width = 18; chart_fix(ch); pj.add_chart(ch, 'A32')

# ---------------- Returns ----------------
rt = sheet('Returns', 'Owner returns', 'What an owner pays, what the club earns and what it would need to be worth.', [50, 14] + [11] * 10)
put(rt, 'A4', 'Expansion fee (US$M)'); put(rt, 'B4', f'={I("fee")}', GREEN, USD0)
put(rt, 'A5', 'Private share of ballpark cost (US$M)'); put(rt, 'B5', f'={I("stadium")}*(1-{I("public_share")})', GREEN, USD0)
put(rt, 'A6', 'Owner outlay (US$M)', BOLD); put(rt, 'B6', '=B4+B5', BOLD, USD0)
put(rt, 'A7', 'Revenue in season 10 (US$M)'); put(rt, 'B7', '=Projection!K19', GREEN, USD)
put(rt, 'A8', 'Exit value at the scenario multiple (US$M)'); put(rt, 'B8', f'=B7*{I("exit_multiple")}', BLACK, USD0)
header(rt, 10, ['Cash flow (US$M)', 'Year 0'] + [f'Season {s}' for s in range(1, 11)])
put(rt, 'A11', 'Operating income'); put(rt, 'B11', 0, BLACK, USD)
for s in range(1, 11): put(rt, f'{L(s+2)}11', f'=INDEX(Projection!$B$26:$K$26,{s})', GREEN, USD)
put(rt, 'A12', 'Outlay and exit at the scenario multiple'); put(rt, 'B12', '=-B6', BLACK, USD)
for s in range(1, 11): put(rt, f'{L(s+2)}12', f'={L(s+2)}11' + ('+$B$8' if s == 10 else ''), BLACK, USD)
put(rt, 'A13', 'Outlay and exit if value grows at the 2016-26 pace'); put(rt, 'B13', '=-B6', BLACK, USD)
for s in range(1, 11): put(rt, f'{L(s+2)}13', f'={L(s+2)}11' + ('+$B$20' if s == 10 else ''), BLACK, USD)
put(rt, 'A15', 'IRR, exit at the scenario multiple', BOLD); put(rt, 'B15', '=IFERROR(IRR(B12:L12,-0.05),"n/a")', BOLD, PCT)
put(rt, 'A16', 'NPV at the target return (US$M)'); put(rt, 'B16', f'=B12+NPV({I("disc")},C12:L12)', BLACK, USD0)
put(rt, 'A18', 'Franchise-value test', BOLD)
put(rt, 'A19', 'Average annual value growth, 2016-26'); put(rt, 'B19', f'={I("vgrowth")}', GREEN, PCT)
put(rt, 'A20', 'Fee grown at that pace for ten seasons (US$M)'); put(rt, 'B20', '=B4*(1+B19)^10', BLACK, USD0)
put(rt, 'A21', 'IRR if the value grows at that pace', BOLD); put(rt, 'B21', '=IFERROR(IRR(B13:L13,0.03),"n/a")', BOLD, PCT)
put(rt, 'A22', 'Value needed in season 10 for the target return (US$M)'); put(rt, 'B22', f'=(B6-NPV({I("disc")},C11:L11))*(1+{I("disc")})^10', BLACK, USD0)
put(rt, 'A23', 'Annual growth from the fee needed to reach it'); put(rt, 'B23', '=(B22/B4)^(1/10)-1', BLACK, PCT)
put(rt, 'A24', 'Multiple of season-10 revenue that implies'); put(rt, 'B24', '=B22/B7', BLACK, X)
put(rt, 'A26', 'Revenue the club needs to be worth the fee', BOLD)
put(rt, 'A27', 'At the median multiple of the ten least valuable clubs (US$M)'); put(rt, 'B27', '=B4/Comparables!C37', BLACK, USD0)
put(rt, 'A28', 'At the league median multiple (US$M)'); put(rt, 'B28', '=B4/Comparables!C36', BLACK, USD0)
put(rt, 'A30', 'The ballpark is counted as a cost with no value at exit, which is conservative. Exit value covers the club only.', SUB)

# ---------------- FX ----------------
fx = sheet('FX', 'Currency sensitivity', 'Season-4 operating income at different exchange rates. Payroll is in US dollars and most local revenue is in Canadian dollars.', [26, 22, 4, 46, 16])
header(fx, 4, ['US$ per C$', 'Season-4 operating income (US$M)'])
for i, rate in enumerate([round(0.60 + 0.01 * k, 2) for k in range(26)], 5):  # 0.60 to 0.85
    put(fx, f'A{i}', rate, BLUE, '0.00'); put(fx, f'B{i}', f'=(Projection!$E$16-Projection!$E$22)*A{i}+Projection!$E$18-Projection!$E$21', BLACK, USD)
put(fx, 'D5', 'Net Canadian-dollar position, season 4 (C$M)'); put(fx, 'E5', '=Projection!E16-Projection!E22', GREEN, CAD)
put(fx, 'D6', 'Change in operating income per US cent (US$M)'); put(fx, 'E6', '=E5*0.01', BLACK, USD)
put(fx, 'D7', 'Break-even exchange rate, season 4'); put(fx, 'E7', '=IF(E5=0,0,(Projection!E21-Projection!E18)/E5)', BLACK, '0.000')
put(fx, 'D8', 'Exchange rate in the live model'); put(fx, 'E8', f'={I("fx")}', GREEN, '0.0000')
put(fx, 'D10', 'Reference: the Canadian dollar was about 63 US cents when Claude Brochu sold his stake in 1999 (SABR).', SUB)
ch = LineChart(); ch.title = 'Season-4 operating income by exchange rate'; ch.y_axis.title = 'US$M'; ch.x_axis.title = 'US$ per C$'
ch.add_data(Reference(fx, min_col=2, min_row=4, max_row=30), titles_from_data=True); ch.set_categories(Reference(fx, min_col=1, min_row=5, max_row=30))
ch.legend = None; ch.height = 7.5; ch.width = 16; chart_fix(ch); fx.add_chart(ch, 'D12')

# ---------------- Scorecard ----------------
sc = sheet('Scorecard', 'Expansion scorecard', 'Six leading candidates (Passan, ESPN, Sept. 8, 2026). Edit the weights in row 15 to test your own view.', [18, 13, 13, 9, 10, 9, 9, 9, 10, 26, 11, 4, 11, 11, 11, 11, 11, 10, 7])
header(sc, 4, ['Market', 'Population 2025', 'Base population', 'Years', 'Annual growth', 'Big-four teams', 'Owner', 'Funding', 'Site', 'Nearest MLB park', 'Distance (km)', '',
               'Size z', 'Growth z', 'Competition z', 'Room z', 'Readiness z', 'Score', 'Rank'])
sc.row_dimensions[4].height = 30
for i, m in enumerate(markets.itertuples(), 5):
    base_pop = {'Montreal': 4330143, 'Orlando': 2673376, 'Portland': 2512859, 'Nashville': 2014444, 'Raleigh': 1413982, 'Salt Lake City': 1257936}[m.market]
    yrs = 4.0 if m.market == 'Montreal' else 5.25
    put(sc, f'A{i}', m.market, BOLD if m.market == 'Montreal' else BLACK); put(sc, f'B{i}', int(m.pop), BLUE, NUM); put(sc, f'C{i}', base_pop, BLUE, NUM); put(sc, f'D{i}', yrs, BLUE, '0.00')
    put(sc, f'E{i}', f'=(B{i}/C{i})^(1/D{i})-1', BLACK, '0.00%'); put(sc, f'F{i}', int(m.big4), BLUE, '0')
    put(sc, f'G{i}', int(m.owner), BLUE, '0'); put(sc, f'H{i}', int(m.funding), BLUE, '0'); put(sc, f'I{i}', float(m.site), BLUE, '0.0')
    put(sc, f'J{i}', m.nearest_park, BLUE); put(sc, f'K{i}', int(m.nearest_km), BLUE, NUM)
    put(sc, f'M{i}', f'=(LN(B{i})-AVERAGE(LN_B))/STDEVP(LN_B)'.replace('AVERAGE(LN_B)', 'SUMPRODUCT(LN($B$5:$B$10))/6').replace('STDEVP(LN_B)', 'SQRT(SUMPRODUCT((LN($B$5:$B$10)-SUMPRODUCT(LN($B$5:$B$10))/6)^2)/6)'), BLACK, '0.00')
    put(sc, f'N{i}', f'=(E{i}-AVERAGE($E$5:$E$10))/STDEVP($E$5:$E$10)', BLACK, '0.00')
    put(sc, f'O{i}', f'=(AVERAGE($F$5:$F$10)-F{i})/STDEVP($F$5:$F$10)', BLACK, '0.00')
    put(sc, f'P{i}', f'=(LN(K{i})-SUMPRODUCT(LN($K$5:$K$10))/6)/SQRT(SUMPRODUCT((LN($K$5:$K$10)-SUMPRODUCT(LN($K$5:$K$10))/6)^2)/6)', BLACK, '0.00')
    put(sc, f'Q{i}', f'=(SUM(G{i}:I{i})-SUMPRODUCT($G$5:$I$10)/6)/SQRT(SUMPRODUCT(($G$5:$G$10+$H$5:$H$10+$I$5:$I$10-SUMPRODUCT($G$5:$I$10)/6)^2)/6)', BLACK, '0.00')
    put(sc, f'R{i}', f'=SUMPRODUCT(M{i}:Q{i},$M$15:$Q$15)', BOLD, '0.00'); put(sc, f'S{i}', f'=RANK(R{i},$R$5:$R$10)', BOLD, '0')
header(sc, 4, ['Score: equal', 'Score: market', 'Score: MLB-style'], col=21)
for cc in 'UVW': sc.column_dimensions[cc].width = 12
put(sc, 'A12', 'Measures: size is the log of population, growth is annual population growth, competition rewards fewer NFL/NBA/NHL clubs, room is the log of the distance to the nearest MLB park, readiness is owner + stadium funding + stadium site (Passan; Orlando\'s site was "proposed" and scores 0.5). Each is turned into a z-score across the six markets.', SUB)
put(sc, 'L15', 'Weights', BOLD)
for j, w in enumerate([0.2] * 5): put(sc, f'{"MNOPQ"[j]}15', w, BLUE, '0%', YEL)
put(sc, 'R15', '=SUM(M15:Q15)', BLACK, '0%'); put(sc, 'S15', '=IF(ROUND(R15,4)=1,"OK","Weights must sum to 100%")', BLACK)
header(sc, 17, ['Preset weights', '', '', '', '', '', '', '', '', '', '', '', 'Size', 'Growth', 'Competition', 'Room', 'Readiness', 'Montreal rank', ''])
presets = [('Equal weights', [0.2] * 5, mk['rank_equal_weights']['Montreal']), ('Market only (no readiness)', [0.25, 0.25, 0.25, 0.25, 0], mk['rank_market_only']['Montreal']),
           ('Readiness-heavy, like MLB\'s stated test', [0.15, 0.10, 0.05, 0.10, 0.60], mk['rank_mlb_style']['Montreal'])]
for i, (nm, w, rk) in enumerate(presets, 18):
    put(sc, f'A{i}', nm)
    for j, x in enumerate(w): put(sc, f'{"MNOPQ"[j]}{i}', x, BLUE, '0%')
    hc = 'UVW'[i - 18]
    for k in range(5, 11): put(sc, f'{hc}{k}', f'=SUMPRODUCT($M{k}:$Q{k},$M${i}:$Q${i})', BLACK, '0.00')
    put(sc, f'R{i}', f'=RANK({hc}5,{hc}$5:{hc}$10)', BOLD, '0')
header(sc, 23, ['Monte Carlo (from market_model.py)', '', '', '', '', '', '', '', '', '', '', '', 'Ranked first', 'Top two', 'Median rank', '', '', '', ''])
for i, (m, v) in enumerate(sorted(mk['monte_carlo'].items(), key=lambda kv: -kv[1]['top2']), 24):
    put(sc, f'A{i}', m); put(sc, f'M{i}', v['first'] / 100, BLUE, '0.0%'); put(sc, f'N{i}', v['top2'] / 100, BLUE, '0.0%'); put(sc, f'O{i}', v['median_rank'], BLUE, '0.0')
put(sc, 'A30', '100,000 random sets of weights drawn evenly over all possible weightings (Dirichlet with all parameters 1), seed 20261225. Values pasted from the Python run.', SUB)

# ---------------- Expos_History ----------------
eh = sheet('Expos_History', 'The Expos record, 1969 to 2004', 'Lahman Baseball Database. NL average and rank are per home game.', [8, 6, 6, 9, 9, 12, 11, 12, 11, 9, 7, 26])
header(eh, 4, ['Year', 'W', 'L', 'Win %', 'Home games', 'Attendance', 'Per game', 'NL avg per game', 'Share of NL avg', 'NL rank', 'NL teams', 'Park'])
mon = ex[ex.team == 'MON'].reset_index(drop=True)
for i, r in mon.iterrows():
    rr = 5 + i
    put(eh, f'A{rr}', str(int(r.year)), BLUE); put(eh, f'B{rr}', int(r.W), BLUE); put(eh, f'C{rr}', int(r.L), BLUE); put(eh, f'D{rr}', f'=B{rr}/(B{rr}+C{rr})', BLACK, '.000')
    put(eh, f'E{rr}', int(r.Ghome), BLUE); put(eh, f'F{rr}', int(r.attendance), BLUE, NUM); put(eh, f'G{rr}', f'=F{rr}/E{rr}', BLACK, NUM)
    put(eh, f'H{rr}', round(float(r.nl_apg)), BLUE, NUM); put(eh, f'I{rr}', f'=G{rr}/H{rr}', BLACK, '0%'); put(eh, f'J{rr}', int(r.nl_rank), BLUE); put(eh, f'K{rr}', int(r.nl_teams), BLUE); put(eh, f'L{rr}', r.park, BLUE)
last = 4 + len(mon)
put(eh, f'A{last+2}', 'Total attendance, 1969-2004', BOLD); put(eh, f'F{last+2}', f'=SUM(F5:F{last})', BOLD, NUM)
put(eh, f'A{last+3}', 'Seasons last in NL attendance', BOLD); put(eh, f'F{last+3}', f'=SUMPRODUCT((J5:J{last}=K5:K{last})*1)', BOLD, '0')
p0 = last + 6
header(eh, p0, ['Year', 'Payroll (US$M)', 'MLB rank', 'Teams', '% of MLB avg'])
pm = pay[pay.team == 'MON'].reset_index(drop=True)
for i, r in pm.iterrows():
    rr = p0 + 1 + i
    put(eh, f'A{rr}', str(int(r.year)), BLUE); put(eh, f'B{rr}', round(r.payroll / 1e6, 2), BLUE, USD); put(eh, f'C{rr}', int(r['rank']), BLUE); put(eh, f'D{rr}', int(r.teams), BLUE); put(eh, f'E{rr}', round(float(r.rel), 3), BLUE, '0%')
pl = p0 + len(pm)
put(eh, f'A{pl+2}', 'Seasons in the bottom five', BOLD); put(eh, f'C{pl+2}', f'=SUMPRODUCT((C{p0+1}:C{pl}>D{p0+1}:D{pl}-5)*1)', BOLD, '0')
ch = BarChart(); ch.type = 'col'; ch.title = 'Expos attendance per game vs NL average'; ch.y_axis.title = 'Fans per game'
ch.add_data(Reference(eh, min_col=7, min_row=4, max_row=last), titles_from_data=True)
ln = LineChart(); ln.add_data(Reference(eh, min_col=8, min_row=4, max_row=last), titles_from_data=True)
ch.set_categories(Reference(eh, min_col=1, min_row=5, max_row=last)); ch += ln; ch.height = 9; ch.width = 22; chart_fix(ch); eh.add_chart(ch, 'N4')

# ---------------- Comparables ----------------
cp = sheet('Comparables', 'Comparables', 'Forbes 2026 values, MLB metro populations, ballpark costs, expansion fees and exhibition crowds.', [26, 12, 12, 12, 4, 26, 14, 8, 4, 30, 12, 12, 14, 10])
header(cp, 4, ['Club (Forbes 2026)', 'Value (US$B)', 'Revenue (US$M)', 'Value / revenue'])
fb = forbes.sort_values('value_bn', ascending=False).reset_index(drop=True)
for i, r in fb.iterrows():
    rr = 5 + i; put(cp, f'A{rr}', r.team, BLUE); put(cp, f'B{rr}', float(r.value_bn), BLUE, '$0.00'); put(cp, f'C{rr}', int(r.revenue_m), BLUE, USD0); put(cp, f'D{rr}', f'=B{rr}*1000/C{rr}', BLACK, X)
put(cp, 'A35', 'Average value (US$B)', BOLD); put(cp, 'C35', '=AVERAGE(B5:B34)', BOLD, '$0.00')
put(cp, 'A36', 'Median multiple, all 30', BOLD); put(cp, 'C36', '=MEDIAN(D5:D34)', BOLD, X)
put(cp, 'A37', 'Median multiple, ten least valuable', BOLD); put(cp, 'C37', '=MEDIAN(D25:D34)', BOLD, X)
put(cp, 'A38', 'Mean revenue (US$M)', BOLD); put(cp, 'C38', '=AVERAGE(C5:C34)', BOLD, USD0)
put(cp, 'A39', 'Source: Forbes MLB valuations, 2026 (values as of March 2026, 2025-season revenue).', SUB)
header(cp, 4, ['Metro (MLB markets)', 'Population 2025', 'MLB clubs'], col=6)
for i, r in mlbm.sort_values('pop', ascending=False).reset_index(drop=True).iterrows():
    rr = 5 + i; put(cp, f'F{rr}', r.market, BLUE); put(cp, f'G{rr}', int(r['pop']), BLUE, NUM); put(cp, f'H{rr}', int(r.clubs), BLUE)
put(cp, 'F33', 'Montreal (CMA)', BOLD); put(cp, 'G33', 4597837, BLUE, NUM)
put(cp, 'F34', 'Montreal rank among these', BOLD); put(cp, 'G34', '=COUNTIF(G5:G31,">"&G33)+1', BOLD, '0')
put(cp, 'F35', 'U.S.: Census Vintage 2025 MSA estimates. Canada: Statistics Canada Table 17-10-0148-01. Definitions differ slightly.', SUB)
header(cp, 4, ['Ballpark', 'Cost (US$M)', 'Public (US$M)', 'Public share', 'Seats'], col=10)
parks = [('Rays, Tampa (approved 2026, opens 2029)', 2360, 876, 31000), ('Athletics, Las Vegas (opens 2028)', 2000, 380, 33000)]
for i, (n, c, p, s) in enumerate(parks, 5):
    put(cp, f'J{i}', n, BLUE); put(cp, f'K{i}', c, BLUE, USD0); put(cp, f'L{i}', p, BLUE, USD0); put(cp, f'M{i}', f'=L{i}/K{i}', BLACK, PCT); put(cp, f'N{i}', s, BLUE, NUM)
put(cp, 'J7', 'Sources: MLB.com (Dec. 2026) and Bay News 9 (Aug. 2026) for Tampa; AP via CBS News (Dec. 2025) for Las Vegas.', SUB)
header(cp, 9, ['Expansion fee history', 'Fee (US$M)', 'First season'], col=10)
for i, (n, f_, y) in enumerate([('Montreal Expos', 10, 1969), ('Colorado and Florida', 95, 1993), ('Arizona and Tampa Bay', 130, 1998), ('Next expansion (reported range)', 2500, 2032)], 10):
    put(cp, f'J{i}', n, BLUE); put(cp, f'K{i}', f_, BLUE, USD0); put(cp, f'L{i}', y, BLUE, '0')
put(cp, 'J14', 'Sources: SABR (Expos); ESPN (1993 and 1998); Passan, ESPN (2026).', SUB)
header(cp, 16, ['Olympic Stadium exhibitions', 'Game 1', 'Game 2', 'Total'], col=10)
for i, (y, o, g1, g2, t) in enumerate([(2014, 'Mets', None, None, 96350), (2015, 'Reds', 46314, 50231, None), (2016, 'Red Sox', 52682, 53420, None),
                                         (2017, 'Pirates', 43180, 52202, None), (2018, 'Cardinals', 25335, 25636, None), (2019, 'Brewers', 24482, None, None)], 17):
    put(cp, f'J{i}', f'{y} vs. {o}', BLUE); put(cp, f'K{i}', g1, BLUE, NUM); put(cp, f'L{i}', g2, BLUE, NUM)
    put(cp, f'M{i}', t if t else (f'=K{i}+L{i}' if g2 else None), BLUE if t else BLACK, NUM)
put(cp, 'J23', '2018 game 2 is derived from CTV\'s 11-game total (469,832 through March 25, 2019). 2019 game 2 not found.', SUB)
header(cp, 26, ['Non-player cost benchmark', 'Revenue (US$M)', 'Operating income (US$M)', '2025 payroll (US$M)', 'Non-player (US$M)'], col=10)
cp.row_dimensions[26].height = 30
cb = pd.read_csv(HERE / 'cost_benchmark.csv')
for i, r in cb.iterrows():
    rr = 27 + i
    put(cp, f'J{rr}', r.team, BLUE); put(cp, f'K{rr}', int(r.revenue), BLUE, USD0); put(cp, f'L{rr}', int(r.operating_income), BLUE, USD0)
    put(cp, f'M{rr}', round(float(r.payroll_2025), 6), BLUE, USD); put(cp, f'N{rr}', f'=K{rr}-L{rr}-M{rr}', BLACK, USD)
put(cp, 'J37', 'Median of the ten', BOLD); put(cp, 'N37', '=MEDIAN(N27:N36)', BOLD, USD)
put(cp, 'J38', 'Forbes 2026 revenue and operating income (2025 season). Final 2025 luxury-tax payrolls from the AP (Dec. 2025), which include $17.2M per club for benefits.', SUB)

# ---------------- Sources ----------------
so = sheet('Sources', 'Sources', 'Full citations are in the report bibliography.', [6, 120])
SRC = ['Lahman Baseball Database (Sean Lahman), via the Webucator MySQL edition, github.com/WebucatorTraining/lahman-baseball-mysql',
       'Jeff Passan, "Breaking Down the Candidates for MLB\'s Next Expansion Teams," ESPN, republished by TSN, September 8, 2026',
       'Maury Brown, "MLB 32 Team Expansion Timeline and Cities Best Positioned to Land a Franchise," Forbes, April 29, 2026',
       'Forbes MLB valuations 2026, as listed in "Forbes List of the Most Valuable MLB Teams," Wikipedia (retrieved December 2026)',
       'AP via CBS News, Forbes average MLB team value of $1.3 billion, March 23, 2016',
       'U.S. Census Bureau, Vintage 2025 metropolitan area population estimates (released March 26, 2026)',
       'Statistics Canada, Table 17-10-0148-01, population estimates by CMA, July 1, 2025 (released January 14, 2026)',
       'Bank of Canada, daily exchange rates, December 16, 2026',
       'MLB.com, "MLB Increases Cap and Floor in Latest Proposal, Sets 2028 Target," November 4, 2026',
       'Associated Press, MLB 2025 attendance (71,409,421 fans, 29,471 per game), September 2025',
       'MLB.com, "Rays Take Big Steps Toward Ballpark Groundbreaking," December 2026',
       'Associated Press, "Athletics\' $2 Billion Las Vegas Stadium on Track for 2028 Opening," December 2025',
       'SABR BioProject, "Montreal Expos Team Ownership History"',
       'CBC, TSN, CTV, CBS Sports and ESPN game reports on the 2014-2019 Olympic Stadium exhibitions',
       'George Priestman, "US Professional Sports Leagues Ranked by Revenue," GiveMeSport, November 17, 2026 (Sportico 2025 revenue estimates and mix)',
       'Associated Press, "2025 Major League Baseball Luxury Tax Payrolls List," December 2025',
       'Drew Lerner, "Cardinals Expecting Two-Thirds Reduction in Local Media Revenue," Awful Announcing, February 5, 2026',
       'InsiderSport, "MLB Regional Broadcast Rights Worth $1.6bn," October 19, 2026 (Ampere Analysis)',
       'Mark Feinsand, "Details of MLB\'s Proposed Salary Cap and Floor System," MLB.com, July 31, 2026',
       'Steve Rennie, "Tampa Bay Rays Team Ownership History," SABR BioProject (1998 central-fund holdback)',
       'CBS Sports, Forbes 2017 MLB valuations: $9.03 billion league revenue in 2016, up 7.5%, April 11, 2017',
       'SponsorUnited, "MLB 2025 Sponsorship Intelligence Report," October 28, 2025']
for i, s_ in enumerate(SRC, 4): put(so, f'A{i}', i - 3, BOLD); put(so, f'B{i}', s_)

wb.move_sheet('Sources', offset=0)
OUT.parent.mkdir(exist_ok=True); wb.save(OUT); print('saved', OUT)
