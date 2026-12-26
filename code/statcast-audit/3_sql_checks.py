import sqlite3, pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent
OUT = str(HERE / 'output') + '/'
c = pd.read_csv(OUT + 'scott_statcast_clean.csv', low_memory=False)
con = sqlite3.connect(OUT + 'scott_statcast.sqlite')
c.to_sql('pitches', con, if_exists='replace', index=False)
Q = {
'duplicates': """SELECT game_pk, at_bat_number, pitch_number, COUNT(*) AS n
FROM pitches
GROUP BY game_pk, at_bat_number, pitch_number
HAVING COUNT(*) > 1;""",
'totals': """SELECT game_year,
       COUNT(DISTINCT game_pk)                                   AS games,
       SUM(events IN ('strikeout', 'strikeout_double_play'))     AS k,
       SUM(events IN ('walk', 'intent_walk'))                    AS bb,
       SUM(events IS NOT NULL)                                   AS pa,
       ROUND(100.0 * SUM(events IN ('strikeout', 'strikeout_double_play'))
             / SUM(events IS NOT NULL), 1)                       AS k_pct
FROM pitches
GROUP BY game_year;""",
'spin_gaps': """SELECT game_date, home_team,
       SUM(release_spin_rate IS NULL AND release_speed IS NOT NULL) AS no_spin,
       COUNT(*)                                                     AS pitches
FROM pitches
GROUP BY game_pk
HAVING no_spin > 0
ORDER BY game_date;""",
}
for k, q in Q.items():
    print('---', k); print(pd.read_sql(q, con).to_string(index=False))
