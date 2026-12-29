"""Build the Excel workbook (every loaded organization) and a blank template.

The column headers come from data/meta.json, which scripts/export_meta.mjs writes from
src/validation/schema.js, so the workbook and the app's Excel import always agree.
"""
import json
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
meta = json.loads((ROOT / 'data' / 'meta.json').read_text())
players = json.loads((ROOT / 'data' / 'players.json').read_text())
clubs = json.loads((ROOT / 'data' / 'clubs.json').read_text())
HEAD = Font(bold=True, color='FFFFFF')
FILL = PatternFill('solid', fgColor='0F172A')
WRAP = Alignment(wrap_text=True, vertical='top')


def cell_value(p, key):
    v = p.get(key)
    if key in ('on40', 'rule5Pick', 'twoWay'):
        return 'Y' if v else 'N'
    if key == 'superTwo':
        return '' if v is None else ('Y' if v else 'N')
    if v is None:
        return ''
    return v


def header_row(ws, headers, widths=None):
    ws.append(headers)
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=1, column=i)
        c.font, c.fill = HEAD, FILL
        ws.column_dimensions[get_column_letter(i)].width = (widths or {}).get(h, max(10, min(28, len(h) + 4)))
    ws.freeze_panes = 'A2'


def start_sheet(wb, blank):
    ws = wb.active
    ws.title = 'Start here'
    lines = [
        ('MLB Roster & Transaction Compliance Tool: data workbook', True),
        ('', False),
        ('1. Download. ' + ('This is the blank template.' if blank else 'This workbook holds every player in every loaded organization, as of Dec. 28-29, 2026.'), False),
        ('2. Edit. Change or add rows on the Players sheet. Keep the headers exactly as they are. Columns in bold on row 1 of Players are required.', False),
        ('3. Upload. In the tool, open "Excel 1-2-3" and upload this file. The tool checks every row and lists any problems by row and column before it loads anything.', False),
        ('', False),
        ('Field guide (Players sheet)', True),
    ]
    for f in meta['playerFields']:
        lines.append((f"{f['header']}{' (required)' if f['required'] else ''}: {f['hint']}", False))
    lines += [('', False), ('Sources', True),
              ('FanGraphs RosterResource depth charts: every player in each organization, options remaining, MLB service time, how acquired, original signing and Rule 5 status. Read Dec. 28-29, 2026.', False),
              ('MLB.com club 40-man roster pages: who is on the 40-man roster, uniform number and date of birth. Read Dec. 29, 2026.', False),
              ('Arbitration status and estimates: the Arbitration Comparables Database (2027 class from MLB Trade Rumors, Oct. 2, 2026, updated for moves through Dec. 27).', False),
              ('2027 tax payroll: FanGraphs RosterResource payroll breakdown, Dec. 27, 2026. Repeat-payor status: MLB Trade Rumors, Dec. 2026.', False),
              ('Service time and options are FanGraphs estimates. MLB does not publish either.', False)]
    for text, bold in lines:
        ws.append([text])
        ws.cell(row=ws.max_row, column=1).font = Font(bold=bold, size=13 if bold and ws.max_row == 1 else 11)
    ws.column_dimensions['A'].width = 140


def build(path, blank=False):
    wb = Workbook()
    start_sheet(wb, blank)
    ws = wb.create_sheet('Players')
    fields = meta['playerFields']
    header_row(ws, [f['header'] for f in fields], {'Player': 24, 'How acquired': 26, 'Source': 40})
    for i, f in enumerate(fields, 1):
        if f['required']:
            ws.cell(row=1, column=i).font = Font(bold=True, color='FDE68A')
    rows = [] if blank else players
    for p in rows:
        ws.append([cell_value(p, f['key']) for f in fields])
    if blank:
        ws.append(['NYM', 'Example Player', 'SS', 'R', 23.4, '', 'AA', 'N', 'MILB', '', '', "Dec'27", '2024', 'NYM', '3', '91', "Drafted 3rd Rd (91) '24", '0', 'N', 'N', '', '', '', 'example row, delete'])
    n = max(ws.max_row, 2) + 2000
    col = {f['key']: get_column_letter(i) for i, f in enumerate(fields, 1)}
    for key, options in [('level', 'MLB,AAA,AA,A+,A,Rk,Inj,DFA'), ('on40', 'Y,N'), ('status', 'ACTIVE,OPTIONED,INJURED,IL10,IL15,IL60,MILB,DFA'),
                         ('rule5Pick', 'Y,N'), ('twoWay', 'Y,N'), ('superTwo', 'Y,N')]:
        dv = DataValidation(type='list', formula1=f'"{options}"', allow_blank=True)
        dv.add(f'{col[key]}2:{col[key]}{n}')
        ws.add_data_validation(dv)
    ws.auto_filter.ref = f'A1:{get_column_letter(len(fields))}{max(ws.max_row, 2)}'

    wc = wb.create_sheet('Clubs')
    header_row(wc, ['Club', 'Name', 'League', 'Division', 'Triple-A', 'Double-A', 'High-A', 'Single-A', 'Complex', '2027 tax payroll ($M)', 'Tax payor status if over in 2027', 'Players loaded', '40-man'],
               {'Name': 24, 'Triple-A': 22, 'Double-A': 22, 'High-A': 22, 'Single-A': 22, 'Complex': 16})
    for c in clubs:
        a = c['affiliates']
        cnt = c.get('counts', {})
        wc.append([c['code'], c['name'], c['league'], c['division'], a['AAA'], a['AA'], a['A+'], a['A'], a['Rk'],
                   round(c['cbtPayroll'] / 1e6, 1) if c['cbtPayroll'] else '', c['payorStatus'], '' if blank else cnt.get('org', ''), '' if blank else cnt.get('forty', '')])

    wr = wb.create_sheet('Rule cards')
    header_row(wr, ['ID', 'Rule', 'Severity', 'Effective from', 'Effective to', 'Explanation', 'Exceptions', 'Sources'],
               {'Rule': 30, 'Explanation': 80, 'Exceptions': 40, 'Sources': 60})
    for r in meta['rules']:
        wr.append([r['id'], r['title'], r['severity'], r['effective']['from'], r['effective'].get('to', ''), r['explain'], r['exceptions'], ' | '.join(r['sources'])])
    for row in wr.iter_rows(min_row=2):
        for c in row:
            c.alignment = WRAP
    wb.save(path)


if __name__ == '__main__':
    out = ROOT / 'dist'
    out.mkdir(exist_ok=True)
    build(out / 'MLB_Roster_Compliance_Data.xlsx')
    build(out / 'MLB_Roster_Compliance_Template.xlsx', blank=True)
    print('workbooks written', len(players), 'players')
