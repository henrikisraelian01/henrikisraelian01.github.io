// ====================================================================================================
// 3.5 development planning and decision support. Loaded after prospects.js and shares its helpers.
// Data come from development.py through D.dev.
// ====================================================================================================
const RISK_KEYS=['exit','decline','breakout'];
const RISK_TXT={exit:'No recorded appearance next season',decline:'Production falls next season',breakout:'Breaks out next season'};
const METRIC_DIR={h:{k:-1,bb:1,iso:1},p:{k:1,bb:-1,hr:-1}};
const METRIC_NAME={h:{k:'Strikeout rate',bb:'Walk rate',iso:'Isolated power'},p:{k:'Strikeout rate',bb:'Walk rate',hr:'Home runs per batter faced'}};
const METRIC_PCT={h:{k:0,bb:1,iso:2},p:{k:0,bb:1,hr:3}};
const PW_STATES=['No recorded appearance','Same level or lower','Up one level','Up two or more','MLB'];
const PW_COL=['#c4cccb','#9fb3af','#5f8f95','#257de0','#0b303b'];
const LINE_COL=['#257de0','#f47230','#00b894','#f2a600','#ee7fac','#008a17'];
const POS_ROWS={h:['C','MI','CI','OF','DH'],p:['SP','RP']};
const SLOTS={C:1,MI:2,CI:2,OF:3,DH:1,SP:5,RP:7};
const MONTHS=['April','May','June','July','August','September'];
const fmtMetric=(m,v)=>m==='iso'?r3(v):rate(v);
const cap1=t=>t.charAt(0).toUpperCase()+t.slice(1);

function riskOf(r){const o={};if(r.rk)RISK_KEYS.forEach((k,i)=>{if(r.rk[i]!=null)o[k]=r.rk[i]/1e3});return o}
function riskBase(k,key){const m=D.dev.models[k][key];return m?m.rate:null}
function defText(k,key){
 const b=D.dev.definitions.breakout[k],dc=D.dev.definitions.decline[k];
 if(key==='exit')return 'the MLB and affiliated minor league season totals show no game, plate appearance or batter faced for the player the following year. A missing appearance alone cannot establish roster status';
 if(key==='decline')return k==='h'?'his OPS+ falls '+(-dc)+' or more points the next season, among players with 150 or more plate appearances in both seasons':'his K−BB% falls '+(-dc)+' or more points against his league the next season, among pitchers with 150 or more batters faced in both seasons';
 return k==='h'?'a hitter below '+b.below+' OPS+ reaches '+b.reach+' or better, up at least '+b.gain+' points, over '+b.n+' or more plate appearances at the same or a higher level':'a pitcher less than '+b.below+' points of K−BB% above his league reaches '+b.reach+' or more, up at least '+b.gain+' points, over '+b.n+' or more batters faced at the same or a higher level';
}

// ---------- historical test lines for flags ----------
function fmtOutcome(o,x,signed){
 if(x==null||!isFinite(x))return '—';
 const s=signed?(x>0?'+':x<0?'−':''):'',a=signed?Math.abs(x):x;
 if(['mlb2','moved_up','exit'].includes(o)||o.startsWith('still'))return signed?s+f1(100*a)+' points':rate(a);
 if(o==='babip_change')return s+(1000*a).toFixed(0)+(signed?' points':' points of BABIP');
 if(o==='hr_change')return s+f1(100*a,2)+' points';
 if(o==='era_change')return s+f1(a,2)+' runs';
 if(o==='abs_change')return s+f1(a,1)+' points';
 return s+f1(a,3);
}
function flagVal(k,code){return (D.dev.flagval[k]||[]).filter(v=>v.code===code)}
function valSentence(v){
 const signedOutcome=['babip_change','hr_change','era_change'].includes(v.outcome);
 const show=x=>signedOutcome?fmtOutcome(v.outcome,x,true):fmtOutcome(v.outcome,x,false);
 return cap1(v.label)+': '+show(v.flagged)+' for flagged players against '+show(v.others)+' for similar players without the flag ('+fmtOutcome(v.outcome,v.diff,true)+', 95% range '+fmtOutcome(v.outcome,v.lo,true)+' to '+fmtOutcome(v.outcome,v.hi,true)+').';
}
function verdictTag(v,short){return '<span class="badge '+(v==='Supported'?'':v==='Contradicted'?'bad':'n')+'">'+(short?(v==='Supported'?'Holds up':v==='Contradicted'?'Contradicted':'Not clear'):(v==='Supported'?'Holds up in past seasons':v==='Contradicted'?'Contradicted by past seasons':'Past seasons are not clear'))+'</span>'}

// ---------- profile: risk and pathways ----------
function riskCard(){
 const r=sel(),R=riskOf(r),k=r.k;
 const why=key=>r.vet?'Not estimated for MLB veterans.':r.early?'Not estimated for players whose careers began before 2006.':key==='decline'?'Needs 150 or more '+unitLong(k)+' at his top level in 2026.':key==='breakout'?(r.nt<150?'Needs 150 or more '+unitLong(k)+' at his top level in 2026.':'Only estimated for players below the breakout line. His 2026 production is already above it.'):'Not estimated.';
 const title={exit:'No recorded appearance in 2027',decline:'His production drops off',breakout:'His production jumps'};
 $('p-risk').innerHTML=RISK_KEYS.map(key=>{const v=R[key];if(v==null)return '<div class="rbox na"><div class="over">'+RISK_TXT[key]+'</div><div class="big">No estimate</div><p>'+why(key)+'</p></div>';
  const b=riskBase(k,key);return '<div class="rbox"><div class="over">'+RISK_TXT[key]+'</div><h3>'+title[key]+'</h3><div class="big">'+rate(v)+'</div>'+bar01(v,null,null,b)+'<p>Dashed line: '+rate(b)+', the rate among all players the model was fit on.</p></div>'}).join('');
 const e=D.dev.eval[k];
 $('p-risk-note').textContent='Appearance measure: '+defText(k,'exit')+'. Production falls: '+defText(k,'decline')+'. Breaks out: '+defText(k,'breakout')+'. Each model was tested on 2021–2025 seasons it never saw (AUC '+e.exit.test.auc.model.toFixed(2)+', '+e.decline.test.auc.model.toFixed(2)+' and '+e.breakout.test.auc.model.toFixed(2)+'; the Validation page has the details).';
}
function pathwayRows(r){const [ab,tr]=r.tg||[null,null];if(ab==null||tr==null)return null;return D.dev.pathways[r.k][r.lv+'|'+ab+'|'+tr]||null}
function pathwaysCard(){
 const r=sel(),P=pathwayRows(r),k=r.k,TIER=['bottom third','middle third','top third'];
 $('pw-legend').innerHTML=PW_STATES.map((t,i)=>'<span><span class="sw" style="background:'+PW_COL[i]+'"></span>'+t+'</span>').join('');
 if(!P){$('pw-chart').innerHTML='<p class="note">Fewer than 40 players from 2006–2016 match his level, age for level and production tier, so there is no pathway table for him.</p>';$('pw-note').textContent=''}
 else{
  const W=boxW('pw-chart',520,640),L=W<480?70:96,rowH=34,Hh=3*rowH+30,x=lin(0,1,L,W-10);let s='<svg viewBox="0 0 '+W+' '+Hh+'" role="img" aria-label="Where similar players were later">';
  P.slice(1).forEach((cnt,i)=>{const tot=cnt.reduce((a,b)=>a+b,0)||1;let acc=0;const y=i*rowH+6;s+='<text class="axislabel" x="'+(L-8)+'" y="'+(y+17)+'" text-anchor="end">+'+(i+1)+' season'+(i?'s':'')+'</text>';
   cnt.forEach((c,j)=>{const w=c/tot,x0=x(acc),x1=x(acc+w);if(w>0)s+='<rect data-tip="'+i+'|'+j+'" x="'+x0+'" y="'+y+'" width="'+Math.max(0,x1-x0-2)+'" height="24" rx="3" fill="'+PW_COL[j]+'"/>'+(w>=0.09?'<text x="'+((x0+x1)/2)+'" y="'+(y+16)+'" text-anchor="middle" font-size="11.5" font-weight="700" fill="'+(j>=3?'#fff':'#0b303b')+'" pointer-events="none">'+Math.round(100*w)+'%</text>':'');acc+=w})});
  for(const t of [0,.25,.5,.75,1])s+='<text class="charttext" x="'+x(t)+'" y="'+(Hh-4)+'" text-anchor="middle" font-size="10">'+100*t+'%</text>';
  $('pw-chart').innerHTML=s+'</svg>';
  hover($('pw-chart'),t=>{const [i,j]=t.split('|').map(Number),cnt=P[i+1],tot=cnt.reduce((a,b)=>a+b,0);return '<b>'+(i+1)+' season'+(i?'s':'')+' later</b><br>'+PW_STATES[j]+': '+cnt[j]+' of '+tot+' ('+Math.round(100*cnt[j]/tot)+'%)'});
  $('pw-note').textContent='Based on '+num(P[0])+' players from 2006–2016 at '+LV[r.lv]+', '+BINS[r.tg[0]].replace('younger','years younger').replace('older','years older')+' than the level and in the '+TIER[r.tg[1]]+' for production at the level, as he is. The chart uses the highest level with a recorded appearance. A gap does not establish that the player left baseball. Rookie to Single-A counts as one step.';
 }
 // comparables' paths
 const C=compsOf(r).filter(c=>c.path);
 if(!C.length){$('pw-comps').innerHTML='<p class="note">No comparables for this player.</p>';return}
 const W=boxW('pw-comps',520,640),L=60,R=16,T=10,rowH=26,levels=[6,5,4,3,2,1,0,-1],Hh=T+levels.length*rowH+26,x=lin(0,5,L,W-R),y=st=>T+levels.indexOf(st)*rowH+rowH/2;
 let s='<svg viewBox="0 0 '+W+' '+Hh+'" role="img" aria-label="Comparables, season by season">';
 levels.forEach(l=>{s+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+y(l)+'" y2="'+y(l)+'" stroke="var(--grid)"/><text class="axislabel" x="'+(L-8)+'" y="'+(y(l)+4)+'" text-anchor="end" font-size="11">'+(l===-1?'No game':l===6?'MLB':LVS[l])+'</text>'});
 for(let o=0;o<=5;o++)s+='<text class="charttext" x="'+x(o)+'" y="'+(Hh-6)+'" text-anchor="middle" font-size="10.5">'+(o?'+'+o:'then')+'</text>';
 C.forEach((c,i)=>{const pts=[[0,c.lv]].concat(c.path.map((st,j)=>[j+1,st])).filter(p=>p[1]!=null);const d=pts.map((p,j)=>(j?'L':'M')+x(p[0]).toFixed(1)+' '+(y(p[1])+(i-2.5)*3).toFixed(1)).join(' ');
  s+='<g data-tip="'+i+'"><path d="'+d+'" fill="none" stroke="'+LINE_COL[i]+'" stroke-width="2.2" stroke-linejoin="round"/>'+pts.map(p=>'<circle cx="'+x(p[0])+'" cy="'+(y(p[1])+(i-2.5)*3)+'" r="3.2" fill="'+LINE_COL[i]+'"/>').join('')+'</g>';
});
 $('pw-comps').innerHTML=s+'</svg><p class="legend small">'+C.map((c,i)=>'<span><span class="sw" style="background:'+LINE_COL[i]+'"></span>'+esc(c.name)+' '+c.season+'</span>').join('')+'</p>';
 hover($('pw-comps'),i=>{const c=C[+i];const st=c.path.map((v,j)=>(c.season+j+1)+': '+(v==null?'no data':v===-1?'no recorded appearance':v===6?'MLB':LVS[v])).join('<br>');$('pw-cap').textContent=c.name+' ('+c.season+', '+LV[c.lv]+')';return '<b>'+esc(c.name)+'</b> '+c.season+' '+LV[c.lv]+'<br>'+st});
}

// ---------- simulation of a changed line ----------
function rawLine(r){const t=r.top||{};return r.k==='h'?{k:t.k,bb:t.bb,iso:t.iso,babip:t.babip,obp:t.obp,slg:t.slg}:{k:t.k,bb:t.bb,hr:t.hr,fip:t.fip,ip:t.ip,n:t.n}}
function lgAt(k,lv){const L=LL[k][CUR*10+lv];if(!L)return null;return k==='h'?{k:L[2]/1e3,bb:L[3]/1e3,iso:L[4]/1e3,babip:L[5]/1e3,obp:L[6]/1e3,slg:L[7]/1e3}:{k:L[2]/1e3,bb:L[3]/1e3,hr:L[4]/1e3,gb:L[5]/1e3,era:L[6]/100}}
// The marks the model would see if he posted his 2026 rates plus the changes in ch, over n PA or BF at level lv.
// OPS follows from the changes to first order: SLG rises one for one with ISO, each strikeout turned into a ball
// in play adds his BABIP to OBP and SLG, and each extra walk adds to OBP. FIP is recomputed for pitchers.
function simOverride(r,ch,lv,n){
 const k=r.k,raw=rawLine(r),L=lgAt(k,lv),Rk=D.meta.reliability[k],sh=(idx,key)=>(n*idx+Rk[key].k0*100)/(n+Rk[key].k0),perf={};
 if(raw.k==null||raw.bb==null||!L)return null;
 if(k==='h'){
  if(raw.iso==null||raw.obp==null||raw.slg==null)return null;
  const babip=raw.babip??L.babip,dOps=(ch.iso||0)-2*(ch.k||0)*babip+(ch.bb||0)*(1-raw.obp);
  perf.k_top=sh(100*(raw.k+(ch.k||0))/L.k,'k');perf.bb_top=sh(100*(raw.bb+(ch.bb||0))/L.bb,'bb');perf.iso_top=sh(100*(raw.iso+(ch.iso||0))/L.iso,'iso');
  perf.babip_top=sh(100*babip/L.babip,'babip');perf.ops_top=sh(100*(raw.obp+raw.slg+dOps)/(L.obp+L.slg),'ops');perf.ops_all=perf.ops_top;
 }else{
  if(raw.hr==null||raw.fip==null)return null;
  const bfip=raw.ip>0?raw.n/raw.ip:4.3,fip=raw.fip+(13*(ch.hr||0)+3*(ch.bb||0)-2*(ch.k||0))*bfip;
  perf.k_top=sh(100*(raw.k+(ch.k||0))/L.k,'k');perf.bb_top=sh(100*(raw.bb+(ch.bb||0))/L.bb,'bb');perf.hr_top=sh(100*Math.max(0,raw.hr+(ch.hr||0))/L.hr,'hr');perf.fip_top=sh(100*fip/L.era,'fip');
 }
 const ar=(r.ar2??0)-((lgAge(k,lv)??0)-(lgAge(k,r.lv)??0));
 return {lv,ar,nt:n,na:n,perf,step:r.sx[PERF[k].length+1]+(lv-r.lv)};
}
// The change is measured between two simulated lines (with and without it) and then added to his real estimate on the
// log-odds scale, so every row starts from the estimate shown on his profile.
const logit=p=>Math.log(Math.max(1e-6,p)/Math.max(1e-6,1-p)),expit=z=>1/(1+Math.exp(-z));
function simDelta(r,ch,lv,n,a0){const a=a0||simOverride(r,{},r.lv,n),b=simOverride(r,ch,lv,n);if(!a||!b)return null;const out={};for(const key of OUTS)if(r.p[key]){const d=score(r,key,b).eta-score(r,key,a).eta;out[key]={base:r.p[key].p,now:expit(logit(r.p[key].p)+d)}}return out}
// share of same-level season pairs with a change at least this size in the direction asked
function commonness(k,m,lv,x){
 const C=D.dev.changes[k][m]&&D.dev.changes[k][m][String(lv)];if(!C||!x)return null;const q=C.q;
 let F;if(x<=q[0])F=0.01*(x<q[0]?0.5:1);else if(x>=q[98])F=0.99+(x>q[98]?0.005:0);else{let i=0;while(q[i+1]<x)i++;F=(i+1+(x-q[i])/((q[i+1]-q[i])||1))/100}
 return x>0?1-F:F;
}
function nextLevel(lv){return lv===0?2:Math.min(5,lv+1)}

// ---------- development plan ----------
function planTarget(r){if(r.inMLB||r.lv===5)return 5;if(r.p.next&&r.p.next.p>=0.5)return nextLevel(r.lv);return r.lv}
function benchRate(k,m,lv){const Bq=D.dev.bench[k][m]&&D.dev.bench[k][m][String(lv)];if(!Bq)return null;const p=METRIC_DIR[k][m]>0?D.dev.bench_pct:100-D.dev.bench_pct;return Bq[p/5-1]}
function nEval(k,m){const R=D.meta.reliability[k][m];return Math.min(450,Math.max(150,Math.round(R?R.k0:200)))}
function paceOf(r){const def=r.k==='h'?D.dev.pace.h:D.dev.pace[r.pos==='SP'?'SP':'RP'];const n=r.na>=150?Math.min(r.na,def*1.15):def;return n/5.5}
function whenAt(n,pace){const m=n/pace;if(m>5.6)return 'not until 2028 at his 2026 pace';const i=Math.floor(m),f=m-i;return (f<1/3?'early ':f<2/3?'mid-':'late ')+MONTHS[Math.min(5,i)]}
function mainOutcome(r){if(r.lv>=4)return r.p.mlb2?'mlb2':'sustain';return r.p.next?'next':'sustain'}
function objectives(r){
 const k=r.k,tl=planTarget(r),out=[];
 for(const m of Object.keys(METRIC_DIR[k])){
  const pcv=r.pc[METRIC_PCT[k][m]],cur=rawLine(r)[m],b=benchRate(k,m,tl);if(cur==null||b==null)continue;
  const dir=METRIC_DIR[k][m],gap=b-cur,below=dir>0?cur<b:cur>b;if(!below)continue;
  const n=Math.max(nEval(k,m),150),ch={};ch[m]=gap;const eff=simDelta(r,ch,tl,n,simOverride(r,{},tl,n));
  const dec=pcv==null?null:Math.min(9,Math.floor(pcv/10)),A=D.dev.achieve[k][m]&&D.dev.achieve[k][m][String(r.lv)],ach=A&&dec!=null?A[dec]:null;
  const bv=(D.dev.benchval[k]||[]).find(v=>v.metric===m);
  out.push({m,name:METRIC_NAME[k][m],pcv,cur,b,gap,n,eff,ach:ach&&ach[1]!=null?{p:ach[1],n:ach[0]}:null,bv,tl});
 }
 const mo=mainOutcome(r);out.forEach(o=>{o.gain=o.eff&&o.eff[mo]?o.eff[mo].now-o.eff[mo].base:0});
 return out.sort((a,b)=>b.gain-a.gain).slice(0,3);
}
function eta(r){const all=compsOf(r),C=all.filter(c=>c.first!=null&&c.first>=c.season),yrs=C.map(c=>Math.max(1,c.first-c.season)).sort((a,b)=>a-b);return {reached:C.length,of:all.length,med:yrs.length?yrs[Math.floor((yrs.length-1)/2)]:null}}
function milestones(r,O){
 const k=r.k,tl=planTarget(r),pace=paceOf(r),out=[];
 const assign=r.inMLB?'Competes for an MLB role in spring training ('+pct(r.p.sustain?.p)+' chance of sustained MLB time within three seasons)':r.lv===5&&r.p.mlb2&&r.p.mlb2.p>=0.5?'Opens 2027 at Triple-A as an MLB call-up candidate ('+pct(r.p.mlb2.p)+' chance of reaching MLB within two seasons)':tl>r.lv?'Opens 2027 at '+LV[tl]+' ('+pct(r.p.next.p)+' chance of a higher level next season)':'Starts 2027 back at '+LV[r.lv]+(r.p.next?' ('+pct(r.p.next.p)+' chance of a higher level during or after 2027)':'');
 out.push({when:'Spring 2027',m:0,what:assign});
 O.forEach(o=>{const mo=o.n/pace;out.push({when:cap1(whenAt(o.n,pace)),m:mo,what:'First read on '+o.name.toLowerCase()+' against the benchmark ('+o.n+' '+unit(k)+' at '+LV[o.tl]+')'})});
 out.push({when:'Early July',m:3,what:'Mid-season review of every objective and the assignment'});
 out.push({when:'Mid-September',m:5.5,what:'End-of-season review. Rerun the readiness model with the 2027 line'});
 const E=eta(r);out.push({when:'MLB',m:null,what:r.inMLB?'Already reached MLB in 2026':r.prior?'Reached MLB in '+firstMLB(r)+'. The plan aims at sustained MLB time ('+pct(r.p.sustain?.p)+')':(r.p.mlb2?pct(r.p.mlb2.p)+' chance of reaching MLB by the end of 2028. ':'')+(E.reached?E.reached+' of his '+E.of+' comparables reached MLB, a median of '+E.med+' season'+(E.med>1?'s':'')+' after the comparable season, which points to '+(CUR+E.med)+'.':'None of his comparables reached MLB.')});
 return out.sort((a,b)=>(a.m??99)-(b.m??99));
}
function plan(){
 if(!state.plan||!BYID[state.plan])state.plan=state.sel;
 const r=BYID[state.plan],k=r.k;
 $('plan-head').innerHTML='<div><div class="over">2027 development plan · '+(k==='h'?'Hitter':'Pitcher')+' · '+POS[r.pos]+'</div><h2>'+esc(r.n)+'</h2><p class="line">'+esc(D.meta.orgs[r.o])+' · '+esc(r.team)+' ('+LV[r.lv]+') · age '+r.a+' '+ageChip(r.ar2)+'</p></div><dl>'+
  OUTS.map(key=>'<div><dt>'+OUT_COL[key]+'</dt><dd>'+(r.p[key]?pct(r.p[key].p):noEst(r,key).short)+'</dd></div>').join('')+
  RISK_KEYS.map(key=>{const v=riskOf(r)[key];return '<div><dt>'+({exit:'No recorded appearance in 2027',decline:'Decline risk',breakout:'Breakout'})[key]+'</dt><dd>'+(v==null?'—':rate(v))+'</dd></div>'}).join('')+'</dl>';
 if(r.vet){$('tl-chart').innerHTML='';$('tl-list').innerHTML='';$('tl-note').textContent='';$('obj-lede').textContent='MLB veterans are outside the models, so there is no plan for him.';$('obj-table').innerHTML='';$('plan-keep').innerHTML='';$('plan-check').innerHTML='';return}
 const O=objectives(r),MS=milestones(r,O),tl=planTarget(r),mo=mainOutcome(r);
 // timeline strip
 const W=boxW('tl-chart',960,1200),L=20,R=20,x=lin(0,5.6,L,W-R);let s='<svg viewBox="0 0 '+W+' 64" role="img" aria-label="2027 season timeline">';
 s+='<line x1="'+x(0)+'" x2="'+x(5.6)+'" y1="30" y2="30" stroke="#9fb3af" stroke-width="3" stroke-linecap="round"/>';
 MONTHS.forEach((mn,i)=>{s+='<line x1="'+x(i)+'" x2="'+x(i)+'" y1="24" y2="36" stroke="#9fb3af"/><text class="charttext" x="'+(x(i)+4)+'" y="56" font-size="11">'+(W<600?mn.slice(0,3):mn)+'</text>'});
 MS.forEach((m,i)=>{if(m.m==null)return;s+='<circle data-tip="'+i+'" cx="'+x(Math.min(5.6,m.m))+'" cy="30" r="7" fill="'+(m.what.startsWith('First read')?'#257de0':'#086950')+'" stroke="#fff" stroke-width="2"/>'});
 $('tl-chart').innerHTML=s+'</svg>';hover($('tl-chart'),i=>'<b>'+esc(MS[+i].when)+'</b><br>'+esc(MS[+i].what));
 $('tl-title').textContent='2027 milestones for '+r.n;
 $('tl-list').innerHTML=MS.map(m=>'<li><b>'+esc(m.when)+'</b>'+esc(m.what)+'</li>').join('');
 $('tl-note').textContent='Dates assume a season from early April to mid-September and his 2026 pace of about '+Math.round(paceOf(r))+' '+unitLong(k)+' a month (or a typical '+(k==='h'?'regular':r.pos==='SP'?'starter':'reliever')+'\'s pace if he played less). Each first read comes at the sample where that rate starts to carry real weight, from the training-season reliability table, with a floor of 150 and a cap of 450.';
 $('obj-lede').textContent=O.length?'Each benchmark is the '+ord(D.dev.bench_pct)+' percentile at '+LV[tl]+' in 2026, the level the plan is written for. Objectives are ordered by how much reaching the benchmark would move the model\'s estimate of '+lowFirst(OUT_SHORT[mo])+'.':'He is at or above the '+ord(D.dev.bench_pct)+' percentile at '+LV[tl]+' on every planned measure, so the plan is to hold those levels at the next assignment and to work on the checks below.';
 $('obj-table').innerHTML=O.length?'<table><thead><tr><th class="l">Measure</th><th>2026</th><th>Benchmark</th><th>Change needed</th><th>Evaluate after</th><th>Reached it the next season</th><th>'+OUT_COL[mo]+' if reached</th><th class="l">Historical test</th></tr></thead><tbody>'+O.map(o=>{const e=o.eff&&o.eff[mo];
  return '<tr><td class="l"><b>'+o.name+'</b><span class="sub">'+(o.pcv==null?'':ord(o.pcv)+' percentile at '+LVS[r.lv])+'</span></td><td>'+fmtMetric(o.m,o.cur)+'</td><td><b>'+fmtMetric(o.m,o.b)+'</b></td><td>'+(o.m==='iso'?sg(1000*o.gap,0)+' pts':sg(100*o.gap)+' pts')+'</td><td>'+o.n+' '+unit(k)+'</td><td>'+(o.ach?pct(o.ach.p)+' <small>of '+num(o.ach.n)+'</small>':'—')+'</td><td>'+(e?pct(e.base)+' → <b>'+pct(e.now)+'</b>':'—')+'</td><td class="l" style="white-space:normal">'+(o.bv?verdictTag(o.bv.verdict,true)+' <small>'+fmtOutcome('mlb2',o.bv.diff,true)+'</small>':'—')+'</td></tr>'}).join('')+'</tbody></table>':'';
 $('obj-note').textContent=O.length?'"Reached it the next season" is the share of 2006–2025 players at '+LV[r.lv]+' who started from his decile and reached the '+ord(D.dev.bench_pct)+' percentile the following season. The model column holds everything else in his 2026 line fixed, sets the measure to the benchmark over that many '+unitLong(k)+' and recomputes the estimate. The historical test compares players below the benchmark who reached it the next season with similar players who did not, on reaching MLB within two seasons.':'';
 const I=flagItems(r),vline=f=>flagVal(k,f.code).map(v=>'<p class="conf">'+verdictTag(v.verdict)+' '+esc(valSentence(v))+'</p>').join('');
 const item=f=>'<div class="flag '+f.type+'"><h3>'+esc(f.title)+' <span class="badge n">'+SUP[f.sup]+' evidence</span></h3><p>'+esc(f.what)+' '+esc(f.todo)+'</p><p class="conf">'+esc(f.confirm)+'</p>'+vline(f)+'</div>';
 const keep=I.filter(f=>f.type==='strength'),check=I.filter(f=>f.type==='check'),work=I.filter(f=>f.type==='work');
 $('plan-keep').innerHTML=keep.length?keep.map(item).join(''):'<p class="note">No statistical strengths flagged.</p>';
 $('plan-check').innerHTML=(check.length||work.length)?check.concat(work).map(item).join(''):'<p class="note">Nothing flagged for the staff to check.</p>';
}
function planRows(r){const O=r.vet?[]:objectives(r),E=eta(r);return {O,MS:r.vet?[]:milestones(r,O),E,tl:planTarget(r)}}
function planCsv(){
 const r=BYID[state.plan],{O,MS}=planRows(r);
 const rows=[['section','item','detail1','detail2','detail3']];
 rows.push(['player',r.n,r.o,r.team,LV[r.lv]]);
 for(const k of OUTS)rows.push(['estimate',OUT_SHORT[k],r.p[k]?r.p[k].p:'','','']);
 for(const o of O)rows.push(['objective',o.name,'2026 '+o.cur,'benchmark '+o.b,'evaluate after '+o.n+' '+unit(r.k)]);
 for(const m of MS)rows.push(['milestone',m.when,m.what,'','']);
 download(fold(r.n).replace(/[^a-z0-9]+/g,'-')+'-2027-plan.csv',rows);
}
function planPrint(){
 const r=BYID[state.plan];plan();
 $('report').innerHTML='<div class="plan"><h1>'+esc(r.n)+': 2027 development plan</h1><div class="sub">'+esc(D.meta.orgs[r.o])+' · '+esc(r.team)+' ('+LV[r.lv]+') · '+POS[r.pos]+' · age '+r.a+' ('+sg(r.ar2)+' for level)</div>'+
  '<h2>Estimates</h2>'+$('plan-head').querySelector('dl').outerHTML+'<h2>Milestones</h2><ol>'+$('tl-list').innerHTML+'</ol><h2>Objectives</h2>'+$('obj-table').innerHTML+'<p style="font-size:11px">'+esc($('obj-note').textContent)+'</p>'+
  '<div class="two"><div><h2>Strengths to protect</h2>'+$('plan-keep').innerHTML+'</div><div><h2>Questions for the staff</h2>'+$('plan-check').innerHTML+'</div></div>'+
  '<div class="foot">Henrik Israelian · Player development platform 3.5 · MLB Stats API season totals 2006–2026. Every model and flag on this plan is tested on past seasons on the lab\'s Validation page.</div></div>';
 window.print();
}

// ---------- simulator scenarios ----------
function scenarios(r){
 const k=r.k,n=Math.max(150,r.nt),lvUp=nextLevel(r.lv);
 const P=k==='h'?[['Cut strikeouts by 3 points',{k:-.03},'k'],['Add 2 points of walks',{bb:.02},'bb'],['Add .030 of isolated power',{iso:.03},'iso'],['All three together',{k:-.03,bb:.02,iso:.03},null]]
  :[['Add 3 points of strikeouts',{k:.03},'k'],['Cut walks by 2 points',{bb:-.02},'bb'],['Cut home runs by 0.5 per 100 batters',{hr:-.005},'hr'],['All three together',{k:.03,bb:-.02,hr:-.005},null]];
 const rows=P.map(([label,ch,m])=>({label,d:simDelta(r,ch,r.lv,n),common:m?commonness(k,m,r.lv,ch[m]):null,m}));
 if(r.lv<5&&!r.inMLB)rows.push({label:'Same rates, one level up ('+LV[lvUp]+')',d:simDelta(r,{},lvUp,n),common:null,up:true});
 return {rows,n};
}
function scenarioCard(){
 const r=BYID[state.wi];if(!r)return;const S=scenarios(r),k=r.k;
 $('sc-title').textContent='What a realistic change would be worth for '+r.n;
 $('sc-lede').textContent='Each row changes one part of his 2026 line at '+LV[r.lv]+', holds the rest fixed and recomputes the model over '+S.n+' '+unitLong(k)+'. The last column says how often players at '+LV[r.lv]+' actually made a change at least that large from one season to the next.';
 const cell=(d,key)=>!d||!d[key]?'<td class="muted-cell">'+noEst(r,key).short+'</td>':'<td>'+pct(d[key].base)+' → <b>'+pct(d[key].now)+'</b> <small class="'+(d[key].now>=d[key].base?'pos':'neg')+'">'+sg(100*(d[key].now-d[key].base),0)+'</small></td>';
 $('sc-table').innerHTML='<table><thead><tr><th class="l">Scenario</th><th>Next level</th><th>MLB in 2</th><th>Sustained</th><th>How common</th></tr></thead><tbody>'+S.rows.map(x=>'<tr><td class="l">'+esc(x.label)+'</td>'+OUTS.map(key=>cell(x.d,key)).join('')+'<td>'+(x.common==null?(x.up?'<small>'+(r.p.next?pct(r.p.next.p)+' chance he moves up':'—')+'</small>':'<small>not measured jointly</small>'):pct(x.common)+' <small>of players</small>')+'</td></tr>').join('')+'</tbody></table>';
 $('sc-note').textContent=k==='h'?'OPS follows the changes to first order: SLG rises one for one with ISO, each strikeout turned into a ball in play adds his average on balls in play to OBP and SLG, and each extra walk adds to OBP. Moving up a level keeps his raw rates and compares them with the higher level\'s league, which is usually the hard part.':'FIP is recomputed from the new rates with his own batters faced per inning. ERA and ground-ball rate are left as they were. Moving up a level keeps his raw rates and compares them with the higher level\'s league, which is usually the hard part.';
}

// ---------- watchlist & risk ----------
function riskLists(){
 const K=state.wkind,o=state.worg,P=PL.filter(r=>r.k===K&&!r.vet&&(o==='all'||r.o===o)),R=r=>riskOf(r);
 const L=[
  ['Breakout candidates','Highest chance of a breakout next season among players the readiness model rates below 25% for sustained MLB time. '+cap1(defText(K,'breakout'))+'.',P.filter(r=>R(r).breakout!=null&&(r.p.sustain?.p??0)<0.25).sort((a,b)=>R(b).breakout-R(a).breakout),r=>[LVS[r.lv],ageChip(r.ar2),r.prod==null?'—':ord(r.prod),pct(R(r).breakout)],['Level','Age','Prod.','Breakout']],
  ['Production most likely to fall','Highest chance of a decline next season among Single-A to Triple-A players at the 70th percentile or better for production. Most of the risk comes from luck in the 2026 line and from tougher leagues after a promotion. Rookie-level players are left out because short complex-league seasons fill the list otherwise.',P.filter(r=>R(r).decline!=null&&r.prod>=70&&r.lv>=2).sort((a,b)=>R(b).decline-R(a).decline),r=>[LVS[r.lv],ageChip(r.ar2),ord(r.prod),pct(R(r).decline)],['Level','Age','Prod.','Decline']],
  ['Participation in 2027','Highest estimated chance of no recorded MLB or affiliated minor league appearance in 2027 among players with at least a 10% chance of sustained MLB time. Check roster and injury records before interpreting a gap.',P.filter(r=>R(r).exit!=null&&(r.p.sustain?.p??0)>=0.1).sort((a,b)=>R(b).exit-R(a).exit),r=>[LVS[r.lv],ageChip(r.ar2),pct(r.p.sustain?.p),rate(R(r).exit)],['Level','Age','Sustained','No appearance']]
 ];
 $('risk-grid').innerHTML=L.map(([t,note,list,cells,heads],i)=>'<article class="card'+(i===2?' wide':'')+'"><div class="over">Model list · '+(K==='h'?'Hitters':'Pitchers')+(o==='all'?'':' · '+o)+'</div><h2>'+t+'</h2><p class="note">'+note+'</p>'+(list.length?'<div class="clip"><table><thead><tr><th class="l">Player</th><th class="l">Org</th>'+heads.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+
  list.slice(0,12).map(r=>'<tr data-id="'+r.u+'"><td class="l"><button type="button" class="jump" data-id="'+r.u+'">'+esc(r.n)+'</button></td><td class="l">'+r.o+'</td>'+cells(r).map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>':'<p class="muted">No players meet this test.</p>')+'</article>').join('');
}

// ---------- depth charts ----------
function mlbAt(o,K){return K==='h'?D.dev.depth.hitters.filter(x=>x[0]===o).map(x=>({id:x[1],n:x[2],pos:x[3],a:x[4],pa:x[5],ops:x[6],multi:x[7],opsAll:x[8]})).sort((a,b)=>b.pa-a.pa)
 :D.dev.depth.pitchers.filter(x=>x[0]===o).map(x=>({id:x[1],n:x[2],pos:x[3],a:x[4],ip:x[5],era:x[6],kbb:x[7],multi:x[8]})).sort((a,b)=>b.ip-a.ip)}
const pos_=p=>({C:'C',MI:'MI',CI:'CI',OF:'OF',DH:'DH'})[p]||p;
function depthScreens(o,K){
 const M=mlbAt(o,K),P=PL.filter(r=>r.o===o&&r.k===K&&!r.vet),lgE=D.dev.depth.lg_era;
 return POS_ROWS[K].map(pos=>{
  const regs=M.filter(m=>m.pos===pos&&(K==='h'?m.pa>=300:pos==='SP'?m.ip>=80:m.ip>=40)),regIds=new Set(M.filter(m=>K==='h'?m.pa>=300:m.ip>=40).map(m=>m.id));
  const ready=P.filter(r=>r.pos===pos&&r.lv>=4&&(r.p.sustain?.p??0)>=0.35&&!regIds.has(r.id)).sort((a,b)=>b.p.sustain.p-a.p.sustain.p);
  const est=regs.filter(m=>m.a!=null&&m.a<=33&&(K==='h'?(m.ops??0)>=95:m.era!=null&&m.era<=1.05*lgE));
  const status=ready.length&&est.length>=SLOTS[pos]?'Crowded':est.length<SLOTS[pos]?(ready.length?'Opening, with a candidate':'Opening'):'Settled';
  return {pos,ready,regs,est,status};
 });
}
function depth(){
 if(!$('dc-org').options.length){orgOptions($('dc-org'),false);$('dc-org').value=state.dco}
 const o=state.dco,K=state.dck;for(const b of $('dc-kind').children)b.setAttribute('aria-pressed',b.dataset.dck===K);
 const M=mlbAt(o,K),P=PL.filter(r=>r.o===o&&r.k===K&&!r.vet),cols=[6,5,4,3,2,0];
 $('dc-over').textContent=D.meta.orgs[o]+' · end of the 2026 season';$('dc-title').textContent=(K==='h'?'Position players':'Pitchers')+' by level';
 const mlbItem=m=>'<li>'+esc(m.n)+' <small>'+(m.a??'')+' · '+(K==='h'?m.pa+' PA · OPS '+(m.ops??'—')+' at '+pos_(m.pos):m.ip+' IP · ERA '+f1(m.era,2))+(m.multi?' · 2 teams':'')+'</small></li>';
 const minItem=r=>'<li><button type="button" class="jump" data-id="'+r.u+'">'+esc(r.n)+'</button> <small>'+r.a+' '+ageChip(r.ar2)+' · '+pct(r.p.sustain?.p)+'</small></li>';
 $('dc-table').innerHTML='<table class="depth"><thead><tr><th class="l">'+(K==='h'?'Position':'Role')+'</th>'+cols.map(c=>'<th class="l">'+(c===6?'MLB 2026':LV[c])+'</th>').join('')+'</tr></thead><tbody>'+POS_ROWS[K].map(pos=>'<tr><td class="l"><b>'+POS[pos]+'</b></td>'+cols.map(c=>{
  const L=c===6?M.filter(m=>m.pos===pos).slice(0,4).map(mlbItem):P.filter(r=>r.pos===pos&&r.lv===c).sort((a,b)=>(b.p.sustain?.p??0)-(a.p.sustain?.p??0)).slice(0,4).map(minItem);
  const more=c===6?M.filter(m=>m.pos===pos).length-4:P.filter(r=>r.pos===pos&&r.lv===c).length-4;
  return '<td class="l"><ol class="dl">'+L.join('')+'</ol>'+(more>0?'<small class="muted">and '+more+' more</small>':'')+'</td>'}).join('')+'</tr>').join('')+'</tbody></table>';
 $('dc-legend').innerHTML='<span>MLB: playing time and OPS against the 2026 MLB average at his position (100), or ERA</span><span>Minors: chance of sustained MLB time</span>';
 $('dc-note').textContent='MLB players are listed with the club the 2026 MLB file gives them'+(K==='h'?' and their primary position':' and as starters if half or more of their games were starts')+'. Minor leaguers are sorted by the readiness model\'s chance of sustained MLB time. Offseason trades, signings, injuries and 40-man roster moves are not in the data.';
 const S=depthScreens(o,K);
 $('dc-screens').innerHTML='<table><thead><tr><th class="l">'+(K==='h'?'Position':'Role')+'</th><th>Lineup or staff slots</th><th class="l">Established MLB players</th><th class="l">Ready soon (AA or AAA)</th><th class="l">Screen</th></tr></thead><tbody>'+S.map(x=>'<tr><td class="l"><b>'+POS[x.pos]+'</b></td><td>'+SLOTS[x.pos]+'</td><td class="l" style="white-space:normal">'+(x.est.map(m=>esc(m.n)+' ('+m.a+')').join(', ')||'none')+'</td><td class="l" style="white-space:normal">'+(x.ready.map(r=>'<button type="button" class="jump" data-id="'+r.u+'">'+esc(r.n)+'</button> '+pct(r.p.sustain.p)).join(', ')||'none')+'</td><td class="l"><span class="badge '+(x.status==='Crowded'?'bad':x.status.startsWith('Opening')?'':'n')+'">'+x.status+'</span></td></tr>').join('')+'</tbody></table>';
 $('dc-screen-note').textContent='Established means a 2026 MLB regular ('+(K==='h'?'300 or more plate appearances':'80 or more innings as a starter, 40 or more in relief')+') aged 33 or younger who was within 5% of the MLB average or better ('+(K==='h'?'OPS against his position, 95 or more':'ERA '+f1(1.05*D.dev.depth.lg_era,2)+' or lower')+'). Ready soon means a Double-A or Triple-A player with at least a 35% chance of sustained MLB time who was not already an MLB regular in 2026. Crowded: a ready player and at least as many established players as slots. Opening: fewer established players than slots. These are screens to start a conversation, not roster decisions.';
}

// ---------- reports ----------
function clubSummary(o){
 const R=farmRows(),me=R.find(x=>x.o===o),rank=k=>[...R].sort((a,b)=>b[k]-a[k]).findIndex(x=>x.o===o)+1;
 const P=orgPlayers(o),top=P.filter(r=>r.p.sustain).sort((a,b)=>b.p.sustain.p-a.p.sustain.p);
 return {me,rank,P,top};
}
function reportHtml(o){
 if(o==='league'){
  const R=farmRows().sort((a,b)=>b.sustain-a.sustain),T=PL.filter(r=>!r.vet&&r.p.sustain).sort((a,b)=>b.p.sustain.p-a.p.sustain.p).slice(0,25);
  return '<h1>Farm systems, end of 2026</h1><p class="sub">All 30 clubs · MLB Stats API season totals · readiness, risk and breakout models tested on 2021–2025 seasons</p>'+
   '<h2>Clubs by expected sustained MLB players</h2><div class="clip"><table><thead><tr><th>#</th><th class="l">Club</th><th>Players</th><th>Expected sustained</th><th>Expected in MLB within two</th><th>Reached MLB in 2026</th><th>2+ years young</th></tr></thead><tbody>'+R.map((r,i)=>'<tr><td>'+(i+1)+'</td><td class="l">'+esc(D.meta.orgs[r.o])+'</td><td>'+r.n+'</td><td>'+f1(r.sustain)+'</td><td>'+f1(r.mlb2)+'</td><td>'+r.inm+'</td><td>'+r.young+'</td></tr>').join('')+'</tbody></table></div>'+
   '<h2>25 highest chances of sustained MLB time</h2><div class="clip"><table><thead><tr><th class="l">Player</th><th class="l">Club</th><th>Level</th><th>Age</th><th>Sustained</th><th>MLB in 2</th><th>Decline risk</th></tr></thead><tbody>'+T.map(r=>'<tr><td class="l">'+esc(r.n)+'</td><td class="l">'+r.o+'</td><td>'+LVS[r.lv]+'</td><td>'+r.a+' '+ageChip(r.ar2)+'</td><td>'+pct(r.p.sustain.p)+'</td><td>'+(r.p.mlb2?pct(r.p.mlb2.p):noEst(r,'mlb2').short)+'</td><td>'+pct(riskOf(r).decline)+'</td></tr>').join('')+'</tbody></table></div>'+
   '<div class="foot">Henrik Israelian · Player development platform 3.5. Expected players add up each player\'s probability. Two-way players count once.</div>';
 }
 const {me,rank,P,top}=clubSummary(o),name=D.meta.orgs[o];
 const sec=(t,h)=>'<h2>'+t+'</h2>'+h;
 const tbl=(rows,heads)=>'<div class="clip"><table><thead><tr>'+heads.map((h,i)=>'<th'+(i<2?' class="l"':'')+'>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.join('')+'</tbody></table></div>';
 const rk=r=>riskOf(r);
 const brk=P.filter(r=>rk(r).breakout!=null&&(r.p.sustain?.p??0)<0.25).sort((a,b)=>rk(b).breakout-rk(a).breakout).slice(0,6);
 const dec=P.filter(r=>rk(r).decline!=null&&r.prod>=70&&r.lv>=2).sort((a,b)=>rk(b).decline-rk(a).decline).slice(0,6);
 const scr=['h','p'].flatMap(K=>depthScreens(o,K)).filter(x=>x.status!=='Settled');
 const plans=top.slice(0,10).map(r=>{const {O,E,tl}=planRows(r);return '<tr><td class="l">'+esc(r.n)+'</td><td class="l">'+LVS[r.lv]+' → '+LVS[tl]+'</td><td class="l" style="white-space:normal">'+(O.map(x=>x.name+' to '+fmtMetric(x.m,x.b)).join('; ')||'hold current levels')+'</td><td>'+(r.inMLB?'in MLB':E.med?String(CUR+E.med):'—')+'</td></tr>'});
 return '<h1>'+esc(name)+': player development report</h1><p class="sub">End of the 2026 season · '+me.n+' players in the models · MLB Stats API season totals</p>'+
  '<div class="kpis rp">'+[['Expected sustained MLB players',f1(me.sustain),'ranks '+ord(rank('sustain'))+' of 30'],['Expected in MLB within two',f1(me.mlb2),'ranks '+ord(rank('mlb2'))+' of 30'],['Reached MLB in 2026',me.inm,'minor leaguers who debuted or returned'],['Two or more years young',me.young,'for their level, 100+ PA or BF'],['Club history flags',me.moved,'multi-team lines or two clubs']].map(([a,b,c])=>'<div><span>'+a+'</span><b>'+b+'</b><small>'+c+'</small></div>').join('')+'</div>'+
  sec('Top 15 by chance of sustained MLB time',tbl(top.slice(0,15).map(r=>'<tr><td class="l">'+esc(r.n)+'</td><td class="l">'+esc(r.team)+'</td><td>'+r.pos+'</td><td>'+r.a+' '+ageChip(r.ar2)+'</td><td>'+(r.p.next?pct(r.p.next.p):noEst(r,'next').short)+'</td><td>'+(r.p.mlb2?pct(r.p.mlb2.p):noEst(r,'mlb2').short)+'</td><td><b>'+pct(r.p.sustain.p)+'</b></td><td>'+pct(rk(r).decline)+'</td></tr>'),['Player','Team','Pos','Age','Next level','MLB in 2','Sustained','Decline risk']))+
  sec('Depth chart screens',scr.length?tbl(scr.map(x=>'<tr><td class="l">'+POS[x.pos]+'</td><td class="l">'+x.status+'</td><td>'+x.est.length+' of '+SLOTS[x.pos]+'</td><td class="l" style="white-space:normal">'+(x.ready.map(r=>esc(r.n)).join(', ')||'none')+'</td></tr>'),['Position','Screen','Established','Ready soon']):'<p>Every position is settled on these screens.</p>')+
  sec('Breakout candidates',brk.length?tbl(brk.map(r=>'<tr><td class="l">'+esc(r.n)+'</td><td class="l">'+esc(r.team)+'</td><td>'+r.a+'</td><td>'+(r.prod==null?'—':ord(r.prod))+'</td><td><b>'+pct(rk(r).breakout)+'</b></td></tr>'),['Player','Team','Age','Production pct','Breakout']):'<p>None in the model list.</p>')+
  sec('Production most likely to fall',dec.length?tbl(dec.map(r=>'<tr><td class="l">'+esc(r.n)+'</td><td class="l">'+esc(r.team)+'</td><td>'+r.a+'</td><td>'+ord(r.prod)+'</td><td><b>'+pct(rk(r).decline)+'</b></td></tr>'),['Player','Team','Age','Production pct','Decline']):'<p>None in the model list.</p>')+
  sec('Development plans for the top 10',tbl(plans,['Player','2027 level','Objectives (benchmark)','MLB ETA']))+
  '<div class="foot">Henrik Israelian · Player development platform 3.5 · MLB Stats API season totals 2006–2026. Readiness, risk and breakout models are tested on 2021–2025 seasons. Plans hold everything else in a player\'s line fixed. Screens and plans start a conversation with the staff, they do not replace scouting, health or contract information.</div>';
}
function reports(){
 const sel_=$('rp-org');if(!sel_.options.length){orgOptions(sel_,false);sel_.insertAdjacentHTML('afterbegin','<option value="league">All 30 clubs</option>');sel_.value=state.rpo}
 $('rp-body').innerHTML=reportHtml(state.rpo);
}
function reportCsv(){
 const o=state.rpo;
 if(o==='league'){const R=farmRows().sort((a,b)=>b.sustain-a.sustain);download('farm-systems-2026.csv',[['club','players','expected_sustained','expected_mlb_within_2','reached_mlb_2026','two_plus_years_young','club_history_flags'],...R.map(r=>[r.o,r.n,+r.sustain.toFixed(2),+r.mlb2.toFixed(2),r.inm,r.young,r.moved])]);return}
 const P=orgPlayers(o);
 download(o.toLowerCase()+'-development-report-2026.csv',[['player_id','name','type','position','level','team','age','age_vs_level','p_next_level','p_mlb_within_2','p_sustained_mlb','p_no_recorded_appearance','p_decline','p_breakout','plan_level_2027','objective_1','objective_2','objective_3','mlb_eta','flags'],
  ...P.map(r=>{const {O,E,tl}=planRows(r),R=riskOf(r);return [r.id,r.n,r.k,r.pos,LV[r.lv],r.team,r.a,r.ar2,r.p.next?.p,r.p.mlb2?.p,r.p.sustain?.p,R.exit,R.decline,R.breakout,LV[tl],...[0,1,2].map(i=>O[i]?O[i].name+' to '+(O[i].m==='iso'?O[i].b.toFixed(3):(100*O[i].b).toFixed(1)+'%'):''),r.inMLB?'in MLB':E.med?CUR+E.med:'',flagItems(r).map(f=>f.title).join('; ')]})]);
}
function reportPrint(){reports();$('report').innerHTML='<div class="plan">'+$('rp-body').innerHTML+'</div>';window.print()}

// ---------- validation ----------
function validation(){
 const E=D.dev.eval;
 $('va-lede').textContent='3.5 adds three next-season models, a set of development flags and plan benchmarks. Each is tested on history: the models on 2021–2025 seasons they never saw, after being fit on 2006–2016 and tuned on 2017–2018, and the flags and benchmarks by comparing players with similar players at the same level, age for level and production tier. One flag failed its first test and was rewritten (see below).';
 const rows=[];for(const k of ['h','p'])for(const key of RISK_KEYS){const t=E[k][key].test;rows.push('<tr><td class="l">'+(k==='h'?'Hitters':'Pitchers')+'</td><td class="l">'+RISK_TXT[key]+'</td><td>'+num(t.n)+'</td><td>'+rate(t.rate)+'</td><td>'+t.auc.level_age.toFixed(3)+'</td><td><b>'+t.auc.model.toFixed(3)+'</b></td><td>'+t.logloss.level_age.toFixed(4)+'</td><td><b>'+t.logloss.model.toFixed(4)+'</b></td><td>'+t.gain_lo.toFixed(3)+' to '+t.gain_hi.toFixed(3)+'</td><td>'+rate(t.top50.level_age,0)+' → <b>'+rate(t.top50.model,0)+'</b></td></tr>')}
 $('va-models').innerHTML='<table><thead><tr><th class="l">Group</th><th class="l">Outcome</th><th>Test player-seasons</th><th>Rate</th><th>AUC level + age</th><th>AUC model</th><th>Log loss level + age</th><th>Log loss model</th><th>95% range of the gain</th><th>Hit rate of the top 50 each season</th></tr></thead><tbody>'+rows.join('')+'</tbody></table>';
 const weak=[];for(const k of ['h','p'])for(const key of RISK_KEYS){const t=E[k][key].test;if(t.auc.model-t.auc.level_age<0.05)weak.push((k==='h'?'hitters':'pitchers')+' '+RISK_TXT[key].toLowerCase())}
 $('va-models-note').textContent='"Level + age" uses only level and age for level, the way most people read a roster. The top-50 column takes the 50 players each model rates highest in each test season and counts how many reached the outcome. '+(weak.length?'The gain is small for '+weak.join(' and ')+', so treat those lists as a short list for scouts rather than a forecast. ':'')+'Definitions: no recorded appearance means '+defText('h','exit')+'. Decline means, for hitters, '+defText('h','decline')+', and for pitchers, '+defText('p','decline')+'. Breakout means '+defText('h','breakout')+', or '+defText('p','breakout')+'.';
 const gap=['h','p'].map(k=>{const t=E[k].exit.test;return (k==='h'?'hitters':'pitchers')+' averaged '+rate(t.mean_prediction)+' predicted versus '+rate(t.events/t.n)+' observed'});
 $('va-models-note').textContent+=' For no recorded appearance in the 2021–2025 test, '+gap.join(' and ')+'. The current forecasts use a separate fit that includes those seasons.';
 $('va-calib').innerHTML=[['h','exit'],['h','decline'],['h','breakout'],['p','exit'],['p','decline'],['p','breakout']].map(([k,key])=>{const c=E[k][key].test.calibration,mx=Math.max(...c.map(z=>Math.max(z[0],z[1])))*1.08,W=300,Hh=230,L=40,B=30,x=lin(0,mx,L,W-10),y=lin(0,mx,Hh-B,10);
  let s='<svg viewBox="0 0 '+W+' '+Hh+'">';for(const t of ticks(0,mx,4)){s+='<line x1="'+L+'" x2="'+(W-10)+'" y1="'+y(t)+'" y2="'+y(t)+'" stroke="var(--grid)"/><text class="charttext" x="'+(L-5)+'" y="'+(y(t)+4)+'" text-anchor="end" font-size="10">'+Math.round(100*t)+'%</text><text class="charttext" x="'+x(t)+'" y="'+(Hh-14)+'" text-anchor="middle" font-size="10">'+Math.round(100*t)+'%</text>'}
  s+='<line x1="'+x(0)+'" y1="'+y(0)+'" x2="'+x(mx)+'" y2="'+y(mx)+'" stroke="#8a9a97" stroke-dasharray="4 3"/><polyline points="'+c.map(z=>x(z[0])+','+y(z[1])).join(' ')+'" fill="none" stroke="#257de0" stroke-width="2"/>'+c.map(z=>'<circle cx="'+x(z[0])+'" cy="'+y(z[1])+'" r="4.5" fill="#257de0" stroke="#fff" stroke-width="1.5"/>').join('')+'<text class="charttext" x="'+((L+W)/2)+'" y="'+(Hh-1)+'" text-anchor="middle" font-size="10">predicted</text></svg>';
  return '<figure><figcaption>'+(k==='h'?'Hitters':'Pitchers')+' · '+RISK_TXT[key]+'<span>n '+num(E[k][key].test.n)+'</span></figcaption>'+s+'</figure>'}).join('');
 $('va-flags-lede').textContent='Each development flag on a profile makes a claim, for example that a contact problem tends to persist, or that a high average on balls in play tends to fall back. The table applies the same rules to every season from 2006 to 2025 and checks the claim in the following seasons. Flagged players are compared with unflagged players at the same level, age for level and production tier, so the difference is not just a level or age effect.';
 const FN=(k,c)=>(FLAG[k][c]||FLAG.both[c])[1];
 const fr=[];for(const k of ['h','p'])for(const v of D.dev.flagval[k]){const sg2=['babip_change','hr_change','era_change'].includes(v.outcome);fr.push('<tr><td class="l txt"><b>'+esc(FN(k,v.code))+'</b><small>'+(k==='h'?'Hitters':'Pitchers')+'</small></td><td class="l txt">'+esc(cap1(v.label))+'</td><td>'+num(v.n)+'</td><td>'+fmtOutcome(v.outcome,v.flagged,sg2)+'</td><td>'+fmtOutcome(v.outcome,v.others,sg2)+'</td><td><b>'+fmtOutcome(v.outcome,v.diff,true)+'</b><small>'+fmtOutcome(v.outcome,v.lo,true)+' to '+fmtOutcome(v.outcome,v.hi,true)+'</small></td><td>'+(v.early?fmtOutcome(v.outcome,v.early.diff,true):'—')+'<small>'+(v.late?'2021 on: '+fmtOutcome(v.outcome,v.late.diff,true):'')+'</small></td><td class="l">'+verdictTag(v.verdict,true)+'</td></tr>')}
 $('va-flags').innerHTML='<table class="vtab"><thead><tr><th class="l">Flag</th><th class="l">Tested on</th><th>Flagged seasons</th><th>Flagged</th><th>Similar players</th><th>Difference and 95% range</th><th>2006–2016</th><th class="l">Result</th></tr></thead><tbody>'+fr.join('')+'</tbody></table>';
 $('va-flags-note').textContent='The 95% range comes from resampling players, so a player\'s seasons stay together. "Power fell from 2025" failed its first test: flagged players reached MLB more often, because most of the drops came with a promotion to a tougher league. The rule now compares two seasons at the same level, and the row above is the rewritten rule. "Starter workload" does not show a clear link to missing the next season, so it stays on profiles as a question for the staff, marked as not confirmed.';
 const br=[];for(const k of ['h','p'])for(const v of D.dev.benchval[k])br.push('<tr><td class="l">'+(k==='h'?'Hitters':'Pitchers')+'</td><td class="l">'+METRIC_NAME[k][v.metric]+'</td><td>'+num(v.n)+'</td><td>'+num(v.compared)+'</td><td>'+rate(v.flagged)+'</td><td>'+rate(v.others)+'</td><td><b>'+fmtOutcome('mlb2',v.diff,true)+'</b><small> ('+fmtOutcome('mlb2',v.lo,true)+' to '+fmtOutcome('mlb2',v.hi,true)+')</small></td><td class="l">'+verdictTag(v.verdict,true)+'</td></tr>');
 $('va-bench').innerHTML='<table><thead><tr><th class="l">Group</th><th class="l">Benchmark measure</th><th>Reached it</th><th>Did not</th><th>Reached MLB, reached it</th><th>Reached MLB, did not</th><th>Difference (95% range)</th><th class="l">Result</th></tr></thead><tbody>'+br.join('')+'</tbody></table>';
 $('va-bench-note').textContent='Players below the '+ord(D.dev.bench_pct)+' percentile on a measure in one season, split by whether they reached it the next season, then compared on reaching MLB within two seasons after that, within the same level, age for level and production tier. Players who had already appeared in MLB are left out, as in the readiness model.';
 const cr=[];for(const k of ['h','p'])for(const [m,byl] of Object.entries(D.dev.changes[k]))for(const [lv,z] of Object.entries(byl))cr.push('<tr><td class="l">'+(k==='h'?'Hitters':'Pitchers')+'</td><td class="l">'+METRIC_NAME[k][m]+'</td><td class="l">'+LV[+lv]+'</td><td>'+num(z.n)+'</td><td>'+[9,24,49,74,89].map(i=>m==='iso'?sg(1000*z.q[i],0):sg(100*z.q[i])).join('</td><td>')+'</td></tr>');
 $('va-changes').innerHTML='<table><thead><tr><th class="l">Group</th><th class="l">Rate</th><th class="l">Level</th><th>Player pairs</th><th>10th</th><th>25th</th><th>Median</th><th>75th</th><th>90th</th></tr></thead><tbody>'+cr.join('')+'</tbody></table>';
}
