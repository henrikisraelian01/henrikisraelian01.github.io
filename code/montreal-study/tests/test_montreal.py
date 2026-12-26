"""Tests for the Montreal expansion study.

The database checks run on the shipped data/montreal.sqlite. The full rebuild runs every script in a
temporary copy and needs data/lahman.sql (python ../get_data.py downloads it). Each expected number is
the one printed in the report, so a change to any script that moves a published figure fails here.
"""
import json, shutil, sqlite3, subprocess, sys
from pathlib import Path
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
DB = HERE / 'data' / 'montreal.sqlite'
LAHMAN = HERE / 'data' / 'lahman.sql'
ORDER = ['load_lahman', 'expos_analysis', 'expansion_curves', 'market_model', 'forbes_multiples', 'benchmarks', 'finance_model', 'build_db', 'sql_checks']


def run(folder, scripts):
    for s in scripts:
        r = subprocess.run([sys.executable, f'{s}.py'], cwd=folder, capture_output=True, text=True)
        assert r.returncode == 0, f'{s}.py failed:\n{r.stderr[-2000:]}'


# ---------- the shipped database
@pytest.fixture(scope='module')
def con():
    return sqlite3.connect(DB)


def test_database_has_every_table(con):
    tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    assert {'expos_seasons', 'payroll_ranks', 'curves', 'new_parks', 'markets', 'mlb_markets', 'forbes_2026', 'cost_benchmark', 'exhibitions'} <= tables


def era(e, a, b):
    z = e[e.year.between(a, b)]
    apg = z.attendance.sum() / z.Ghome.sum()
    nl = (z.nl_apg * z.Ghome).sum() / z.Ghome.sum()                 # NL average weighted by home games, as in expos_analysis.py
    return round(apg), round(apg / nl * 100)


def test_expos_attendance_eras(con):
    e = pd.read_sql("select * from expos_seasons where team = 'MON'", con)
    assert (e.year.min(), e.year.max(), len(e)) == (1969, 2004, 36)
    assert era(e, 1979, 1983) == (27662, 128)
    assert era(e, 1995, 2004) == (12835, 44)
    last = e[e.year.between(1998, 2004)]
    assert (last.nl_rank == last.nl_teams).all()                     # last in NL attendance every year from 1998 to 2004


def test_market_rank(con):
    mlb = pd.read_sql('select * from mlb_markets', con)
    mtl = pd.read_sql("select pop from markets where market like 'Montreal%'", con)['pop'].iloc[0]
    assert mtl == 4597837
    assert (mlb['pop'] > mtl).sum() + 1 == 14                         # 14th among MLB metros if it joined


def test_cost_benchmark_median(con):
    c = pd.read_sql('select * from cost_benchmark', con)
    nonplayer = c.revenue - c.operating_income - c.payroll_2025
    assert len(c) == 10 and round(nonplayer.median(), 2) == 159.08


# ---------- benchmarks only (no download needed)
def test_benchmarks(tmp_path):
    shutil.copytree(HERE, tmp_path / 'm', ignore=shutil.ignore_patterns('tests', '__pycache__'))
    run(tmp_path / 'm', ['forbes_multiples', 'benchmarks'])
    b = json.load(open(tmp_path / 'm' / 'benchmarks.json'))
    assert round(b['seat_per_fan_usd'], 2) == 61.00 and round(b['other_per_fan_usd'], 2) == 22.18
    assert round(b['sponsorship_usd'], 1) == 61.6 and b['central_usd_32'] == pytest.approx(103.125)
    assert round(b['rev_growth'], 4) == 0.0393 and b['stadium'] == 2180.0
    assert round(b['public_share_as'], 2) == 0.19 and round(b['public_share_rays'], 2) == 0.37


# ---------- full rebuild from the Lahman dump
@pytest.fixture(scope='module')
def rebuilt(tmp_path_factory):
    if not LAHMAN.exists():
        pytest.skip('data/lahman.sql not downloaded (run python ../get_data.py)')
    tmp = tmp_path_factory.mktemp('mtl') / 'm'
    shutil.copytree(HERE, tmp, ignore=shutil.ignore_patterns('tests', '__pycache__', 'output', 'charts'))
    run(tmp, ORDER)
    return tmp


def test_post_strike_gap(rebuilt):
    m = json.load(open(rebuilt / 'expos_results.json'))['post94_model']
    assert m['n'] == 358                                               # NL team-seasons, 1977 to 2004
    assert (m['pct'], m['lo_pct'], m['hi_pct']) == (-41.0, -47.6, -33.6)
    assert round(m['ten_wins']) == 25                                  # ten more wins, about 25 percent more fans


def test_finance_base_case(rebuilt):
    f = json.load(open(rebuilt / 'finance_results.json'))
    b = f['Base']
    assert round(b['outlay'], 1) == 4265.8
    assert round(b['rev_y4']) == 587 and round(b['oi_y4']) == 117 and round(b['oi_sum']) == 735
    assert (b['att_y4'], b['att_y10']) == (32340, 20659)
    assert round(b['irr_if_value_grows'], 1) == 4.4 and round(b['growth_needed_7pct'], 1) == 11.3
    assert f['att_breakeven_y4'] == 20750 and round(f['fx_per_cent'], 2) == 2.99


def test_finance_scenarios(rebuilt):
    f = json.load(open(rebuilt / 'finance_results.json'))
    assert round(f['Bear']['oi_sum']) == 107 and round(f['Bull']['oi_sum']) == 1618
    assert round(f['Bear']['outlay']) == 4680 and round(f['Bull']['outlay']) == 3871
    assert (f['rev_needed_small_mult'], f['rev_needed_all_mult']) == (502, 396)


def test_market_model(rebuilt):
    m = json.load(open(rebuilt / 'market_results.json'))
    assert m['mtl_rank_among_mlb_metros'] == 14 and m['mtl_vs_next_candidate'] == 1.55 and m['mtl_vs_smallest_mlb'] == 2.92


def test_rebuilt_database_matches_shipped(rebuilt):
    new, old = sqlite3.connect(rebuilt / 'montreal.sqlite'), sqlite3.connect(DB)
    for t in ['expos_seasons', 'curves', 'new_parks', 'forbes_2026', 'cost_benchmark']:
        pd.testing.assert_frame_equal(pd.read_sql(f'select * from {t}', new), pd.read_sql(f'select * from {t}', old), check_dtype=False)
