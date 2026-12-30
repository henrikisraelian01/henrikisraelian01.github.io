"""Optional independent SQL and NumPy replication from the raw downloaded tables."""
from pathlib import Path
import csv,json,sqlite3
import numpy as np

ROOT=Path(__file__).resolve().parent
db=sqlite3.connect(':memory:')
db.execute('CREATE TABLE pitches(id TEXT,yr INTEGER,g INTEGER,gs INTEGER,outs INTEGER,er INTEGER,hr INTEGER,bb INTEGER,hbp INTEGER,k INTEGER,tbf INTEGER)')
with (ROOT/'data'/'Pitching.csv').open(encoding='utf-8-sig', newline='') as f:
    raw=csv.DictReader(f)
    fields='playerID yearID G GS IPouts ER HR BB HBP SO BFP'.split()
    db.executemany('INSERT INTO pitches VALUES(?,?,?,?,?,?,?,?,?,?,?)',([r[v] for v in fields] for r in raw if r['lgID'] in ('AL','NL') and 1970<=int(r['yearID'])<=2025))
sql="""
WITH league AS (
 SELECT yr,SUM(er)*27.0/SUM(outs) AS lg,
 SUM(27*er-39*hr-9*(bb+hbp)+6*k)*1.0/SUM(outs) AS adjust
 FROM pitches GROUP BY yr
), yrly AS (
 SELECT id, yr, SUM(g) games, SUM(gs) starts, SUM(outs) total_outs,
 SUM(k)*100.0/SUM(tbf) k_rate, SUM(bb+hbp)*100.0/SUM(tbf) free_rate,
 SUM(hr)*100.0/SUM(tbf) hr_rate, SUM(tbf) bf,
 SUM(39*hr+9*(bb+hbp)-6*k)*1.0/SUM(outs) AS component
 FROM pitches GROUP BY id,yr
)
SELECT a.id,b.yr,a.component+lg1.adjust,b.component+lg2.adjust,lg1.lg,
       a.k_rate,a.free_rate,a.hr_rate,a.bf
FROM yrly a JOIN yrly b ON b.yr=a.yr+1 AND b.id=a.id
JOIN league lg1 ON lg1.yr=a.yr JOIN league lg2 ON lg2.yr=b.yr
WHERE a.starts>=10 AND a.total_outs>=150 AND a.starts*1.0/a.games>=0.8
AND b.starts*1.0/b.games<=0.2 AND b.total_outs>=60
ORDER BY b.yr,a.id
"""
result=db.execute(sql).fetchall()
with (ROOT/'data'/'transitions.csv').open(encoding='utf-8') as f: derived=list(csv.DictReader(f))
assert [(r[0],r[1]) for r in result]==[(r['id'],int(r['year'])) for r in derived]
yr,a,b,lg,k,free,hr,bf=np.array([v[1:] for v in result],dtype=float).T
np.testing.assert_allclose(a,[float(r['a_fip']) for r in derived],atol=1e-10,rtol=0)
np.testing.assert_allclose(b,[float(r['b_fip']) for r in derived],atol=1e-10,rtol=0)
train=yr<=2014
X=np.array([a-lg,k,free,hr,np.log(bf)]).T
z=(X-X[train].mean(axis=0))/X[train].std(axis=0)
y=(b-lg)[train]
# An augmented least-squares fit, independent of the production linear solver.
beta=np.linalg.lstsq(np.vstack([z[train],5*np.eye(5)]),np.r_[y-y.mean(),np.zeros(5)],rcond=None)[0]
pred=z[~train]@beta+y.mean()+lg[~train]
np.testing.assert_allclose(pred,[float(t['pred_ridge']) for t in derived if t['pred_ridge']],atol=1e-10,rtol=0)
print('Independent SQL and least-squares verification passed for',len(result),'pairs and',len(pred),'forecasts')
