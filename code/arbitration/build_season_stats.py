"""Season lines for every major leaguer, built from Retrosheet play-by-play.

Retrosheet published the 2026 event files on Dec. 13, 2026. The Chadwick Bureau
mirrors every season at https://github.com/chadwickbureau/retrosheet (seasons/).
One source for every year keeps the platform and career lines consistent, and
it is the only free source with 2026 lines and with the game state needed for holds.

Usage: python build_season_stats.py 2013 2026   (first and last season)

Retrosheet does not record holds, so they are rebuilt here from the game state.
A reliever earns a hold when he enters with a lead in a save situation (Rule 9.19(c)),
records at least one out, never gives up the lead while he pitches and does
not finish the game, earn the save or earn the win. Two stricter readings can
be switched on for comparison. HOLDS_STRICT_RUNNERS=1 also takes the hold away
when runners he left on base later score the tying run. HOLDS_INNING_RULE=1
requires a full inning for the three-run-lead case. Both matched Fox Sports'
2026 leaders less closely than the default, so the default is used.
The totals are checked against published leaders in tests/.

The information used here was obtained free of charge from and is copyrighted
by Retrosheet. Interested parties may contact Retrosheet at www.retrosheet.org.
"""
import glob
import os
import subprocess
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RETRO = os.environ.get('RETROSHEET', os.path.join(HERE, 'data', 'retrosheet'))
CW = os.environ.get('CHADWICK_BIN', '')          # folder holding cwdaily, cwevent, cwgame
OUT = os.path.join(HERE, 'data')


def cw(tool):
    return os.path.join(CW, tool) if CW else tool


def run(tool, args, season):
    folder = os.path.join(RETRO, 'seasons', str(season))
    files = sorted(glob.glob(os.path.join(folder, f'{season}*.EVA')) + glob.glob(os.path.join(folder, f'{season}*.EVN')))
    if len(files) != 30:
        sys.exit(f'expected 30 regular-season event files in {folder}, found {len(files)}')
    res = subprocess.run([cw(tool), '-y', str(season), '-n'] + args + [os.path.basename(f) for f in files],
                         cwd=folder, capture_output=True, text=True, check=True)
    from io import StringIO
    return pd.read_csv(StringIO(res.stdout), low_memory=False)


def daily(season):
    d = run('cwdaily', [], season)
    d.columns = [c.strip().upper() for c in d.columns]
    return d


def games(season):
    g = run('cwgame', [], season)
    g.columns = [c.strip().upper() for c in g.columns]
    return g


STRICT_RUNNERS = os.environ.get('HOLDS_STRICT_RUNNERS') == '1'
OFFICIAL_INNING_RULE = os.environ.get('HOLDS_INNING_RULE') == '1'


def holds(games_df, season):
    """Rebuild holds from the play-by-play game state."""
    ev = run('cwevent', ['-f', '0,2,3,4,14,26,27,28,40,58,59,60,61,75,76,77,79', '-x', '2,6,7,45'], season)
    ev.columns = ['game', 'inning', 'bat_home', 'outs', 'pitcher', 'r1', 'r2', 'r3', 'outs_on_play',
                  'bdest', 'd1', 'd2', 'd3', 'rp1', 'rp2', 'rp3', 'end_game',
                  'fld_team', 'off_score', 'def_score', 'runs_on_play']
    ev['runners'] = ev[['r1', 'r2', 'r3']].notna().sum(axis=1)
    ev['lead_before'] = ev['def_score'] - ev['off_score']          # fielding team's lead before the play
    ev['lead_after'] = ev['lead_before'] - ev['runs_on_play']

    g = games_df.set_index('GAME_ID')
    win = g['WIN_PIT_ID'].to_dict()
    sv = g['SAVE_PIT_ID'].to_dict()

    out = []
    for (game, team), grp in ev.groupby(['game', 'fld_team'], sort=False):
        order = list(dict.fromkeys(grp['pitcher']))                  # pitchers in order of appearance
        last = order[-1]
        # pitchers charged with a run that cost the lead after they left
        lost_on_their_runners = set()
        for r in grp[grp['lead_after'] < 1].itertuples():
            for dest, resp in ((r.d1, r.rp1), (r.d2, r.rp2), (r.d3, r.rp3)):
                if dest >= 4 and isinstance(resp, str) and resp != r.pitcher:
                    lost_on_their_runners.add(resp)
        for i, p in enumerate(order):
            if i == 0:
                continue                                            # starters cannot earn holds
            stint = grp[grp['pitcher'] == p]
            first = stint.iloc[0]
            lead = first['lead_before']
            if lead < 1:
                continue
            outs = stint['outs_on_play'].sum()
            if outs < 1:
                continue
            # Rule 9.19(c): the tying run on base, at bat or on deck; a lead of three runs
            # or fewer with at least one inning pitched; or three innings pitched
            tying_run_near = lead <= first['runners'] + 2
            inning_rule = outs >= 3 if OFFICIAL_INNING_RULE else True
            if not (tying_run_near or (lead <= 3 and inning_rule) or outs >= 9):
                continue
            if (stint['lead_after'] < 1).any():                     # lost the lead while pitching
                continue
            if STRICT_RUNNERS and p in lost_on_their_runners:       # runners he left scored to lose it
                continue
            if p == last or p == sv.get(game) or p == win.get(game):
                continue
            out.append((p, team, game))
    h = pd.DataFrame(out, columns=['player', 'team', 'game'])
    return h.groupby(['player', 'team']).size().rename('P_HLD').reset_index()


BAT = ['B_G', 'B_PA', 'B_AB', 'B_R', 'B_H', 'B_2B', 'B_3B', 'B_HR', 'B_RBI', 'B_BB', 'B_IBB', 'B_SO', 'B_HP',
       'B_SH', 'B_SF', 'B_SB', 'B_CS', 'B_GDP']
PIT = ['P_G', 'P_GS', 'P_CG', 'P_SHO', 'P_GF', 'P_W', 'P_L', 'P_SV', 'P_OUT', 'P_TBF', 'P_R', 'P_ER', 'P_H',
       'P_HR', 'P_BB', 'P_IBB', 'P_SO', 'P_HP', 'P_WP']
FLD_G = ['F_P_G', 'F_C_G', 'F_1B_G', 'F_2B_G', 'F_3B_G', 'F_SS_G', 'F_LF_G', 'F_CF_G', 'F_RF_G', 'B_G_DH']


def season_lines(season):
    d = daily(season)
    g = games(season)
    h = holds(g, season)
    keep = ['PLAYER_ID', 'TEAM_ID'] + BAT + PIT + FLD_G
    by_team = d[keep].groupby(['PLAYER_ID', 'TEAM_ID'], as_index=False).sum()
    by_team = by_team.merge(h.rename(columns={'player': 'PLAYER_ID', 'team': 'TEAM_ID'}),
                            on=['PLAYER_ID', 'TEAM_ID'], how='left').fillna({'P_HLD': 0})
    by_team['P_HLD'] = by_team['P_HLD'].astype(int)
    season_df = by_team.drop(columns='TEAM_ID').groupby('PLAYER_ID', as_index=False).sum()
    teams = by_team.groupby('PLAYER_ID')['TEAM_ID'].agg(lambda s: '/'.join(s)).rename('TEAMS')
    season_df = season_df.merge(teams, on='PLAYER_ID')
    season_df.insert(1, 'SEASON', season)
    by_team.insert(2, 'SEASON', season)
    return season_df, by_team


def main():
    first, last = (int(a) for a in sys.argv[1:3]) if len(sys.argv) >= 3 else (2026, 2026)
    os.makedirs(os.path.join(OUT, 'seasons'), exist_ok=True)
    for season in range(first, last + 1):
        s_df, t_df = season_lines(season)
        s_df.to_csv(os.path.join(OUT, 'seasons', f'stats_{season}.csv'), index=False)
        t_df.to_csv(os.path.join(OUT, 'seasons', f'stats_{season}_by_team.csv'), index=False)
        print(f'{season}: {len(s_df)} players, {int(s_df["B_PA"].sum())} PA, '
              f'{int(s_df["P_OUT"].sum())} outs, {int(s_df["P_HLD"].sum())} holds')


if __name__ == '__main__':
    main()
