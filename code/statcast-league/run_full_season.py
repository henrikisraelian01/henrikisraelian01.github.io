"""Run the league-wide audit on the full 2026 regular season and cross-check it against Retrosheet.

    python fetch_snapshot.py                     # the public 2026 Statcast copy and MLB's schedule, checksummed
    python run_full_season.py                    # writes output/2026_full/

Inputs, all with defaults that point inside this repository:

    --snapshot   data/snapshot/statcast_2026.csv.gz   Savant's 2026 regular-season export, 40 columns
    --schedule   data/snapshot/schedule_2026.json     MLB's 2026 schedule, for clubs and parks
    --register   ../statcast-audit/data/chadwick      Chadwick register (python ../get_data.py)
    --official   ../arbitration/data/seasons/stats_2026.csv   Retrosheet season lines
    --retro-pa, --retro-games   data/retrosheet_2026_*        Retrosheet plate appearances and games, shipped here
    --retrosheet DIR            rebuild those two files from Retrosheet's event files (needs CHADWICK_BIN)
"""
import argparse, glob, json, os, time
from pathlib import Path

import pandas as pd

import audit_lib as A
import retro_xcheck as X
import snapshot as S

HERE = Path(__file__).resolve().parent


def load_register(folder):
    files = sorted(glob.glob(str(Path(folder) / 'people-*.csv')))
    if not files:
        raise FileNotFoundError(f'No Chadwick register in {folder}. Run python ../get_data.py')
    return pd.concat([pd.read_csv(f, dtype=str, low_memory=False, usecols=['key_mlbam', 'key_retro', 'name_first', 'name_last', 'birth_year'])
                      for f in files], ignore_index=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--snapshot', default=str(HERE / 'data/snapshot/statcast_2026.csv.gz'))
    ap.add_argument('--schedule', default=str(HERE / 'data/snapshot/schedule_2026.json'))
    ap.add_argument('--register', default=str(HERE.parent / 'statcast-audit/data/chadwick'))
    ap.add_argument('--official', default=str(HERE.parent / 'arbitration/data/seasons/stats_2026.csv'))
    ap.add_argument('--retro-pa', default=str(HERE / 'data/retrosheet_2026_pa.csv.gz'))
    ap.add_argument('--retro-games', default=str(HERE / 'data/retrosheet_2026_games.csv'))
    ap.add_argument('--retro-prepitch', default=str(HERE / 'data/retrosheet_2026_prepitch_outs.csv'))
    ap.add_argument('--retrosheet', help='folder with Retrosheet 2026 event files, to rebuild the two Retrosheet tables')
    ap.add_argument('--out', default=str(HERE / 'output/2026_full'))
    a = ap.parse_args(argv)
    t0 = time.time()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(a.snapshot, low_memory=False)
    d0, notes = S.adapt(raw, a.schedule)
    reg = load_register(a.register)
    if a.retrosheet:
        rpa, rgm, rpre = X.build_retrosheet_tables(a.retrosheet, 2026, os.environ['CHADWICK_BIN'])
        rpa.to_csv(a.retro_pa, index=False)
        rgm.to_csv(a.retro_games, index=False)
        rpre.to_csv(a.retro_prepitch, index=False)
    rpa, rgm, rpre = pd.read_csv(a.retro_pa), pd.read_csv(a.retro_games), pd.read_csv(a.retro_prepitch)
    official = X.official_from_retrosheet(pd.read_csv(a.official), reg, 2026)

    # every check in the audit, with Retrosheet's season lines as the official file
    d, res = A.run(d0, register=reg, official=official)
    # the cross-check against Retrosheet, plate appearance by plate appearance
    xc = X.cross_check(d, S.schedule_games(a.schedule), rpa, rgm, reg)
    gaps = X.explain_sequence_gaps(d, xc['pairs'])
    totals = X.explain_totals(res['official']['tables']['comparison'], xc, reg, rpre)

    log = A.issue_log(res)
    cov = S.coverage_table()
    log = log.merge(cov, on='check', how='left')
    log.to_csv(out / 'issue_log.csv', index=False)
    cov.to_csv(out / 'coverage.csv', index=False)
    A.pitcher_report(d, res).to_csv(out / 'pitcher_report.csv', index=False)
    A.park_report(res).to_csv(out / 'park_report.csv', index=False)
    res['spin']['tables']['games'].to_csv(out / 'game_spin_coverage.csv', index=False)
    res['tags']['tables']['flags'].to_csv(out / 'tag_flags.csv', index=False)
    res['tags']['tables']['rare'].to_csv(out / 'rare_tags.csv', index=False)
    res['shifts']['tables']['outings'].to_csv(out / 'outing_monitor.csv', index=False)
    res['shifts']['tables']['verdicts'].to_csv(out / 'shift_verdicts.csv', index=False)
    res['shifts']['tables']['park_wide_games'].to_csv(out / 'park_wide_shift_games.csv', index=False)
    res['innings']['tables']['totals'].to_csv(out / 'innings_game_state.csv', index=False)
    res['bad_spin']['tables']['pitches'].to_csv(out / 'implausible_spin.csv', index=False)
    res['ids']['tables']['namesake_pitchers'].to_csv(out / 'namesake_pitchers.csv', index=False)
    totals.to_csv(out / 'official_comparison.csv', index=False)
    gaps.to_csv(out / 'sequence_gaps_explained.csv', index=False)
    j = xc['pairs']
    keep = ['game_pk', 'GAME_ID', 'at_bat_number', 'inning', 'batter', 'bat_retro', 'BAT_ID', 'pitcher', 'PIT_ID', 'events', 'retro_result',
            'rows', 'pitches', 'auto_calls']
    j[~j.batter_agrees][keep + ['batter_note']].to_csv(out / 'xcheck_batter_changes.csv', index=False)
    j[~j.result_agrees][keep + ['result_note']].to_csv(out / 'xcheck_result_differences.csv', index=False)
    j[~j.pitches_agree][keep].to_csv(out / 'xcheck_pitch_count_differences.csv', index=False)
    xc['retro_only'].to_csv(out / 'xcheck_retrosheet_only.csv', index=False)
    xc['per_game'].to_csv(out / 'xcheck_games.csv', index=False)

    has = res['official']['tables']['comparison'].outs_official.notna()
    summary = dict(
        source=dict(file=os.path.basename(a.snapshot), **{k: v for k, v in notes.items() if k != 'games_missing_from_copy'}),
        rows=len(d), tracked=int(d.is_pitch.sum()), pitchers=int(d.pitcher.nunique()), games=int(d.game_pk.nunique()),
        seconds=round(time.time() - t0, 1),
        checks={r['check']: dict(rows=r['rows'], status=r['status'], found=r['found']) for r in res.values()},
        crosscheck=dict(xc['summary'], outs_before_first_pitch=int(rpre.EVENT_OUTS_CT.sum())),
        sequence_gaps={k: int(v) for k, v in gaps.explained_by.value_counts().items()},
        totals=dict(pitcher_seasons=int(has.sum()), match_as_is=int(res['official']['tables']['comparison'].matched.sum()),
                    match_after_adding_missing_rows=int(totals.all_match_after.sum()),
                    k_match=int(totals.k_match.sum()), bb_match=int(totals.bb_match.sum()),
                    outs_match=int(totals.outs_match.sum()), gs_match=int(totals.gs_match.sum())),
    )
    json.dump(summary, open(out / 'summary.json', 'w'), indent=1)
    print(log[['id', 'check', 'rows', 'status', 'coverage']].to_string(index=False))
    print(json.dumps(summary['crosscheck'], indent=1))
    print(json.dumps(summary['totals'], indent=1))
    print(f"\n{summary['rows']:,} pitches, {summary['pitchers']:,} pitchers, {summary['games']:,} games in {summary['seconds']}s. Outputs in {out}/")
    return d, res, xc, summary


if __name__ == '__main__':
    main()
