"""Load selected Lahman tables from the Webucator MySQL dump into SQLite."""
import re, sqlite3, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
SRC = HERE / 'data' / 'lahman.sql'          # updated-lahman-mysql.sql from the Webucator repository (see README)
OUT = HERE / 'lahman.sqlite'
KEEP = ['teams', 'salaries', 'homegames', 'parks', 'teamsfranchises']
sql = open(SRC, encoding='utf-8', errors='replace').read()

def columns(t):
    m = re.search(r"CREATE TABLE `?%s`? \((.*?)\n\)" % t, sql, re.S)
    cols = []
    for line in m.group(1).split('\n'):
        line = line.strip()
        mm = re.match(r"`?([A-Za-z0-9_.]+)`?\s", line)
        if mm and not line.upper().startswith(('PRIMARY', 'KEY', 'UNIQUE', 'CONSTRAINT', 'INDEX', 'FOREIGN')):
            cols.append(mm.group(1))
    return cols

def rows(t):
    for m in re.finditer(r"INSERT INTO `%s`(?: \([^)]*\))? VALUES\s*(.*?);\n" % t, sql, re.S):
        body = m.group(1); i = 0; n = len(body)
        while i < n:
            if body[i] != '(':
                i += 1; continue
            i += 1; vals = []; cur = ''; inq = False; quoted = False
            while i < n:
                c = body[i]
                if inq:
                    if c == '\\' and i + 1 < n:
                        cur += body[i + 1]; i += 2; continue
                    if c == "'":
                        if i + 1 < n and body[i + 1] == "'":
                            cur += "'"; i += 2; continue
                        inq = False; i += 1; continue
                    cur += c; i += 1; continue
                if c == "'":
                    inq = True; quoted = True; i += 1; continue
                if c in ',)':
                    v = cur.strip()
                    if quoted: vals.append(cur)
                    elif v.upper() == 'NULL' or v == '': vals.append(None)
                    else:
                        try: vals.append(int(v))
                        except ValueError:
                            try: vals.append(float(v))
                            except ValueError: vals.append(v)
                    cur = ''; quoted = False; i += 1
                    if c == ')': break
                    continue
                cur += c; i += 1
            yield vals

con = sqlite3.connect(OUT)
for t in KEEP:
    cols = columns(t)
    con.execute(f'DROP TABLE IF EXISTS {t}')
    con.execute(f'CREATE TABLE {t} ({", ".join(chr(34)+c+chr(34) for c in cols)})')
    data = list(rows(t))
    bad = [r for r in data if len(r) != len(cols)]
    assert not bad, (t, len(cols), bad[:2])
    con.executemany(f'INSERT INTO {t} VALUES ({",".join("?"*len(cols))})', data)
    print(t, len(cols), 'cols', len(data), 'rows')
con.commit()
print(con.execute('SELECT MIN(yearID), MAX(yearID) FROM teams').fetchone(), con.execute('SELECT MIN(yearID), MAX(yearID) FROM salaries').fetchone())
print(con.execute("SELECT yearID, teamID, W, L, attendance, park FROM teams WHERE franchID='WSN' ORDER BY yearID LIMIT 3").fetchall())
