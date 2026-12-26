"""Run queries.sql against montreal.sqlite and print each result."""
import sqlite3, pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent
con = sqlite3.connect(HERE / 'montreal.sqlite')
for q in [x.strip() for x in open(HERE / 'queries.sql').read().split(';') if x.strip()]:
    title = q.splitlines()[0]
    print('\n' + title); print(pd.read_sql(q, con).to_string(index=False))
