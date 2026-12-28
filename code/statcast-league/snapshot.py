"""Turn the public 2026 Statcast snapshot into the shape the audit reads.

The full-season run uses a public, checksummed copy of Baseball Savant's 2026 regular-season export
(see fetch_snapshot.py). That copy keeps 40 of Savant's 118 columns and leaves out rows with no
pitch type, which are mostly automatic balls and strikes under the pitch clock. This module

1. adds the columns the audit needs that the copy does not carry (season, game type, home and away
   club, park), using MLB's 2026 schedule from the same source;
2. lists which checks the copy can run in full, which it can run in part and which it cannot run.

Nothing in the pitch data is changed. Every added column comes from the schedule.
"""
import json

import numpy as np
import pandas as pd

# MLB Stats API team ID -> the club code Baseball Savant uses, and the code Retrosheet uses
SAVANT = {108: 'LAA', 109: 'AZ', 110: 'BAL', 111: 'BOS', 112: 'CHC', 113: 'CIN', 114: 'CLE', 115: 'COL', 116: 'DET', 117: 'HOU',
          118: 'KC', 119: 'LAD', 120: 'WSH', 121: 'NYM', 133: 'ATH', 134: 'PIT', 135: 'SD', 136: 'SEA', 137: 'SF', 138: 'STL',
          139: 'TB', 140: 'TEX', 141: 'TOR', 142: 'MIN', 143: 'PHI', 144: 'ATL', 145: 'CWS', 146: 'MIA', 147: 'NYY', 158: 'MIL'}
RETRO = {108: 'ANA', 109: 'ARI', 110: 'BAL', 111: 'BOS', 112: 'CHN', 113: 'CIN', 114: 'CLE', 115: 'COL', 116: 'DET', 117: 'HOU',
         118: 'KCA', 119: 'LAN', 120: 'WAS', 121: 'NYN', 133: 'ATH', 134: 'PIT', 135: 'SDN', 136: 'SEA', 137: 'SFN', 138: 'SLN',
         139: 'TBA', 140: 'TEX', 141: 'TOR', 142: 'MIN', 143: 'PHI', 144: 'ATL', 145: 'CHA', 146: 'MIA', 147: 'NYA', 158: 'MIL'}

# What the 40-column copy supports, check by check. The notebook runs every check on Savant's full export.
COVERAGE = {
    'Duplicate pitches': ('Full', ''),
    'Missing tracking': ('Part', 'Rows with no pitch type were left out of the copy, so only tracked rows missing speed or spin can be counted. '
                                 'The Retrosheet cross-check counts the automatic balls and strikes instead'),
    'Spin coverage': ('Full', ''),
    'Schema drift': ('Part', 'Only the 40 columns in the copy can be tested'),
    'Implausible spin': ('Full', ''),
    'Value ranges': ('Part', 'Extension and arm angle are not in the copy'),
    'Field agreement': ('Not run', 'api_break_x_arm is not in the copy'),
    'Pitch sequence': ('Part', 'Rows left out of the copy leave gaps in pitch numbers. The Retrosheet cross-check separates those from real gaps'),
    'Pitch tags vs movement': ('Full', 'Horizontal break is rebuilt from pfx_x and the pitcher\'s hand'),
    'Outing-level shifts': ('Full', 'Release height and arm angle are reported as blank'),
    'Innings count logic': ('Full', ''),
    'Totals vs official lines': ('Full', 'Official lines come from Retrosheet\'s 2026 play-by-play'),
    'Player IDs': ('Part', 'The copy keeps the catcher (fielder_2) but not the other seven fielders'),
}


def schedule_games(schedule):
    """One row per regular-season game that was played, from MLB's schedule JSON (dict or path)."""
    s = json.load(open(schedule)) if isinstance(schedule, str) else schedule
    rows = []
    for day in s['dates']:
        for g in day['games']:
            if g.get('gameType') != 'R' or g['status']['codedGameState'] not in ('F', 'O'):
                continue                                       # postponed, cancelled and suspended listings carry no pitches
            h, a = g['teams']['home'], g['teams']['away']
            rows.append(dict(game_pk=g['gamePk'], official_date=g['officialDate'], game_number=g.get('gameNumber', 1),
                             double_header=g.get('doubleHeader', 'N'), state=g['status']['detailedState'],
                             home_id=h['team']['id'], away_id=a['team']['id'], home_score=h.get('score'), away_score=a.get('score'),
                             venue_name=g['venue']['name'], scheduled_innings=g.get('scheduledInnings', 9)))
    t = pd.DataFrame(rows).drop_duplicates('game_pk', keep='last')
    t['home_team'] = t.home_id.map(SAVANT)
    t['away_team'] = t.away_id.map(SAVANT)
    t['home_retro'] = t.home_id.map(RETRO)
    t['away_retro'] = t.away_id.map(RETRO)
    return t.reset_index(drop=True)


def adapt(raw, schedule):
    """Add game_year, game_type, home_team, away_team and venue_name to the copy. Returns (table, notes)."""
    d = raw.copy()
    games = schedule_games(schedule)
    d = d.merge(games[['game_pk', 'home_team', 'away_team', 'venue_name']], on='game_pk', how='left')
    unmatched = int(d.home_team.isna().sum())
    d['game_year'] = pd.to_datetime(d.game_date).dt.year
    d['game_type'] = 'R'
    notes = dict(rows=len(d), columns=int(raw.shape[1]), games=int(d.game_pk.nunique()), rows_without_schedule=unmatched,
                 schedule_games=len(games), games_missing_from_copy=sorted(set(games.game_pk) - set(d.game_pk)))
    return d, notes


def coverage_table():
    return pd.DataFrame([dict(check=k, coverage=v[0], note=v[1]) for k, v in COVERAGE.items()])
