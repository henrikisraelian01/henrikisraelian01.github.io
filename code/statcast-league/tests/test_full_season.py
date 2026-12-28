"""The full-season run: the Retrosheet cross-check on small cases with known answers, then the published 2026 figures.

The 2026 figures are read from output/2026_full, which ships with the code. When the Statcast copy is present
(python fetch_snapshot.py), the last test reruns the whole season and checks it reproduces them.
"""
import json, os, shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import audit_lib as A
import retro_xcheck as X
import snapshot as S

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / 'output' / '2026_full'
SNAP = HERE / 'data' / 'snapshot'
REG = HERE.parent / 'statcast-audit' / 'data' / 'chadwick'


# ---------- small cases
def test_pitch_codes_count_thrown_pitches_and_clock_calls_apart():
    ev = pd.DataFrame(dict(GAME_ID='X', EVENT_ID=[1, 2, 3], INN_CT=1, BAT_HOME_ID=0, BAT_ID=['a', 'b', 'c'], PIT_ID='p', RESP_PIT_ID='p',
                           EVENT_CD=[3, 14, 8], PITCH_SEQ_TX=['CFBS', 'VBB*B>B', '.1'], BAT_EVENT_FL=['T', 'T', 'F'], PA_TRUNC_FL=['F', 'F', 'T'],
                           REMOVED_FOR_PH_BAT_ID=np.nan))
    pa = X.plate_appearances(ev)
    assert pa.pitches.tolist() == [4, 4, 0]          # markers like *, > and . are not pitches. A pickoff throw is not a pitch
    assert pa.auto_balls.tolist() == [0, 1, 0] and pa.truncated.tolist() == [False, False, True]


def test_alignment_pairs_matching_batters_and_marks_a_changed_one():
    sc = pd.DataFrame(dict(bat_retro=['a', 'b', 'c', 'd']))
    rs = pd.DataFrame(dict(BAT_ID=['a', 'b', 'x', 'd', 'e']))      # c was replaced mid plate appearance, e has no Statcast row
    out = X.align_game(sc, rs)
    assert [(i, j, same) for i, j, same in out] == [(0, 0, True), (1, 1, True), (2, 2, False), (3, 3, True)]


def test_game_ids_use_home_club_date_and_doubleheader_number():
    sg = pd.DataFrame(dict(game_pk=[1, 2, 3], official_date=['2026-05-01', '2026-05-02', '2026-05-02'], game_number=[1, 1, 2],
                           double_header=['N', 'Y', 'Y'], home_retro='NYN', away_retro='ATL', home_score=[3, 1, 2], away_score=[2, 0, 5]))
    rg = pd.DataFrame(dict(GAME_ID=['NYN202605010', 'NYN202605021', 'NYN202605022'], AWAY_TEAM_ID='ATL', HOME_TEAM_ID='NYN', PARK_ID='NYC20',
                           AWAY_SCORE_CT=[2, 0, 5], HOME_SCORE_CT=[3, 1, 2]))
    m = X.match_games(sg, rg)
    assert m.GAME_ID.tolist() == ['NYN202605010', 'NYN202605021', 'NYN202605022'] and m.score_agrees.all()


def _half(game, inning, half, pitcher, outs_list, events, start_ab):
    rows = []
    for k, (o, e) in enumerate(zip(outs_list, events)):
        rows.append(dict(game_pk=game, game_date='2026-05-01', game_year=2026, game_type='R', home_team='NYM', away_team='ATL', pitcher=pitcher,
                         player_name=str(pitcher), p_throws='R', batter=900 + start_ab + k, pitch_type='FF', at_bat_number=start_ab + k, pitch_number=1,
                         balls=0, strikes=0, inning=inning, inning_topbot=half, outs_when_up=o, events=e, description='hit_into_play',
                         release_speed=95.0, release_spin_rate=2300.0, pfx_x=-0.6, pfx_z=1.3, plate_x=0.0, plate_z=2.5, home_score=0, away_score=1))
    return rows


def test_whole_game_outs_follow_the_next_plate_appearance_in_the_game():
    # top 1: pitcher 1 gets two outs, pitcher 2 enters, a runner is picked off before his first pitch (outs go 1 -> 2 between
    # plate appearances) and he gets the third out. Bottom 1: pitcher 3 retires the side. The game ends there.
    rows = (_half(5, 1, 'Top', 1, [0, 0], ['field_out', 'single'], 1) + _half(5, 1, 'Top', 2, [2], ['strikeout'], 3) +
            _half(5, 1, 'Bot', 3, [0, 1, 2], ['field_out', 'field_out', 'field_out'], 4))
    rows[1]['outs_when_up'] = 1
    d = A.prepare(pd.DataFrame(rows))
    t = A.innings_from_game_state(d)['tables']['totals'].set_index('pitcher').outs
    assert t.to_dict() == {1: 2, 2: 1, 3: 3}


def test_coverage_table_names_every_check():
    cov = S.coverage_table()
    assert len(cov) == 13 and set(cov.coverage) == {'Full', 'Part', 'Not run'}
    assert cov.set_index('check').loc['Field agreement', 'coverage'] == 'Not run'


# ---------- the published 2026 run
@pytest.fixture(scope='module')
def summary():
    return json.load(open(OUT / 'summary.json'))


def test_season_size(summary):
    assert (summary['rows'], summary['pitchers'], summary['games']) == (714114, 868, 2429)
    assert summary['source']['columns'] == 40 and summary['source']['rows_without_schedule'] == 0


def test_issue_log(summary):
    c = summary['checks']
    assert c['Duplicate pitches']['rows'] == 0 and c['Implausible spin']['rows'] == 260
    assert c['Spin coverage']['found'].startswith('1143 tracked pitches have no spin. 14 outings and 2 games')
    assert c['Pitch tags vs movement']['rows'] == 4082 and c['Outing-level shifts']['rows'] == 2914
    log = pd.read_csv(OUT / 'issue_log.csv')
    assert log.id.tolist() == [f'LQ-{i:02d}' for i in range(1, 14)] and log.coverage.notna().all()


def test_every_game_and_score_matches_retrosheet(summary):
    x = summary['crosscheck']
    assert x['games_statcast'] == x['games_retrosheet'] == x['games_matched'] == x['final_scores_agree'] == 2429


def test_every_plate_appearance_lines_up(summary):
    x = summary['crosscheck']
    assert x['pa_statcast'] == x['pa_aligned'] == x['pitcher_agrees'] == 183786 and x['pa_statcast_only'] == 0
    assert (x['batter_agrees'], x['batter_changed_mid_pa']) == (183764, 22)
    assert (x['pitches_agree'], x['result_agrees'], x['result_no_row'], x['result_scoring_differs']) == (183754, 183415, 301, 70)


def test_what_retrosheet_has_that_statcast_does_not(summary):
    x = summary['crosscheck']
    assert x['pa_retrosheet_only'] == 547 == x['retro_only_no_pitch_ibb'] + x['retro_only_no_pitch_other'] + x['tracking_gap_pa']
    assert (x['retro_only_no_pitch_ibb'], x['tracking_gap_pa'], x['tracking_gap_pitches'], x['tracking_gap_games']) == (418, 90, 349, 15)


def test_sequence_gaps_are_explained(summary):
    assert summary['sequence_gaps'] == {'Automatic ball or strike': 330, 'Pitch missing from the copy': 20}


def test_season_totals_against_retrosheet(summary):
    t = summary['totals']
    assert (t['pitcher_seasons'], t['match_as_is'], t['match_after_adding_missing_rows']) == (868, 524, 847)
    assert (t['k_match'], t['bb_match'], t['outs_match'], t['gs_match']) == (868, 868, 847, 867)
    c = pd.read_csv(OUT / 'official_comparison.csv')
    notes = c[~c.all_match_after].note.value_counts().to_dict()
    assert notes == {'Pitched in a stretch the Statcast file is missing': 15, 'Needs review': 6}


def test_every_batter_change_is_in_retrosheets_substitutions():
    b = pd.read_csv(OUT / 'xcheck_batter_changes.csv')
    assert len(b) == 22 and b.batter_note.str.startswith('Batter changed').all()


def test_shipped_retrosheet_tables():
    pa = pd.read_csv(HERE / 'data' / 'retrosheet_2026_pa.csv.gz')
    gm = pd.read_csv(HERE / 'data' / 'retrosheet_2026_games.csv')
    assert len(gm) == 2429 and len(pa) == 184333 and pa.GAME_ID.nunique() == 2429


def test_full_season_rerun_reproduces_the_published_run(tmp_path, summary):
    if not (SNAP / 'statcast_2026.csv.gz').exists() or not list(REG.glob('people-*.csv')):
        pytest.skip('needs the Statcast copy (python fetch_snapshot.py) and the Chadwick register (python ../get_data.py)')
    import run_full_season
    _, _, _, s = run_full_season.main(['--out', str(tmp_path)])
    for k in ['rows', 'pitchers', 'games', 'checks', 'crosscheck', 'sequence_gaps', 'totals']:
        assert s[k] == summary[k], k
