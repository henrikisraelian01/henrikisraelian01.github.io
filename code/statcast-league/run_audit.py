"""Run the league-wide Statcast audit.

    python run_audit.py --input "data/statcast_2026/*.csv.gz" --register data/chadwick --out output/2026

Writes the issue log, the pitcher, park and game reports, every flagged pitch and a summary JSON.
Add --official official_2026.csv to compare totals with official lines (see the notebook for one way
to build that file), and --write-clean to save the full flagged pitch table.
"""
import argparse, glob, json, time
from pathlib import Path
import pandas as pd

import audit_lib as A


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', required=True, nargs='+', help='Savant export files or glob patterns')
    ap.add_argument('--register', help='folder holding the Chadwick people-*.csv files')
    ap.add_argument('--official', help='CSV of official lines: pitcher, game_year, IP, GS, SO, BB')
    ap.add_argument('--season', type=int, help='keep one season only')
    ap.add_argument('--out', default='output')
    ap.add_argument('--write-clean', action='store_true')
    a = ap.parse_args(argv)
    t0 = time.time()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    raw = A.load(a.input)
    if a.season:
        raw = raw[pd.to_datetime(raw.game_date).dt.year == a.season]
    reg = None
    if a.register:
        files = sorted(glob.glob(str(Path(a.register) / 'people-*.csv')))
        reg = pd.concat([pd.read_csv(f, dtype=str, low_memory=False, usecols=['key_mlbam', 'name_first', 'name_last', 'birth_year'])
                         for f in files], ignore_index=True)
    off = pd.read_csv(a.official) if a.official else None
    d, res = A.run(raw, register=reg, official=off)
    log = A.issue_log(res)
    log.to_csv(out / 'issue_log.csv', index=False)
    pr = A.pitcher_report(d, res); pr.to_csv(out / 'pitcher_report.csv', index=False)
    pk = A.park_report(res); pk.to_csv(out / 'park_report.csv', index=False)
    res['spin']['tables']['games'].to_csv(out / 'game_spin_coverage.csv', index=False)
    res['tags']['tables']['flags'].to_csv(out / 'tag_flags.csv', index=False)
    res['tags']['tables']['rare'].to_csv(out / 'rare_tags.csv', index=False)
    res['shifts']['tables']['outings'].to_csv(out / 'outing_monitor.csv', index=False)
    res['shifts']['tables']['park_wide_games'].to_csv(out / 'park_wide_shift_games.csv', index=False)
    res['innings']['tables']['totals'].to_csv(out / 'innings_game_state.csv', index=False)
    res['bad_spin']['tables']['pitches'].to_csv(out / 'implausible_spin.csv', index=False)
    if 'official' in res:
        res['official']['tables']['comparison'].to_csv(out / 'official_comparison.csv', index=False)
    if 'ids' in res:
        res['ids']['tables']['namesake_pitchers'].to_csv(out / 'namesake_pitchers.csv', index=False)
    if a.write_clean:
        d.to_csv(out / 'statcast_clean.csv.gz', index=False)
    summary = dict(rows=len(d), tracked=int(d.is_pitch.sum()), pitchers=int(d.pitcher.nunique()), games=int(d.game_pk.nunique()),
                   seasons=sorted(int(y) for y in d.game_year.unique()), seconds=round(time.time() - t0, 1),
                   checks={r['check']: dict(rows=r['rows'], status=r['status'], found=r['found']) for r in res.values()})
    json.dump(summary, open(out / 'summary.json', 'w'), indent=1)
    print(log[['id', 'check', 'rows', 'status']].to_string(index=False))
    print(f"\n{summary['rows']:,} rows, {summary['pitchers']:,} pitchers, {summary['games']:,} games in {summary['seconds']}s. Outputs in {out}/")
    return d, res


if __name__ == '__main__':
    main()
