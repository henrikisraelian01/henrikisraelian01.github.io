"""Collect every table behind the Montreal study into one SQLite file (montreal.sqlite)."""
import sqlite3, pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent
con = sqlite3.connect(HERE / 'montreal.sqlite')
for name in ['expos_seasons', 'payroll_ranks', 'curves', 'new_parks', 'markets', 'mlb_markets', 'forbes_2026', 'cost_benchmark']:
    pd.read_csv(HERE / f'{name}.csv').to_sql(name, con, if_exists='replace', index=False)
ex = pd.DataFrame([
    (2014, 'New York Mets', None, None, 96350, 'CBC, March 2015 (two-game total)'),
    (2015, 'Cincinnati Reds', 46314, 50231, 96545, 'TSN / Canadian Press, April 3-4, 2015'),
    (2016, 'Boston Red Sox', 52682, 53420, 106102, 'CBS Sports, April 2016'),
    (2017, 'Pittsburgh Pirates', 43180, 52202, 95382, 'ESPN box scores, March 31 and April 1, 2017'),
    (2018, 'St. Louis Cardinals', 25335, 25636, 50971, 'CBC (game 1); game 2 derived from the 11-game total in CTV, March 26, 2019'),
    (2019, 'Milwaukee Brewers', 24482, None, None, 'CTV / Canadian Press, March 26, 2019 (game 1)')],
    columns=['year', 'opponent', 'game1', 'game2', 'total', 'source'])
ex.to_sql('exhibitions', con, if_exists='replace', index=False)
print({r[0]: con.execute(f'SELECT COUNT(*) FROM "{r[0]}"').fetchone()[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")})
