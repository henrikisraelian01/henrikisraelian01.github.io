"""Browser tests for the arsenal lab, the 3.4 prospect lab and the 3.4 platform build, run in headless Chromium.

Run with:  python test_browser.py
Needs:     pip install playwright numpy && python -m playwright install chromium
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright

import build_arsenal as B

ROOT = Path(__file__).resolve().parent
LAB = (ROOT / 'public' / 'arsenal-lab.html').as_uri()
PORTABLE = (ROOT / 'dist' / 'player-development-3.5.html').as_uri()
PROSPECTS = (ROOT / 'public' / 'prospect-lab.html').as_uri()
P_TABS = ['board', 'farm', 'depth', 'profile', 'plan', 'whatif', 'compare', 'watch', 'reports', 'model', 'validation', 'method']
TABS = ['arsenal', 'movement', 'locations', 'trends', 'release', 'results', 'relief', 'model', 'method']
BAD_TEXT = ('undefined', 'NaN', 'Infinity', 'null')
results = []


def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail and not ok else ''))


def python_prob(group, shape):
    spec = json.loads((ROOT / 'data' / 'arsenal' / 'league.json').read_text())['model']['groups'][group]
    x = np.array([[shape[f] for f in spec['features']]], float)
    z = (x - np.array(spec['mean'])) / np.array(spec['scale'])
    eta = spec['intercept'] + B.poly2(z, spec['powers']) @ np.array(spec['coef'])
    return float(1 / (1 + np.exp(-eta[0])))


with sync_playwright() as pw:
    browser = pw.chromium.launch()

    # ------------------------------------------------------------ lab, desktop
    page = browser.new_page(viewport={'width': 1366, 'height': 900}, accept_downloads=True)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    page.goto(LAB)
    page.wait_for_selector('#ars-table table')
    seasons = page.evaluate("Object.keys(D.seasons)")
    check('lab lists 21 pitcher-seasons', len(seasons) == 21, len(seasons))

    bad = []
    for k in seasons:
        who, year = k.split('-')
        page.evaluate(f"setPitcher('{who}',{year})")
        for t in TABS:
            page.click(f'[data-tab="{t}"]')
            if t == 'release':
                if not page.is_disabled('[data-relcmp="prev"]'):
                    page.click('[data-relcmp="prev"]')
                for m in ('side', 'ext', 'arm', 'vaa', 'height'):
                    page.select_option('#rel-metric', m)
            text = page.inner_text(f'#v-{t}')
            hits = [w for w in BAD_TEXT if w in text]
            if hits:
                bad.append((k, t, hits))
    check(f'every view renders for every pitcher-season ({len(seasons) * len(TABS)})', not bad and not errors, (bad[:3], errors[:3]))

    # Filters: the page's aggregate must agree with the Python summary for the same pitches.
    page.evaluate("setPitcher('scott',2026)")
    page.click('[data-tab="arsenal"]')
    js = page.evaluate("agg(filtered('A','all')).by")
    payload = page.evaluate("D.seasons['scott-2026'].arsenal")
    diffs = []
    for r in payload:
        j = js[r['pitch_type']]
        for f in ('n', 'velo', 'ivb', 'hb', 'whiff', 'csw', 'zone', 'chase'):
            a, b = r[f], j[f]
            if a is None and b is None:
                continue
            tol = 0 if f == 'n' else 0.051  # the build rounds to one decimal
            if a is None or b is None or abs(a - b) > tol:
                diffs.append((r['pitch_type'], f, a, b))
    check('in-page aggregates match the Python build (Scott 2026)', not diffs, diffs[:4])

    lhb = page.evaluate("agg(filtered('L','all')).all.n")
    rhb = page.evaluate("agg(filtered('R','all')).all.n")
    two = page.evaluate("agg(filtered('A','two')).all.n")
    check('batter-side filters split the pitches cleanly', lhb + rhb == 1964 and 0 < two < 1964, (lhb, rhb, two))

    # Model: the page's arithmetic equals the Python model for the same pitch shape.
    shape = dict(velo=95.5, ivb=15.2, hb=9.5, spin_k=2.299, same=1)
    jsp = page.evaluate("s=>prob('FB',s)", shape)
    check('in-page whiff model equals the Python model', abs(jsp - python_prob('FB', shape)) < 1e-9, (jsp, python_prob('FB', shape)))

    # CSV export.
    with page.expect_download() as dl:
        page.click('#export')
    path = dl.value.path()
    lines = Path(path).read_text(encoding='utf-8').splitlines()
    check('pitch download has a header and 1,964 rows', len(lines) == 1965 and lines[0].startswith('"pitcher"') and 'extension_ft' in lines[0], len(lines))

    # Release view: release-point chart, spin dial and consistency table for Scott 2026.
    page.click('[data-tab="release"]')
    check('release view draws its charts', page.locator('#rel-chart svg circle').count() > 1900 and page.locator('#axis-chart svg').count() == 1
          and page.locator('#cons-table tbody tr').count() == 6)
    page.click('[data-relcmp="prev"]')
    check('release view compares with 2024', '2024 average' in page.inner_text('#rel-chart') and 'from 2024' in page.inner_text('#rel-kpis'))
    page.click('[data-tab="model"]')
    check('whiff model shows shape and location estimates', page.locator('#mx-chart rect').count() >= 5 and 'Test 6' in page.inner_text('#model-card'))
    page.click('[data-tab="relief"]')
    check('relief view includes Eli Morgan, 2021 to 2022', 'Eli Morgan 2021 → 2022' in page.inner_text('#relief-cards'))
    page.click('[data-tab="method"]')
    check('method page shows the Savant cross-check and audit', '22,052 of 22,052' in page.inner_text('#m-savant') and 'None still differ' in page.inner_text('#plat-title'))
    page.evaluate("setPitcher('morgan',2021)")
    page.click('[data-tab="arsenal"]')
    check('2021 season says it has no league ranking', 'start in 2024' in page.inner_text('#pct-strips'))
    page.evaluate("setPitcher('scott',2026)")

    # Coaching report renders for print.
    page.evaluate("window.print=()=>{}")
    page.click('#print')
    report = page.inner_text('#report')
    check('coaching report fills in', 'Christian Scott' in report and 'Questions for the video session' in report)

    # Hash links open the right pitcher and view.
    page.goto(LAB + '#slaten-2025/movement')
    page.wait_for_timeout(200)
    check('hash link opens Slaten 2025 movement', 'Justin Slaten, 2025' in page.inner_text('header') and not page.is_hidden('#v-movement'))
    page.evaluate("location.hash='#detmers-2026/trends'")
    page.wait_for_timeout(200)
    check('hash change switches pitcher and view', 'Reid Detmers' in page.inner_text('header') and not page.is_hidden('#v-trends'))
    page.close()

    # ------------------------------------------------------------ lab, tablet and phone
    for width in (820, 390):
        p = browser.new_page(viewport={'width': width, 'height': 900})
        p.goto(LAB)
        p.wait_for_selector('#ars-table table')
        wide = []
        for t in TABS:
            p.click(f'[data-tab="{t}"]')
            if p.evaluate("document.documentElement.scrollWidth") > width + 1:
                wide.append(t)
        check(f'no sideways page scroll at {width}px', not wide, wide)
        p.close()

    # ------------------------------------------------------------ prospect lab (3.4)
    page = browser.new_page(viewport={'width': 1366, 'height': 900}, accept_downloads=True)
    perr = []
    page.on('pageerror', lambda e: perr.append(str(e)))
    page.on('console', lambda m: perr.append(m.text) if m.type == 'error' else None)
    page.goto(PROSPECTS)
    page.wait_for_function('window.__lab', timeout=60000)
    payload = json.loads((ROOT / 'data' / 'prospects' / 'payload.json').read_text())
    n_page = page.evaluate('window.__lab.PL.length')
    check('prospect lab unpacks every player record', n_page == len(payload['players']), (n_page, len(payload['players'])))
    live = page.evaluate('window.__lab.liveCheck()')
    check('page recomputes every readiness probability within half a point', live['n'] > 15000 and live['max'] < 0.005, live)
    ids = page.evaluate("""(()=>{const L=window.__lab.PL,f=fn=>{const r=L.find(fn);return r?r.id:null};
      return [f(r=>r.k==='h'&&r.lv===5&&!r.vet&&!r.inMLB),f(r=>r.k==='p'&&r.pos==='SP'&&r.lv===4),f(r=>r.vet),f(r=>r.inMLB&&!r.vet),f(r=>r.lv===0&&r.nt<50),
              f(r=>r.k==='p'&&r.pos==='RP'&&r.fl.some(x=>x[0]==='luck')),f(r=>r.k==='h'&&r.fl.some(x=>x[0]==='power_drop'))]})()""")
    bad = []
    for pid in [i for i in ids if i]:
        page.evaluate(f'window.__lab.openPlayer({pid})')
        text = page.inner_text('#v-profile')
        hits = [w for w in BAD_TEXT if w in text]
        if hits:
            bad.append((pid, hits))
    for t in P_TABS:
        page.evaluate(f"window.__lab.setTab('{t}')")
        text = page.inner_text(f'#v-{t}')
        hits = [w for w in BAD_TEXT if w in text]
        if hits:
            bad.append((t, hits))
    check(f'every lab view and {len([i for i in ids if i])} kinds of player profile render cleanly', not bad and not perr, (bad[:3], perr[:3]))
    # Search, then the profile, then the deep link
    page.evaluate("window.__lab.setTab('profile')")
    page.fill('#pq', 'made')
    page.wait_for_selector('#pq-list button')
    first = page.inner_text('#pq-list button >> nth=0')
    page.keyboard.press('Enter')
    check('search finds and opens Jesús Made', 'Jesús Made' in first and page.inner_text('#p-head h2') == 'Jesús Made', first)
    made = page.evaluate('window.__lab.BYID[window.__lab.state.sel].id')
    page.goto(PROSPECTS + f'#player-{made}')
    page.wait_for_function('window.__lab', timeout=60000)
    check('a #player link opens that profile', page.is_visible('#v-profile') and page.inner_text('#p-head h2') == 'Jesús Made')
    rec = next(r for r in payload['players'] if r['id'] == made)
    hrow = [h for h in rec['h'] if h[0] == 2026 and h[1] == rec['lv']][0]
    shown = page.inner_text('#p-career')
    check('career table matches the stored 2026 line', f"{hrow[4]}" in shown and f"{hrow[5] / 10:.1f}%" in shown, (hrow[:6],))
    # Board filters and export
    page.evaluate("window.__lab.setTab('board')")
    page.select_option('#org', 'NYM')
    page.click('#kind-seg button[data-kind="p"]')
    with page.expect_download() as d:
        page.click('#board-csv')
    rows = Path(d.value.path()).read_text(encoding='utf-8-sig').strip().split('\n')
    expected = sum(1 for r in payload['players'] if r['k'] == 'p' and r['o'] == 'NYM' and not r['f'] & 1)
    check('board export lists every Mets minor league pitcher', len(rows) - 1 == expected and rows[0].startswith('player_id,name,org'), (len(rows) - 1, expected))
    # Compare and what-if
    page.evaluate("""(()=>{const L=window.__lab;L.state.cmp=L.PL.filter(r=>r.k==='h'&&r.p.mlb2).sort((a,b)=>b.p.mlb2.p-a.p.mlb2.p).slice(0,3).map(r=>r.u);L.setTab('compare')})()""")
    check('compare shows three hitters side by side', page.locator('#cmp-table thead th').count() == 4 and page.is_visible('#cmp-ready svg'))
    mid = page.evaluate("window.__lab.PL.find(r=>r.k==='h'&&r.p.mlb2&&r.p.mlb2.p>0.2&&r.p.mlb2.p<0.4).u")
    page.evaluate(f"(()=>{{const L=window.__lab;L.state.sel='{mid}';L.state.wi=null;L.setTab('whatif')}})()")
    before = page.inner_text('#wi-out')
    page.eval_on_selector('[data-wi="ops_top"]', "e=>{e.value=180;e.dispatchEvent(new Event('input',{bubbles:true}))}")
    after = page.inner_text('#wi-out')
    check('what-if responds when his production rises', before != after and any(l.startswith('+') for l in after.split('\n')), after[:120])
    # 3.4.1 corrections: eligibility, two-way players, club flags
    prior = page.evaluate("window.__lab.PL.find(r=>r.prior&&!r.inMLB&&!r.vet).id")
    page.evaluate(f'window.__lab.openPlayer({prior})')
    check('a player with earlier MLB time gets no "reaches MLB" estimate', 'Reached MLB in' in page.inner_text('#p-ready'))
    farm = page.evaluate("""(()=>{const L=window.__lab,R=L.farmRows(),ids=new Set(L.PL.filter(r=>!r.vet).map(r=>r.id));
      return {n:R.reduce((a,r)=>a+r.n,0),people:ids.size,records:L.PL.filter(r=>!r.vet).length}})()""")
    check('club totals count each two-way player once', farm['n'] == farm['people'] < farm['records'], farm)
    tw = page.evaluate("Object.values(window.__lab.BYPID).find(L=>L.length>1)[0].id")
    page.goto(PROSPECTS + f'#player-{tw}-p')
    page.wait_for_function('window.__lab', timeout=60000)
    head = page.inner_text('#p-head')
    check('a two-way player opens his pitching record and links to his hitting record', head.lower().startswith('pitcher') and 'also has a hitting record' in head.lower(), head[:80])
    cross = page.evaluate("window.__lab.PL.find(r=>r.cross).id")
    page.evaluate(f'window.__lab.openPlayer({cross})')
    check('a player with rows in two clubs is flagged with a note', 'clubs:' in page.inner_text('#p-head') and page.is_visible('.club-note'))
    # 3.5: plans, timelines, simulator scenarios, depth charts, reports and validation
    mid = page.evaluate("window.__lab.PL.find(r=>r.k==='h'&&!r.vet&&r.lv===3&&r.nt>=300&&r.p.next&&r.p.next.p>0.3&&r.p.next.p<0.7&&r.pc[0]<40).u")
    page.evaluate(f"(()=>{{const L=window.__lab;L.state.plan='{mid}';L.setTab('plan')}})()")
    objs = page.locator('#obj-table tbody tr').count()
    ms = page.inner_text('#tl-list')
    check('a development plan lists objectives with benchmarks and a 2027 timeline', objs >= 1 and 'Spring 2027' in ms.title() and 'MLB' in ms and 'First read' in ms, (objs, ms[:120]))
    eff = page.evaluate(f"(()=>{{const L=window.__lab,r=L.BYID['{mid}'];return L.objectives(r).map(o=>{{const k=r.lv>=4?'mlb2':'next';return o.eff&&o.eff[k]?o.eff[k].now-o.eff[k].base:null}})}})()")
    check('reaching a benchmark never lowers the plan estimate', all(e is None or e >= -1e-9 for e in eff), eff)
    with page.expect_download() as d:
        page.click('#plan-csv')
    check('the plan downloads as a CSV', 'objective' in Path(d.value.path()).read_text(encoding='utf-8-sig'))
    page.evaluate(f"(()=>{{const L=window.__lab;L.state.wi=null;L.state.sel='{mid}';L.setTab('whatif')}})()")
    sc = page.evaluate(f"window.__lab.scenarios(window.__lab.BYID['{mid}'])")
    first = sc['rows'][0]
    check('cutting strikeouts in the simulator raises his estimate, and the change has a frequency', first['d']['next']['now'] > first['d']['next']['base'] and 0 < first['common'] < 1, first)
    page.evaluate("(()=>{const L=window.__lab;L.state.dco='NYM';L.state.dck='h';L.setTab('depth')})()")
    rows = page.locator('#dc-table tbody tr').count()
    check('the Mets depth chart has five position rows, MLB names and screens', rows == 5 and 'Lindor' in page.inner_text('#dc-table') and page.locator('#dc-screens tbody tr').count() == 5, rows)
    page.goto(PROSPECTS + '#depth-ATL')
    page.wait_for_function('window.__lab', timeout=60000)
    check('a #depth link opens that club', page.is_visible('#v-depth') and 'atlanta braves' in page.inner_text('#dc-over').lower())
    page.evaluate("(()=>{const L=window.__lab;L.state.rpo='NYM';L.setTab('reports')})()")
    body = page.inner_text('#rp-body')
    with page.expect_download() as d:
        page.click('#rp-csv')
    lines = Path(d.value.path()).read_text(encoding='utf-8-sig').strip().split('\n')
    people = page.evaluate("window.__lab.PL.filter(r=>r.o==='NYM'&&!r.vet).length")
    check('the Mets report has its sections and the CSV has every Mets minor leaguer', 'ranks' in body and 'Development plans for the top 10' in body and len(lines) - 1 == people, (len(lines) - 1, people))
    check('report CSV names the measured outcome', 'p_no_recorded_appearance' in lines[0] and 'p_exit' not in lines[0])
    page.evaluate("(()=>{const L=window.__lab;L.state.rpo='league';L.setTab('reports')})()")
    check('the league report ranks all 30 clubs', page.locator('#rp-body table').first.locator('tbody tr').count() == 30)
    page.evaluate("window.__lab.setTab('validation')")
    n_flags = sum(len(v) for v in payload['dev']['flagval'].values())
    check('the validation page shows every flag test and six model tests', page.locator('#va-flags tbody tr').count() == n_flags and page.locator('#va-models tbody tr').count() == 6)
    page.evaluate(f'window.__lab.openPlayer("{mid}")')
    check('the profile shows risk estimates and historical pathways', page.locator('#p-risk .rbox').count() == 3 and page.locator('#pw-chart svg').count() == 1)
    for player, estimate in [(825761, '2.9%'), (694385, '15.7%')]:
        page.evaluate(f'window.__lab.openPlayer({player})')
        box = page.locator('#p-risk .rbox').first.inner_text().lower()
        check(f'corrected participation estimate for {player}',
              'no recorded appearance' in box and estimate in box and
              'No recorded appearance' in page.inner_text('#pw-legend') and
              'provisional' not in page.inner_text('#p-risk-note').lower(), box)
    # Model page numbers come straight from the evaluation file
    page.evaluate("window.__lab.setTab('model')")
    ev = json.loads((ROOT / 'data' / 'prospects' / 'model_evaluation.json').read_text())
    table = page.inner_text('#m-table')
    check('model page shows the tested AUC for all six models', all(f"{ev[k][o]['test']['auc']['model']:.3f}" in table for k in 'hp' for o in ('next', 'mlb2', 'sustain')))
    page.close()
    for width in (390, 768):
        p = browser.new_page(viewport={'width': width, 'height': 860})
        p.goto(PROSPECTS)
        p.wait_for_function('window.__lab', timeout=60000)
        wide = []
        for t in P_TABS:
            p.evaluate(f"window.__lab.setTab('{t}')")
            if p.evaluate("document.documentElement.scrollWidth") > width + 1:
                wide.append(t)
        check(f'prospect lab has no sideways page scroll at {width}px', not wide, wide)
        p.close()

    # ------------------------------------------------------------ portable platform
    page = browser.new_page(viewport={'width': 1366, 'height': 900})
    perr = []
    page.on('pageerror', lambda e: perr.append(str(e)))
    page.goto(PORTABLE)
    page.wait_for_selector('text=MLB Player Development')
    check('platform header shows v3.5', 'v3.5' in page.inner_text('header'))
    check('overview shows the arsenal lab card', page.is_visible('text=Pitch arsenal lab') and page.is_visible('text=Open the lab →'))
    page.click('text=Open the lab →')
    frame = page.frame_locator('iframe[title="Statcast pitch arsenal lab"]')
    frame.locator('#ars-table table').wait_for()
    check('lab opens inside the platform for Scott', 'Christian Scott, 2026' in frame.locator('header').inner_text())
    page.click('text=← Player profiles')
    page.click('button:has-text("Justin Slaten")')
    page.click('button:has-text("Pitching & scenarios")')
    note = page.locator('text=stored values for Justin Slaten against his 2026 Statcast pitches').inner_text()
    check('Pitching tab reports Slaten\'s audit (46 checked, 19 corrected, none open)', '46' in note and 'corrected 19' in note and 'None still differ' in note, note)
    page.click('text=See the audit →')
    frame = page.frame_locator('iframe[title="Statcast pitch arsenal lab"]')
    frame.locator('#m-plat table').wait_for()
    check('reconciliation link opens Slaten on Method & checks',
          'Justin Slaten, 2026' in frame.locator('header').inner_text() and frame.locator('#v-method').is_visible())
    page.click('text=← Player profiles')
    page.click('button:has-text("Bullpen study")')
    page.frame_locator('iframe[title="MLB rotation to bullpen outcomes"]').locator('body').wait_for()
    check('3.2 bullpen study still opens', page.locator('iframe[title="MLB rotation to bullpen outcomes"]').count() == 1)
    page.click('text=← Player profiles')
    page.click('nav button:has-text("Prospect lab")')
    frame = page.frame_locator('iframe[title="Prospect development lab"]')
    frame.locator('#p-head h2').wait_for(timeout=60000)
    check('prospect lab opens inside the platform on Slaten\'s minor league profile', frame.locator('#p-head h2').inner_text() == 'Justin Slaten')
    page.click('text=← Player profiles')
    page.click('button:has-text("Travis Bazzana")')
    page.click('text=Open the prospect lab →')
    frame = page.frame_locator('iframe[title="Prospect development lab"]')
    frame.locator('#board-table table').wait_for(timeout=60000)
    check('overview card opens the prospect board', frame.locator('#v-board').is_visible())
    page.click('text=← Player profiles')
    page.click('button:has-text("Coaching & Exec Reports")')
    check('reports carry the data checks', 'Data checks:' in page.inner_text('main') and '26 corrected' not in page.inner_text('main'))
    page.click('button:has-text("Audit & 54 Tests")')
    check('54 platform tests pass in the browser', page.is_visible('text=(54/54)'))
    check('no platform script errors', not perr, perr[:3])
    browser.close()

failed = [r for r in results if not r[1]]
print(f'\n{len(results) - len(failed)} of {len(results)} browser checks passed')
sys.exit(1 if failed else 0)
