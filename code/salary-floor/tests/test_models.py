"""Tests for the salary floor models. Each expected number is the one published in the paper and on the site.

Needs the three public input files from markroepke/payroll_per_win (python ../get_data.py downloads them).
"""
import json, shutil, subprocess, sys
from pathlib import Path
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
NEED = ['payrolls_opening_day.csv', 'wins_by_season.csv', 'playoff_teams.csv']


def test_shipped_inputs():
    c = pd.read_csv(HERE / 'data' / 'championship_cohorts.csv')
    assert len(c) == 123 and set(c.league) == {'MLB', 'NBA', 'NFL', 'NHL'}
    assert (c.season.min(), c.season.max()) == (1995, 2025)
    k = pd.read_csv(HERE / 'data' / 'club_inputs_2026.csv')
    assert len(k) == 30 and k.club.is_unique


@pytest.fixture(scope='module')
def out(tmp_path_factory):
    if not all((HERE / 'data' / f).exists() for f in NEED):
        pytest.skip('payroll inputs not downloaded (run python ../get_data.py)')
    tmp = tmp_path_factory.mktemp('sf') / 's'
    shutil.copytree(HERE, tmp, ignore=shutil.ignore_patterns('tests', '__pycache__', 'output'))
    for s in ['models', 'change_model']:
        r = subprocess.run([sys.executable, f'{s}.py'], cwd=tmp, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-2000:]
    return tmp / 'output'


def test_payroll_and_wins_regression(out):
    r = json.load(open(out / 'repro.json'))
    p = r['regression']['pooled']
    assert r['regression_n_main'] == 570 and p['n'] == 570            # 2006 to 2025 without 2020
    assert (round(p['beta'], 2), round(p['lo'], 2), round(p['hi'], 2)) == (10.09, 6.47, 13.71)
    assert round(p['dbl'], 2) == 7.00                                  # wins from doubling relative payroll
    assert round(r['regression']['two_way_fe']['beta'], 2) == 9.65
    assert r['regression']['two_way_incl_2020']['n'] == 600


def test_payroll_groups(out):
    g = json.load(open(out / 'repro.json'))['groups']
    assert (g['top']['wins'], g['middle']['wins'], g['bottom']['wins']) == (85.6, 80.9, 76.5)


def test_title_team_retention(out):
    b = json.load(open(out / 'repro.json'))['baseline_roster_mean']
    assert b == {'MLB': 45.2, 'NBA': 16.9, 'NFL': 61.4, 'NHL': 29.4}


def test_points_file(out):
    pts = pd.read_csv(out / 'payroll_wins_points.csv')
    assert len(pts) == 570 and 2020 not in set(pts.season)


def test_evidence_database_has_19_tables():
    import sqlite3
    con = sqlite3.connect(HERE / 'data' / 'mlb_evidence.sqlite')
    tables = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
    assert len(tables) == 19                                          # the figure on the homepage
    assert con.execute('select count(*) from championship_cohorts').fetchone()[0] == 123
