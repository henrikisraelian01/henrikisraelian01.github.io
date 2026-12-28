"""Tests for the payroll and tax model. Each expected number is the one published on the site and in the memos."""
import json, shutil, subprocess, sys
from pathlib import Path
import pytest

import cbt

HERE = Path(__file__).resolve().parents[1]


def test_three_time_payor_in_every_tier():
    # $70M over: 20 x 50% + 20 x 62% + 20 x 95% + 10 x 110% = $52.4M
    assert round(cbt.tax(314e6, 244e6, 3) / 1e6, 1) == 52.4


def test_rates_match_the_agreement():
    assert cbt.RATES == {1: [0.20, 0.32, 0.625, 0.80], 2: [0.30, 0.42, 0.75, 0.90], 3: [0.50, 0.62, 0.95, 1.10]}
    assert [cbt.THRESHOLDS[y] for y in range(2022, 2027)] == [230e6, 233e6, 237e6, 241e6, 244e6]


@pytest.fixture(scope='module')
def model(tmp_path_factory):
    tmp = tmp_path_factory.mktemp('pay') / 'p'
    shutil.copytree(HERE, tmp, ignore=shutil.ignore_patterns('tests', '__pycache__', 'output'))
    r = subprocess.run([sys.executable, 'model.py'], cwd=tmp, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.load(open(tmp / 'output' / 'payroll_model.json'))


def test_all_thirty_clubs(model):
    c = model['clubs']
    assert len(c) == 30 and len({x['code'] for x in c}) == 30
    for x in c:
        assert abs(x['guaranteed_pct'] + x['arb_pct'] + x['prearb_pct'] - 100) < 0.5, x['club']
        assert x['commit_2028'] >= x['commit_2029'] - 60                       # commitments taper, with slack for back-loading


def test_league_totals(model):
    t = model['totals']
    assert (t['tax_2027_freeze'], t['payors_2027_freeze']) == (501.8, 8)
    assert (t['tax_2027_trend'], t['payors_2027_trend']) == (477.1, 8)
    assert t['over_cap_2028_committed'] == ['Dodgers'] and t['under_floor_2028_committed'] == 25


def test_2027_status_follows_payor_history(model):
    s = {x['code']: x['status_2027'] for x in model['clubs']}
    assert {k for k, v in s.items() if v == 3} == {'LAD', 'NYM', 'NYY', 'PHI', 'TOR', 'SDP', 'BOS'}
    assert {k for k, v in s.items() if v == 2} == {'CHC', 'ATL'}


def test_dodgers_and_braves(model):
    c = {x['code']: x for x in model['clubs']}
    assert (c['LAD']['cbt_2027'], c['LAD']['tax_2027_freeze'], c['LAD']['cap_room_2028_committed']) == (406.0, 153.6, -14.8)
    assert c['ATL']['tax_2027_freeze'] == 3.0


@pytest.mark.parametrize('code,cbt27,tax,cost,cbt28,room28', [
    ('NYM', 384.1, 129.5, 2.10, 248.5, 9.7),
    ('NYY', 336.4, 77.0, 2.10, 217.4, 40.8),
    ('PHI', 322.1, 61.3, 2.10, 188.1, 70.1),
    ('TOR', 290.1, 28.2, 1.95, 225.3, 32.9),
    ('BOS', 260.6, 8.3, 1.50, 133.2, 125.0),
])
def test_five_club_figures_in_the_memos(model, code, cbt27, tax, cost, cbt28, room28):
    d = model['detail'][code]
    f = d['scenarios']['freeze'][0]
    assert round(d['cbt']['2027'], 1) == cbt27 and f['tax'] == tax
    assert round(1 + cbt.RATES[d['status_2027']][min(int(f['over'] // 20), 3)], 2) == cost
    assert round(d['cbt']['2028'], 1) == cbt28
    assert round(model['cap'] - d['cbt']['2028'], 1) == room28


def test_mlb_proposal_scenario(model):
    p = model['detail']['NYM']['scenarios']['mlb_proposal']
    assert p[0]['line'] == 244.0 and p[0]['tax'] == 129.5                    # 2027 keeps the old tax
    assert all(x['line'] == 258.2 and x['tax'] is None for x in p[1:])         # a cap from 2028
