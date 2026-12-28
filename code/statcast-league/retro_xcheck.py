"""Cross-check a season of Statcast against Retrosheet, an independent record of every play.

Statcast comes from MLB's tracking systems. Retrosheet is built by volunteers from scorers' records and
video, so the two share no pipeline. When they agree on a plate appearance, both are very likely right.
When they disagree, one of them needs a look.

The cross-check works at three levels.

1. Games. Each Statcast game_pk is matched to a Retrosheet game ID through MLB's schedule (home club,
   date and game number). The schedule's final score is compared with Retrosheet's.
2. Plate appearances. Inside each game, the two lists of plate appearances are lined up by batter, in
   order. For each pair the pitcher, the result and the number of pitches are compared. Automatic balls
   and strikes under the pitch clock are counted from Retrosheet's pitch codes (V and A), which is how
   rows that never reached the Statcast file are told apart from real gaps.
3. Pitcher seasons. Strikeouts, walks, outs and starts are compared with Retrosheet's season lines
   through check LQ-12 in audit_lib.

Retrosheet tables are built with the Chadwick tools (build_retrosheet_tables) or read from the small
files shipped in data/.
"""
import difflib
import os
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

PITCH_CODES = set('BCFHIKLMOPQRSTUXY')     # every code for a pitch actually thrown
AUTO_BALL, AUTO_STRIKE = 'V', 'A'          # pitch clock calls with no pitch

# Statcast plate appearance result -> Retrosheet event codes that describe the same play
EVENT_MATCH = {
    'single': {20}, 'double': {21}, 'triple': {22}, 'home_run': {23},
    'walk': {14}, 'intent_walk': {15}, 'hit_by_pitch': {16}, 'catcher_interf': {17},
    'strikeout': {3}, 'strikeout_double_play': {3},
    'field_error': {18}, 'fielders_choice': {19}, 'fielders_choice_out': {19, 2},
    'field_out': {2}, 'force_out': {2, 19}, 'grounded_into_double_play': {2}, 'double_play': {2}, 'triple_play': {2},
    'sac_fly': {2}, 'sac_bunt': {2, 19, 18}, 'sac_fly_double_play': {2}, 'sac_bunt_double_play': {2},
    'caught_stealing_2b': {6}, 'caught_stealing_3b': {6}, 'caught_stealing_home': {6},
    'pickoff_1b': {8}, 'pickoff_2b': {8}, 'pickoff_3b': {8},
    'pickoff_caught_stealing_2b': {6, 8}, 'pickoff_caught_stealing_3b': {6, 8}, 'pickoff_caught_stealing_home': {6, 8},
    'other_out': {2, 6, 8}, 'stolen_base_2b': {4}, 'wild_pitch': {9}, 'passed_ball': {10}, 'balk': {11},
    # a plate appearance cut short when a runner made the last out, or the game ended on a runner play
    'truncated_pa': {4, 6, 8, 9, 10, 11, 12},
}
EVENT_NAMES = {2: 'out', 3: 'strikeout', 4: 'stolen base', 6: 'caught stealing', 8: 'pickoff', 9: 'wild pitch', 10: 'passed ball',
               11: 'balk', 12: 'other advance', 14: 'walk', 15: 'intentional walk', 16: 'hit by pitch', 17: 'interference',
               18: 'error', 19: "fielder's choice", 20: 'single', 21: 'double', 22: 'triple', 23: 'home run'}


# ------------------------------------------------------------------ Retrosheet tables
def build_retrosheet_tables(season_dir, season, chadwick_bin):
    """Run cwevent and cwgame on a season's regular-season event files. Returns (plate_appearances, games)."""
    files = sorted(f for f in os.listdir(season_dir) if len(f) == 11 and f[:4] == str(season) and f[-4:] in ('.EVA', '.EVN'))
    def run(tool, args):
        r = subprocess.run([str(Path(chadwick_bin) / tool), '-y', str(season), '-n'] + args + files,
                           cwd=season_dir, capture_output=True, text=True, check=True)
        from io import StringIO
        return pd.read_csv(StringIO(r.stdout), low_memory=False)
    ev = run('cwevent', ['-f', '0,2,3,4,7,10,14,16,34,35,40,86,96', '-x', '11,12'])
    gm = run('cwgame', ['-f', '0,1,2,7,8,9,33,34,35'])
    return plate_appearances(ev), gm, outs_before_first_pitch(ev)


def outs_before_first_pitch(ev):
    """Outs a pitcher made on the bases before he threw his first pitch of the game, usually a pickoff.

    Retrosheet credits that out to him. A Statcast file has no row for him until his first pitch, so a count
    built from Statcast gives the out to the pitcher before him. One row per such out.
    """
    e = ev.sort_values(['GAME_ID', 'EVENT_ID']).copy()
    s = e.PITCH_SEQ_TX.fillna('').astype(str)
    e['threw'] = s.map(lambda x: any(ch in PITCH_CODES for ch in x.split('.')[-1]))
    e['prev_pit'] = e.groupby(['GAME_ID', 'BAT_HOME_ID']).PIT_ID.shift(1)
    first = ~e.duplicated(['GAME_ID', 'PIT_ID'])
    seen = e.groupby(['GAME_ID', 'PIT_ID']).threw.cumsum() - e.threw.astype(int)
    pre = e[(seen == 0) & ~e.threw & (e.EVENT_OUTS_CT > 0) & e.EVENT_CD.isin([6, 8]) & (e.PIT_ID != e.prev_pit)]
    pre = pre[first[pre.index] | (pre.groupby(['GAME_ID', 'PIT_ID']).cumcount() == 0)]
    return pre[['GAME_ID', 'EVENT_ID', 'PIT_ID', 'prev_pit', 'EVENT_CD', 'EVENT_OUTS_CT']].reset_index(drop=True)


def plate_appearances(ev):
    """Keep the events that end a plate appearance, including ones cut short when the inning ended."""
    seg = ev[(ev.BAT_EVENT_FL == 'T') | (ev.PA_TRUNC_FL == 'T')].copy()
    s = seg.PITCH_SEQ_TX.fillna('').astype(str)
    seg['pitches'] = s.map(lambda x: sum(ch in PITCH_CODES for ch in x))
    seg['auto_balls'] = s.str.count(AUTO_BALL)
    seg['auto_strikes'] = s.str.count(AUTO_STRIKE)
    seg['truncated'] = seg.PA_TRUNC_FL == 'T'
    seg['replaced_batter'] = seg.REMOVED_FOR_PH_BAT_ID if 'REMOVED_FOR_PH_BAT_ID' in seg else np.nan
    keep = ['GAME_ID', 'EVENT_ID', 'INN_CT', 'BAT_HOME_ID', 'BAT_ID', 'PIT_ID', 'RESP_PIT_ID', 'EVENT_CD', 'pitches', 'auto_balls', 'auto_strikes',
            'truncated', 'replaced_batter']
    return seg[keep].sort_values(['GAME_ID', 'EVENT_ID']).reset_index(drop=True)


# ------------------------------------------------------------------ matching
def match_games(schedule_games, retro_games):
    """game_pk -> Retrosheet GAME_ID through home club, date and game number, checked against the final score."""
    g = schedule_games.copy()
    digit = np.where(g.double_header.isin(['Y', 'S']), g.game_number.astype(int), 0)
    g['GAME_ID'] = g.home_retro + pd.to_datetime(g.official_date).dt.strftime('%Y%m%d') + pd.Series(digit, index=g.index).astype(str)
    r = retro_games.rename(columns={'AWAY_SCORE_CT': 'r_away', 'HOME_SCORE_CT': 'r_home'})
    m = g.merge(r[['GAME_ID', 'AWAY_TEAM_ID', 'HOME_TEAM_ID', 'PARK_ID', 'r_away', 'r_home']], on='GAME_ID', how='left')
    m['matched_by'] = np.where(m.HOME_TEAM_ID.notna(), 'date', 'none').astype(object)
    # a game the schedule lists on a later date (a resumed game) is found by its clubs and score instead
    miss = m.HOME_TEAM_ID.isna()
    if miss.any():
        used = set(m.GAME_ID[~miss])
        pool = r[~r.GAME_ID.isin(used)].copy()
        for i in m.index[miss]:
            c = pool[(pool.HOME_TEAM_ID == m.at[i, 'home_retro']) & (pool.AWAY_TEAM_ID == m.at[i, 'away_retro']) &
                     (pool.r_home == m.at[i, 'home_score']) & (pool.r_away == m.at[i, 'away_score'])]
            if len(c) == 1:
                for col in ['GAME_ID', 'AWAY_TEAM_ID', 'HOME_TEAM_ID', 'PARK_ID', 'r_away', 'r_home']:
                    m.at[i, col] = c.iloc[0][col]
                m.at[i, 'matched_by'] = 'clubs and score'
                pool = pool.drop(c.index)
    m['score_agrees'] = (m.r_home == m.home_score) & (m.r_away == m.away_score)
    return m


def statcast_plate_appearances(d, mlbam_to_retro):
    """One row per Statcast plate appearance: batter, last pitcher, result and rows."""
    s = d.sort_values(['game_pk', 'at_bat_number', 'pitch_number'])
    pa = s.groupby(['game_pk', 'at_bat_number']).agg(batter=('batter', 'first'), pitcher=('pitcher', 'last'),
                                                     events=('events', 'last'), rows=('pitch_number', 'size'),
                                                     max_pitch_number=('pitch_number', 'max'), inning=('inning', 'first')).reset_index()
    pa['bat_retro'] = pa.batter.map(mlbam_to_retro)
    pa['pit_retro'] = pa.pitcher.map(mlbam_to_retro)
    return pa


def align_game(sc, rs):
    """Line up one game's plate appearances by batter, in order.

    Returns (statcast_row, retro_row, same_batter) triples. Runs of plate appearances where the batters agree
    are paired one for one. A run where the two sources list different batters for the same number of plate
    appearances, between two runs that agree, is paired too and marked as a batter disagreement.
    """
    a, b = list(sc.bat_retro.fillna('?')), list(rs.BAT_ID)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            out += [(sc.index[i1 + k], rs.index[j1 + k], True) for k in range(i2 - i1)]
        elif tag == 'replace' and i2 - i1 == j2 - j1:
            out += [(sc.index[i1 + k], rs.index[j1 + k], False) for k in range(i2 - i1)]
    return out


def cross_check(d, schedule_games, retro_pa, retro_games, register):
    """Compare a prepared Statcast table with Retrosheet. Returns a dict of tables and a summary."""
    reg = register.dropna(subset=['key_mlbam', 'key_retro'])
    m2r = dict(zip(reg.key_mlbam.astype(float).astype(int), reg.key_retro))
    games = match_games(schedule_games, retro_games)
    sc = statcast_plate_appearances(d, m2r).merge(games[['game_pk', 'GAME_ID']], on='game_pk', how='left')
    rs = retro_pa.copy()
    pairs = []
    rs_by_game = {g: t for g, t in rs.groupby('GAME_ID')}
    for g, t in sc.groupby('GAME_ID'):
        if g in rs_by_game:
            pairs += align_game(t, rs_by_game[g])
    si, ri, same = (map(list, zip(*pairs)) if pairs else ([], [], []))
    j = pd.concat([sc.loc[si].reset_index(drop=True), rs.loc[ri].reset_index(drop=True).drop(columns=['GAME_ID'])], axis=1)
    j['batter_agrees'] = same
    j['pitcher_agrees'] = j.pit_retro == j.PIT_ID
    j['result_agrees'] = [ (e in EVENT_MATCH and c in EVENT_MATCH[e]) for e, c in zip(j.events, j.EVENT_CD)]
    j['pitches_agree'] = j.rows == j.pitches
    j['auto_calls'] = j.auto_balls + j.auto_strikes
    j['missing_rows'] = j.pitches - j.rows
    j['retro_result'] = j.EVENT_CD.map(EVENT_NAMES)
    j['result_note'] = np.select([j.result_agrees, j.events.isna()],
                                 ['', 'No result row in the file. The result was recorded on a row with no pitch, such as an automatic ball'],
                                 'Scoring differs. Review the play')
    j['batter_note'] = np.where(j.batter_agrees, '', np.where(j.replaced_batter == j.bat_retro,
                                'Batter changed during the plate appearance. Statcast lists the batter who started it, Retrosheet the one charged with the result',
                                'Needs review'))
    sc_un = sc.drop(index=si)
    rs_un = rs.drop(index=ri)
    rs_un = rs_un[rs_un.GAME_ID.isin(set(sc.GAME_ID))].copy()
    rs_un['why'] = np.select([(rs_un.pitches == 0) & (rs_un.EVENT_CD == 15), rs_un.pitches == 0],
                             ['Automatic intentional walk. No pitch, so no Statcast row',
                              'Plate appearance ended before a pitch. No Statcast row'],
                             'Tracking gap. Retrosheet has pitches that the Statcast file does not')
    per_game = j.groupby('game_pk').agg(pa=('rows', 'size'), pitcher_agrees=('pitcher_agrees', 'mean'),
                                        result_agrees=('result_agrees', 'mean'), pitches_agree=('pitches_agree', 'mean'),
                                        statcast_rows=('rows', 'sum'), retro_pitches=('pitches', 'sum'), auto_calls=('auto_calls', 'sum')).reset_index()
    per_game = games[['game_pk', 'GAME_ID', 'official_date', 'home_team', 'away_team', 'venue_name', 'home_score', 'away_score',
                      'r_home', 'r_away', 'score_agrees', 'matched_by']].merge(per_game, on='game_pk', how='left')
    per_game['statcast_only_pa'] = per_game.game_pk.map(sc_un.groupby('game_pk').size()).fillna(0).astype(int)
    per_game['retro_only_pa'] = per_game.GAME_ID.map(rs_un.groupby('GAME_ID').size()).fillna(0).astype(int)
    summary = dict(
        games_statcast=int(d.game_pk.nunique()), games_retrosheet=int(len(retro_games)), games_matched=int(games.HOME_TEAM_ID.notna().sum()),
        games_matched_by_score=int((games.matched_by == 'clubs and score').sum()), final_scores_agree=int(games.score_agrees.sum()),
        pa_statcast=int(len(sc)), pa_retrosheet=int(len(rs[rs.GAME_ID.isin(set(sc.GAME_ID))])), pa_aligned=int(len(j)),
        pa_statcast_only=int(len(sc_un)), pa_retrosheet_only=int(len(rs_un)),
        pitcher_agrees=int(j.pitcher_agrees.sum()), result_agrees=int(j.result_agrees.sum()), pitches_agree=int(j.pitches_agree.sum()),
        statcast_rows=int(j.rows.sum()), retro_pitches=int(j.pitches.sum()), auto_balls=int(j.auto_balls.sum()), auto_strikes=int(j.auto_strikes.sum()),
        result_no_row=int(j.result_note.str.startswith('No result row').sum()), result_scoring_differs=int(j.result_note.str.startswith('Scoring').sum()),
        batter_agrees=int(j.batter_agrees.sum()), batter_changed_mid_pa=int(j.batter_note.str.startswith('Batter changed').sum()),
        retro_only_no_pitch_ibb=int(rs_un.why.str.startswith('Automatic').sum()),
        retro_only_no_pitch_other=int(rs_un.why.str.startswith('Plate appearance ended').sum()),
        tracking_gap_pa=int(rs_un.why.str.startswith('Tracking gap').sum()),
        tracking_gap_pitches=int(rs_un[rs_un.why.str.startswith('Tracking gap')].pitches.sum()),
        tracking_gap_games=int(rs_un[rs_un.why.str.startswith('Tracking gap')].GAME_ID.nunique()),
    )
    return dict(pairs=j, games=games, per_game=per_game, statcast_only=sc_un, retro_only=rs_un, summary=summary)


def explain_sequence_gaps(d, pairs):
    """For each plate appearance check LQ-08 flagged, say whether Retrosheet explains the gap."""
    s = d.sort_values(['game_pk', 'at_bat_number', 'pitch_number'])
    exp = s.groupby(['game_pk', 'at_bat_number']).cumcount() + 1
    broken = s[s.pitch_number != exp][['game_pk', 'at_bat_number']].drop_duplicates()
    b = broken.merge(pairs[['game_pk', 'at_bat_number', 'rows', 'max_pitch_number', 'pitches', 'auto_calls']], on=['game_pk', 'at_bat_number'], how='left')
    gap = b.max_pitch_number - b.rows
    b['explained_by'] = np.select(
        [b.pitches.isna(), gap <= b.auto_calls, b.pitches == b.max_pitch_number - b.auto_calls],
        ['Not aligned with Retrosheet', 'Automatic ball or strike', 'Pitch missing from the copy'],
        'Needs review')
    return b


def official_from_retrosheet(stats, register, season):
    """Retrosheet season lines in the shape reconcile_official expects: pitcher (MLBAM), game_year, IP, GS, SO, BB."""
    reg = register.dropna(subset=['key_mlbam', 'key_retro'])
    r2m = dict(zip(reg.key_retro, reg.key_mlbam.astype(float).astype(int)))
    p = stats[stats.P_TBF.fillna(0) > 0].copy()
    p['pitcher'] = p.PLAYER_ID.map(r2m)
    p = p.dropna(subset=['pitcher'])
    return pd.DataFrame(dict(pitcher=p.pitcher.astype(int), game_year=season, IP=p.P_OUT.map(lambda o: f'{int(o) // 3}.{int(o) % 3}'),
                             GS=p.P_GS.astype(int), SO=p.P_SO.astype(int), BB=p.P_BB.astype(int), retro_id=p.PLAYER_ID))


def explain_totals(comparison, xc, register, prepitch=None):
    """Add back what the file is missing and test whether every pitcher-season then matches Retrosheet.

    comparison: the table from audit_lib.reconcile_official (Statcast totals beside Retrosheet's lines).
    For each pitcher, strikeouts and walks are added for plate appearances whose result row is not in the file
    and for plate appearances the file does not have at all. If the file's only problem is those missing rows,
    every pitcher-season matches after this step.
    """
    reg = register.dropna(subset=['key_mlbam', 'key_retro'])
    r2m = dict(zip(reg.key_retro, reg.key_mlbam.astype(float).astype(int)))
    j = xc['pairs']
    # 1. results the file has no row for, and plate appearances it does not have, credited to the responsible pitcher
    miss = j[j.events.isna()][['RESP_PIT_ID', 'EVENT_CD']]
    add = pd.concat([miss, xc['retro_only'][['RESP_PIT_ID', 'EVENT_CD']]])
    add['pitcher'] = add.RESP_PIT_ID.map(r2m)
    # 2. walks and strikeouts after a pitching change in the middle of a plate appearance. Statcast credits the
    #    pitcher who threw the last pitch. The scoring rules (9.15 and 9.16) can charge the one he replaced
    moved = j[j.events.notna() & (j.RESP_PIT_ID != j.PIT_ID)][['PIT_ID', 'RESP_PIT_ID', 'EVENT_CD']]
    give = moved.assign(pitcher=moved.PIT_ID.map(r2m))
    take = moved.assign(pitcher=moved.RESP_PIT_ID.map(r2m))
    def count(t, codes):
        return t[t.EVENT_CD.isin(codes)].groupby('pitcher').size()
    m = comparison.copy()
    for col, codes in [('k', [3]), ('bb', [14, 15])]:
        m[col + '_adj'] = (m[col] + m.pitcher.map(count(add, codes)).fillna(0) + m.pitcher.map(count(take, codes)).fillna(0)
                           - m.pitcher.map(count(give, codes)).fillna(0)).astype(int)
    gap_pitchers = set(xc['retro_only'][xc['retro_only'].why.str.startswith('Tracking')].PIT_ID.map(r2m))
    # 3. outs a reliever made before his first pitch move from the pitcher before him to the reliever
    m['outs_adj'] = m.outs
    if prepitch is not None and len(prepitch):
        gain = prepitch.assign(pitcher=prepitch.PIT_ID.map(r2m)).groupby('pitcher').EVENT_OUTS_CT.sum()
        lose = prepitch.assign(pitcher=prepitch.prev_pit.map(r2m)).groupby('pitcher').EVENT_OUTS_CT.sum()
        m['outs_adj'] = (m.outs + m.pitcher.map(gain).fillna(0) - m.pitcher.map(lose).fillna(0)).astype(int)
    has = m.outs_official.notna()
    m['k_match'] = m.k_adj == m.SO
    m['bb_match'] = m.bb_adj == m.BB
    m['outs_match'] = m.outs_adj == m.outs_official
    m['gs_match'] = m.gs == m.GS
    m['all_match_after'] = m.k_match & m.bb_match & m.outs_match & m.gs_match
    m['note'] = np.select([m.all_match_after, m.pitcher.isin(gap_pitchers)],
                          ['', 'Pitched in a stretch the Statcast file is missing'], 'Needs review')
    return m[has].reset_index(drop=True)
