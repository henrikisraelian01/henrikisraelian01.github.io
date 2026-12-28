"""Download every public input the projects need, so anyone can rebuild the results from scratch.

    python get_data.py               # Lahman dump, payroll inputs and the Chadwick register
    python get_data.py --savant      # also pull Christian Scott's pitches from Baseball Savant (needs pybaseball)
    python get_data.py --retrosheet  # also pull the 2013-2026 Retrosheet files the arbitration database is built from (needs git)
    python get_data.py --snapshot    # also pull the public 2024-2026 Statcast copies for the full-season audit and the reliever model (needs git)

Everything comes from public GitHub repositories except the Savant export. Files that are already
present are skipped.
"""
import argparse, subprocess, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = 'https://raw.githubusercontent.com'
FILES = {
    HERE / 'montreal-study/data/lahman.sql': f'{RAW}/WebucatorTraining/lahman-baseball-mysql/master/updated-lahman-mysql.sql',
    **{HERE / f'salary-floor/data/{f}': f'{RAW}/markroepke/payroll_per_win/main/data/{f}'
       for f in ['payrolls_opening_day.csv', 'wins_by_season.csv', 'playoff_teams.csv']},
    **{HERE / f'statcast-audit/data/chadwick/people-{c}.csv': f'{RAW}/chadwickbureau/register/master/data/people-{c}.csv'
       for c in '0123456789abcdef'},
}


def fetch(path, url):
    if path.exists():
        print('have', path.relative_to(HERE)); return
    path.parent.mkdir(parents=True, exist_ok=True)
    print('get ', path.relative_to(HERE))
    urllib.request.urlretrieve(url, path)


def savant():
    from pybaseball import statcast_pitcher
    out = HERE / 'statcast-audit/data/savant_data.csv'
    if out.exists():
        print('have', out.relative_to(HERE)); return
    import pandas as pd
    d = pd.concat([statcast_pitcher('2024-03-20', '2024-10-01', 681035), statcast_pitcher('2026-03-20', '2026-10-01', 681035)])
    d = d[d.game_type == 'R']
    d.to_csv(out, index=False)
    print(f'saved {len(d):,} pitches. The published audit used 2,753, and Savant revises data from time to time')


def retrosheet():
    """Event and roster files for 2013-2026 from the Chadwick Bureau's Retrosheet mirror (about 400 MB)."""
    out = HERE / 'arbitration/data/retrosheet'
    if (out / 'seasons' / '2026').exists():
        print('have', out.relative_to(HERE)); return
    print('get ', out.relative_to(HERE))
    subprocess.run(['git', 'clone', '--depth', '1', '--filter=blob:none', '--sparse',
                    'https://github.com/chadwickbureau/retrosheet', str(out)], check=True)
    subprocess.run(['git', '-C', str(out), 'sparse-checkout', 'set', *[f'seasons/{y}' for y in range(2013, 2027)]], check=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--savant', action='store_true')
    ap.add_argument('--retrosheet', action='store_true')
    ap.add_argument('--snapshot', action='store_true')
    a = ap.parse_args()
    for p, u in FILES.items():
        fetch(p, u)
    if a.savant:
        savant()
    if a.retrosheet:
        retrosheet()
    if a.snapshot:
        subprocess.run(['python', str(HERE / 'statcast-league' / 'fetch_snapshot.py'), '--all-seasons'], check=True)
