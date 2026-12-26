"""The league pipeline must give the same answers as the hand-built Christian Scott audit.

Runs only when his Savant export is present (statcast-audit/data/savant_data.csv or SCOTT_SAVANT).
"""
import os
from pathlib import Path
import glob
import pandas as pd
import pytest

import audit_lib as A

ROOT = Path(__file__).resolve().parents[2]
RAW = Path(os.environ.get('SCOTT_SAVANT', ROOT / 'statcast-audit' / 'data' / 'savant_data.csv'))
REG = Path(os.environ.get('CHADWICK_DIR', ROOT / 'statcast-audit' / 'data' / 'chadwick'))
pytestmark = pytest.mark.skipif(not RAW.exists(), reason='Scott Savant export not downloaded')


@pytest.fixture(scope='module')
def audit():
    reg = None
    files = sorted(glob.glob(str(REG / 'people-*.csv')))
    if files:
        reg = pd.concat([pd.read_csv(f, dtype=str, usecols=['key_mlbam', 'name_first', 'name_last', 'birth_year']) for f in files])
    return A.run(A.load(str(RAW)), register=reg)


def test_tracking_and_spin(audit):
    d, res = audit
    assert len(d) == 2753 and res['untracked']['rows'] == 2
    assert res['spin']['rows'] == 75                                 # 74 on May 1, 2026 plus one on May 30
    o = res['spin']['tables']['outings']
    assert o[o.outage].game_date.dt.strftime('%Y-%m-%d').tolist() == ['2026-05-01']
    assert sorted(res['bad_spin']['tables']['pitches'].release_spin_rate.astype(int)) == [66, 70, 351]
    assert len(res['schema']['tables']['empty']) == 8


def test_pitch_tags(audit):
    d, res = audit
    f = res['tags']['tables']['flags']
    assert sorted(zip(f.pitch_type, f.dq_tag_looks_like)) == [('FF', 'SI'), ('SI', 'FF'), ('ST', 'CU')]
    rare = res['tags']['tables']['rare']
    assert sorted(zip(rare.game_year, rare.pitch_type, rare.n)) == [(2024, 'FC', 2), (2026, 'SL', 1)]


def test_outing_verdicts_match_the_review(audit):
    d, res = audit
    o = res['shifts']['tables']['outings']
    v = dict(zip(o[o.flag].game_date.dt.strftime('%Y-%m-%d'), o[o.flag].note.str.split('.').str[0]))
    assert v == {'2024-07-08': 'Needs video', '2026-05-01': 'Likely capture issue', '2026-05-07': 'Legitimate'}


def test_innings_match_the_official_lines(audit):
    d, res = audit
    t = res['innings']['tables']['totals'].set_index('game_year')
    assert (t.loc[2026, 'ip'], t.loc[2026, 'gs'], t.loc[2026, 'k'], t.loc[2026, 'bb']) == ('110.0', 23, 134, 47)
    assert (t.loc[2024, 'ip'], t.loc[2024, 'gs'], t.loc[2024, 'k']) == ('47.1', 9, 39)
    assert t.loc[2026, 'ip_naive'] == '108.2'


@pytest.mark.skipif(not REG.exists(), reason='Chadwick register not downloaded')
def test_ids(audit):
    d, res = audit
    m = res['ids']['tables']['matches'].set_index('role')
    assert (m.matched == m.ids).all()
    assert res['ids']['tables']['namesake_pitchers'].register_entries_with_name.tolist() == [2]
