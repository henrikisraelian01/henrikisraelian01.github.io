"""Each check on a small table where the right answer is known in advance."""
import numpy as np
import pandas as pd
import pytest

import audit_lib as A
import config as C
from helpers import pitches, arsenal, season


def prep(df):
    return A.prepare(df)


# ---------- helpers
def test_ip_text_and_back():
    assert A.ip_text(330) == '110.0' and A.ip_text(142) == '47.1' and A.ip_text(2) == '0.2'
    assert A.outs_from_ip('47.1') == 142 and A.outs_from_ip(110.0) == 330


def test_prepare_keeps_regular_season_and_builds_movement():
    df = pitches(5)
    df.loc[0, 'game_type'] = 'S'                       # a spring training row
    d = prep(df)
    assert len(d) == 4
    assert np.allclose(d.hb, d.api_break_x_arm * 12) and np.allclose(d.ivb, d.pfx_z * 12)


def test_prepare_builds_hb_from_pfx_x_when_arm_field_missing():
    r, l = pitches(3, throws='R', hb=8), pitches(3, throws='L', hb=8, pitcher=2, game_pk=101)
    d = prep(pd.concat([r, l]).drop(columns='api_break_x_arm'))
    assert (d.hb > 0).all()                            # arm side is positive for both hands


# ---------- validate
def test_duplicates_flag_every_copy():
    d = prep(pitches(10))
    d = pd.concat([d, d.iloc[[3]]], ignore_index=True)
    r = A.check_duplicates(d)
    assert r['rows'] == 2 and d.dq_duplicate.sum() == 2 and r['status'] == 'Routed'


def test_untracked_rows_are_kept_and_flagged():
    df = pitches(10)
    df.loc[[2, 5], 'release_speed'] = np.nan
    df.loc[[2, 5], 'description'] = 'automatic_ball'
    d = prep(df)
    r = A.check_missing_tracking(d)
    assert r['rows'] == 2 and len(d) == 10 and d.dq_untracked.sum() == 2


def test_full_game_spin_outage_is_found_and_tied_to_the_park():
    ok = pitches(30, game_pk=1, home='NYM')
    out = pitches(30, game_pk=2, home='LAA', pitcher=2, date='2026-05-02')
    out['release_spin_rate'] = np.nan
    one = pitches(30, game_pk=3, home='NYM', pitcher=3, date='2026-05-03')
    one.loc[0, 'release_spin_rate'] = np.nan
    d = prep(pd.concat([ok, out, one], ignore_index=True))
    r = A.check_spin_coverage(d)
    g = r['tables']['games'].set_index('game_pk')
    assert bool(g.loc[2, 'outage']) and not bool(g.loc[3, 'outage'])
    v = r['tables']['venues'].set_index('venue')
    assert v.loc['LAA', 'outage_games'] == 1 and v.loc['NYM', 'outage_games'] == 0
    assert r['rows'] == 31


def test_implausible_spin_is_blanked_and_original_kept_but_knuckleballs_pass():
    df = pitches(10)
    df.loc[1, 'release_spin_rate'] = 66
    kn = pitches(5, pitcher=2, game_pk=101, pitch_type='KN', speed=76, spin=300)
    d = prep(pd.concat([df, kn], ignore_index=True))
    r = A.check_implausible_spin(d)
    assert r['rows'] == 1
    row = d[d.dq_spin_implausible].iloc[0]
    assert np.isnan(row.release_spin_rate) and row.release_spin_rate_raw == 66
    assert d[d.pitch_type == 'KN'].release_spin_rate.notna().all()


def test_ranges_catch_impossible_speed():
    df = pitches(10)
    df.loc[4, 'release_speed'] = 140
    d = prep(df)
    r = A.check_ranges(d)
    assert r['rows'] == 1 and d.dq_out_of_range.sum() == 1


def test_field_agreement_uses_the_pitcher_hand():
    r_hand, l_hand = pitches(10, throws='R'), pitches(10, throws='L', pitcher=2, game_pk=101)
    d = prep(pd.concat([r_hand, l_hand], ignore_index=True))
    assert A.check_field_agreement(d)['rows'] == 0
    d.loc[0, 'pfx_x'] = -d.loc[0, 'pfx_x']           # break the sign rule on one pitch
    assert A.check_field_agreement(d)['rows'] == 1


def test_sequence_gap_is_found():
    df = pitches(3)
    pa = pd.concat([df.iloc[[0]]] * 3, ignore_index=True)
    pa['pitch_number'] = [1, 2, 4]                     # pitch 3 is missing
    d = prep(pd.concat([pa, df.iloc[1:]], ignore_index=True))
    r = A.check_sequence(d)
    assert r['rows'] == 1 and d.dq_sequence.sum() == 3


def test_tag_check_flags_a_slider_tagged_as_a_fastball_and_nothing_else():
    df = season(games=2)
    i = df.index[df.pitch_type == 'SL'][0]
    df.loc[i, 'pitch_type'] = 'FF'                     # tracking says slider, tag says four-seam
    d = prep(df)
    r = A.check_pitch_tags(d)
    assert r['rows'] == 1
    assert d.loc[i, 'dq_tag_review'] and d.loc[i, 'dq_tag_looks_like'] == 'SL'


def test_tag_check_skips_small_pitcher_seasons():
    df = arsenal(n_ff=30, n_sl=20)                     # 50 pitches, under the 100-pitch minimum
    df.loc[df.index[df.pitch_type == 'SL'][0], 'pitch_type'] = 'FF'
    d = prep(df)
    r = A.check_pitch_tags(d)
    assert r['rows'] == 0 and r['tables']['checked'].pitcher_seasons_skipped[0] == 1


def test_rare_tags_are_listed():
    df = season(games=2)
    df.loc[df.index[:2], 'pitch_type'] = 'FC'
    d = prep(df)
    rare = A.check_pitch_tags(d)['tables']['rare']
    assert ((rare.pitch_type == 'FC') & (rare.n == 2)).any()


# ---------- outing shifts
def _shift_case(home_shift='NYM', move_others=False, park_wide=False):
    """One pitcher with a normal season and one outing where his fastball runs 3 inches more."""
    base = season(pitcher=1, games=6)
    odd = arsenal(1, game_pk=999, home=home_shift, date='2026-06-01')
    odd.loc[odd.pitch_type == 'FF', 'api_break_x_arm'] += 3 / 12
    if move_others:
        odd.loc[odd.pitch_type == 'SL', 'api_break_x_arm'] += 3 / 12
    parts = [base, odd]
    if park_wide:                                     # three more pitchers in the same game, all shifted the same way
        for k in range(2, 5):
            s = season(pitcher=k, games=6, first_game=200 + 10 * k)
            o = arsenal(k, game_pk=999, home=home_shift, date='2026-06-01', start_ab=1000 * k)
            o.loc[o.pitch_type == 'FF', 'api_break_x_arm'] += 3 / 12
            parts += [s, o]
    d = prep(pd.concat(parts, ignore_index=True))
    spin = A.check_spin_coverage(d)
    r = A.check_outing_shifts(d, spin)
    o = r['tables']['outings']
    return o[(o.pitcher == 1) & (o.game_pk == 999)].iloc[0], r


def test_shift_with_only_the_fastball_moving_needs_video():
    row, _ = _shift_case()
    assert row.flag and row.note.startswith('Needs video')


def test_shift_at_coors_is_legitimate():
    row, _ = _shift_case(home_shift='COL')
    assert row.note.startswith('Legitimate')


def test_shift_with_every_pitch_moving_is_calibration():
    row, _ = _shift_case(move_others=True)
    assert row.note.startswith('Likely tracking calibration')


def test_park_wide_shift_is_caught_across_pitchers():
    row, r = _shift_case(park_wide=True)
    assert row.park_wide_shift and row.note.startswith('Likely park calibration')
    assert 999 in set(r['tables']['park_wide_games'].game_pk)


# ---------- innings
def _game_with_caught_stealing():
    """Inning 1: strikeout, a runner caught stealing during the next PA then a single, a flyout to end it.
    Inning 2: a walk, then the pitcher leaves. That's 3 outs (1.0 IP), but the results alone show 2."""
    rows = [  # at_bat_number, pitch_number, inning, outs_when_up, events
        (1, 1, 1, 0, 'strikeout'),
        (2, 1, 1, 1, None), (2, 2, 1, 2, 'single'),      # the out on the bases happens between these two pitches
        (3, 1, 1, 2, 'field_out'),
        (10, 1, 2, 0, 'walk')]
    df = pitches(len(rows))
    for i, (ab, pn, inn, o, ev) in enumerate(rows):
        df.loc[i, ['at_bat_number', 'pitch_number', 'inning', 'outs_when_up', 'events']] = [ab, pn, inn, o, ev]
    return df


def test_innings_count_outs_made_on_the_bases():
    d = prep(_game_with_caught_stealing())
    t = A.innings_from_game_state(d)['tables']['totals'].iloc[0]
    assert t.outs == 3 and t.ip == '1.0' and t.ip_naive == '0.2' and t.outs_missed_by_events == 1
    assert t.k == 1 and t.bb == 1 and t.gs == 1


def test_reliever_entering_in_the_first_is_not_a_starter():
    starter = pitches(3, pitcher=1, inning=1)
    reliever = pitches(3, pitcher=2, inning=1, start_ab=4)
    t = A.innings_from_game_state(prep(pd.concat([starter, reliever], ignore_index=True)))['tables']['totals'].set_index('pitcher')
    assert t.loc[1, 'gs'] == 1 and t.loc[2, 'gs'] == 0


def test_official_reconciliation_flags_a_mismatch():
    d = prep(_game_with_caught_stealing())
    tot = A.innings_from_game_state(d)['tables']['totals']
    good = pd.DataFrame(dict(pitcher=[1], game_year=[2026], IP=['1.0'], GS=[1], SO=[1], BB=[1]))
    bad = good.assign(IP=['0.2'])
    assert A.reconcile_official(tot, good)['rows'] == 0
    assert A.reconcile_official(tot, bad)['rows'] == 1


# ---------- IDs
def test_ids_match_and_namesakes_are_flagged():
    d = prep(pitches(3, pitcher=681035))
    d['batter'] = [1, 2, 3]
    reg = pd.DataFrame(dict(key_mlbam=['681035', '1', '2', '3', '999'], name_first=['Christian', 'A', 'B', 'C', 'Christian'],
                            name_last=['Scott', 'X', 'Y', 'Z', 'Scott'], birth_year=['1999'] * 5))
    r = A.check_ids(d, reg)
    m = r['tables']['matches'].set_index('role')
    assert m.loc['pitcher', 'matched'] == 1 and m.loc['batter', 'matched'] == 3
    assert list(r['tables']['namesake_pitchers'].pitcher) == [681035]


# ---------- whole run
def test_run_never_drops_a_pitch_and_reports_add_up():
    df = season(games=3)
    df.loc[0, 'release_speed'] = np.nan
    d, res = A.run(df)
    assert len(d) == len(df)
    pr = A.pitcher_report(d, res)
    assert pr.rows.sum() == len(df) and pr.untracked.sum() == 1
    log = A.issue_log(res)
    assert list(log.id[:3]) == ['LQ-01', 'LQ-02', 'LQ-03'] and set(log.status) <= {'Passed', 'Resolved', 'Routed', 'Reviewed'}
