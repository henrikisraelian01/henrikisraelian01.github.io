"""Spot-check MLB Stats API totals against the corrected v3.3.1's Lahman-derived transition extract."""
import csv,io,zipfile,pathlib,json
from collect import ROOT
import sys
project=pathlib.Path(sys.argv[1])
def read(z,suffix):
    f=next(n for n in z.namelist() if n.endswith(suffix))
    return list(csv.DictReader(io.StringIO(z.read(f).decode('utf-8-sig'))))
with zipfile.ZipFile(project) as z:
    ids={d['pitcher']:int(d['mlbam_id']) for d in read(z,'/data/arsenal/arsenal_summary.csv')}
    peer_pairs=[r for r in read(z,'/data/transitions.csv') if r['name'] in ids]
result=[]
fields={'G':'gamesPlayed','GS':'gamesStarted','IPouts':'outs','ER':'earnedRuns','HR':'homeRuns','BB':'baseOnBalls','HBP':'hitBatsmen','SO':'strikeOuts','BFP':'battersFaced'}
for pair in peer_pairs:
    name=pair['name'];pid=ids[name]
    for prefix,year in [('a',int(pair['year'])-1),('b',int(pair['year']))]:
        src=json.loads((ROOT/'raw'/f'{year}_1_pitching.json').read_text())['stats'][0]['splits']
        records=[r for r in src if r['player']['id']==pid]
        assert len(records)==1
        stat=records[0]['stat']
        for field,api_field in fields.items():
            orig=int(float(pair[f'{prefix}_{field}']))
            val=stat.get(api_field)
            result.append(dict(player_id=pid,player_name=name,season=year,metric=api_field,v3_3_1_lahman=orig,stats_api=val,match=orig==val))
out=ROOT/'export'/'v3_3_1_spot_check.csv'
with out.open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,list(result[0]));w.writeheader();w.writerows(result)
print('Comparisons:',len(result),'Matches:',sum(r['match'] for r in result))
for r in result:
    if not r['match']:print(r)
