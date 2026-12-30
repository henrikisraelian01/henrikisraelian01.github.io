"""Fetch season-level public MLB Stats API data, one request per season/level/group.
No FanGraphs data or paid credentials are used. Run from this directory.
"""
import csv,concurrent.futures as cf,hashlib,json,pathlib,subprocess,time,urllib.parse,random
ROOT=pathlib.Path(__file__).resolve().parent
BASE='https://statsapi.mlb.com/api/v1/stats'
YEAR0=2006;YEAR1=2026
SPORTS={1:'MLB',11:'AAA',12:'AA',13:'High-A',14:'Single-A',15:'Short-season A',16:'Rookie'}
FIELDS='stats,type,displayName,group,totalSplits,splits,season,stat,age,gamesPlayed,gamesStarted,gamesPitched,plateAppearances,atBats,runs,hits,doubles,triples,homeRuns,strikeOuts,baseOnBalls,intentionalWalks,hitByPitch,hitBatsmen,stolenBases,caughtStealing,groundIntoDoublePlay,sacBunts,sacFlies,catchersInterference,totalBases,avg,obp,slg,ops,babip,rbi,battersFaced,outs,earnedRuns,inningsPitched,era,whip,groundOuts,airOuts,numberOfPitches,strikes,wins,losses,saves,holds,blownSaves,completeGames,shutouts,wildPitches,balks,player,id,fullName,team,name,league,sport,position,abbreviation,numTeams'
def params(y,s,g,offset=None,limit=5000):
 p=dict(stats='season',group=g,sportIds=s,season=y,gameType='R',playerPool='ALL',limit=limit,fields=FIELDS)
 if offset is not None:p['offset']=offset
 return BASE+'?'+urllib.parse.urlencode(p,safe=',')
def verify(data,y,s,g):
 stats=data.get('stats',[])
 assert len(stats)==1,(y,s,g,'response stats array',len(stats))
 d=stats[0];assert d['group']['displayName']==g
 rows=d.get('splits',[]);n=int(d['totalSplits'])
 keys=set()
 for r in rows:
  assert int(r['season'])==y and int(r['sport']['id'])==s,(y,s,g,'scope mismatch',r.get('season'),r.get('sport'))
  pid=int(r['player']['id']);assert pid not in keys,(y,s,g,'duplicate player key',pid);keys.add(pid)
  assert isinstance(r['stat'],dict) and r['stat'].get('gamesPlayed',0)>=0
 return n,rows
def fetch(job):
 y,s,g=job;key=f'{y}_{s}_{g}';path=ROOT/'raw'/f'{key}.json';url=params(y,s,g)
 if path.exists():
  try:
   total,rows=verify(json.loads(path.read_text()),y,s,g)
   assert len(rows)==total
   return dict(year=y,sport_id=s,group=g,rows=total,url=url,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),file=path.name,attempt='cached')
  except Exception:pass
 for attempt in range(4):
  try:
   temp=path.with_suffix('.part')
   r=subprocess.run(['curl','-fLsS','--compressed','--connect-timeout','25','--max-time','180',url,'-o',str(temp)],capture_output=True,text=True)
   if r.returncode:raise RuntimeError(r.stderr[-150:])
   data=json.loads(temp.read_text());total,rows=verify(data,y,s,g)
   assert len(rows)==total,(y,s,g,'incomplete',len(rows),total)
   temp.replace(path)
   print(f'PASS {y} {SPORTS[s]} {g}: {total:,}',flush=True)
   return dict(year=y,sport_id=s,group=g,rows=total,url=url,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),file=path.name,attempt=attempt+1)
  except Exception as e:
   print(f'RETRY {key}: {str(e)[:240]}',flush=True)
   time.sleep(2+2**attempt+random.random())
 return dict(year=y,sport_id=s,group=g,error='download or validation did not complete',url=url)
def jobs():
 for y in range(YEAR0,YEAR1+1):
  # 2020 minors cancelled; legacy Class A Short Season existed through 2019.
  sports=[1]+([] if y==2020 else [11,12,13,14,16]+([15] if y<2020 else []))
  for s in sports:
   for g in ['hitting','pitching']:yield (y,s,g)
if __name__=='__main__':
 todo=list(jobs())
 with cf.ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(fetch,todo))
 manifest=ROOT/'download_manifest.json';manifest.write_text(json.dumps(results,indent=2))
 print('END',len(results),'jobs',sum('error' not in x for x in results),'complete',sum(x.get('rows',0) for x in results),'rows',flush=True)
 print('failed',[x for x in results if 'error' in x],flush=True)
