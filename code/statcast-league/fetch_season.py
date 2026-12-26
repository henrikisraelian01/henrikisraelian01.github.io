"""Download one season of Statcast pitch data from Baseball Savant, a week at a time.

Run this in Google Colab or on your own computer (it needs internet access to baseballsavant.mlb.com):

    pip install -r requirements-fetch.txt
    python fetch_season.py --season 2026

Each week is saved as its own file in data/statcast_<season>/, so a dropped connection only costs one
week. Run it again and finished weeks are skipped. Spring training and postseason rows are dropped later
by the audit, which keeps regular-season games only.
"""
import argparse
import datetime as dt
from pathlib import Path


def weeks(start, end, days):
    a = start
    while a <= end:
        b = min(a + dt.timedelta(days=days - 1), end)
        yield a, b
        a = b + dt.timedelta(days=1)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--season', type=int, required=True)
    ap.add_argument('--start', help='first date, YYYY-MM-DD (default March 15)')
    ap.add_argument('--end', help='last date, YYYY-MM-DD (default October 5)')
    ap.add_argument('--days', type=int, default=7)
    ap.add_argument('--out', help='folder (default data/statcast_<season>)')
    a = ap.parse_args(argv)
    from pybaseball import statcast, cache          # imported here so the audit itself never needs pybaseball
    cache.enable()
    start = dt.date.fromisoformat(a.start or f'{a.season}-03-15')
    end = dt.date.fromisoformat(a.end or f'{a.season}-10-05')
    out = Path(a.out or f'data/statcast_{a.season}'); out.mkdir(parents=True, exist_ok=True)
    total = 0
    for s, e in weeks(start, end, a.days):
        f = out / f'{s}_{e}.csv.gz'
        if f.exists():
            print('have', f.name); continue
        df = statcast(str(s), str(e), verbose=False, parallel=True)
        if len(df):
            df.to_csv(f, index=False)
        total += len(df)
        print(f'{s} to {e}: {len(df):,} rows')
    print(f'Done. {total:,} new rows in {out}/')


if __name__ == '__main__':
    main()
