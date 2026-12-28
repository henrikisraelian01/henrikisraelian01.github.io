"""Tests for the reliever model and the Mets target list. Each expected number is the one published in the memo."""
import json, os, shutil, subprocess, sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import features as Fe
import reliever_model as M

HERE = Path(__file__).resolve().parents[1]
SNAP = Path(os.environ.get('STATCAST_SNAPSHOT', HERE.parent / 'statcast-league' / 'data' / 'snapshot'))


@pytest.fixture(scope='module')
def rerun(tmp_path_factory):
    """Copy the project and the three folders it reads, then run both scripts from scratch."""
    root = tmp_path_factory.mktemp('bt')
    shutil.copytree(HERE, root / 'bullpen-targets', ignore=shutil.ignore_patterns('output', '__pycache__', 'tests'))
    for d in ['arbitration', 'payroll']:
        shutil.copytree(HERE.parent / d, root / d, ignore=shutil.ignore_patterns('tests', '__pycache__', 'retrosheet'))
    for s in ['reliever_model.py', 'targets.py']:
        r = subprocess.run([sys.executable, s], cwd=root / 'bullpen-targets', capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-2000:]
    out = root / 'bullpen-targets' / 'output'
    return json.load(open(out / 'model_test.json')), pd.read_csv(out / 'targets_2027.csv'), json.load(open(out / 'targets_summary.json'))


def test_feature_files_cover_three_seasons():
    for y, n in [(2024, 855), (2025, 873), (2026, 868)]:
        f = pd.read_csv(HERE / 'data' / f'features_{y}.csv')
        assert len(f) == n and f.pitcher.is_unique and f.retro_id.notna().all() and f.P_OUT.notna().all()
        assert f.k_pct.between(0, 1).all() and f.whiff_pct.between(0, 1).all()


def test_strikeouts_match_retrosheet():
    # strikeouts counted from Statcast plate appearances against Retrosheet's season lines. The copy can only
    # come up short (a strikeout on an automatic strike has no row), never over
    f = pd.read_csv(HERE / 'data' / 'features_2026.csv')
    big = f[f.pa >= 100]
    diff = (big.k_pct * big.pa - big.P_SO).round().astype(int)
    assert len(big) == 517 and (diff == 0).sum() == 477 and diff.max() == 0 and diff.min() == -4


def test_samples_and_rules(rerun):
    mt, _, _ = rerun
    assert (mt['train']['pitchers'], mt['test']['pitchers']) == (178, 189)
    assert mt['rules'] == dict(min_pa=100, min_pa_next=80, relief_share=0.7, relief_share_next=0.5)


def test_skills_beat_era_out_of_sample(rerun):
    mt, _, _ = rerun
    r = {x['model']: x for x in mt['results']}
    assert r['Skills']['woba_rmse'] == 0.0426 and r['League average']['woba_rmse'] == 0.0436
    assert (r['Skills']['woba_r'], r['ERA']['woba_r'], r['K-BB%']['woba_r']) == (0.261, 0.083, 0.253)
    assert (r['Skills']['era_r'], r['ERA']['era_r']) == (0.183, 0.068)
    assert r['Skills']['woba_rmse'] == min(x['woba_rmse'] for x in mt['results'])


def test_buy_low_groups(rerun):
    mt, _, _ = rerun
    g = {x['group']: x for x in mt['buy_low_test']}
    a, b = g['Top-quarter skills, ERA 4.00 or higher'], g['Bottom-half skills, ERA under 3.00']
    assert (a['pitchers'], a['era_2025'], a['era_2026']) == (7, 4.68, 2.8)
    assert (b['pitchers'], b['era_2025'], b['era_2026']) == (14, 2.4, 3.7)


def test_runs_conversion(rerun):
    mt, _, _ = rerun
    assert mt['runs_per_pa_per_woba'] == 0.6409 and mt['residual_sd'] == 0.0426


def test_mets_cost_and_pricing(rerun):
    _, _, s = rerun
    assert s['cost_per_dollar'] == 2.1 and s['candidates'] == 61
    assert s['pricing_rank_corr'] == {'P_SV': 0.702, 'era': -0.017, 'k_pct': 0.47, 'proj_woba': 0.177}


def test_memo_figures(rerun):
    _, t, _ = rerun
    v = t.set_index('player')
    sl = v.loc['Justin Slaten']
    assert (round(sl.proj_woba, 3), round(sl.runs_saved, 1), round(sl.salary_2027, 2), round(sl.mets_cost, 2)) == (0.305, 2.6, 1.15, 2.42)
    assert round(sl.p_better_than_average, 2) == 0.65 and round(sl.era, 2) == 4.60 and round(sl.babip, 3) == 0.361
    la = v.loc['Jacob Latz']
    assert (round(la.runs_saved, 1), round(la.salary_2027, 2), round(la.p_better_than_average, 2)) == (4.3, 2.91, 0.73)
    assert 'Mets' not in set(t.team)
    assert t.iloc[0].player == 'Jhoan Duran'


def test_pool_is_players_still_on_one_year_terms(rerun):
    _, t, _ = rerun
    assert set(t.status) <= {'tendered', 'settled'}
    assert 'Mason Miller' not in set(t.player)          # six-year extension with the Padres, Dec. 1, 2026
    assert 'Cole Sulser' not in set(t.player)           # non-tendered by the Rays


def test_pitch_mix_behind_the_development_plan():
    m = pd.read_csv(HERE / 'data' / 'pitch_mix_2026.csv')
    s = m[m.pitcher == 686580].set_index('pitch_type')
    assert round(s.loc['FC', 'usage'], 3) == 0.415 and round(s.loc['ST', 'whiff_pct'], 3) == 0.415
    assert s.loc['FC', 'run_value_per_100'] > 0 > s.loc['SI', 'run_value_per_100']
    assert np.isclose(m.groupby('pitcher').usage.sum(), 1).all()


def test_rebuild_features_from_the_snapshot(tmp_path):
    if not (SNAP / 'statcast_2026.csv.gz').exists():
        pytest.skip('Statcast copy not downloaded (python ../statcast-league/fetch_snapshot.py --all-seasons)')
    reg = Fe.register()
    got = Fe.season_table(SNAP / 'statcast_2026.csv.gz', 2026, reg)
    want = pd.read_csv(HERE / 'data' / 'features_2026.csv')
    got.to_csv(tmp_path / 'f.csv', index=False)
    pd.testing.assert_frame_equal(pd.read_csv(tmp_path / 'f.csv'), want, check_dtype=False)
