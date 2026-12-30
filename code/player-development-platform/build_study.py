"""Rebuild the bullpen study. Uses the standard library only (Python 3.10+)."""
import argparse, collections, csv, hashlib, random, json, math, statistics as st, unicodedata, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
PIN="f91e6ed4824ad5cdb75c3a5495d228294d91a184"
BASE=f"https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/{PIN}/csv/Lahman/"
FIRST,LAST,TEST=1970,2025,2015
KEYS=('G','GS','IPouts','ER','HR','BB','HBP','SO','BFP')
MODES=('carry','average','shift','ridge')
def rows(path):
    with path.open(encoding="utf-8-sig",newline="") as f: yield from csv.DictReader(f)
def save(path,records):
    rec=list(records)
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rec[0]),lineterminator='\n')
        w.writeheader();w.writerows(rec)
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if 'a'<=c<='z')
def rate(a):
    return 3*(13*a['HR']+3*(a['BB']+a['HBP'])-2*a['SO'])/a['IPouts']
def aggregate():
    people={r['playerID']:r for r in rows(DATA/'People.csv')}
    seasons=collections.defaultdict(collections.Counter)
    teams=collections.defaultdict(list)
    league=collections.defaultdict(collections.Counter)
    for r in rows(DATA/'Pitching.csv'):
        y=int(r['yearID'])
        if not FIRST<=y<=LAST or r['lgID'] not in ['AL','NL']:continue
        k=r['playerID'],y
        assert all(r[t] for t in KEYS)
        stats={t:int(r[t]) for t in KEYS}
        assert stats['G']>=stats['GS']>=0
        seasons[k].update(stats);league[y].update(stats)
        teams[k].append((int(r['stint']),r['teamID']))
    assert set(league)==set(range(FIRST,LAST+1))
    save(DATA/'league.csv',({'year':y,**{k:league[y][k] for k in KEYS}} for y in sorted(league)))
    def code(k):return '/'.join(dict.fromkeys(t for _,t in sorted(teams[k])))
    eligible=[]
    for key in sorted(seasons,key=lambda k:(k[1],k[0])):
        pid,y=key; a=seasons[key]
        if y>=LAST or a['GS']<10 or a['IPouts']<150 or 5*a['GS']<4*a['G']:continue
        fkey=(pid,y+1);b=seasons.get(fkey,{})
        person=people[pid]
        entry=dict(id=pid,name=(person['nameFirst']+' '+person['nameLast']).strip(),hand=person['throws'],year=y+1,fromTeam=code(key),toTeam=code(fkey))
        for prefix,t in [('a',a),('b',b)]:
            for col in KEYS:entry[prefix+col]=t.get(col,'')
        eligible.append(entry)
    save(DATA/'eligibility.csv',eligible)
    # A row here means the pitcher appears in the provided year window.
    # The original windows sometimes span several seasons or levels.
    xwalk=[]
    for r in rows(ROOT/'base'/'starter_to_reliever_cohort_60.csv'):
        start,end=map(int,r['seasons'].split('-'))
        ids=[i for i,p in people.items() if norm(p['nameFirst']+p['nameLast'])==norm(r['name']) and any((i,y) in seasons for y in range(start,end+1))]
        if r['name']=='Michael King':ids=['kingmi01'] # recorded as Mike King
        assert len(ids)==1,(r['name'],ids)
        i=ids[0];desc=[]
        for y in range(start,end+1):
            if (i,y) in seasons:
                p=seasons[i,y];desc.append(f"{y} {code((i,y))} {p['GS']}/{p['G']}")
        linked=[str(x['year']) for x in eligible if x['id']==i and start<int(x['year'])<=end and category(x)=='scored']
        xwalk.append(dict(originalId=r['pitcher_id'],pitcher=r['name'],seasons=r['seasons'],lahmanID=i,mlbStartsOverGames=' | '.join(desc),qualifyingOutcomeYear=';'.join(linked),interpretation='season roles overlap' if linked else 'different scope or criteria'))
    save(DATA/'legacy_crosswalk.csv',xwalk)
def category(row):
    if row['bG'] in ('',0):return 'absent'
    if 5*row['bGS']>row['bG']:return 'other'
    return 'short' if row['bIPouts']<60 else 'scored'
def season(t,league):
    lg=league['era'];fip=rate(t)+league['c'] if t['IPouts'] else None
    return {**t,'fip':fip,'era':27*t['ER']/t['IPouts'] if t['IPouts'] else None,'lg':lg}
def examples():
    league={}
    for r in rows(DATA/'league.csv'):
        a={k:int(r[k]) for k in KEYS};era=27*a['ER']/a['IPouts']
        league[int(r['year'])]={'era':era,'c':era-rate(a)}
    out=[]
    for r in rows(DATA/'eligibility.csv'):
        for k in KEYS:
            for prefix in ['a','b']:
                if r[prefix+k]!='':r[prefix+k]=int(r[prefix+k])
        yr=int(r['year'])
        def line(prefix,y):return season({k:r[prefix+k] for k in KEYS},league[y])
        a=line('a',yr-1);b=line('b',yr) if r['bG'] else None
        out.append(dict(id=r['id'],name=r['name'],hand=r['hand'],year=yr,fromTeam=r['fromTeam'],toTeam=r['toTeam'],a=a,b=b,group=category(r)))
    return out,league
def solve(matrix,rhs):
    m=[row[:]+[b] for row,b in zip(matrix,rhs)];n=len(m)
    for k in range(n):
        piv=max(range(k,n),key=lambda j:abs(m[j][k]));m[piv],m[k]=m[k],m[piv]
        if abs(m[k][k])<1e-12:raise ValueError('Singular fit')
        m[k]=[v/m[k][k] for v in m[k]]
        for j in range(n):
            if k!=j:
                q=m[j][k];m[j]=[v-q*y for v,y in zip(m[j],m[k])]
    return [r[-1] for r in m]
def features(a):
    """All features come from the first season. No realized bullpen workload."""
    return [a['fip']-a['lg'],100*a['SO']/a['BFP'],100*(a['BB']+a['HBP'])/a['BFP'],100*a['HR']/a['BFP'],math.log(a['BFP'])]
def fit(train):
    assert all(x['year']<TEST and x['group']=='scored' for x in train)
    f=[features(x['a']) for x in train]
    means=list(map(st.mean,zip(*f)));scales=list(map(st.pstdev,zip(*f)))
    z=[[(v-m)/s for v,m,s in zip(row,means,scales)] for row in f]
    y=[x['b']['fip']-x['a']['lg'] for x in train];avg=st.mean(y)
    cols=list(zip(*z))
    dot=lambda u,v:sum(a*b for a,b in zip(u,v))
    penalty=25.0
    beta=solve([[dot(u,v)+(penalty if i==j else 0.) for i,u in enumerate(cols)] for j,v in enumerate(cols)],
               [dot(u,[b-avg for b in y]) for u in cols])
    return dict(features=['Prior FIP minus league ERA','K%','BB + HBP %','HR/BF %','ln(BF)'],means=means,scales=scales,beta=beta,intercept=avg,penalty=penalty,
                average=st.mean(r['b']['fip'] for r in train),shift=st.mean(r['b']['fip']-r['a']['fip'] for r in train))
def predict(a,model):
    ridge=a['lg']+model['intercept']+sum(b*(v-m)/s for v,m,s,b in zip(features(a),model['means'],model['scales'],model['beta']))
    return dict(carry=a['fip'],average=model['average'],shift=a['fip']+model['shift'],ridge=ridge)
def score(test):
    def errors(k):
        d=[t['pred'][k]-t['b']['fip'] for t in test]
        return dict(rmse=math.sqrt(st.mean(x*x for x in d)),mae=st.mean(abs(x) for x in d),bias=st.mean(d))
    return {k:errors(k) for k in MODES}
def summarize(s):
    delta=[t['b']['fip']-t['a']['fip'] for t in s]
    return dict(n=len(s),unique=len({r['id'] for r in s}),lower=sum(d<0 for d in delta),higher=sum(d>0 for d in delta),median=st.median(delta),mean=st.mean(delta))
def bootstrap(test):
    """Resample pitchers, keeping repeated transitions together. Training is held fixed."""
    groups=collections.defaultdict(list)
    for r in test:
        groups[r['id']].append(tuple((r['pred'][k]-r['b']['fip'])**2 for k in ('ridge','average')))
    rng=random.Random(32025);pairs=list(groups.values());deltas=[]
    for _ in range(5000):
        group=[item for g in rng.choices(pairs,k=len(pairs)) for item in g]
        delta=math.sqrt(sum(z[0] for z in group)/len(group))-math.sqrt(sum(z[1] for z in group)/len(group))
        deltas.append(delta)
    deltas.sort()
    return [deltas[124],deltas[4874]]
def client():
    allrows,league=examples()
    scored=[t for t in allrows if t['group']=='scored']
    train=[t for t in scored if t['year']<TEST];test=[t for t in scored if t['year']>=TEST]
    train_ids={t['id'] for t in train}
    model=fit(train)
    for t in test:
        t['pred']=predict(t['a'],model)
        t['seen']=t['id'] in train_ids
    def view(x):return {k:v for k,v in x.items() if k not in ('group',)}
    def flat(t):
        a={k:v for k,v in t.items() if k not in ('a','b','pred','group')}
        for label in ['a','b']:
            for k,v in t[label].items():a[label+'_'+k]=v
        a['deltaFIP']=t['b']['fip']-t['a']['fip']
        a['seen']=t.get('seen','')
        for m in MODES:a['pred_'+m]=t.get('pred',{}).get(m,'')
        return a
    save(DATA/'transitions.csv',[flat(r) for r in scored])
    counts=dict(collections.Counter(x['group'] for x in allrows))
    thin=[t for t in allrows if t['group']=='short' and t['b']['IPouts']>0]
    strict=[t for t in scored if t['a']['GS']==t['a']['G'] and t['b']['GS']==0]
    check=dict(main=summarize(scored),pure=summarize(strict),forty=summarize([t for t in scored if t['b']['IPouts']>=120]),any=summarize(scored+thin),
               no2020=summarize([t for t in scored if t['year'] not in [2020,2021]]))
    report=dict(boot95=bootstrap(test),counts=counts,total=len(allrows),checks=check,fit=model,train=summarize(train),test=summarize(test),firstTest=TEST,scores=score(test),
                unseenScores=score([t for t in test if not t['seen']]),nUnseen=sum(not t['seen'] for t in test),shortNoOut=counts['short']-len(thin))
    (DATA/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    return dict(**report,rows=[view(t) for t in scored],small=[view(t) for t in allrows if t['group']=='short'])
def build_page(payload):
    markup=(ROOT/'src'/'study.html').read_text()
    output=markup.replace('/*__STYLE__*/',(ROOT/'src'/'style.css').read_text()).replace('/*__JS__*/',(ROOT/'src'/'study.js').read_text())
    output=output.replace('__PAYLOAD__',json.dumps(payload,separators=(',',':'),ensure_ascii=False,allow_nan=False).replace('<','\\u003c'))
    (ROOT/'public').mkdir(exist_ok=True)
    (ROOT/'public'/'bullpen-study.html').write_text(output)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--download',action='store_true',help='Fetch the pinned Lahman inputs and rebuild the eligibility file')
    ap.add_argument('--raw',action='store_true',help='Rebuild eligibility from local data/People.csv and Pitching.csv')
    ap.add_argument('--data-only',action='store_true')
    args=ap.parse_args()
    if args.download:
        for key in ('Pitching','People'):
            with urllib.request.urlopen(BASE+key+'.csv',timeout=90) as f:raw=f.read()
            if hashlib.sha256(raw).hexdigest()!=json.loads((DATA/'inputs.json').read_text())[key]:raise ValueError('Unexpected file '+key)
            (DATA/(key+'.csv')).write_bytes(raw)
    if args.raw or args.download:aggregate()
    out=client()
    if not args.data_only:build_page(out)
    print(out['counts'],out['checks'],out['test'],out['scores'])
if __name__=='__main__':main()
