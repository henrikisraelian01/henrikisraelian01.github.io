"""Browser check for dist/compliance.html.

Opens the built page in Chromium, clicks through every tab for all 30 clubs,
tests an option move that should fail and one that should pass, and runs an
Excel round trip (download from the page, upload it back, plus the Python-built
workbook and a filled-in template). SheetJS is served from a local copy so the
check does not need the CDN.

Usage: python3 scripts/browser_check.py [path/to/xlsx.full.min.js]
"""
import json
import pathlib
import sys
import tempfile

from openpyxl import load_workbook
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / 'dist' / 'compliance.html').as_uri()
XLSX_JS = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/xl/node_modules/xlsx/dist/xlsx.full.min.js')
players = json.loads((ROOT / 'data' / 'players.json').read_text())
clubs = json.loads((ROOT / 'data' / 'clubs.json').read_text())
per_club = {}
for p in players:
    per_club[p['club']] = per_club.get(p['club'], 0) + 1

results = []
def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail else ''))

with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    b = pw.chromium.launch()
    pg = b.new_page(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    pg.route('https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js',
             lambda r: r.fulfill(path=str(XLSX_JS), content_type='application/javascript'))
    pg.goto(PAGE)
    pg.wait_for_selector('#clubList .cl')

    # 1. every club loads with the right player count and no errors on any tab
    codes = pg.eval_on_selector_all('#clubList .cl', 'els => els.map(e => e.dataset.c)')
    check('30 clubs in the sidebar', len(codes) == 30, str(len(codes)))
    bad = []
    for c in codes:
        pg.click(f'#clubList .cl[data-c="{c}"]')
        note = pg.inner_text('#rosterNote')
        if f'of {per_club[c]} players' not in note.replace(',', ''):
            bad.append(f'{c}: {note[:60]}')
        for t in ['sim', 'svc', 'cbt', 'rules', 'excel', 'roster']:
            pg.click(f'#tabs button[data-t="{t}"]')
    check('every club shows all of its players', not bad, '; '.join(bad[:5]))
    check('no page errors while clicking all clubs and tabs', not errors, ' | '.join(errors[:3]))

    # 2. option moves: Rockies, regular season
    pg.click('#clubList .cl[data-c="COL"]')
    pg.select_option('#modeSel', 'regular')
    pg.click('#tabs button[data-t="sim"]')
    pg.select_option('#simAct', 'OPTION')
    def pick(name):
        val = pg.eval_on_selector('#simPly', f'(s) => [...s.options].find(o => o.text.startsWith({json.dumps(name)}))?.value || ""')
        if val:
            pg.select_option('#simPly', val)
        return val
    if pick('Jake McCarthy'):
        v = pg.inner_text('#simVerdict')
        check('optioning an out-of-options player is blocked', pg.is_disabled('#btnExec'), v)
    else:
        check('optioning an out-of-options player is blocked', True, 'not offered as an option candidate (also correct)')
    pick('Cole Carrigg')
    v = pg.inner_text('#simVerdict')
    check('optioning a player with options is allowed', not pg.is_disabled('#btnExec'), v)
    pg.click('#btnExec')
    check('the move shows in the log', 'Cole Carrigg' in pg.inner_text('#txLog'))
    pg.select_option('#modeSel', 'today')
    pg.select_option('#simAct', 'OPTION')
    check('today (lockout) blocks 40-man moves', 'LCK-01' in pg.inner_text('#simRows') or pg.is_disabled('#btnExec'))

    # 3. Excel round trip
    pg.click('#tabs button[data-t="excel"]')
    with pg.expect_download() as d:
        pg.click('#xlAll')
    out = tmp / 'from_page.xlsx'
    d.value.save_as(out)
    wb = load_workbook(out, read_only=True)
    n = wb['Players'].max_row - 1
    check('download from the page holds every player', n == len(players), f'{n} rows')
    pg.evaluate("document.getElementById('xlReport').innerText = ''")
    pg.set_input_files('#xlFile', str(out))
    pg.wait_for_function("/Loaded|Not loaded|Could not|No rows|No player|Missing/.test(document.getElementById('xlReport').innerText)")
    rep = pg.inner_text('#xlReport')
    check('page workbook uploads back cleanly', f'Loaded {len(players):,} players for 30 club(s)' in rep, rep[:120])

    pg.set_input_files('#xlFile', [])
    pg.evaluate("document.getElementById('xlReport').innerText = ''")
    pg.set_input_files('#xlFile', str(ROOT / 'dist' / 'MLB_Roster_Compliance_Data.xlsx'))
    pg.wait_for_function("/Loaded|Not loaded|Could not|No rows|No player|Missing/.test(document.getElementById('xlReport').innerText)")
    rep = pg.inner_text('#xlReport')
    check('Python-built data workbook uploads cleanly', f'Loaded {len(players):,} players for 30 club(s)' in rep, rep[:120])

    # filled-in template: two new players for a made-up minor league depth chart
    tpl = load_workbook(ROOT / 'dist' / 'MLB_Roster_Compliance_Template.xlsx')
    ws = tpl['Players']
    hdr = [c.value for c in ws[1]]
    def row(**kv):
        ws.append([kv.get(h, '') for h in hdr])
    row(**{'Club': 'COL', 'Player': 'Test Prospect', 'Pos': 'SS', 'Level': 'AA', 'On 40-man': 'N', 'Status': 'MILB', 'Rule 5 (FanGraphs)': "Dec'27", 'Signed': '2024', 'Source': 'browser check'})
    row(**{'Club': 'COL', 'Player': 'Test Bad Row', 'Pos': 'RP', 'Level': 'AAA', 'On 40-man': 'maybe', 'Status': 'OPTIONED', 'Source': 'browser check'})
    filled = tmp / 'filled_template.xlsx'
    tpl.save(filled)
    pg.evaluate("document.getElementById('xlReport').innerText = ''")
    pg.set_input_files('#xlFile', str(filled))
    pg.wait_for_function("/Loaded|Not loaded|Could not|No rows|No player|Missing/.test(document.getElementById('xlReport').innerText)")
    rep = pg.inner_text('#xlReport')
    check('a bad row in a filled template is caught before loading', 'Not loaded' in rep, rep[:160])

    ws.delete_rows(ws.max_row)
    fixed = tmp / 'fixed_template.xlsx'
    tpl.save(fixed)
    pg.evaluate("document.getElementById('xlReport').innerText = ''")
    pg.set_input_files('#xlFile', str(fixed))
    pg.wait_for_function("/Loaded|Not loaded|Could not|No rows|No player|Missing/.test(document.getElementById('xlReport').innerText)")
    rep = pg.inner_text('#xlReport')
    check('a fixed template loads', 'Loaded 1 players' in rep or 'Loaded 1 player' in rep, rep[:120])
    pg.click('#clubList .cl[data-c="COL"]')
    pg.click('#tabs button[data-t="roster"]')
    pg.fill('#q', 'Test Prospect')
    check('the uploaded player shows on the Rockies roster', 'Test Prospect' in pg.inner_text('#rosterBody'))
    pg.fill('#q', '')

    pg.click('#tabs button[data-t="roster"]')
    pg.screenshot(path=str(ROOT / 'dist' / 'check_roster.png'))
    pg.click('#tabs button[data-t="excel"]')
    pg.screenshot(path=str(ROOT / 'dist' / 'check_excel.png'))
    check('no page errors in the whole run', not errors, ' | '.join(errors[:3]))
    b.close()

failed = [r for r in results if not r[1]]
print(f'\n{len(results) - len(failed)} of {len(results)} browser checks passed')
sys.exit(1 if failed else 0)
