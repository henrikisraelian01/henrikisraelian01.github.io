"""Tests for the arbitration comparables database. Each expected number is the one published on the site.

The shipped database, season lines and outputs are enough for every test except the two rebuilds,
which need the Retrosheet files (python ../get_data.py --retrosheet) and, for the season lines,
the Chadwick tools.
"""
import json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
FIX = Path(__file__).resolve().parent / 'fixtures'
DB = HERE / 'data' / 'arbitration.sqlite'
RETRO = Path(os.environ.get('RETROSHEET', HERE / 'data' / 'retrosheet'))


def q(sql):
    with sqlite3.connect(DB) as c:
        return pd.read_sql(sql, c)


# ---------- the database ----------

def test_case_counts():
    c = q('select season, count(*) n, sum(one_year) one_year from cases group by season')
    assert c.set_index('season')['n'].to_dict() == {2023: 240, 2024: 223, 2025: 202, 2026: 213}
    assert c['n'].sum() == 878 and c['one_year'].sum() == 841
    assert q('select count(*) n from eligible_2027')['n'][0] == 296
    assert q('select count(*) n from unmatched_names')['n'][0] == 0


def test_every_case_has_an_id_and_a_source():
    c = q('select * from cases')
    assert c['retro_id'].notna().all()
    assert c['outcome_source'].str.startswith('https://').all()
    assert not c.duplicated(['season', 'retro_id']).any()


def test_hearing_records_match_ap():
    # AP year-end stories: clubs 13-6 in 2023, players 9-6 in 2024, teams 5-4 in 2025, players 8-4 in 2026
    c = q("select season, kind, count(*) n from cases where kind like 'hearing%' group by season, kind")
    got = {(r.season, r.kind): r.n for r in c.itertuples()}
    want = {2023: (6, 13), 2024: (9, 6), 2025: (4, 5), 2026: (8, 4)}
    for y, (p, cl) in want.items():
        assert (got[(y, 'hearing_player')], got[(y, 'hearing_club')]) == (p, cl), y


def test_hearing_salary_is_the_winning_figure():
    c = q("select * from cases where kind like 'hearing%'")
    won = c['kind'].eq('hearing_player')
    assert (c.loc[won, 'salary'] == c.loc[won, 'player_figure']).all()
    assert (c.loc[~won, 'salary'] == c.loc[~won, 'club_figure']).all()


def test_record_cases():
    c = q('select season, player, salary, kind from cases')
    get = lambda y, p: c[(c['season'] == y) & (c['player'] == p)].iloc[0]
    assert (get(2026, 'Tarik Skubal')['salary'], get(2026, 'Tarik Skubal')['kind']) == (32.0, 'hearing_player')
    assert get(2024, 'Juan Soto')['salary'] == 31.0
    assert (get(2024, 'Vladimir Guerrero Jr.')['salary'], get(2024, 'Vladimir Guerrero Jr.')['kind']) == (19.9, 'hearing_player')


def test_settled_after_filing_sits_between_the_figures():
    c = q("select * from cases where kind = 'settled_after_filing'")
    assert ((c['salary'] >= c['club_figure']) & (c['salary'] <= c['player_figure'])).all()


def test_roles_and_first_time_flags():
    c = q('select * from cases')
    later = c[c['season'] >= 2024]
    assert set(later['role']) == {'H', 'SP', 'RP'}
    assert later['first_time'].notna().all()
    # a repeat case lacks last year's salary only when last year's terms were never reported
    gap = later[(later['first_time'] == 0) & later['prior_arb_salary'].isna()]
    prev = c.set_index(['retro_id', 'season'])
    assert len(gap) == 4
    for r in gap.itertuples():
        assert prev.loc[(r.retro_id, r.season - 1), 'kind'] == 'unknown'


# ---------- the season lines ----------

def test_holds_match_fox_sports_leaders():
    fox = pd.read_csv(FIX / 'fox_holds_2026_top25.csv')
    s = pd.read_csv(HERE / 'data' / 'seasons' / 'stats_2026.csv')
    m = fox.merge(s, left_on='retro_id', right_on='PLAYER_ID')
    assert len(m) == 25
    err = (m['fox_holds'] - m['P_HLD']).abs()
    assert (err == 0).sum() == 14 and err.sum() == 15 and err.max() == 2


def test_season_lines_match_lahman_player_by_player():
    lah = pd.read_csv(FIX / 'lahman_2023_2025.csv')
    for y in (2023, 2024, 2025):
        s = pd.read_csv(HERE / 'data' / 'seasons' / f'stats_{y}.csv')
        m = lah[lah['season'] == y].merge(s, left_on='retro_id', right_on='PLAYER_ID', how='left')
        assert m['PLAYER_ID'].notna().all(), y
        for a, b in [('H', 'B_H'), ('HR', 'B_HR'), ('RBI', 'B_RBI'), ('SV', 'P_SV'), ('OUTS', 'P_OUT')]:
            assert (m[a] == m[b]).all(), (y, a)


def test_every_season_is_present():
    for y in range(2013, 2027):
        s = pd.read_csv(HERE / 'data' / 'seasons' / f'stats_{y}.csv')
        assert len(s) > 1000 and s['PLAYER_ID'].is_unique, y
    s = pd.read_csv(HERE / 'data' / 'seasons' / 'stats_2026.csv')
    scott = s[s['PLAYER_ID'] == 'scotc001'].iloc[0]                    # matches the Statcast audit
    assert (scott['P_GS'], scott['P_OUT'], scott['P_SO'], scott['P_BB']) == (23, 330, 134, 47)


# ---------- the comparable finder ----------

@pytest.fixture(scope='module')
def rerun(tmp_path_factory):
    tmp = tmp_path_factory.mktemp('arb') / 'a'
    shutil.copytree(HERE, tmp, ignore=shutil.ignore_patterns('tests', '__pycache__', 'output', 'retrosheet'))
    for s in ['backtest', 'estimate_2027']:
        r = subprocess.run([sys.executable, f'{s}.py'], cwd=tmp, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-2000:]
    return tmp / 'output'


def test_settings_chosen_on_2025(rerun):
    b = json.load(open(rerun / 'backtest.json'))
    assert b['tuning_best'] == {'k': 3, 'growth': 1.02} == b['settings']


def test_backtest_on_2026(rerun):
    b = json.load(open(rerun / 'backtest.json'))
    c, m, a = b['test_2026_comps'], b['test_2026_mlbtr'], b['test_2026_average_of_both']
    assert c['n'] == m['n'] == a['n'] == 204
    assert (c['median_abs_pct_error'], c['within_10pct']) == (10.5, 48.5)
    assert (m['median_abs_pct_error'], m['within_10pct']) == (8.5, 55.9)
    assert (a['median_abs_pct_error'], a['within_10pct'], a['within_25pct']) == (7.9, 60.3, 89.2)
    assert round(a['mean_abs_error_mm'], 2) == 0.40 and round(c['mean_abs_error_mm'], 2) == 0.55
    rp = b['test_2026_RP']
    assert (rp['comps']['median_abs_pct_error'], rp['mlbtr']['median_abs_pct_error']) == (7.3, 9.6)


def test_comparables_only_come_from_earlier_seasons():
    import comps
    cases, _ = comps.load()
    t26 = cases[(cases['season'] == 2026) & cases['one_year'].astype(bool)].head(25)
    for _, t in t26.iterrows():
        c = comps.comps_for(t, cases)                                   # the full pool, 2026 included
        assert c.empty or c['season'].max() < 2026


def test_2027_estimates(rerun):
    e = pd.read_csv(rerun / 'estimates_2027.csv')
    assert len(e) == 296 and e['comp_estimate'].notna().all()
    assert (round(e['mlbtr_projection'].sum(), 1), round(e['comp_estimate'].sum(), 1), round(e['blended'].sum(), 1)) == (982.6, 972.2, 977.4)
    v = e.set_index('player')
    # the figures behind the decision memos
    assert round(v.loc['Luis García Jr.', 'blended'], 2) == 11.23
    assert round(v.loc['Jhoan Duran', 'blended'], 2) == 11.00
    assert round(v.loc['Bryson Stott', 'blended'], 2) == 8.94
    assert round(v.loc['Brandon Marsh', 'blended'], 2) == 7.83
    assert round(v.loc['Louis Varland', 'comp_estimate'], 2) == 2.80


def test_class_status_as_of_dec_27(rerun):
    e = pd.read_csv(HERE / 'data' / 'eligible_2027.csv')
    assert e['status'].value_counts().to_dict() == {'tendered': 210, 'settled': 36, 'non_tendered': 27, 'removed': 15,
                                                    'extended': 5, 'option': 3}
    v = e.set_index('player')
    assert v.loc['Mason Miller', 'status'] == 'extended' and round(v.loc['Mason Miller', 'agreed_salary'], 3) == 13.833
    assert v.loc['Jarren Duran', 'current_team_code'] == 'SDN' and v.loc['Jarren Duran', 'status'] == 'tendered'
    assert v.loc['William Contreras', 'status'] == 'option'
    has_source = e['status_source'].fillna('') != ''
    assert (has_source == ((e['status'] != 'tendered') | e['moved'])).all()     # every reported move carries a source
    chk = json.load(open(rerun / 'early_check_2027.json'))
    assert chk['n'] == 21
    assert chk['totals']['open'] == {'n': 210, 'mlbtr': 777.3, 'comps': 761.8, 'blend': 769.6}
    assert chk['blended']['median_ape'] == 4.6 and chk['mlbtr_projection']['median_ape'] == 5.7


def test_comparables_follow_the_cba_rules(rerun):
    est = json.load(open(rerun / 'estimates_2027.json'))
    cases = q('select season, player, team, role, service_class, first_time from cases')
    key = cases.set_index(['season', 'player', 'team'])
    short = [p['player'] for p in est if len(p['comp_detail']) < 3]
    assert short == ['Peter Lambert']             # a first-time starter with five years has only two matches
    for p in est:
        assert 1 <= len(p['comp_detail']) <= 3
        assert abs(sum(c['weight'] for c in p['comp_detail']) - 1) < 0.002     # weights are rounded to 3 places
        for c in p['comp_detail']:
            row = key.loc[(c['season'], c['player'], c['team'])]
            assert c['season'] < 2027
            assert row['role'] == p['role']                                 # same role
            assert row['service_class'] == int(p['service'])                 # same service class
            assert (c['prior'] is None) == (p['prior_arb_salary'] is None)   # raises match raises


# ---------- full rebuilds, when the raw files are present ----------

def test_rebuild_database_from_raw_files(tmp_path):
    if not (RETRO / 'seasons').exists():
        pytest.skip('Retrosheet files not downloaded (run python ../get_data.py --retrosheet)')
    tmp = tmp_path / 'a'
    shutil.copytree(HERE, tmp, ignore=shutil.ignore_patterns('tests', '__pycache__', 'output', 'retrosheet', 'arbitration.sqlite'))
    r = subprocess.run([sys.executable, 'build_arb_db.py'], cwd=tmp, capture_output=True, text=True,
                       env={**os.environ, 'RETROSHEET': str(RETRO)})
    assert r.returncode == 0, r.stderr[-2000:]
    with sqlite3.connect(tmp / 'data' / 'arbitration.sqlite') as new, sqlite3.connect(DB) as old:
        for t in ['cases', 'eligible_2027', 'platform_stats', 'career_stats']:
            a, b = pd.read_sql(f'select * from {t}', new), pd.read_sql(f'select * from {t}', old)
            pd.testing.assert_frame_equal(a, b, check_dtype=False)


def test_rebuild_season_lines_from_play_by_play(tmp_path):
    cw = os.environ.get('CHADWICK_BIN')
    if not (RETRO / 'seasons').exists() or not cw:
        pytest.skip('needs the Retrosheet files and the Chadwick tools (set RETROSHEET and CHADWICK_BIN)')
    tmp = tmp_path / 'a'
    shutil.copytree(HERE, tmp, ignore=shutil.ignore_patterns('tests', '__pycache__', 'output', 'retrosheet'))
    r = subprocess.run([sys.executable, 'build_season_stats.py', '2026', '2026'], cwd=tmp, capture_output=True, text=True,
                       env={**os.environ, 'RETROSHEET': str(RETRO), 'CHADWICK_BIN': cw})
    assert r.returncode == 0, r.stderr[-2000:]
    a = pd.read_csv(tmp / 'data' / 'seasons' / 'stats_2026.csv')
    b = pd.read_csv(HERE / 'data' / 'seasons' / 'stats_2026.csv')
    pd.testing.assert_frame_equal(a, b)
