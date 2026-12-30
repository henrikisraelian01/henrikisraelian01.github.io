"""Validate downloaded JSON and export regular-season leaderboards as CSV."""
import csv, hashlib, json, pathlib, collections, shutil, zipfile
from collect import ROOT, SPORTS, jobs, verify
OUT=ROOT/'export'
OUT.mkdir(exist_ok=True)
man=json.loads((ROOT/'download_manifest.json').read_text())
expected=set(jobs())
assert len(man)==len(expected)
assert set((m['year'],m['sport_id'],m['group']) for m in man)==expected
assert all('error' not in m for m in man)
meta=['player_id','player_name','season','sport_id','level','source_sport_abbreviation','game_type','reported_team_id','reported_team_name','reported_league_id','reported_league_name','numTeams','position']
groups=collections.defaultdict(list)
coverage=[]
keys=set()
for m in sorted(man,key=lambda m:(m['year'],m['sport_id'],m['group'])):
    y,s,g=m['year'],m['sport_id'],m['group']
    p=ROOT/'raw'/m['file']
    assert hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256']
    n,rows=verify(json.loads(p.read_text()),y,s,g)
    assert len(rows)==n==m['rows']
    cov=dict(season=y,sport_id=s,level=SPORTS[s],group=g,rows=n,unique_players=n,
             missing_age=0,missing_name=0,invalid_player_id=0,reported_mexican_league=0,missing_team=0,multi_team=0,missing_pa_or_bf=0,zero_pa_or_bf=0,ip_outs_discrepancies=0)
    for r in sorted(rows,key=lambda r:r['player']['id']):
        st=r['stat']
        key=(r['player']['id'],y,s,g)
        assert key not in keys; keys.add(key)
        d=dict(player_id=r['player']['id'],player_name=r['player'].get('fullName'),season=y,sport_id=s,
                level=SPORTS[s],source_sport_abbreviation=r['sport'].get('abbreviation'),
                game_type='R',reported_team_id=r.get('team',{}).get('id'),reported_team_name=r.get('team',{}).get('name'),
                reported_league_id=r.get('league',{}).get('id'),reported_league_name=r.get('league',{}).get('name'),
                numTeams=r.get('numTeams'),position=r.get('position',{}).get('abbreviation'))
        assert not set(d).intersection(st)
        d.update(st)
        if st.get('age') is None:cov['missing_age']+=1
        if not d['player_name']:cov['missing_name']+=1
        if d['player_id']<=0:
            cov['invalid_player_id']+=1;cov['unique_players']-=1
        if d['reported_league_id']==125:cov['reported_mexican_league']+=1
        if d['reported_team_id'] is None:cov['missing_team']+=1
        if (d['numTeams'] or 0)>1:cov['multi_team']+=1
        exposure=st.get('plateAppearances' if g=='hitting' else 'battersFaced')
        if exposure is None:cov['missing_pa_or_bf']+=1
        elif exposure==0:cov['zero_pa_or_bf']+=1
        if g=='pitching' and st.get('inningsPitched') is not None and st.get('outs') is not None:
            ip=str(st['inningsPitched']).split('.')
            if len(ip)!=2 or ip[1] not in ('0','1','2') or int(ip[0])*3+int(ip[1])!=st['outs']:
                cov['ip_outs_discrepancies']+=1
        groups[('MLB' if s==1 else 'MiLB',g)].append(d)
    coverage.append(cov)

def writecsv(path,rows,fields):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fields,extrasaction='raise')
        w.writeheader();w.writerows(rows)
    with path.open(encoding='utf-8-sig',newline='') as f:
        assert sum(1 for _ in csv.DictReader(f))==len(rows)

counts={}
for (scope,g),rows in sorted(groups.items()):
    fields=meta+['age']+sorted(set().union(*(r.keys() for r in rows))-set(meta)-{'age'})
    path=OUT/f'{scope}_{g}_2006-2026.csv'
    writecsv(path,rows,fields)
    counts[path.name]={'rows':len(rows),'players':len({r['player_id'] for r in rows if r['player_id']>0}),'columns':len(fields)}
    print(path.name,counts[path.name])
writecsv(OUT/'coverage.csv',coverage,list(coverage[0]))
writecsv(OUT/'source_manifest.csv',man,list(man[0]))
mi={r['player_id'] for (scope,g),rows in groups.items() if scope=='MiLB' for r in rows if r['player_id']>0}
ml={r['player_id'] for (scope,g),rows in groups.items() if scope=='MLB' for r in rows if r['player_id']>0}
minor_first={}; major_first={}
for (scope,g),rows in groups.items():
    dest=minor_first if scope=='MiLB' else major_first
    for r in rows:dest[r['player_id']]=min(dest.get(r['player_id'],10000),r['season'])
same_or_later=sum(major_first[p]>=minor_first[p] for p in mi&ml)
strictly_later=sum(major_first[p]>minor_first[p] for p in mi&ml)
summary=dict(total_rows=len(keys),queries=len(man),files=counts,minor_unique_players=len(mi),
             mlb_unique_players=len(ml),overlapping_player_ids=len(mi&ml),
             earliest_mlb_same_or_later_than_earliest_minor=same_or_later,
             earliest_mlb_strictly_later_than_earliest_minor=strictly_later,
             coverage_totals={k:sum(c[k] for c in coverage) for k in ('missing_age','missing_name','invalid_player_id','reported_mexican_league','missing_team','multi_team','missing_pa_or_bf','zero_pa_or_bf','ip_outs_discrepancies')},
             empty_queries=[c for c in coverage if c['rows']==0])
(OUT/'validation_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
for fname in ['collect.py','assemble.py']:shutil.copyfile(ROOT/fname,OUT/fname)
