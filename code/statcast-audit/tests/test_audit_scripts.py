"""Tests for the Christian Scott audit. Runs the four scripts in a temporary copy and checks the published figures.

Needs his Savant export at data/savant_data.csv and the Chadwick register in data/chadwick/
(python ../get_data.py downloads the register; see the README for the Savant export).
Savant revises data from time to time. If it backfills the May 1, 2026 spin, these tests will say so.
"""
import json, shutil, subprocess, sys
from pathlib import Path
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not (HERE / 'data' / 'savant_data.csv').exists() or not (HERE / 'data' / 'chadwick').exists(),
                                reason='Savant export or Chadwick register not downloaded')


@pytest.fixture(scope='module')
def out(tmp_path_factory):
    tmp = tmp_path_factory.mktemp('sa') / 's'
    shutil.copytree(HERE, tmp, ignore=shutil.ignore_patterns('tests', '__pycache__', 'output'))
    for s in ['1_dq_checks', '2_reconcile', '3_sql_checks', '4_breakout']:
        r = subprocess.run([sys.executable, f'{s}.py'], cwd=tmp, capture_output=True, text=True)
        assert r.returncode == 0, f'{s}.py failed:\n{r.stderr[-2000:]}'
    return tmp / 'output'


def test_issue_log(out):
    log = pd.read_csv(out / 'issue_log.csv')
    assert len(log) == 16 and list(log.id) == [f'DQ-{i:02d}' for i in range(1, 17)]
    assert set(log.status) <= {'Passed', 'Resolved', 'Routed', 'Reviewed'}


def test_validation_findings(out):
    r = json.load(open(out / 'dq_results.json'))
    assert r['rows'] == 2753 and len(r['untracked']) == 2 and len(r['empty_cols']) == 8
    assert [(g['game_date'], g['n'], g['of']) for g in r['spin_gap']][0] == ('2026-05-01', 74, 74)
    assert sorted(float(b['release_spin_rate']) for b in r['bad_spin']) == [66.0, 70.0, 351.0]
    assert len(r['tag_flags']) == 3


def test_innings_match_official(out):
    rc = json.load(open(out / 'dq_results.json'))['recon']
    assert (rc['2026']['IP'], rc['2026']['GS'], rc['2026']['K'], rc['2026']['BB']) == ('110.0', 23, 134, 47)
    assert (rc['2024']['IP'], rc['2024']['GS'], rc['2024']['K']) == ('47.1', 9, 39)
    assert rc['2026']['naive_IP'] == '108.2'


def test_reconciled_file_keeps_originals(out):
    c = pd.read_csv(out / 'scott_statcast_reconciled.csv', low_memory=False)
    changed = c[c.pitch_type.fillna('') != c.pitch_type_original.fillna('')]
    assert len(c) == 2753 and len(changed) == 4                        # four retags, each with its original tag kept
    assert c.dq_note.notna().sum() >= 4


def test_published_figures(out):
    c = pd.read_csv(out / 'scott_statcast_reconciled.csv', low_memory=False)
    b = c[(c.game_year == 2026) & c.dq_bbe & ~c.dq_bunt]
    assert round(b.launch_speed.mean(), 1) == 86.8                     # DQ-17: Savant leaves bunts out of average exit velocity
    k = json.load(open(out / 'breakout.json'))['2026']['all']
    assert (k['pa'], k['k'], k['bbe']) == (474, 134, 284)
