'use strict';
// Prospect development lab (player development platform 3.5).
// Data: build_prospects.py writes the payload into #lab as plain JSON.
const $=id=>document.getElementById(id);
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f1=(n,d=1)=>n==null||!isFinite(n)?'—':Number(n).toFixed(d);
const sg=(n,d=1)=>n==null||!isFinite(n)?'—':(n>0?'+':n<0?'−':'')+Math.abs(n).toFixed(d);
const ord=n=>n==null?'—':n+(n%100>=11&&n%100<=13?'th':['th','st','nd','rd'][n%10]||'th');
const rate=(v,d=1)=>v==null||!isFinite(v)?'—':(100*v).toFixed(d)+'%';
const r3=v=>v==null||!isFinite(v)?'—':(v<1?v.toFixed(3).replace(/^0/,''):v.toFixed(3));
const pct=p=>p==null||!isFinite(p)?'—':p<0.01?'<1%':p>0.99?'>99%':Math.round(100*p)+'%';
const fold=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const num=n=>Number(n).toLocaleString('en-US');
const lowFirst=t=>/^[A-Z][A-Z]/.test(t)?t:t.charAt(0).toLowerCase()+t.slice(1);

const LV=['Rookie','Short-season A','Single-A','High-A','Double-A','Triple-A','MLB'];
const LVS=['ROK','SS-A','A','A+','AA','AAA','MLB'];
const OUTS=['next','mlb2','sustain'];
const OUT_SHORT={next:'Higher level next season',mlb2:'MLB within two seasons',sustain:'Sustained MLB time'};
const OUT_COL={next:'Next level',mlb2:'MLB in 2',sustain:'Sustained'};
const POS={C:'Catcher',MI:'Middle infielder',CI:'Corner infielder',OF:'Outfielder',DH:'Designated hitter',UT:'Utility player',SP:'Starting pitcher',RP:'Relief pitcher'};
const SUP=['Strong','Moderate','Limited'],SUP_TXT=['300 or more','150 to 299','under 150'];
const BINS=['2+ younger','1-2 younger','0-1 younger','0-1 older','1-2 older','2+ older'];
const binOf=ar=>ar==null?null:ar<=-2?0:ar<=-1?1:ar<=0?2:ar<=1?3:ar<=2?4:5;
const AGE_CLASS=['age-y2','age-y1','age-e','age-e','age-o1','age-o2'];
const AGE_COL=['var(--young2)','var(--young1)','var(--even)','var(--even)','var(--old1)','var(--old2)'];
const ageBin5=ar=>ar==null?2:ar<=-2?0:ar<=-1?1:ar<1?2:ar<2?4:5;
const CMP=['#257de0','#f47230','#00b894'];
const PERF={h:['k_top','bb_top','iso_top','babip_top','ops_top','ops_all','sba_top'],p:['k_top','bb_top','hr_top','gb_top','fip_top','era_top']};
const unit=k=>k==='h'?'PA':'BF',unitLong=k=>k==='h'?'plate appearances':'batters faced';

let D,PL=[],BYID={},BYPID={},TEAMS=[],LL={},HR={},CUR=2026;
const state={tab:'board',kind:'h',org:'all',lv:'all',pos:'all',sort:'mlb2',q:'',vets:false,page:0,sel:null,drv:'mlb2',cmp:[],wkind:'h',worg:'all',farm:'sustain',forg:null,mseg:'h-next',wi:null,wiv:null,plan:null,dco:'NYM',dck:'h',rpo:'NYM'};

// ---------- unpacking ----------
async function unpack(){return JSON.parse($('lab').textContent)}
const dv=(v,s)=>v==null?null:v/s;
function H(r){
 if(r._h)return r._h;
 return r._h=r.h.map(a=>r.k==='h'
  ?{season:a[0],lv:a[1],team:TEAMS[a[2]],age:a[3],n:a[4],k:dv(a[5],1e3),bb:dv(a[6],1e3),iso:dv(a[7],1e3),babip:dv(a[8],1e3),obp:dv(a[9],1e3),slg:dv(a[10],1e3),ops:a[11],hr:a[12],sb:a[13],ar:dv(a[14],10)}
  :{season:a[0],lv:a[1],team:TEAMS[a[2]],age:a[3],n:a[4],ip:dv(a[5],10),k:dv(a[6],1e3),bb:dv(a[7],1e3),hr:dv(a[8],1e3),gb:dv(a[9],1e3),era:dv(a[10],100),fip:dv(a[11],100),gs:a[12],g:a[13],ar:dv(a[14],10)});
}
function M(r){
 if(r._m)return r._m;
 return r._m=r.m.map(a=>r.k==='h'?{season:a[0],n:a[1],k:dv(a[2],1e3),bb:dv(a[3],1e3),iso:dv(a[4],1e3),obp:dv(a[5],1e3),slg:dv(a[6],1e3)}
  :{season:a[0],ip:dv(a[1],10),k:dv(a[2],1e3),bb:dv(a[3],1e3),era:dv(a[4],100),gs:a[5],g:a[6]});
}
function prep(r){
 r.u=r.k+r.id;r.team=TEAMS[r.t];r.ar2=dv(r.ar,100);r.vet=!!(r.f&1);r.inMLB=!!(r.f&2);r.multi=!!(r.f&4);r.up=!!(r.f&8);r.prior=!!(r.f&16);r.early=!!(r.f&32);r.cross=!!(r.f&64);
 r.p={};for(const k of OUTS)if(r.pr[k])r.p[k]={p:r.pr[k][0]/1e3,lo:r.pr[k][1]/1e3,hi:r.pr[k][2]/1e3};
 const top=H(r).filter(x=>x.season===CUR&&x.lv===r.lv);r.top=top.sort((a,b)=>b.n-a.n)[0]||null;
 r.prod=r.k==='h'?r.pc[5]:r.pc[2];
 r.key=fold(r.n+' '+r.team+' '+r.o+' '+(D.meta.orgs[r.o]||''));
 r.nameKey=fold(r.n);
}
function season(r){
 // one line per minor league season, every level together, with the league line at the same mix of levels
 if(r._s)return r._s;
 const by={};
 for(const x of H(r)){const s=by[x.season]||(by[x.season]={season:x.season,n:0,lv:[],rows:[]});s.n+=x.n;s.lv.push(x.lv);s.rows.push(x)}
 const fields=r.k==='h'?['k','bb','iso','babip','ops']:['k','bb','hr','gb','fip','era'];
 return r._s=Object.values(by).sort((a,b)=>a.season-b.season).map(s=>{
  const o={season:s.season,n:s.n,lv:[...new Set(s.lv)].sort((a,b)=>b-a),age:s.rows[0].age,ip:0,lg:{}};
  for(const f of fields){let w=0,v=0,lw=0,lv=0;for(const x of s.rows){const wt=f==='fip'||f==='era'?x.ip:x.n;if(x[f]!=null&&wt){w+=wt;v+=wt*x[f]}
   const L=LL[r.k][x.season*10+x.lv];if(L&&wt){const lval=r.k==='h'?{k:L[2]/1e3,bb:L[3]/1e3,iso:L[4]/1e3,babip:L[5]/1e3,ops:100}[f]:{k:L[2]/1e3,bb:L[3]/1e3,hr:L[4]/1e3,gb:L[5]/1e3,fip:L[6]/100,era:L[6]/100}[f];if(lval!=null){lw+=wt;lv+=wt*lval}}}
   o[f]=w?v/w:null;o.lg[f]=lw?lv/lw:null}
  if(r.k==='p'){o.ip=s.rows.reduce((a,x)=>a+x.ip,0);o.kbb=o.k!=null&&o.bb!=null?o.k-o.bb:null;o.lg.kbb=o.lg.k!=null?o.lg.k-o.lg.bb:null}
  const wa=s.rows.reduce((a,x)=>a+(x.ar==null?0:x.ar*x.n),0);o.ar=s.n?wa/s.n:null;
  return o});
}
const hasP=(r,k)=>!!r.p[k];
const twin=r=>(BYPID[r.id]||[]).find(x=>x!==r)||null;
function firstMLB(r){const m=M(r);return m.length?m[0].season:null}
// Why an outcome has no estimate, under the same rules as the training cohorts.
function noEst(r,k){
 if(r.vet)return {short:'veteran',head:'No estimate',body:'He is past the rookie limits of 130 at-bats or 50 innings in MLB, and the model is built for players before they establish themselves.'};
 if(r.early)return {short:'—',head:'No estimate',body:'His career began before the data start in 2006, so his early record is missing and the model leaves him out.'};
 if(k!=='sustain'&&r.inMLB)return {short:'in MLB',head:'Already in MLB',body:'He appeared in MLB in 2026, so this question is settled. Sustained MLB time is still estimated.'};
 if(k==='mlb2'&&r.prior)return {short:'reached '+firstMLB(r),head:'Reached MLB in '+firstMLB(r),body:'He has already appeared in MLB, so the model, which was fit only on players who had not, gives no estimate for this question. Next level and sustained MLB time are still estimated.'};
 return {short:'—',head:'No estimate',body:'This outcome is not estimated for him.'};
}
function baseRate(r,k){
 if(k==='sustain'){const L=PL.filter(x=>x.k===r.k&&x.lv===r.lv&&!x.vet&&x.p.sustain);return {v:L.reduce((a,x)=>a+x.p.sustain.p,0)/L.length,txt:'average for 2026 '+LV[r.lv]+' '+(r.k==='h'?'hitters':'pitchers')+' in this model'}}
 const b=binOf(r.ar2),row=HR[r.k][LV[r.lv]+'|'+BINS[b]];
 return row?{v:row[k],txt:'share of 2006–2018 '+LV[r.lv]+' players '+(b<=2?BINS[b].replace('younger','years younger'):BINS[b].replace('older','years older'))+' than the level who did it, out of '+num(row.n)}:null;
}

// ---------- model, run in the page ----------
function feats(r,o={}){
 const k=r.k,X={},lv=o.lv??r.lv;
 for(let i=0;i<6;i++)X['lvl_'+i]=lv===i?1:0;
 let ar=o.ar??(r.ar2??0);ar=Math.min(8,Math.max(-6,ar));X.age_rel=ar;X.age_rel2=ar*ar;
 const nt=o.nt??r.nt,na=o.na??r.na;X.log_n_top=Math.log1p(nt);X.log_n_all=Math.log1p(na);
 const sx=r.sx,np=PERF[k].length;
 PERF[k].forEach((c,i)=>{let v=o.perf&&o.perf[c]!=null?o.perf[c]:(sx[i]==null?100:sx[i]/10);X[c]=(Math.min(300,Math.max(20,v))-100)/100});
 let key;
 if(k==='h'){for(const g of ['C','MI','CI','OF','DH'])X['pos_'+g]=r.pos===g?1:0;key='ops_top'}
 else{X.gs_share=(r.gs??0)/1e3;X.log_ip=Math.log1p((r.ip??0)/3);X.kbb_top=X.k_top-X.bb_top;key='kbb_top'}
 X.pro_years=Math.min(12,Math.max(0,sx[np]));X.up_in_season=(r.f>>3)&1;X.step=Math.min(3,Math.max(-2,(o.step??sx[np+1])));X.new=sx[np+2];
 for(let i=0;i<6;i++){X['age_x_'+i]=X['lvl_'+i]*ar;X['perf_x_'+i]=X['lvl_'+i]*X[key]}
 return X;
}
function score(r,key,o){
 const m=D.models[r.k][key],X=feats(r,o),g=new Array(D.driver_groups[r.k].length).fill(0);let eta=m.intercept;
 m.features.forEach((f,i)=>{const c=m.coef[i]*(X[f]-m.mean[i])/m.scale[i];eta+=c;g[m.group[i]]+=c});
 return {p:1/(1+Math.exp(-eta)),eta,g,base:1/(1+Math.exp(-m.intercept))};
}

// ---------- svg helpers ----------
const lin=(d0,d1,r0,r1)=>v=>r0+(v-d0)*(r1-r0)/(d1-d0);
// Charts are drawn at the width of their box, so text stays at its real size on a phone.
const boxW=(id,def,max=def)=>{const w=$(id).clientWidth;return w?Math.min(max,Math.max(300,Math.round(w))):def};
function ticks(a,b,n=5){const span=b-a||1,s0=span/n,mag=Math.pow(10,Math.floor(Math.log10(s0))),e=s0/mag,st=(e>=7.5?10:e>=3.5?5:e>=1.5?2:1)*mag,out=[];for(let v=Math.ceil(a/st)*st;v<=b+1e-9;v+=st)out.push(+v.toFixed(10));return out}
const tip=$('tip');
function showTip(html,ev){tip.innerHTML=html;tip.hidden=false;const w=tip.offsetWidth,h=tip.offsetHeight;let x=ev.clientX+14,y=ev.clientY+14;if(x+w>innerWidth-8)x=ev.clientX-w-14;if(y+h>innerHeight-8)y=ev.clientY-h-14;tip.style.left=Math.max(6,x)+'px';tip.style.top=Math.max(6,y)+'px'}
const hideTip=()=>{tip.hidden=true};
function hover(el,fn){const h=ev=>{const t=ev.target.closest('[data-tip]');if(!t){hideTip();return}const h=fn(t.dataset.tip,t);if(h)showTip(h,ev);else hideTip()};el.onmousemove=h;el.onclick=h;el.onmouseleave=hideTip}
function bar01(v,lo,hi,base,w=300){
 const x=lin(0,1,4,w-4),c=v==null?'':'<rect x="4" y="11" width="'+(w-8)+'" height="8" rx="4" fill="#e7eeeb"/>'+(lo!=null?'<rect x="'+x(lo)+'" y="9" width="'+Math.max(2,x(hi)-x(lo))+'" height="12" rx="4" fill="#9fd4c0"/>':'')+
  (base!=null?'<line x1="'+x(base)+'" x2="'+x(base)+'" y1="4" y2="26" stroke="#51676c" stroke-width="1.5" stroke-dasharray="3 2"/>':'')+'<circle cx="'+x(v)+'" cy="15" r="6" fill="#086950" stroke="#fff" stroke-width="2"/>';
 return '<svg viewBox="0 0 '+w+' 30" aria-hidden="true">'+c+'</svg>';
}

// ---------- controls ----------
function orgOptions(sel,withAll=true){
 const codes=Object.keys(D.meta.orgs).sort((a,b)=>D.meta.orgs[a].localeCompare(D.meta.orgs[b]));
 sel.innerHTML=(withAll?'<option value="all">All 30 clubs</option>':'')+codes.map(c=>'<option value="'+c+'">'+esc(D.meta.orgs[c])+'</option>').join('');
}
function fillControls(){
 orgOptions($('org'));orgOptions($('w-org'));orgOptions($('farm-org'),false);
 $('level').innerHTML='<option value="all">All levels</option>'+[5,4,3,2,0].map(l=>'<option value="'+l+'">'+LV[l]+'</option>').join('');
 fillPos();
}
function fillPos(){
 const P=state.kind==='h'?['C','MI','CI','OF','DH']:['SP','RP'];
 $('pos').innerHTML='<option value="all">All</option>'+P.map(p=>'<option value="'+p+'">'+POS[p]+'s</option>').join('');$('pos').value=state.pos=P.includes(state.pos)?state.pos:'all';
}
function setTab(t){
 state.tab=t;for(const b of document.querySelectorAll('#tabs button'))b.setAttribute('aria-pressed',b.dataset.tab===t);
 for(const s of document.querySelectorAll('section[data-view]'))s.hidden=s.dataset.view!==t;
 render();setHash();
}
function setHash(){try{const h=state.tab==='plan'&&state.plan?'plan-'+BYID[state.plan].id+(twin(BYID[state.plan])?'-'+BYID[state.plan].k:''):state.tab==='depth'?'depth-'+state.dco:state.tab==='profile'&&state.sel?'player-'+BYID[state.sel].id+(twin(BYID[state.sel])?'-'+BYID[state.sel].k:''):state.tab==='farm'&&state.forg?'org-'+state.forg:state.tab;history.replaceState(null,'','#'+h)}catch(e){}}
// Records are keyed by type and MLBAM ID ('h683953'), because a two-way player has a hitting and a pitching record.
function resolve(id){if(BYID[id])return id;const L=BYPID[+id];return L?[...L].sort((a,b)=>b.na-a.na)[0].u:null}
function openPlayer(id){const u=resolve(id);if(!u)return;state.sel=u;setTab('profile');scrollTo({top:0})}

// ---------- search boxes ----------
function search(q,kind){
 q=fold(q.trim());if(q.length<2)return [];
 const out=[];for(const r of PL){if(kind&&r.k!==kind)continue;const i=r.nameKey.indexOf(q);if(i>=0||r.key.includes(q))out.push([i===0?0:i>0?1:2,r])}
 return out.sort((a,b)=>a[0]-b[0]||(b[1].p.sustain?.p??0)-(a[1].p.sustain?.p??0)).slice(0,12).map(x=>x[1]);
}
function picker(input,list,onPick,kindFn){
 let items=[],on=-1;
 const draw=()=>{list.innerHTML=items.map((r,i)=>'<button type="button" role="option" data-id="'+r.u+'"'+(i===on?' class="on"':'')+'><span>'+esc(r.n)+'</span><small>'+(r.k==='h'?r.pos:r.pos)+' · '+r.o+' · '+LVS[r.lv]+' · age '+r.a+'</small></button>').join('');list.hidden=!items.length};
 input.addEventListener('input',()=>{items=search(input.value,kindFn&&kindFn());on=-1;draw()});
 input.addEventListener('keydown',e=>{if(list.hidden)return;if(e.key==='ArrowDown'){on=Math.min(items.length-1,on+1);draw();e.preventDefault()}else if(e.key==='ArrowUp'){on=Math.max(0,on-1);draw();e.preventDefault()}else if(e.key==='Enter'&&items.length){pick(items[Math.max(0,on)].u)}else if(e.key==='Escape'){list.hidden=true}});
 list.addEventListener('click',e=>{const b=e.target.closest('button');if(b)pick(b.dataset.id)});
 document.addEventListener('click',e=>{if(!list.contains(e.target)&&e.target!==input)list.hidden=true});
 function pick(id){list.hidden=true;input.value='';items=[];onPick(id)}
}

// ---------- board ----------
function ageChip(ar){if(ar==null)return '';const b=ageBin5(ar);return '<span class="age-chip '+['age-y2','age-y1','age-e','','age-o1','age-o2'][b]+'" title="Years against the average age at his level">'+sg(ar)+'</span>'}
function pcell(r,k){
 if(!r.p[k])return '<td class="muted-cell">'+noEst(r,k).short+'</td>';
 const v=r.p[k].p;return '<td><span class="pbar">'+pct(v)+'<i><b style="width:'+Math.max(2,100*v)+'%"></b></i></span></td>';
}
function boardList(){
 const q=fold(state.q.trim());
 let L=PL.filter(r=>r.k===state.kind&&(state.vets||!r.vet)&&(state.org==='all'||r.o===state.org)&&(state.lv==='all'||r.lv===+state.lv)&&(state.pos==='all'||r.pos===state.pos)&&(!q||r.key.includes(q)));
 const pv=(r,k)=>r.p[k]?r.p[k].p:-1;
 const S={mlb2:(a,b)=>pv(b,'mlb2')-pv(a,'mlb2')||pv(b,'sustain')-pv(a,'sustain'),next:(a,b)=>pv(b,'next')-pv(a,'next'),sustain:(a,b)=>pv(b,'sustain')-pv(a,'sustain'),
  age:(a,b)=>(a.ar2??99)-(b.ar2??99),prod:(a,b)=>((b.nt>=100?b.prod:-1)??-1)-((a.nt>=100?a.prod:-1)??-1),name:(a,b)=>a.n.localeCompare(b.n)};
 return L.sort(S[state.sort]);
}
function board(){
 const L=boardList(),K=state.kind,per=50,pages=Math.max(1,Math.ceil(L.length/per));state.page=Math.min(state.page,pages-1);
 const sum=k=>L.reduce((a,r)=>a+(r.p[k]?r.p[k].p:0),0),young=L.filter(r=>r.ar2!=null&&r.ar2<=-2&&r.nt>=100).length,inm=L.filter(r=>r.inMLB&&!r.vet).length;
 const mini=(l,v,c)=>'<div><span>'+l+'</span><b>'+v+'</b><small>'+c+'</small></div>';
 $('board-kpis').innerHTML=mini(K==='h'?'Hitters':'Pitchers',num(L.length),(state.org==='all'?'all 30 farm systems':D.meta.orgs[state.org])+(state.lv==='all'?'':' · '+LV[state.lv]))+
  mini('Expected in MLB within two',f1(sum('mlb2'),1),'sum of the model\'s probabilities')+mini('Expected sustained MLB players',f1(sum('sustain'),1),'300 PA or 100 IP within three seasons')+
  mini('Two or more years young','  '+young,'for the level, with 100+ '+unit(K))+mini('Reached MLB in 2026',inm,'no two-season estimate needed');
 $('board-over').textContent='2026 '+(K==='h'?'hitters':'pitchers')+(state.org==='all'?'':' · '+D.meta.orgs[state.org]);
 const sortTxt=lowFirst($('sort').selectedOptions[0].textContent);
 $('board-title').textContent='Ranked by '+sortTxt;
 const head=K==='h'?['#','Player','Org','Team','Age','PA','K%','BB%','ISO','OPS+','Next level','MLB in 2','Sustained']:['#','Player','Org','Team','Age','IP','K%','BB%','K−BB%','FIP','Next level','MLB in 2','Sustained'];
 const rows=L.slice(state.page*per,(state.page+1)*per).map((r,i)=>{const t=r.top||{};
  const line=K==='h'?'<td>'+r.nt+'</td><td>'+rate(t.k)+'</td><td>'+rate(t.bb)+'</td><td>'+r3(t.iso)+'</td><td>'+(t.ops??'—')+'</td>'
   :'<td>'+f1(t.ip)+'</td><td>'+rate(t.k)+'</td><td>'+rate(t.bb)+'</td><td>'+(t.k!=null?f1(100*(t.k-t.bb)):'—')+'</td><td>'+f1(t.fip,2)+'</td>';
  return '<tr data-id="'+r.u+'"><td>'+(state.page*per+i+1)+'</td><td class="l"><button type="button" class="jump" data-id="'+r.u+'">'+esc(r.n)+'</button><span class="sub">'+r.pos+' · age '+r.a+(r.vet?' · MLB veteran':r.inMLB?' · in MLB 2026':r.prior?' · MLB before 2026':'')+(r.cross?' · <b title="2026 rows in more than one club">2 clubs</b>':r.multi?' · <span title="A 2026 line combines teams">multi-team</span>':'')+(twin(r)?' · two-way':'')+'</span></td><td class="l">'+r.o+'</td><td class="l">'+esc(r.team)+'<span class="sub">'+LV[r.lv]+'</span></td><td>'+ageChip(r.ar2)+'</td>'+line+pcell(r,'next')+pcell(r,'mlb2')+pcell(r,'sustain')+'</tr>'}).join('');
 $('board-table').innerHTML=L.length?'<table><thead><tr>'+head.map((h,i)=>'<th'+(i===1||i===2||i===3?' class="l"':'')+'>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows+'</tbody></table>':'<p class="center muted">No players match these filters.</p>';
 $('pages').innerHTML='<span>'+(L.length?(state.page*per+1)+'–'+Math.min(L.length,(state.page+1)*per)+' of '+num(L.length):'')+'</span><span><button type="button" data-pg="-1"'+(state.page?'':' disabled')+'>← Previous</button><button type="button" data-pg="1"'+(state.page<pages-1?'':' disabled')+'>Next →</button></span>';
 $('board-legend').innerHTML='<span class="age-chip age-y2">−2.0</span> young for level <span class="age-chip age-o2">+2.0</span> old for level';
 $('board-note').textContent=(K==='h'?'Rates are from his highest 2026 level. OPS+ puts his OPS on his league\'s scale, so 100 is league average and 120 is 20% better.':'Rates are from his highest 2026 level and use batters faced. FIP is on his league\'s ERA scale.')+
  ' Probabilities come from the readiness model. Players who reached MLB in 2026 have no next-level or two-season figure because they are already there, and players who appeared in MLB before 2026 have no two-season figure, the same rule the model was trained on. Sort by sustained MLB time to rank everyone together. "2 clubs" marks a player whose 2026 rows belong to more than one club, and "multi-team" one whose line adds up more than one team. MLB veterans, players past the rookie limits of 130 at-bats or 50 innings, are hidden unless you include them.';
}
function boardCsv(){
 const L=boardList(),K=state.kind;
 const head=['player_id','name','org','team','level','position','age','age_vs_level',K==='h'?'pa_top_level':'bf_top_level','k_pct','bb_pct',K==='h'?'iso':'kbb_pct',K==='h'?'ops_plus':'fip','p_next_level','p_mlb_within_2','p_sustained_mlb','mlb_veteran','reached_mlb_2026','mlb_before_2026','line_combines_teams','clubs_2026','two_way'];
 const rows=L.map(r=>{const t=r.top||{};return [r.id,r.n,r.o,r.team,LV[r.lv],r.pos,r.a,r.ar2,r.nt,t.k,t.bb,K==='h'?t.iso:(t.k!=null?+(t.k-t.bb).toFixed(3):''),K==='h'?t.ops:t.fip,r.p.next?.p,r.p.mlb2?.p,r.p.sustain?.p,r.vet?1:0,r.inMLB?1:0,r.prior?1:0,r.multi?1:0,(r.oc||[r.o]).join(' '),twin(r)?1:0]});
 download('prospect-board-'+(K==='h'?'hitters':'pitchers')+(state.org==='all'?'':'-'+state.org)+'-2026.csv',[head,...rows]);
}
function download(name,rows){
 const csv=rows.map(r=>r.map(v=>v==null||(typeof v==='number'&&!isFinite(v))?'':/[",\n]/.test(String(v))?'"'+String(v).replace(/"/g,'""')+'"':v).join(',')).join('\n');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));a.download=name;document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},500);
}

// ---------- farm systems ----------
function farmRows(){
 const by={};for(const c of Object.keys(D.meta.orgs))by[c]={o:c,n:0,h:0,p:0,two:0,mlb2:0,sustain:0,inm:0,young:0,moved:0,top:null};
 // 3.4.1: a two-way player has a hitting and a pitching record. Each person counts once, with the higher
 // of his two estimates, so club totals do not double count him.
 for(const [pid,recs] of Object.entries(BYPID)){const L=recs.filter(r=>!r.vet&&by[r.o]);if(!L.length)continue;const r0=L[0],b=by[r0.o];
  b.n++;for(const r of L)b[r.k]++;if(L.length>1)b.two++;
  const best=k=>Math.max(0,...L.map(r=>r.p[k]?r.p[k].p:0));b.mlb2+=best('mlb2');b.sustain+=best('sustain');
  const top=L.filter(r=>r.p.sustain).sort((a,c)=>c.p.sustain.p-a.p.sustain.p)[0];if(top&&(!b.top||top.p.sustain.p>b.top.p.sustain.p))b.top=top;
  if(L.some(r=>r.inMLB))b.inm++;if(L.some(r=>r.ar2!=null&&r.ar2<=-2&&r.nt>=100))b.young++;if(L.some(r=>r.multi||r.cross))b.moved++}
 return Object.values(by);
}
function farm(){
 const R=farmRows(),key=state.farm,S=[...R].sort((a,b)=>b[key]-a[key]);
 if(!state.forg)state.forg=S[0].o;
 const W=boxW('farm-chart',520,640),lab=W<480?112:150,row=19,top=8,H=top+S.length*row+26,mx=Math.max(...S.map(r=>r[key]))*1.08,x=lin(0,mx,lab,W-46);
 let s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Expected MLB players by club">';
 for(const t of ticks(0,mx,5))s+='<line x1="'+x(t)+'" x2="'+x(t)+'" y1="'+top+'" y2="'+(H-22)+'" stroke="var(--grid)"/><text class="charttext" x="'+x(t)+'" y="'+(H-6)+'" text-anchor="middle">'+t+'</text>';
 S.forEach((r,i)=>{const y=top+i*row,on=r.o===state.forg;
  s+='<g data-tip="'+r.o+'" data-org="'+r.o+'" style="cursor:pointer"><rect x="0" y="'+y+'" width="'+W+'" height="'+row+'" fill="'+(on?'#e8f6ef':'transparent')+'"/><text class="axislabel" x="'+(lab-6)+'" y="'+(y+13.5)+'" text-anchor="end"'+(on?' font-weight="800"':'')+'>'+esc(D.meta.orgs[r.o].replace(/^(Arizona|Atlanta|Baltimore|Boston|Chicago|Cincinnati|Cleveland|Colorado|Detroit|Houston|Kansas City|Los Angeles|Miami|Milwaukee|Minnesota|New York|Philadelphia|Pittsburgh|San Diego|San Francisco|Seattle|St. Louis|Tampa Bay|Texas|Toronto|Washington) /,''))+'</text>'+
   '<rect x="'+lab+'" y="'+(y+3)+'" width="'+Math.max(2,x(r[key])-lab)+'" height="'+(row-6)+'" rx="4" fill="'+(on?'#086950':'#80a2a4')+'"/><text class="charttext" x="'+(x(r[key])+5)+'" y="'+(y+13.5)+'">'+f1(r[key])+'</text></g>'});
 $('farm-chart').innerHTML=s+'</svg>';
 hover($('farm-chart'),o=>{const r=R.find(x=>x.o===o);return '<b>'+esc(D.meta.orgs[o])+'</b><br>Expected sustained MLB players '+f1(r.sustain)+'<br>Expected in MLB within two '+f1(r.mlb2)+'<br>'+r.n+' players in the model'});
 $('farm-note').textContent=key==='sustain'?'Each bar adds up the chance that each of the club\'s 2026 minor leaguers reaches 300 plate appearances or 100 innings in MLB within three seasons.':'Each bar adds up the chance that each of the club\'s 2026 minor leaguers appears in MLB in 2027 or 2028. Players who already reached MLB in 2026 are not counted here.';
 $('farm-table').innerHTML='<table class="board"><thead><tr><th class="l">Club</th><th>Players</th><th>Hitters</th><th>Pitchers</th><th>Reached MLB in 2026</th><th>Expected in MLB within two</th><th>Expected sustained</th><th>2+ years young</th><th>Multi-team or two clubs</th><th class="l">Highest sustained chance</th></tr></thead><tbody>'+
  [...R].sort((a,b)=>b.sustain-a.sustain).map(r=>'<tr data-org="'+r.o+'"'+(r.o===state.forg?' class="on"':'')+'><td class="l"><b>'+r.o+'</b> '+esc(D.meta.orgs[r.o])+'</td><td>'+r.n+'</td><td>'+r.h+'</td><td>'+r.p+'</td><td>'+r.inm+'</td><td>'+f1(r.mlb2)+'</td><td>'+f1(r.sustain)+'</td><td>'+r.young+'</td><td>'+r.moved+'</td><td class="l">'+(r.top?esc(r.top.n)+' <small>'+pct(r.top.p.sustain.p)+'</small>':'—')+'</td></tr>').join('')+'</tbody></table>';
 $('farm-org').value=state.forg;orgLadder();
}
function orgPlayers(o){return PL.filter(r=>r.o===o&&!r.vet)}
function orgLadder(){
 const o=state.forg,T=D.meta.teams.filter(t=>t.org===o),P=orgPlayers(o);
 $('org-over').textContent=D.meta.orgs[o];$('org-title').textContent='Top players by level';
 $('org-ladder').innerHTML='<div class="ladder">'+[5,4,3,2,0].map(l=>{const names=T.filter(t=>LV.indexOf(t.level)===l).map(t=>t.team),L=P.filter(r=>r.lv===l).sort((a,b)=>(b.p.sustain?.p??0)-(a.p.sustain?.p??0));
  return '<div class="rung"><div class="lv">'+LV[l]+'<small>'+esc(names.join(', ')||'—')+'</small><small>'+L.length+' players</small></div><ol>'+L.slice(0,4).map(r=>'<li><button type="button" class="jump" data-id="'+r.u+'">'+esc(r.n)+'</button> <small class="muted">'+r.pos+', '+r.a+' '+ageChip(r.ar2)+' · sustained '+pct(r.p.sustain?.p)+(r.p.mlb2?' · MLB in 2 '+pct(r.p.mlb2.p):' · MLB in 2: '+noEst(r,'mlb2').short)+'</small></li>').join('')+'</ol></div>'}).join('')+'</div>';
}

// ---------- profile ----------
function sel(){return BYID[state.sel]}
function profile(){
 const r=sel();if(!r)return;const K=r.k;
 const levels26=[...new Set(H(r).filter(x=>x.season===CUR).map(x=>x.lv))].sort((a,b)=>b-a);
 const badges=['<span class="badge'+(r.nt<150?' bad':r.nt<300?' n':'')+'">'+SUP[r.nt>=300?0:r.nt>=150?1:2]+' sample · '+r.nt+' '+unit(K)+' at '+LVS[r.lv]+'</span>'];
 if(r.vet)badges.push('<span class="badge n">MLB veteran</span>');if(r.inMLB)badges.push('<span class="badge">Played in MLB in 2026</span>');if(r.up)badges.push('<span class="badge">Moved up during 2026</span>');if(r.cross)badges.push('<span class="badge bad">2026 rows in '+(r.oc||[]).length+' clubs: '+(r.oc||[]).join(', ')+'</span>');if(r.multi)badges.push('<span class="badge n">A 2026 line combines teams</span>');
 const tw=twin(r);if(tw)badges.push('<button type="button" class="jump badge" data-id="'+tw.u+'">Also has a '+(tw.k==='h'?'hitting':'pitching')+' record →</button>');
 const clubNote=r.cross||r.multi?'<p class="small club-note">'+(r.cross?'His 2026 rows belong to '+(r.oc||[]).map(c=>D.meta.orgs[c]).join(' and ')+'. ':'')+(r.multi?'At least one 2026 line adds up more than one team, and the source names only one of them. ':'')+'He is listed with the '+esc(D.meta.orgs[r.o])+', the club of the team named on his highest 2026 line. Season totals cannot show the order of moves, so check his transactions before relying on the club.</p>':'';
 const LLa=LL[K][CUR*10+r.lv];
 $('p-head').innerHTML='<div><div class="over">'+(K==='h'?'Hitter':'Pitcher')+' · '+POS[r.pos]+'</div><h2>'+esc(r.n)+'</h2><p class="line">'+esc(D.meta.orgs[r.o])+' · '+esc(r.team)+' ('+LV[r.lv]+') · 2026 levels: '+levels26.map(l=>LV[l]).join(', ')+'</p><div class="badges">'+badges.join('')+'</div>'+clubNote+'</div>'+
  '<dl><div><dt>Age in 2026</dt><dd>'+r.a+'</dd></div><div><dt>Age for level</dt><dd>'+sg(r.ar2)+'<small>'+LV[r.lv]+' average '+f1(LLa?LLa[LLa.length-1]/10:null)+'</small></dd></div><div><dt>2026 '+unit(K)+'</dt><dd>'+r.na+'<small>'+r.nt+' at his top level</small></dd></div>'+
  '<div><dt>First pro season</dt><dd>'+(CUR-r.sx[PERF[K].length])+'<small>in this data, which starts in 2006</small></dd></div><div><dt>MLB seasons</dt><dd>'+M(r).length+'<small>'+(M(r).length?'first in '+M(r)[0].season:'none yet')+'</small></dd></div><div><dt>Production percentile</dt><dd>'+(r.prod==null?'—':ord(r.prod))+'<small>'+(K==='h'?'OPS against his league':'K−BB% against his league')+'</small></dd></div></dl>';
 // readiness boxes
 $('p-ready').innerHTML=OUTS.map(k=>{
  if(!r.p[k]){const w=noEst(r,k);return '<div class="rbox na"><div class="over">'+OUT_SHORT[k]+'</div><div class="big">'+w.head+'</div><p>'+w.body+'</p></div>'}
  const P=r.p[k],b=baseRate(r,k);
  return '<div class="rbox"><div class="over">'+OUT_SHORT[k]+'</div><h3>'+esc(D.meta.outcomes[k])+'</h3><div class="big">'+pct(P.p)+'</div><div class="rng">80% range '+pct(P.lo)+' to '+pct(P.hi)+'</div>'+bar01(P.p,P.lo,P.hi,b?b.v:null)+'<p>'+(b?'Dashed line: '+pct(b.v)+', the '+esc(b.txt)+'.':'')+'</p></div>'}).join('');
 drivers();flags();riskCard();path();trends();percentiles();ageChart();mleCard();yoy();comps();pathwaysCard();career();
 $('p-whatif').disabled=r.vet;
}
function drivers(){
 const r=sel(),k=state.drv;for(const b of document.querySelectorAll('#drv-seg button'))b.setAttribute('aria-pressed',b.dataset.drv===k);
 $('drv-title').textContent='Drivers: '+lowFirst(OUT_SHORT[k]);
 if(!r.p[k]){$('drv-chart').innerHTML='<p class="center muted">'+esc(noEst(r,k).body)+'</p>';$('drv-note').textContent='';return}
 const S=score(r,k),G=D.driver_groups[r.k];let items=S.g.map((v,i)=>({g:G[i],v})).filter(x=>x.g!=='Other');
 items.sort((a,b)=>Math.abs(b.v)-Math.abs(a.v));const shown=items.filter(x=>Math.abs(x.v)>=0.05).slice(0,8),rest=items.filter(x=>!shown.includes(x)).reduce((a,x)=>a+x.v,0)+(S.g[G.indexOf('Other')]||0);
 if(Math.abs(rest)>=0.05)shown.push({g:'Everything else',v:rest});
 const W=boxW('drv-chart',520,640),lab=W<480?124:170,row=30,H=shown.length*row+34,mx=Math.max(1,...shown.map(x=>Math.abs(x.v)))*1.15,x=lin(-mx,mx,lab,W-40),z=x(0);
 let s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="What raises and lowers his estimate">';
 s+='<line x1="'+z+'" x2="'+z+'" y1="0" y2="'+(H-26)+'" stroke="var(--axis)"/><text class="charttext" x="'+(z-6)+'" y="'+(H-8)+'" text-anchor="end">lowers his odds</text><text class="charttext" x="'+(z+6)+'" y="'+(H-8)+'">raises his odds</text>';
 shown.forEach((d,i)=>{const y=i*row+4,x1=x(d.v),pos=d.v>=0,m=Math.exp(Math.abs(d.v));
  s+='<g data-tip="'+i+'"><rect x="0" y="'+y+'" width="'+W+'" height="'+row+'" fill="transparent"/><text class="axislabel" x="'+(lab-10)+'" y="'+(y+18)+'" text-anchor="end">'+esc(d.g)+'</text><rect x="'+Math.min(z,x1)+'" y="'+(y+7)+'" width="'+Math.max(2,Math.abs(x1-z))+'" height="15" rx="4" fill="'+(pos?'#086950':'#ab452d')+'"/>'+
   '<text class="charttext" x="'+(pos?x1+5:x1-5)+'" y="'+(y+18)+'" text-anchor="'+(pos?'start':'end')+'">'+(pos?'×':'÷')+f1(m)+'</text></g>'});
 $('drv-chart').innerHTML=s+'</svg>';
 hover($('drv-chart'),i=>{const d=shown[+i];return '<b>'+esc(d.g)+'</b><br>'+(d.v>=0?'Multiplies':'Divides')+' his odds by '+f1(Math.exp(Math.abs(d.v)),2)+' compared with an average player in the seasons the model was fit on.'});
 const m=D.models[r.k][k];
 $('drv-note').textContent='Each bar shows how far one part of his record moves his odds, compared with an average '+(r.k==='h'?'hitter':'pitcher')+' in the '+m.fit_seasons[0]+'–'+m.fit_seasons[m.fit_seasons.length-1]+' seasons the model was fit on, whose chance was '+pct(S.base)+'. These are the model\'s weights, learned from what happened to past players. They describe patterns, not causes.';
}
const FLAG={
 h:{contact:['work','Swing and miss',v=>'He struck out in '+f1(v[0]/10)+'% of plate appearances, '+ord(v[1])+' percentile for contact at his level.','Work on two-strike approach and contact in the zone.','Confirm with zone contact and chase rates from Trackman or Hawk-Eye, which this data does not include.'],
  discipline:['work','Walk rate',v=>'He walked in '+f1(v[0]/10)+'% of plate appearances, '+ord(v[1])+' percentile at his level.','Work on swing decisions and pitch selection.','Check chase rate in tracking data, since a low walk rate can also come from an aggressive plan that is working.'],
  power:['work','Power',v=>'Isolated power of '+r3(v[0]/1000)+', '+ord(v[1])+' percentile at his level.','Look at bat speed, swing path and how often he pulls the ball in the air.','Check exit velocity and bat speed. Isolated power needs about 300 plate appearances before it settles.'],
  power_drop:['check','Power fell from 2025',v=>'His power mark fell from '+f1(v[0]/10,0)+' to '+f1(v[1]/10,0)+' at his top level (100 is league average).','Ask the staff about injuries, swing changes or the jump in level.','Compare exit velocity and launch angle across the two seasons.'],
  babip:['check','Results on balls in play may not hold',v=>'He hit '+r3(v[0]/1000)+' on balls in play, '+ord(v[1])+' percentile. Most hitters drift back toward the league average.','Do not build the promotion case on batting average alone.','Check batted-ball quality and sprint speed to see how much of it is skill.'],
  speed:['strength','Running game',v=>'He attempted steals more often than most hitters at his level ('+ord(v[0])+' percentile).','Put it to use on the bases and at positions where range matters.','Confirm with sprint speed and success rate.'],
  promote:['strength','Producing at this level',v=>'OPS+ of '+v[0]+' at his top level, '+ord(v[1])+' percentile.','A candidate for a harder assignment if the staff agrees the skills behind it are real.','Check whether the line holds up in tracking data against better pitching.']},
 p:{command:['work','Walks',v=>'He walked '+f1(v[0]/10)+'% of batters, '+ord(v[1])+' percentile for control at his level.','Work on strike-throwing, first-pitch strikes and the zone rate of each pitch.','Check zone rate and release consistency in pitch tracking.'],
  bats:['work','Missing bats',v=>'He struck out '+f1(v[0]/10)+'% of batters, '+ord(v[1])+' percentile at his level.','Look at the arsenal for velocity, movement and a putaway pitch.','Check whiff rate by pitch type. The arsenal lab in this platform shows how that is done with Statcast data.'],
  hr:['check','Home runs allowed',v=>'He allowed a home run to '+f1(v[0]/10)+'% of batters, '+ord(v[1])+' percentile. Home run rate is the slowest pitching rate to settle.','Treat it as a watch item unless the contact against him is hard.','Check fly-ball rate, exit velocity allowed and home park.'],
  luck:['check','ERA well above FIP',v=>'His ERA of '+f1(v[0]/100,2)+' sits well above a FIP of '+f1(v[1]/100,2)+'.','Judge him on strikeouts, walks and home runs more than on ERA.','Look at the defense behind him, sequencing and batted-ball quality.'],
  innings:['check','Starter workload',v=>'He started '+v[0]+'% of his games but threw '+v[1]+' innings.','Plan the 2027 innings build-up with the medical staff.','Check for injured-list time, piggyback use or a planned limit.'],
  promote:['strength','Dominating this level',v=>'K−BB% of '+f1(v[0]/10)+' at his top level, '+ord(v[1])+' percentile.','A candidate for a harder assignment.','Check whether the stuff supports it with velocity, movement and whiff data.']},
 both:{old:['check','Old for the level',v=>'He is '+f1(v[0]/10)+' years older than the average player at his level.','Production here counts for less, so a harder assignment is the fair test.','Check whether injuries or a late start explain the age.'],
  young:['strength','Young for the level',v=>'He is '+f1(v[0]/10)+' years younger than the average player at his level.','Holding his own here is a good sign by itself. Let the line settle before a second jump.','Watch for fatigue late in the season.'],
  small:['check','Small sample',v=>'Only '+v[0]+' '+'@U'+' at his top level.','Read every rate on this page with caution.','Wait for more playing time or lean on scouting reports.']}
};
function flagItems(r){return r.fl.map(f=>{const [code,sup,...v]=f,F=FLAG[r.k][code]||FLAG.both[code];return {code,type:F[0],title:F[1],what:F[2](v).replace('@U',unitLong(r.k)),todo:F[3],confirm:F[4],sup}})}
function flags(){
 const r=sel(),I=flagItems(r),order={work:0,check:1,strength:2};I.sort((a,b)=>order[a.type]-order[b.type]);
 $('p-flags').innerHTML=(I.length?I.map(f=>'<div class="flag '+f.type+'"><h3><span class="kind-tag '+f.type+'">'+({work:'Work on',check:'Check',strength:'Strength'})[f.type]+'</span>'+esc(f.title)+' <span class="badge n">'+SUP[f.sup]+' evidence</span></h3><p>'+esc(f.what)+' '+esc(f.todo)+'</p><p class="conf">'+esc(f.confirm)+'</p>'+flagVal(r.k,f.code).map(v=>'<p class="conf">'+verdictTag(v.verdict)+' '+esc(valSentence(v))+'</p>').join('')+'</div>').join('')
  :'<p class="note">No statistical flags. His rates sit in the normal range for his level, so the priorities have to come from scouting and tracking data.</p>')+
  '<p class="small muted">Flags come from fixed rules on his 2026 rates and percentiles. Evidence is strong with '+SUP_TXT[0]+' '+unitLong(r.k)+' at his top level, moderate with '+SUP_TXT[1]+' and limited '+SUP_TXT[2]+'. Each flag names the tracking or scouting check that would confirm it.</p>';
}
function path(){
 const r=sel(),h=H(r),m=M(r),seasons=[...h.map(x=>x.season),...m.map(x=>x.season)],s0=Math.min(...seasons),s1=Math.max(CUR,...seasons);
 const used=new Set([0,2,3,4,5,6,...h.map(x=>x.lv)]),rows=[6,5,4,3,2,1,0].filter(l=>used.has(l));
 const W=boxW('path-chart',960,1200),nar=W<600,L=nar?84:120,R=nar?12:20,T=14,rowH=nar?32:40,Hh=T+rows.length*rowH+34,x=lin(s0-0.6,s1+0.6,L,W-R),y=l=>T+rows.indexOf(l)*rowH+rowH/2,rad=n=>3+9*Math.sqrt(Math.min(n,650)/650);
 let s='<svg viewBox="0 0 '+W+' '+Hh+'" role="img" aria-label="Levels he played each season">';
 rows.forEach(l=>{s+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+y(l)+'" y2="'+y(l)+'" stroke="var(--grid)"/><text class="axislabel" x="'+(L-10)+'" y="'+(y(l)+4)+'" text-anchor="end">'+LV[l]+'</text>'});
 const step=s1-s0>(nar?6:14)?(nar&&s1-s0>12?4:2):1;for(let v=s0;v<=s1;v++){if((v-s0)%step)continue;s+='<text class="charttext" x="'+x(v)+'" y="'+(Hh-10)+'" text-anchor="middle">'+v+'</text>'}
 if(s0<=2020&&s1>=2020)s+='<rect x="'+(x(2020)-14)+'" y="'+T+'" width="28" height="'+(rows.length*rowH)+'" fill="#f3f6f5"/><text class="charttext" x="'+x(2020)+'" y="'+(T+12)+'" text-anchor="middle" font-size="10">no MiLB</text>';
 const topBy={};for(const q of h)topBy[q.season]=Math.max(topBy[q.season]??-1,q.lv);for(const q of m)if((q.n??q.ip)>0)topBy[q.season]=6;
 const pts=Object.keys(topBy).map(Number).sort((a,b)=>a-b).map(v=>x(v)+','+y(topBy[v]));
 s+='<polyline points="'+pts.join(' ')+'" fill="none" stroke="#9fb3af" stroke-width="2"/>';
 h.forEach((q,i)=>{s+='<circle data-tip="h'+i+'" cx="'+x(q.season)+'" cy="'+y(q.lv)+'" r="'+rad(q.n)+'" fill="'+AGE_COL[ageBin5(q.ar)]+'" stroke="#fff" stroke-width="2"/>'});
 m.forEach((q,i)=>{const n=r.k==='h'?q.n:q.ip*4.3;s+='<circle data-tip="m'+i+'" cx="'+x(q.season)+'" cy="'+y(6)+'" r="'+rad(n)+'" fill="#0b303b" stroke="#fff" stroke-width="2"/>'});
 $('path-chart').innerHTML=s+'</svg>';
 $('path-legend').innerHTML=['2+ years young','1–2 young','within a year','1–2 old','2+ years old'].map((t,i)=>'<span><span class="sw" style="background:'+AGE_COL[[0,1,2,4,5][i]]+'"></span>'+t+'</span>').join('')+'<span><span class="sw" style="background:#0b303b"></span>MLB</span>';
 const cap=$('path-cap');
 hover($('path-chart'),id=>{const i=+id.slice(1);if(id[0]==='h'){const q=h[i];const t='<b>'+q.season+' · '+LV[q.lv]+'</b><br>'+esc(q.team)+'<br>Age '+q.age+' ('+sg(q.ar)+' for level) · '+q.n+' '+unit(r.k)+'<br>'+(r.k==='h'?'K '+rate(q.k)+' · BB '+rate(q.bb)+' · ISO '+r3(q.iso)+' · OPS+ '+q.ops:'IP '+f1(q.ip)+' · K '+rate(q.k)+' · BB '+rate(q.bb)+' · FIP '+f1(q.fip,2));cap.innerHTML=t.replace(/<br>/g,' · ');return t}
  const q=m[i],t='<b>'+q.season+' · MLB</b><br>'+(r.k==='h'?q.n+' PA · K '+rate(q.k)+' · BB '+rate(q.bb)+' · OBP '+r3(q.obp)+' · SLG '+r3(q.slg):f1(q.ip)+' IP · K '+rate(q.k)+' · BB '+rate(q.bb)+' · ERA '+f1(q.era,2));cap.innerHTML=t.replace(/<br>/g,' · ');return t});
}
function lineChart(series,ref,opt){
 // series: [{x,y,n}], ref: [{x,y}] league line
 const W=300,Hh=170,L=44,R=10,T=12,B=26,xs=series.map(d=>d.x),vals=[...series.map(d=>d.y),...ref.map(d=>d.y)].filter(v=>v!=null);
 if(!vals.length)return '<p class="muted small">No data.</p>';
 let lo=Math.min(...vals),hi=Math.max(...vals);const pad=(hi-lo)*0.15||Math.abs(hi)*0.1||1;lo-=pad;hi+=pad;if(opt.zero&&lo<0)lo=0;
 const x0=Math.min(...xs),x1=Math.max(...xs),x=lin(x0-0.5,x1+0.5,L,W-R),y=lin(lo,hi,Hh-B,T);
 let s='<svg viewBox="0 0 '+W+' '+Hh+'">';
 for(const t of ticks(lo,hi,4))s+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+y(t)+'" y2="'+y(t)+'" stroke="var(--grid)"/><text class="charttext" x="'+(L-6)+'" y="'+(y(t)+4)+'" text-anchor="end" font-size="10.5">'+opt.fmt(t)+'</text>';
 const st=x1-x0>8?2:1;for(let v=x0;v<=x1;v++)if(!((v-x0)%st))s+='<text class="charttext" x="'+x(v)+'" y="'+(Hh-8)+'" text-anchor="middle" font-size="10.5">'+(x1-x0>5?"'"+String(v).slice(2):v)+'</text>';
 const pl=a=>a.filter(d=>d.y!=null).map(d=>x(d.x)+','+y(d.y)).join(' ');
 s+='<polyline points="'+pl(ref)+'" fill="none" stroke="#8a9a97" stroke-width="1.6" stroke-dasharray="4 3"/><polyline points="'+pl(series)+'" fill="none" stroke="#257de0" stroke-width="2"/>';
 series.forEach((d,i)=>{if(d.y==null)return;const small=d.n<100;s+='<circle data-tip="'+opt.id+'|'+i+'" cx="'+x(d.x)+'" cy="'+y(d.y)+'" r="'+(small?4:4.5)+'" fill="'+(small?'#fff':'#257de0')+'" stroke="#257de0" stroke-width="2"/>'});
 return s+'</svg>';
}
function trends(){
 const r=sel(),S=season(r),K=r.k;
 const defs=K==='h'?[['k','Strikeout rate',v=>f1(100*v,0)+'%',v=>rate(v)],['bb','Walk rate',v=>f1(100*v,0)+'%',v=>rate(v)],['iso','Isolated power',v=>r3(v),v=>r3(v)],['ops','OPS+ (league = 100)',v=>f1(v,0),v=>f1(v,0)]]
  :[['k','Strikeout rate',v=>f1(100*v,0)+'%',v=>rate(v)],['bb','Walk rate',v=>f1(100*v,0)+'%',v=>rate(v)],['kbb','K−BB%',v=>f1(100*v,0)+'%',v=>rate(v)],['fip','FIP',v=>f1(v,1),v=>f1(v,2)]];
 $('trend-grid').innerHTML=defs.map(([f,label,fmt],j)=>'<figure><figcaption>'+label+'<span>'+(S.length>1?S[0].season+'–'+S[S.length-1].season:S[0].season)+'</span></figcaption>'+lineChart(S.map(d=>({x:d.season,y:d[f],n:d.n})),S.map(d=>({x:d.season,y:d.lg[f]})),{fmt,id:j,zero:f!=='ops'})+'</figure>').join('');
 hover($('trend-grid'),t=>{const [j,i]=t.split('|').map(Number),d=S[i],[f,label,,fmt2]=defs[j];return '<b>'+d.season+' · '+d.lv.map(l=>LVS[l]).join(', ')+'</b><br>'+label+' '+fmt2(d[f])+'<br>League at his levels '+fmt2(d.lg[f])+'<br>'+d.n+' '+unit(K)+(d.n<100?' (hollow: under 100)':'')});
 $('trend-note').textContent='Blue is his line for each minor league season with every level he played combined. The dashed gray line is the league average at the same mix of levels. Hollow points have fewer than 100 '+unitLong(K)+'. '+(K==='p'?'FIP is on each league\'s ERA scale, so the gray line is the league ERA.':'')+(M(r).length?' His MLB seasons are in the career table below.':'');
}
function percentiles(){
 const r=sel(),defs=D.pct_defs[r.k];
 $('pct-title').textContent='2026 percentiles among '+LV[r.lv]+' '+(r.k==='h'?'hitters':'pitchers');
 $('p-pct').innerHTML=defs.map(([key,label,desc],i)=>{const v=r.pc[i];const c=v==null?'#ccc':v>=80?'#086950':v<=20?'#ab452d':'#5f8f95';
  return '<div class="pctrow"><div class="nm">'+label+'<small>'+desc+'</small></div><svg viewBox="0 0 300 18" aria-hidden="true"><rect x="0" y="6" width="300" height="6" rx="3" fill="#e7eeeb"/>'+[25,50,75].map(t=>'<line x1="'+3*t+'" x2="'+3*t+'" y1="3" y2="15" stroke="#fff" stroke-width="2"/>').join('')+(v==null?'':'<rect x="0" y="6" width="'+3*v+'" height="6" rx="3" fill="'+c+'" opacity=".35"/><circle cx="'+Math.min(294,Math.max(6,3*v))+'" cy="9" r="6" fill="'+c+'" stroke="#fff" stroke-width="2"/>')+'</svg><b>'+(v==null?'—':v)+'</b></div>'}).join('');
 $('pct-note').textContent='Percentiles are out of 100 against 2026 '+LV[r.lv]+' '+(r.k==='h'?'hitters':'pitchers')+' with at least '+D.meta.min_pct+' '+unitLong(r.k)+' at that level, using his line at his highest level. Higher is always better.'+(r.nt<D.meta.min_pct?' His own sample there is '+r.nt+', below that bar, so treat these as rough.':'');
}
function ageChart(){
 const r=sel(),AD=D.age_dist[r.k],mine=H(r).filter(x=>x.season===CUR),rows=[5,4,3,2,0];
 const W=boxW('age-chart',520,640),L=W<480?80:110,R=16,T=8,rowH=34,Hh=T+rows.length*rowH+28,x=lin(16,32,L,W-R),y=i=>T+i*rowH+rowH/2;
 let s='<svg viewBox="0 0 '+W+' '+Hh+'" role="img" aria-label="Age against each level">';
 for(let a=16;a<=32;a+=(W<480?4:2))s+='<line x1="'+x(a)+'" x2="'+x(a)+'" y1="'+T+'" y2="'+(Hh-24)+'" stroke="var(--grid)"/><text class="charttext" x="'+x(a)+'" y="'+(Hh-8)+'" text-anchor="middle">'+a+'</text>';
 rows.forEach((l,i)=>{const q=AD[LV[l]];if(!q)return;const yy=y(i);
  s+='<text class="axislabel" x="'+(L-10)+'" y="'+(yy+4)+'" text-anchor="end">'+LV[l]+'</text><line x1="'+x(q[0])+'" x2="'+x(q[4])+'" y1="'+yy+'" y2="'+yy+'" stroke="#9fb3af" stroke-width="2"/><rect x="'+x(q[1])+'" y="'+(yy-8)+'" width="'+(x(q[3])-x(q[1]))+'" height="16" rx="4" fill="#dbe6e3"/><line x1="'+x(q[2])+'" x2="'+x(q[2])+'" y1="'+(yy-8)+'" y2="'+(yy+8)+'" stroke="#51676c" stroke-width="2"/>';
  for(const m of mine.filter(z=>z.lv===l)){const cx=x(Math.min(32,Math.max(16,m.age)));s+='<path data-tip="'+l+'" d="M'+cx+' '+(yy-9)+'l9 9-9 9-9-9z" fill="'+AGE_COL[ageBin5(m.ar)]+'" stroke="#0b303b" stroke-width="1.5"/>'}});
 $('age-chart').innerHTML=s+'</svg>';
 hover($('age-chart'),l=>{const q=AD[LV[l]],m=mine.find(z=>z.lv===+l);return '<b>'+LV[l]+'</b><br>His age '+m.age+' ('+sg(m.ar)+' against the level average '+f1(q[5])+')<br>Middle half of the level: '+q[1]+' to '+q[3]});
}
function mleCard(){
 const r=sel(),T=D.translations[r.k],ml=r.ml;
 if(!ml){$('p-mle').innerHTML='<p class="note">No MLB-equivalent line. A translation needs at least 100 '+unitLong(r.k)+' at High-A or above in 2026'+(r.lv<3?', and he played below High-A.':', and his sample at '+LV[r.lv]+' is '+r.nt+'.')+'</p>';return}
 const lv=LV[ml[0]],recent=ml[1],F=(recent?T.factors_recent:T.factors)[lv],L=D.mlb_league[r.k][String(CUR)],v=ml.slice(2).map(x=>x/1000);
 const box=(l,val,lg,sub)=>'<div><span>'+l+'</span><b>'+val+'</b><small>'+(lg??'')+(sub?sub:'')+'</small></div>';
 const html=r.k==='h'?box('K%',rate(v[0]),'MLB avg '+rate(L.k))+box('BB%',rate(v[1]),'MLB avg '+rate(L.bb))+box('ISO',r3(v[2]),'MLB avg '+r3(L.iso))+box('AVG',r3(v[3]),'from the rates above')+box('OBP',r3(v[4]),'')+box('SLG',r3(v[5]),'')
  :box('K%',rate(v[0]),'MLB avg '+rate(L.k))+box('BB%',rate(v[1]),'MLB avg '+rate(L.bb))+box('HR per BF',rate(v[2]),'MLB avg '+rate(L.hr))+box('Ground-ball share',rate(v[3],0),'MLB avg '+rate(L.gb,0))+box('FIP',f1(v[4]*10,2),'on the 2026 MLB scale');
 const te=T.test.k;
 $('p-mle').innerHTML='<div class="mle">'+html+'</div><p class="small">Translated from his 2026 '+lv+' line ('+r.nt+' '+unit(r.k)+') with factors fit on '+num(F.pairs)+' players who went from '+lv+' to MLB '+(recent?'in 2021 or later':'between 2006 and 2018')+', then pulled toward the MLB average because minor league rates only partly carry over. In the 2021–2026 test on '+num(te.pairs)+' players, translated strikeout rates missed the next MLB season by '+f1(100*te.mae_translated)+' points on average, against '+f1(100*te.mae_raw)+' for the raw minor league rate.</p><p class="small muted">This is an equivalent line, not a forecast of playing time. Park effects and the 2023 rule changes are not modeled.</p>';
}
function yoy(){
 const r=sel(),S=season(r),a=S.find(d=>d.season===CUR-1),b=S.find(d=>d.season===CUR);
 $('yoy-title').textContent='What changed from '+(CUR-1)+' to '+CUR;
 if(!a||!b){$('p-yoy').innerHTML='<p class="note">'+(b?'No '+(CUR-1)+' minor league season in the data, so there is nothing to compare yet.':'No 2026 minor league line.')+'</p>';return}
 const F=r.k==='h'?[['Levels',d=>d.lv.map(l=>LVS[l]).join(', '),null],['Age for level',d=>sg(d.ar),(x,y)=>sg(y.ar-x.ar)],['PA',d=>d.n,null],['K%',d=>rate(d.k),(x,y)=>sg(100*(y.k-x.k))],['BB%',d=>rate(d.bb),(x,y)=>sg(100*(y.bb-x.bb))],['ISO',d=>r3(d.iso),(x,y)=>sg(1000*(y.iso-x.iso),0)+' pts'],['BABIP',d=>r3(d.babip),(x,y)=>sg(1000*(y.babip-x.babip),0)+' pts'],['OPS+',d=>f1(d.ops,0),(x,y)=>sg(y.ops-x.ops,0)]]
  :[['Levels',d=>d.lv.map(l=>LVS[l]).join(', '),null],['Age for level',d=>sg(d.ar),(x,y)=>sg(y.ar-x.ar)],['IP',d=>f1(d.ip),null],['K%',d=>rate(d.k),(x,y)=>sg(100*(y.k-x.k))],['BB%',d=>rate(d.bb),(x,y)=>sg(100*(y.bb-x.bb))],['K−BB%',d=>rate(d.kbb),(x,y)=>sg(100*(y.kbb-x.kbb))],['HR per BF',d=>rate(d.hr),(x,y)=>sg(100*(y.hr-x.hr))],['FIP',d=>f1(d.fip,2),(x,y)=>sg(y.fip-x.fip,2)]];
 $('p-yoy').innerHTML='<table><thead><tr><th class="l">Measure</th><th>'+(CUR-1)+'</th><th>'+CUR+'</th><th>Change</th><th>League change</th></tr></thead><tbody>'+F.map(([l,f,d])=>{const key={'K%':'k','BB%':'bb','ISO':'iso','BABIP':'babip','OPS+':'ops','K−BB%':'kbb','HR per BF':'hr','FIP':'fip'}[l];
  const lg=key&&a.lg[key]!=null&&b.lg[key]!=null&&key!=='ops'?(['iso','babip'].includes(key)?sg(1000*(b.lg[key]-a.lg[key]),0)+' pts':key==='fip'?sg(b.lg[key]-a.lg[key],2):sg(100*(b.lg[key]-a.lg[key]))):'';
  return '<tr><td class="l">'+l+'</td><td>'+f(a)+'</td><td>'+f(b)+'</td><td>'+(d?d(a,b):'')+'</td><td>'+lg+'</td></tr>'}).join('')+'</tbody></table><p class="small muted">Each season combines every level he played. The league change column shows how much of a move came from the levels changing around him, since rates shift from one level to the next.</p>';
}
function compsOf(r){return r.cp.map(([i,s])=>{const c=D.comps[i];return {sim:s,name:c[0],season:c[1],lv:c[2],age:c[3],n:c[4],l:c.slice(5,9),first:c[9],vol:c[10],rate:c[11],next:c[12],mlb2:c[13],sustain:c[14],path:c[15]}})}
function comps(){
 const r=sel(),C=compsOf(r),K=r.k;
 $('comp-title').textContent='Players who looked like him at '+LV[r.lv]+', and what happened';
 if(!C.length){$('comp-sum').textContent=r.vet?'Comparables are only drawn for players before they establish themselves in MLB.':'No comparables for this player.';$('p-comps').innerHTML='';return}
 const n=C.length,c=k=>C.filter(x=>x[k]).length;
 $('comp-sum').innerHTML='<b>'+c('next')+' of '+n+'</b> moved up the next season, <b>'+c('mlb2')+' of '+n+'</b> reached MLB within two seasons and <b>'+c('sustain')+' of '+n+'</b> had sustained MLB time within three.';
 const yn=v=>v?'<span class="yes">Yes</span>':'<span class="no">No</span>';
 $('p-comps').innerHTML='<table><thead><tr><th class="l">Player</th><th>Season</th><th>Age</th><th>'+unit(K)+'</th><th>K%</th><th>BB%</th><th>'+(K==='h'?'ISO':'ERA')+'</th><th>'+(K==='h'?'OPS+':'FIP')+'</th><th>Similarity</th><th>Moved up</th><th>MLB in 2</th><th>First MLB</th><th>'+(K==='h'?'MLB PA':'MLB IP')+'</th><th>'+(K==='h'?'MLB OPS':'MLB ERA')+'</th><th>Sustained</th></tr></thead><tbody>'+
  C.map(x=>'<tr><td class="l">'+esc(x.name)+'</td><td>'+x.season+'</td><td>'+x.age+'</td><td>'+x.n+'</td><td>'+rate(x.l[0]/1e3)+'</td><td>'+rate(x.l[1]/1e3)+'</td><td>'+(K==='h'?r3(x.l[2]/1e3):f1(x.l[2]/100,2))+'</td><td>'+(K==='h'?x.l[3]:f1(x.l[3]/100,2))+'</td><td>'+x.sim+'</td><td>'+yn(x.next)+'</td><td>'+yn(x.mlb2)+'</td><td>'+(x.first??'—')+'</td><td>'+(x.vol?num(x.vol):'—')+'</td><td>'+(x.rate==null?'—':K==='h'?r3(x.rate/1e3):f1(x.rate/100,2))+'</td><td>'+yn(x.sustain)+'</td></tr>').join('')+'</tbody></table>';
}
function career(){
 const r=sel(),K=r.k,h=H(r);
 const head=K==='h'?['Season','Level','Team','Age','vs level','PA','K%','BB%','ISO','BABIP','OBP','SLG','OPS+','HR','SB']:['Season','Level','Team','Age','vs level','BF','IP','G','GS','K%','BB%','HR/BF','GO share','ERA','FIP'];
 $('p-career').innerHTML='<table><thead><tr>'+head.map((x,i)=>'<th'+(i<3?' class="l"':'')+'>'+x+'</th>').join('')+'</tr></thead><tbody>'+h.map(q=>'<tr><td class="l">'+q.season+'</td><td class="l">'+LV[q.lv]+'</td><td class="l">'+esc(q.team)+'</td><td>'+q.age+'</td><td>'+sg(q.ar)+'</td><td>'+q.n+'</td>'+
  (K==='h'?'<td>'+rate(q.k)+'</td><td>'+rate(q.bb)+'</td><td>'+r3(q.iso)+'</td><td>'+r3(q.babip)+'</td><td>'+r3(q.obp)+'</td><td>'+r3(q.slg)+'</td><td>'+(q.ops??'—')+'</td><td>'+q.hr+'</td><td>'+q.sb+'</td>'
   :'<td>'+f1(q.ip)+'</td><td>'+q.g+'</td><td>'+q.gs+'</td><td>'+rate(q.k)+'</td><td>'+rate(q.bb)+'</td><td>'+rate(q.hr)+'</td><td>'+rate(q.gb,0)+'</td><td>'+f1(q.era,2)+'</td><td>'+f1(q.fip,2)+'</td>')+'</tr>').join('')+'</tbody></table>';
 const m=M(r);
 $('p-mlb').innerHTML=m.length?'<h3 style="margin:18px 0 6px">MLB</h3><div class="clip"><table><thead><tr><th class="l">Season</th>'+(K==='h'?'<th>PA</th><th>K%</th><th>BB%</th><th>ISO</th><th>OBP</th><th>SLG</th>':'<th>IP</th><th>G</th><th>GS</th><th>K%</th><th>BB%</th><th>ERA</th>')+'</tr></thead><tbody>'+
  m.map(q=>'<tr><td class="l">'+q.season+'</td>'+(K==='h'?'<td>'+q.n+'</td><td>'+rate(q.k)+'</td><td>'+rate(q.bb)+'</td><td>'+r3(q.iso)+'</td><td>'+r3(q.obp)+'</td><td>'+r3(q.slg)+'</td>':'<td>'+f1(q.ip)+'</td><td>'+q.g+'</td><td>'+q.gs+'</td><td>'+rate(q.k)+'</td><td>'+rate(q.bb)+'</td><td>'+f1(q.era,2)+'</td>')+'</tr>').join('')+'</tbody></table></div>':'';
}
function playerCsv(){
 const r=sel(),K=r.k,h=H(r);
 const head=K==='h'?['season','level','team','age','age_vs_level','pa','k_pct','bb_pct','iso','babip','obp','slg','ops_plus','hr','sb']:['season','level','team','age','age_vs_level','bf','ip','g','gs','k_pct','bb_pct','hr_per_bf','go_share','era','fip'];
 const rows=h.map(q=>K==='h'?[q.season,LV[q.lv],q.team,q.age,q.ar,q.n,q.k,q.bb,q.iso,q.babip,q.obp,q.slg,q.ops,q.hr,q.sb]:[q.season,LV[q.lv],q.team,q.age,q.ar,q.n,q.ip,q.g,q.gs,q.k,q.bb,q.hr,q.gb,q.era,q.fip]);
 download(fold(r.n).replace(/[^a-z0-9]+/g,'-')+'-minor-league-record.csv',[head,...rows]);
}

// ---------- compare ----------
function compare(){
 const C=state.cmp.map(id=>BYID[id]).filter(Boolean);
 $('cmp-chips').innerHTML=C.map((r,i)=>'<button type="button" data-rm="'+r.u+'"><span class="cmp-sw" style="background:'+CMP[i]+'"></span>'+esc(r.n)+' ✕</button>').join('');
 $('cmp-empty').hidden=C.length>=2;$('cmp-body').hidden=C.length<2;if(C.length<2)return;
 const K=C[0].k;
 // readiness grouped bars
 const W=boxW('cmp-ready',520,640),lab=W<480?112:150,gh=C.length*18+26,Hh=OUTS.length*gh+26,x=lin(0,1,lab,W-50);
 let s='<svg viewBox="0 0 '+W+' '+Hh+'" role="img" aria-label="Readiness probabilities side by side">';
 for(const t of [0,.25,.5,.75,1])s+='<line x1="'+x(t)+'" x2="'+x(t)+'" y1="0" y2="'+(Hh-22)+'" stroke="var(--grid)"/><text class="charttext" x="'+x(t)+'" y="'+(Hh-6)+'" text-anchor="middle">'+100*t+'%</text>';
 OUTS.forEach((k,j)=>{const y0=j*gh+4;s+='<text class="axislabel" x="'+(lab-10)+'" y="'+(y0+gh/2)+'" text-anchor="end">'+(W<480?OUT_COL[k]:OUT_SHORT[k])+'</text>';
  C.forEach((r,i)=>{const y=y0+i*18+4,P=r.p[k];if(!P){s+='<text class="charttext" x="'+(x(0)+4)+'" y="'+(y+11)+'">'+noEst(r,k).short+'</text>';return}
   s+='<g data-tip="'+j+'|'+i+'"><rect x="'+x(0)+'" y="'+y+'" width="'+Math.max(2,x(P.p)-x(0))+'" height="14" rx="3" fill="'+CMP[i]+'"/><line x1="'+x(P.lo)+'" x2="'+x(P.hi)+'" y1="'+(y+7)+'" y2="'+(y+7)+'" stroke="#0b303b" stroke-width="1.5"/><text class="charttext" x="'+(x(P.p)+6)+'" y="'+(y+11)+'">'+pct(P.p)+'</text></g>'})});
 $('cmp-ready').innerHTML=s+'</svg>';
 hover($('cmp-ready'),t=>{const [j,i]=t.split('|').map(Number),r=C[i],P=r.p[OUTS[j]];return '<b>'+esc(r.n)+'</b><br>'+OUT_SHORT[OUTS[j]]+' '+pct(P.p)+'<br>80% range '+pct(P.lo)+' to '+pct(P.hi)});
 // percentiles dot plot
 const defs=D.pct_defs[K],rh=30,H2=defs.length*rh+28,x2=lin(0,100,lab,W-20);
 let s2='<svg viewBox="0 0 '+W+' '+H2+'" role="img" aria-label="Percentiles side by side">';
 for(const t of [0,25,50,75,100])s2+='<line x1="'+x2(t)+'" x2="'+x2(t)+'" y1="0" y2="'+(H2-22)+'" stroke="var(--grid)"/><text class="charttext" x="'+x2(t)+'" y="'+(H2-6)+'" text-anchor="middle">'+t+'</text>';
 defs.forEach(([,label],j)=>{const y=j*rh+rh/2;s2+='<text class="axislabel" x="'+(lab-10)+'" y="'+(y+4)+'" text-anchor="end">'+(W<480?label.replace('Base-stealing activity','Steals').replace('Strikeouts minus walks','K−BB%').replace('Home run prevention','HR prevention'):label)+'</text><line x1="'+x2(0)+'" x2="'+x2(100)+'" y1="'+y+'" y2="'+y+'" stroke="#e1e9e6" stroke-width="6" stroke-linecap="round"/>';
  C.forEach((r,i)=>{const v=r.pc[j];if(v!=null)s2+='<circle data-tip="'+j+'|'+i+'" cx="'+x2(v)+'" cy="'+y+'" r="7" fill="'+CMP[i]+'" stroke="#fff" stroke-width="2"/>'})});
 $('cmp-pct').innerHTML=s2+'</svg><p class="legend small">'+C.map((r,i)=>'<span><span class="cmp-sw" style="background:'+CMP[i]+'"></span>'+esc(r.n)+' ('+LVS[r.lv]+')</span>').join('')+'</p>';
 hover($('cmp-pct'),t=>{const [j,i]=t.split('|').map(Number),r=C[i];return '<b>'+esc(r.n)+'</b><br>'+defs[j][1]+': '+ord(r.pc[j])+' percentile among '+LV[r.lv]+' peers'});
 const rows=[['Club and team',r=>esc(r.o+' · '+r.team)],['Level',r=>LV[r.lv]],['Position',r=>POS[r.pos]],['Age (vs level)',r=>r.a+' '+ageChip(r.ar2)],['2026 '+unit(K)+' (top level)',r=>r.na+' ('+r.nt+')']];
 if(K==='h')rows.push(['K% / BB%',r=>rate(r.top?.k)+' / '+rate(r.top?.bb)],['ISO',r=>r3(r.top?.iso)],['OPS+',r=>r.top?.ops??'—']);else rows.push(['K% / BB%',r=>rate(r.top?.k)+' / '+rate(r.top?.bb)],['IP',r=>f1(r.top?.ip)],['FIP',r=>f1(r.top?.fip,2)]);
 for(const k of OUTS)rows.push([OUT_SHORT[k],r=>r.p[k]?pct(r.p[k].p)+' <small>(80% range '+pct(r.p[k].lo)+' to '+pct(r.p[k].hi)+')</small>':noEst(r,k).short]);
 rows.push(['MLB-equivalent line',r=>!r.ml?'—':K==='h'?r3(r.ml[5]/1e3)+' AVG, '+r3(r.ml[6]/1e3)+' OBP, '+r3(r.ml[7]/1e3)+' SLG':rate(r.ml[2]/1e3)+' K, '+rate(r.ml[3]/1e3)+' BB, '+f1(r.ml[6]/100,2)+' FIP']);
 rows.push(['Comparables who reached MLB in 2',r=>{const c=compsOf(r);return c.length?c.filter(x=>x.mlb2).length+' of '+c.length:'—'}]);
 rows.push(['Flags',r=>flagItems(r).map(f=>'<span class="kind-tag '+f.type+'">'+esc(f.title)+'</span>').join(' ')||'none']);
 $('cmp-table').innerHTML='<table><thead><tr><th class="l"></th>'+C.map((r,i)=>'<th class="l"><span class="cmp-sw" style="background:'+CMP[i]+'"></span>'+esc(r.n)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(([l,f])=>'<tr><td class="l"><b>'+l+'</b></td>'+C.map(r=>'<td class="l" style="white-space:normal">'+f(r)+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}
function addCompare(id){
 id=resolve(id);const r=BYID[id];if(!r)return;let C=state.cmp.filter(x=>x!==id);
 if(C.length&&BYID[C[0]].k!==r.k)C=[];
 C.push(id);state.cmp=C.slice(-3);
}

// ---------- watchlist ----------
function watch(){
 riskLists();
 const K=state.wkind,o=state.worg,P=PL.filter(r=>r.k===K&&!r.vet&&(o==='all'||r.o===o));
 const prodName=K==='h'?'OPS+ percentile':'K−BB% percentile';
 const gain=r=>{const S=season(r),a=S.find(d=>d.season===CUR-1),b=S.find(d=>d.season===CUR);if(!a||!b||a.n<200||b.n<200)return null;
  return K==='h'?b.ops-a.ops:100*((b.kbb-b.lg.kbb)-(a.kbb-a.lg.kbb))};
 const G=P.map(r=>[r,gain(r)]).filter(x=>x[1]!=null);
 const L=[
  ['Moving fast','Moved up during 2026 and kept producing (production at the 60th percentile or better at his new level).',P.filter(r=>r.up&&r.na>=150&&r.prod>=60).sort((a,b)=>(b.p.mlb2?.p??b.p.sustain?.p??0)-(a.p.mlb2?.p??a.p.sustain?.p??0)),r=>[LVS[r.lv],ageChip(r.ar2),ord(r.prod),r.p.mlb2?pct(r.p.mlb2.p):noEst(r,'mlb2').short],['Level','Age','Prod.','MLB in 2']],
  ['Young for the level and producing','At least a year and a half younger than his level, at the 70th percentile or better.',P.filter(r=>r.ar2!=null&&r.ar2<=-1.5&&r.nt>=150&&r.prod>=70).sort((a,b)=>a.ar2-b.ar2),r=>[LVS[r.lv],ageChip(r.ar2),ord(r.prod),pct(r.p.sustain?.p)],['Level','Age','Prod.','Sustained']],
  ['Biggest gains from 2025',K==='h'?'Largest rise in OPS+ against the league.':'Largest rise in K−BB% against the league, in points.',[...G].sort((a,b)=>b[1]-a[1]).map(x=>x[0]),r=>[LVS[r.lv],ageChip(r.ar2),sg(gain(r),K==='h'?0:1),pct(r.p.sustain?.p)],['Level','Age','Change','Sustained']],
  ['Biggest drops from 2025','Largest fall on the same measure. Worth a conversation with the staff about health and assignments.',[...G].sort((a,b)=>a[1]-b[1]).map(x=>x[0]),r=>[LVS[r.lv],ageChip(r.ar2),sg(gain(r),K==='h'?0:1),pct(r.p.sustain?.p)],['Level','Age','Change','Sustained']],
  ['Ahead of the usual path','Single-A to Double-A players whose two-season MLB chance is furthest above the historical rate for his level and age.',P.filter(r=>r.lv>=2&&r.lv<=4&&r.nt>=150&&r.p.mlb2).map(r=>[r,r.p.mlb2.p-(baseRate(r,'mlb2')?.v??0)]).sort((a,b)=>b[1]-a[1]).map(x=>x[0]),r=>[LVS[r.lv],ageChip(r.ar2),pct(r.p.mlb2.p),pct(baseRate(r,'mlb2')?.v)],['Level','Age','MLB in 2','Usual']],
  ['Producing but old for the level','Two or more years older than his level at the 70th percentile or better. A harder assignment is the fair test.',P.filter(r=>r.ar2!=null&&r.ar2>=2&&r.nt>=150&&r.prod>=70&&r.lv<=4).sort((a,b)=>b.prod-a.prod),r=>[LVS[r.lv],ageChip(r.ar2),ord(r.prod),pct(r.p.next?.p)],['Level','Age','Prod.','Next level']]
 ];
 $('watch-grid').innerHTML=L.map(([t,note,list,cells,heads])=>'<article class="card"><div class="over">'+(K==='h'?'Hitters':'Pitchers')+(o==='all'?'':' · '+o)+'</div><h2>'+t+'</h2><p class="note">'+note+(heads.includes('Prod.')?' Prod. is the '+prodName+'.':'')+'</p>'+(list.length?'<div class="clip"><table><thead><tr><th class="l">Player</th><th class="l">Org</th>'+heads.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+
  list.slice(0,12).map(r=>'<tr data-id="'+r.u+'"><td class="l"><button type="button" class="jump" data-id="'+r.u+'">'+esc(r.n)+'</button></td><td class="l">'+r.o+'</td>'+cells(r).map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>':'<p class="muted">No players meet this test'+(o==='all'?'.':' in this system.')+'</p>')+'</article>').join('');
}

// ---------- what-if ----------
function wiInit(id){
 id=resolve(id);const r=BYID[id];if(!r||r.vet)return;state.wi=id;const np=PERF[r.k].length;
 state.wiv={lv:r.lv,age:r.a,nt:r.nt,perf:Object.fromEntries(PERF[r.k].map((c,i)=>[c,r.sx[i]==null?100:Math.round(r.sx[i]/10)]))};
}
function lgAge(k,lv){const L=LL[k][CUR*10+lv];return L?L[L.length-1]/10:null}
function wiOver(r){
 const v=state.wiv,ar=(r.ar2??0)+(v.age-r.a)-((lgAge(r.k,v.lv)??0)-(lgAge(r.k,r.lv)??0)),perf={...v.perf};
 if(r.k==='h'){const real=r.sx[4]==null?100:r.sx[4]/10;perf.ops_all=(r.sx[5]==null?100:r.sx[5]/10)+(perf.ops_top-real)*r.nt/Math.max(1,r.na)}
 return {lv:v.lv,ar,nt:v.nt,na:r.na-r.nt+v.nt,perf,step:r.sx[PERF[r.k].length+1]+(v.lv-r.lv)};
}
function whatif(){
 if(!state.wi||!BYID[state.wi]||BYID[state.wi].vet){const d=sel()&&!sel().vet?sel():PL.find(r=>!r.vet&&r.p.mlb2);wiInit(d.u)}
 const r=BYID[state.wi],v=state.wiv,K=r.k;
 $('wi-over').textContent=r.n+' · '+r.o+' · '+LV[r.lv]+' · age '+r.a;
 const L=LL[K][CUR*10+v.lv]||[],lgr=K==='h'?{k_top:L[2],bb_top:L[3],iso_top:L[4],babip_top:L[5]}:{k_top:L[2],bb_top:L[3],hr_top:L[4],gb_top:L[5],fip_top:L[6],era_top:L[6]};
 const names=K==='h'?{k_top:'Strikeouts',bb_top:'Walks',iso_top:'Power (ISO)',babip_top:'Balls in play',ops_top:'OPS',sba_top:'Steal attempts'}:{k_top:'Strikeouts',bb_top:'Walks',hr_top:'Home runs allowed',gb_top:'Ground-ball share',fip_top:'FIP',era_top:'ERA'};
 const fmtR=(c,x)=>{const base=lgr[c];if(base==null)return '';const val=x/100*base/(c==='fip_top'||c==='era_top'?100:1000);return c==='fip_top'||c==='era_top'?f1(val,2):c==='iso_top'||c==='babip_top'?r3(val):rate(val)};
 const real=Object.fromEntries(PERF[K].map((c,i)=>[c,r.sx[i]==null?100:Math.round(r.sx[i]/10)]));
 let h='<label>Level<select data-wi="lv">'+[0,2,3,4,5].map(l=>'<option value="'+l+'"'+(l===v.lv?' selected':'')+'>'+LV[l]+(l===r.lv?' (real)':'')+'</option>').join('')+'</select><output>league age '+f1(lgAge(K,v.lv))+'</output></label>';
 h+='<label>Age<input type="range" data-wi="age" min="16" max="36" step="1" value="'+v.age+'"><output>'+v.age+' <small>real '+r.a+'</small></output></label>';
 h+='<label>'+unit(K)+' at that level<input type="range" data-wi="nt" min="20" max="'+(K==='h'?700:800)+'" step="10" value="'+v.nt+'"><output>'+v.nt+' <small>real '+r.nt+'</small></output></label>';
 for(const c of PERF[K]){if(c==='ops_all')continue;
  const fr=fmtR(c,v.perf[c]);h+='<label>'+names[c]+'<input type="range" data-wi="'+c+'" min="40" max="220" step="1" value="'+v.perf[c]+'"><output>'+v.perf[c]+' <small>'+(fr?fr+' · ':'')+'real '+real[c]+'</small></output></label>'}
 $('wi-sliders').innerHTML=h;
 const o=wiOver(r);
 $('wi-out').innerHTML=OUTS.map(k=>{if(!r.p[k])return '<div class="wi-row"><h3>'+OUT_SHORT[k]+'</h3><div class="big muted">—</div><div class="was">reached MLB in 2026</div></div>';
  const now=score(r,k).p,w=score(r,k,o).p,x=lin(0,1,4,296);
  return '<div class="wi-row"><h3>'+OUT_SHORT[k]+'</h3><div class="big">'+pct(w)+'</div><div class="was">'+(Math.abs(w-now)<0.005?'no change':sg(100*(w-now),0)+' points')+'<br>real line '+pct(now)+'</div><svg viewBox="0 0 300 24" aria-hidden="true"><rect x="4" y="9" width="292" height="6" rx="3" fill="#e7eeeb"/><circle cx="'+x(now)+'" cy="12" r="6" fill="#fff" stroke="#51676c" stroke-width="2"/><circle cx="'+x(w)+'" cy="12" r="6" fill="#086950" stroke="#fff" stroke-width="2"/></svg></div>'}).join('')+
  '<p class="small muted">Hollow circle: his real line. Green: these inputs. Higher strikeout marks are worse for hitters and better for pitchers, and higher FIP, ERA, walk and home run marks are worse for pitchers. Moving him up a level also counts as a step up from 2025, and playing time changes do not re-weight the rates.</p>';
 scenarioCard();
}

// ---------- model ----------
function model(){
 const E=D.eval,first=E.h.next,seasonsT=o=>Object.keys(E.h[o].test.by_season);
 $('m-lede').innerHTML='Six logistic regressions, one for each outcome for hitters and for pitchers. Each was fit on 2006–'+D.meta.train_end+' seasons, tuned on '+D.meta.valid.join(' and ')+', and then scored once on later seasons it never saw: '+seasonsT('next').join(', ')+' for the next-level question, '+seasonsT('mlb2').join(', ')+' for MLB within two seasons and '+seasonsT('sustain').join(', ')+' for sustained MLB time, since later seasons do not have a complete outcome yet. The 2019 season is left out because 2020 had no minor league season. The live estimates on this page come from the same models refit on every season with a complete outcome.';
 const rows=[];for(const k of ['h','p'])for(const o of OUTS){const e=E[k][o].test;rows.push('<tr><td class="l">'+(k==='h'?'Hitters':'Pitchers')+'</td><td class="l">'+OUT_SHORT[o]+'</td><td>'+num(e.n)+'</td><td>'+rate(e.rate)+'</td><td>'+e.auc.level.toFixed(3)+'</td><td>'+e.auc.level_age.toFixed(3)+'</td><td><b>'+e.auc.model.toFixed(3)+'</b></td><td>'+e.auc.trees.toFixed(3)+'</td><td>'+e.logloss.level_age.toFixed(4)+'</td><td><b>'+e.logloss.model.toFixed(4)+'</b></td><td>'+f1(100*e.gain_vs_level_age/e.logloss.level_age)+'%</td><td>'+e.gain_lo.toFixed(3)+' to '+e.gain_hi.toFixed(3)+'</td></tr>')}
 $('m-table').innerHTML='<table><thead><tr><th class="l">Group</th><th class="l">Outcome</th><th>Test players</th><th>Rate</th><th>AUC level</th><th>AUC level + age</th><th>AUC model</th><th>AUC trees</th><th>Log loss level + age</th><th>Log loss model</th><th>Lower log loss</th><th>95% range of the gain</th></tr></thead><tbody>'+rows.join('')+'</tbody></table>';
 $('m-table-note').textContent='AUC is the chance the model ranks a random player who reached the outcome above one who did not (0.5 is a coin flip). Log loss scores the probabilities themselves, and lower is better. "Level" uses only each level\'s historical rate, and "level + age" adds age for level, which is how most people read a minor league roster. "Trees" is a boosted-tree model fit to the same inputs as a check. It does about as well, so the simpler logistic model is the one used. The 95% range comes from resampling test players 1,000 times.';
 $('m-calib').innerHTML=[['h','next'],['h','mlb2'],['h','sustain'],['p','next'],['p','mlb2'],['p','sustain']].map(([k,o])=>{const c=E[k][o].test.calibration,mx=Math.max(...c.map(z=>Math.max(z[0],z[1])))*1.08,W=300,Hh=230,L=40,B=30,x=lin(0,mx,L,W-10),y=lin(0,mx,Hh-B,10);
  let s='<svg viewBox="0 0 '+W+' '+Hh+'">';for(const t of ticks(0,mx,4)){s+='<line x1="'+L+'" x2="'+(W-10)+'" y1="'+y(t)+'" y2="'+y(t)+'" stroke="var(--grid)"/><text class="charttext" x="'+(L-5)+'" y="'+(y(t)+4)+'" text-anchor="end" font-size="10">'+Math.round(100*t)+'%</text><text class="charttext" x="'+x(t)+'" y="'+(Hh-14)+'" text-anchor="middle" font-size="10">'+Math.round(100*t)+'%</text>'}
  s+='<line x1="'+x(0)+'" y1="'+y(0)+'" x2="'+x(mx)+'" y2="'+y(mx)+'" stroke="#8a9a97" stroke-dasharray="4 3"/><polyline points="'+c.map(z=>x(z[0])+','+y(z[1])).join(' ')+'" fill="none" stroke="#257de0" stroke-width="2"/>'+c.map((z,i)=>'<circle data-tip="'+k+o+'|'+i+'" cx="'+x(z[0])+'" cy="'+y(z[1])+'" r="4.5" fill="#257de0" stroke="#fff" stroke-width="1.5"/>').join('')+'<text class="charttext" x="'+((L+W)/2)+'" y="'+(Hh-1)+'" text-anchor="middle" font-size="10">predicted</text></svg>';
  return '<figure><figcaption>'+(k==='h'?'Hitters':'Pitchers')+' · '+OUT_SHORT[o]+'<span>n '+num(E[k][o].test.n)+'</span></figcaption>'+s+'</figure>'}).join('');
 const tops=[['h','next'],['h','mlb2'],['h','sustain'],['p','next'],['p','mlb2'],['p','sustain']].map(([k,o])=>{const c=E[k][o].test.calibration,z=c[c.length-1];return [k,o,z[0],z[1]]}).filter(z=>Math.abs(z[3]-z[2])>=0.03);
 const andList=a=>a.length<2?a.join(''):a.slice(0,-1).join(', ')+' and '+a[a.length-1],desc=z=>(z[0]==='h'?'hitters':'pitchers')+' '+(z[1]==='next'?'moving up':z[1]==='mlb2'?'reaching MLB within two seasons':'with sustained MLB time')+' ('+rate(z[3],0)+' actual, '+rate(z[2],0)+' predicted)';
 const up=tops.filter(z=>z[3]>z[2]),dn=tops.filter(z=>z[3]<z[2]);
 $('m-calib-note').textContent=!tops.length?'Every group lands within three points of the diagonal.':(up.length?'In the top group, '+andList(up.map(desc))+' did better than the model said, so those estimates lean cautious. ':'')+(dn.length?'For '+andList(dn.map(desc))+' the top group fell a little short of the estimate.':'');
 hover($('m-calib'),t=>{const [ko,i]=t.split('|'),k=ko[0],o=ko.slice(1),z=E[k][o].test.calibration[+i];return 'Group '+(+i+1)+' of 10<br>Predicted '+rate(z[0])+'<br>Actual '+rate(z[1])+'<br>'+num(z[2])+' players'});
 $('m-seg').innerHTML='<label class="inline">Show<select id="m-sel">'+[['h','next'],['h','mlb2'],['h','sustain'],['p','next'],['p','mlb2'],['p','sustain']].map(([k,o])=>'<option value="'+k+'-'+o+'"'+(state.mseg===k+'-'+o?' selected':'')+'>'+(k==='h'?'Hitters':'Pitchers')+' · '+lowFirst(OUT_SHORT[o])+'</option>').join('')+'</select></label>';
 const [mk,mo]=state.mseg.split('-'),e=E[mk][mo].test;
 $('m-lvl-title').textContent=(mk==='h'?'Hitters':'Pitchers')+': '+lowFirst(OUT_SHORT[mo]);
 $('m-level').innerHTML='<table><thead><tr><th class="l">Level</th><th>Players</th><th>Actual</th><th>Predicted</th><th>AUC</th></tr></thead><tbody>'+Object.entries(e.by_level).map(([l,z])=>'<tr><td class="l">'+l+'</td><td>'+num(z.n)+'</td><td>'+rate(z.rate)+'</td><td>'+rate(z.mean_pred)+'</td><td>'+(z.auc==null?'—':z.auc.toFixed(3))+'</td></tr>').join('')+'</tbody></table>';
 $('m-season').innerHTML='<table class="mini"><thead><tr><th class="l">Test season</th><th>Players</th><th>Actual</th><th>Predicted</th></tr></thead><tbody>'+Object.entries(e.by_season).map(([y,z])=>'<tr><td class="l">'+y+'</td><td>'+num(z.n)+'</td><td>'+rate(z.rate)+'</td><td>'+rate(z.mean_pred)+'</td></tr>').join('')+'</tbody></table>';
 const hk=mk;$('m-hist').innerHTML='<table><thead><tr><th class="l">'+(hk==='h'?'Hitters':'Pitchers')+'</th>'+BINS.map(b=>'<th>'+b.replace('younger','young').replace('older','old')+'</th>').join('')+'</tr></thead><tbody>'+
  [...new Set(D.hist_rates[hk].map(z=>z.level))].map(l=>'<tr><td class="l">'+l+'</td>'+BINS.map(b=>{const z=HR[hk][l+'|'+b];return '<td>'+(z&&z.n>=30?rate(z.mlb2):'—')+'</td>'}).join('')+'</tr>').join('')+'</tbody></table>';
 // translations
 const T=D.translations;
 $('t-lede').textContent='Each factor is how much a rate changes, on average, for players who went from that level to MLB in the same or the next season, with players who had large samples at both stops counting for more. Hitters\' strikeout rates rise by the factor shown, for example. A translated rate is then pulled toward the MLB average by the share shown in the last row, fit on 2006–2017 players, because a minor league rate only partly carries over. Factors from 2021 on are used where at least 30 players made the move, since the levels were reorganized that year.';
 const fac=(k,stats,names)=>'<table><thead><tr><th class="l">'+(k==='h'?'Hitters':'Pitchers')+'</th><th>Players</th>'+names.map(n=>'<th>'+n+'</th>').join('')+'</tr></thead><tbody>'+Object.entries(T[k].factors).map(([l,f])=>'<tr><td class="l">'+l+' (2006–2018)</td><td>'+num(f.pairs)+'</td>'+stats.map(s=>'<td>×'+f[s].toFixed(2)+'</td>').join('')+'</tr>'+(T[k].factors_recent[l]?'<tr><td class="l">'+l+' (2021 on)</td><td>'+num(T[k].factors_recent[l].pairs)+'</td>'+stats.map(s=>'<td>×'+T[k].factors_recent[l][s].toFixed(2)+'</td>').join('')+'</tr>':'')).join('')+'<tr><td class="l">Share that carries over</td><td></td>'+stats.map(s=>'<td>'+Math.round(100*T[k].regress[s])+'%</td>').join('')+'</tr></tbody></table>';
 $('t-factors').innerHTML=fac('h',['k','bb','iso','babip','hr'],['K%','BB%','ISO','BABIP','HR'])+'<br>'+fac('p',['k','bb','hr','gb'],['K%','BB%','HR','GB']);
 const tt=(k,stats)=>'<table><thead><tr><th class="l">'+(k==='h'?'Hitters':'Pitchers')+', next MLB season</th><th>Players</th><th>Translated</th><th>Without the pull</th><th>Raw minor league rate</th><th>MLB average</th></tr></thead><tbody>'+stats.map(([s,n,m])=>{const z=T[k].test[s];return '<tr><td class="l">'+n+'</td><td>'+num(z.pairs)+'</td><td><b>'+(m*z.mae_translated).toFixed(m===1000?0:1)+'</b></td><td>'+(m*z.mae_unregressed).toFixed(m===1000?0:1)+'</td><td>'+(m*z.mae_raw).toFixed(m===1000?0:1)+'</td><td>'+(m*z.mae_league).toFixed(m===1000?0:1)+'</td></tr>'}).join('')+'</tbody></table>';
 $('t-test').innerHTML='<p class="small"><b>Average miss in 2021–2026</b> for players who reached MLB the season after a translated line. Rates are in percentage points, and ISO and BABIP in thousandths.</p>'+tt('h',[['k','K%',100],['bb','BB%',100],['iso','ISO',1000],['babip','BABIP',1000],['hr','HR per PA',100]])+'<br>'+tt('p',[['k','K%',100],['bb','BB%',100],['hr','HR per BF',100],['gb','Ground-ball share',100]]);
 const R=D.meta.reliability,nm={k:'Strikeout rate',bb:'Walk rate',iso:'Isolated power',babip:'BABIP',ops:'OPS',sba:'Steal attempts',hr:'Home runs per BF',gb:'Ground-ball share',fip:'FIP',era:'ERA'};
 $('m-rel').innerHTML='<div class="split even">'+['h','p'].map(k=>'<table><thead><tr><th class="l">'+(k==='h'?'Hitters':'Pitchers')+'</th><th>Year-to-year r</th><th>Player pairs</th><th>Half weight at</th><th>All seasons, for comparison</th></tr></thead><tbody>'+Object.entries(R[k]).map(([s,z])=>'<tr><td class="l">'+nm[s]+'</td><td>'+z.r.toFixed(2)+'</td><td>'+num(z.pairs)+'</td><td><b>'+num(z.k0)+'</b> '+unit(k)+'</td><td>'+num(D.meta.reliability_all[k][s].k0)+'</td></tr>').join('')+'</tbody></table>').join('')+'</div>';
}

// ---------- method ----------
function method(){
 const B=D.meta.built_from,F=B.files;
 $('me-data').innerHTML='<p>Season totals for every minor league and MLB player from 2006 to 2026, one row per player, season and level, from the public MLB Stats API (<code>'+esc(B.source)+'</code>), collected on '+esc(B.fetched)+'. The files arrived as one package ('+esc(B.package)+') and are kept in the project with their SHA-256 fingerprints, so every number on this page can be traced to a row. The 2020 minor league season was cancelled, so there is no 2020 minor league data.</p><div class="clip"><table class="mini"><thead><tr><th class="l">File</th><th>Rows</th><th>Duplicate keys</th><th class="l">SHA-256</th></tr></thead><tbody>'+Object.entries(F).map(([n,f])=>'<tr><td class="l">'+esc(n)+'</td><td>'+num(f.rows)+'</td><td>'+f.duplicate_keys+'</td><td class="l"><code>'+f.sha256.slice(0,16)+'…</code></td></tr>').join('')+'</tbody></table></div>';
 $('me-clean').innerHTML='<table><thead><tr><th class="l">File</th><th>Rows</th><th>No player ID</th><th>Mexican League</th><th>No PA or BF</th><th>Pitchers batting</th><th>Position players pitching</th><th>Kept</th></tr></thead><tbody>'+D.meta.clean.map(c=>'<tr><td class="l">'+c.file+'</td><td>'+num(c.rows)+'</td><td>'+c.unidentified+'</td><td>'+num(c.mexican_league)+'</td><td>'+num(c.no_plate_appearances)+'</td><td>'+num(c.pitchers_batting)+'</td><td>'+num(c.position_players_pitching)+'</td><td><b>'+num(c.kept)+'</b></td></tr>').join('')+'</tbody></table>';
 $('me-clean-note').textContent='The Mexican League appears in the Triple-A files but has no MLB affiliates, so it is left out. The next-season participation model and historical paths use both roles before performance filters. Any game played, game pitched, plate appearance or batter faced counts once per player and year. For performance analysis, plate appearances by pitchers are dropped from the hitting file, and so are mop-up innings by position players (under 50 batters faced at a level, unless he is listed as a pitcher or two-way player). Rookie level covers the Dominican Summer League and the complex leagues. Short-season A ran through 2019 and was folded into the new structure in 2021.';
 const oc=D.meta.org_check;
 $('me-org-lede').innerHTML='The season files name each player\'s team but not its parent club. Each 2026 full-season team takes its club from <a href="'+oc.source+'" target="_blank" rel="noopener">MLB.com\'s list of Minor League teams by affiliate</a>, read on '+oc.read+'. That list already carries three names that take effect in 2027, so those three teams are matched through the rename announcements below. Complex-league and Dominican Summer League teams are not on the list by club and carry the club\'s name. All '+num(oc.verified)+' 2026 teams have a club, and the parent club\'s MLBAM team ID is in the table. The match the lab worked out on its own from players who moved between teams, used alone in 3.4, agrees on <b>'+oc.agree+' of '+oc.verified+'</b>.';
 $('me-orgcheck').innerHTML='<table class="mini"><thead><tr><th class="l">2026 name in the data</th><th class="l">Name on MLB.com</th><th>Level</th><th>Club</th><th class="l">Source</th></tr></thead><tbody>'+oc.renames.map(c=>'<tr><td class="l">'+esc(c.team_2026)+'</td><td class="l">'+esc(c.name_on_mlb_com)+'</td><td>'+c.level+'</td><td>'+c.club+'</td><td class="l"><a href="'+c.source_url+'" target="_blank" rel="noopener">'+esc(c.source_title)+'</a>, '+c.source_date+'</td></tr>').join('')+'</tbody></table>';
 $('me-teams').innerHTML='<table class="mini"><thead><tr><th class="l">Team</th><th class="l">Level</th><th class="l">Club</th><th>MLBAM club ID</th><th class="l">How the club is known</th><th>Inferred club</th><th>Agrees</th></tr></thead><tbody>'+[...D.meta.teams].sort((a,b)=>a.org.localeCompare(b.org)||LV.indexOf(b.level)-LV.indexOf(a.level)).map(t=>'<tr><td class="l">'+esc(t.team)+'</td><td class="l">'+t.level+'</td><td class="l">'+t.org+'</td><td>'+t.parent_mlb_id+'</td><td class="l">'+esc(t.method)+'</td><td>'+(t.inferred||'—')+'</td><td class="'+(t.agrees?'pass':'fail')+'">'+(t.agrees?'Yes':'No')+'</td></tr>').join('')+'</tbody></table>';
 const defs=[['Age for level','His age minus the average age at his level that season, weighted by playing time. Age is the age the MLB Stats API reports for the season.'],
  ['League-relative marks','His rate divided by his league\'s rate that season, times 100. Each minor league (for example the Eastern League and the Southern League at Double-A) is its own baseline, which takes out most of the league and park environment.'],
  ['Allowing for sample size','Before the model uses a mark it is pulled toward 100 by an amount set by how fast that rate settles (see the sample size table on the model page). A strikeout rate over 300 plate appearances keeps most of its weight. A batting average on balls in play over the same sample keeps much less.'],
  ['MLB veteran','A player past MLB\'s rookie limits of 130 at-bats or 50 innings before the season. Veterans on rehab or depth assignments are shown but not scored.'],
  ['Who gets each estimate','Each 2026 player is scored under the same rules the model was trained on. Next level: no MLB veterans and nobody who played in MLB in 2026. MLB within two seasons: in addition, nobody who has appeared in MLB at all. Sustained MLB time: every player short of veteran status. Players whose careers began before 2006 get no estimates.'],
  ['Outcomes',OUTS.map(k=>OUT_SHORT[k]+': '+D.meta.outcomes[k]).join('. ')+'. Sustained MLB time means at least 300 plate appearances, or 100 innings, in the three seasons that follow.'],
  ['80% range','The range from the uncertainty in the model\'s fitted weights. It is not the range of what might happen to the player, which is always wider.'],
  ['MLB-equivalent line','What his line would have looked like in MLB terms, using the level factors on the model page and the pull toward the MLB average. Bill James popularized these equivalents in his Baseball Abstract in the mid-1980s.'],
  ['Comparables','The six closest 2006–2018 players at the same level on age for level, playing time and the league-relative marks, with what happened to them.'],
  ['Development priorities','Fixed rules on the 2026 rates and percentiles. Each one names the scouting or tracking check that would confirm it, because season totals cannot show swing decisions, pitch shapes or health.']];
 $('me-defs').innerHTML=defs.map(([t,d])=>'<dt>'+t+'</dt><dd>'+esc(d)+'</dd>').join('');
 const sv=D.meta.savant_check,svp=sv.filter(z=>z.passed).length,pitchers=[...new Set(sv.map(z=>z.pitcher+' '+z.season))];
 $('me-checks').innerHTML='<ul class="source"><li><b>SABR Lahman Database:</b> '+D.meta.lahman_check.passed+' of '+D.meta.lahman_check.checked+' MLB pitching totals in the package match the Lahman figures behind the 3.2 bullpen study ('+D.meta.lahman_check.pitcher_seasons+' pitcher seasons: games, starts, outs, earned runs, home runs, walks, hit batters, strikeouts and batters faced).</li>'+
  '<li><b>Baseball Savant:</b> '+svp+' of '+sv.length+' MLB pitching totals match the pitch-by-pitch Savant exports used by the arsenal lab ('+pitchers.length+' pitcher seasons: games, batters faced, strikeouts, walks, home runs and hit batters).</li>'+
  '<li><b>Organizations:</b> '+oc.name_check.filter(c=>c.passed).length+' of '+oc.name_check.length+' held-out team names match the club the links point to, with one team per club at each full-season level.</li>'+
  '<li><b>Page against build:</b> <span id="live-check">checking…</span></li>'+
  '<li><b>Readiness model:</b> scored once on test seasons after the design was fixed on 2017–2018 (see the model page).</li></ul>';
 $('me-limits').innerHTML=['Season totals only. There is no pitch tracking, batted-ball data, defense, injury history, draft position or scouting grade, and those decide many promotions.',
  'The model learns what clubs did, not what they should have done. A player can be ready and still wait behind a veteran, an option decision or a 40-man roster crunch.',
  'Clubs are known for 2026 teams only. A player whose 2026 line combines teams is shown with the one team the source names for that line, and season totals cannot show when a player changed clubs. Those players are flagged on the board, the profile and the club table.',
  'League-relative marks take out league environment but not single-park effects, and the Pacific Coast League and some Single-A parks still lean hard one way.',
  'Players who were already 23 in 2006 are left out of model fitting, since their early careers are missing from the data.',
  'The 2023 MLB rule changes and the 2021 level reorganization changed run scoring. Factors from 2021 on are used where the sample allows.',
  'Probabilities are estimates for groups of similar players. One player can always beat them or fall short.',
  'Plans and the simulator move one rate at a time and hold the rest of the line fixed. Real development changes several things at once.',
  'Depth charts and their screens use 2026 season totals only, without contracts, injuries, offseason moves or 40-man roster status.',
  'The flag and benchmark tests show what went with what in past seasons. They do not show that acting on a flag causes an improvement.'].map(t=>'<li>'+esc(t)+'</li>').join('');
 const S=[['MLB Stats API season statistics endpoint','https://statsapi.mlb.com/api/v1/stats','source of every season total in the package'],
  ['SABR, Lahman Baseball Database','https://sabr.org/lahman-database/','spot check of MLB season totals'],
  ['Baseball Savant, Statcast Search','https://baseballsavant.mlb.com/statcast_search','pitch-level exports used for the MLB pitching check'],
  ['MLB, "Rookie Eligibility," MLB Glossary','https://www.mlb.com/glossary/rules/rookie-eligibility','130 at-bats or 50 innings limit used for MLB veterans'],
  ['MLB, "Fielding Independent Pitching (FIP)," MLB Glossary','https://www.mlb.com/glossary/advanced-stats/fielding-independent-pitching','FIP formula and league constant'],
  ['MLB, "MLB Announces Minor League Baseball Teams," press release, Feb. 12, 2021','https://www.mlb.com/press-release/press-release-mlb-announces-new-modernized-player-development-system-and-the-120','the 120-club structure that starts in 2021'],
  ['Jonah Pemstein, "A Long-Needed Update on Reliability," FanGraphs, Sept. 19, 2016','https://blogs.fangraphs.com/a-long-needed-update-on-reliability','year-to-year reliability and sample size'],
  ['FanGraphs Library, "Sample Size"','https://library.fangraphs.com/principles/sample-size','why small samples are pulled toward average'],
  ['Clay Davenport, "DTs vs. MLEs: A Validation Study," Baseball Prospectus','https://www.baseballprospectus.com/news/article/49/dts-vs-mles-a-validation-study/','testing minor league translations against later MLB results'],
  ['MLB.com, "Here is where Negro Leagues stars rank among the game\'s best," Feb. 15, 2022','https://www.mlb.com/news/negro-leagues-major-leagues-equivalencies','on Bill James and Major League Equivalencies'],
  ['scikit-learn, LogisticRegression','https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html','model fitting']];
 $('me-sources').innerHTML=S.map(([t,u,w])=>'<li><a href="'+u+'" target="_blank" rel="noopener">'+esc(t)+'</a>. '+esc(w)+'.</li>').join('');
 setTimeout(liveCheck,0);
}
function liveCheck(){
 let n=0,mx=0;for(const r of PL)for(const k of OUTS)if(r.p[k]){const d=Math.abs(score(r,k).p-r.p[k].p);n++;if(d>mx)mx=d}
 const el=$('live-check');if(el)el.textContent='the page recomputed all '+num(n)+' probabilities from the stored model weights, and the largest gap from the build\'s own figures is '+f1(100*mx,2)+' points (rounding in the stored inputs).';
 return {n,max:mx};
}

// ---------- printing ----------
function printPlan(){
 const r=sel();if(!r)return;const I=flagItems(r);
 const rows=OUTS.map(k=>'<tr><td class="l">'+OUT_SHORT[k]+'</td><td>'+(r.p[k]?pct(r.p[k].p):noEst(r,k).short)+'</td><td>'+(r.p[k]?pct(r.p[k].lo)+' to '+pct(r.p[k].hi):'')+'</td></tr>').join('');
 const C=compsOf(r);
 $('report').innerHTML='<div class="plan"><h1>'+esc(r.n)+': development plan</h1><div class="sub">'+esc(D.meta.orgs[r.o])+' · '+esc(r.team)+' ('+LV[r.lv]+') · '+POS[r.pos]+' · age '+r.a+' ('+sg(r.ar2)+' for level) · '+r.nt+' '+unit(r.k)+' at his top level in 2026</div>'+
  '<div class="two"><div><h2>Readiness</h2><table><thead><tr><th class="l">Outcome</th><th>Estimate</th><th>80% range</th></tr></thead><tbody>'+rows+'</tbody></table>'+
  '<h2>League standing</h2><table><tbody>'+D.pct_defs[r.k].map(([,l],i)=>'<tr><td class="l">'+l+'</td><td>'+(r.pc[i]==null?'—':ord(r.pc[i]))+'</td></tr>').join('')+'</tbody></table></div>'+
  '<div><h2>Priorities</h2><div class="flags">'+(I.length?I.map(f=>'<p><b>'+({work:'Work on',check:'Check',strength:'Strength'})[f.type]+': '+esc(f.title)+'</b> ('+SUP[f.sup].toLowerCase()+' evidence). '+esc(f.what)+' '+esc(f.todo)+' '+esc(f.confirm)+'</p>').join(''):'<p>No statistical flags.</p>')+'</div>'+
  (C.length?'<h2>Comparables</h2><p style="font-size:12px">'+C.filter(x=>x.mlb2).length+' of '+C.length+' similar players reached MLB within two seasons: '+C.map(x=>esc(x.name)+' ('+x.season+')').join(', ')+'.</p>':'')+'</div></div>'+
  '<h2>Record</h2>'+$('p-career').innerHTML+'<div class="foot">Henrik Israelian · Player development platform 3.5 · MLB Stats API season totals 2006–2026. Estimates come from a model tested on 2021–2025 seasons and describe groups of similar players.</div></div>';
 window.print();
}
function printOrg(){
 const o=state.forg,R=farmRows().find(x=>x.o===o),P=orgPlayers(o).filter(r=>r.p.sustain).sort((a,b)=>b.p.sustain.p-a.p.sustain.p).slice(0,15);
 $('report').innerHTML='<div class="plan"><h1>'+esc(D.meta.orgs[o])+': farm system summary</h1><div class="sub">'+R.n+' players in the model · expected sustained MLB players '+f1(R.sustain)+' · expected in MLB within two seasons '+f1(R.mlb2)+' · '+R.inm+' reached MLB in 2026</div>'+
  '<h2>Top 15 by chance of sustained MLB time</h2><table><thead><tr><th class="l">Player</th><th class="l">Team</th><th>Pos</th><th>Age</th><th>vs level</th><th>Next level</th><th>MLB in 2</th><th>Sustained</th><th class="l">Flags</th></tr></thead><tbody>'+
  P.map(r=>'<tr><td class="l">'+esc(r.n)+'</td><td class="l">'+esc(r.team)+'</td><td>'+r.pos+'</td><td>'+r.a+'</td><td>'+sg(r.ar2)+'</td><td>'+pct(r.p.next?.p)+'</td><td>'+(r.p.mlb2?pct(r.p.mlb2.p):noEst(r,'mlb2').short)+'</td><td>'+pct(r.p.sustain.p)+'</td><td class="l" style="white-space:normal">'+flagItems(r).map(f=>f.title).join(', ')+'</td></tr>').join('')+'</tbody></table>'+
  '<h2>Ladder</h2>'+$('org-ladder').innerHTML.replace(/<button[^>]*>|<\/button>/g,'')+'<div class="foot">Henrik Israelian · Player development platform 3.5 · MLB Stats API season totals 2006–2026.</div></div>';
 window.print();
}

// ---------- render ----------
function render(){
 if(!D)return;
 const V={board,farm,depth,profile,plan,whatif,compare,watch,reports,model,validation,method};(V[state.tab]||board)();
}
function wire(){
 $('tabs').addEventListener('click',e=>{const b=e.target.closest('button[data-tab]');if(b)setTab(b.dataset.tab)});
 $('kind-seg').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;state.kind=b.dataset.kind;state.page=0;for(const x of $('kind-seg').children)x.setAttribute('aria-pressed',x===b);fillPos();board()});
 for(const [id,key] of [['org','org'],['level','lv'],['pos','pos'],['sort','sort']])$(id).addEventListener('change',e=>{state[key]=e.target.value;state.page=0;board()});
 $('q').addEventListener('input',e=>{state.q=e.target.value;state.page=0;board()});
 $('vets').addEventListener('change',e=>{state.vets=e.target.checked;state.page=0;board()});
 $('board-csv').addEventListener('click',boardCsv);
 $('pages').addEventListener('click',e=>{const b=e.target.closest('button[data-pg]');if(b){state.page+=+b.dataset.pg;board();$('board-table').scrollIntoView({block:'nearest'})}});
 document.querySelector('main').addEventListener('click',e=>{const j=e.target.closest('[data-id]');if(j&&(j.tagName==='TR'||j.classList.contains('jump'))&&!e.target.closest('.results'))openPlayer(j.dataset.id)});
 $('farm-seg').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;state.farm=b.dataset.farm;for(const x of $('farm-seg').children)x.setAttribute('aria-pressed',x===b);farm()});
 $('farm-chart').addEventListener('click',e=>{const g=e.target.closest('[data-org]');if(g){state.forg=g.dataset.org;farm();setHash()}});
 $('farm-table').addEventListener('click',e=>{const g=e.target.closest('[data-org]');if(g){state.forg=g.dataset.org;farm();setHash();$('org-card').scrollIntoView({block:'nearest'})}});
 $('farm-org').addEventListener('change',e=>{state.forg=e.target.value;farm();setHash()});
 $('org-board').addEventListener('click',()=>{state.org=state.forg;$('org').value=state.forg;state.page=0;setTab('board')});
 $('org-print').addEventListener('click',printOrg);
 picker($('pq'),$('pq-list'),id=>openPlayer(id));
 picker($('cq'),$('cq-list'),id=>{addCompare(id);compare()},()=>state.cmp.length?BYID[state.cmp[0]].k:null);
 picker($('wq'),$('wq-list'),id=>{if(BYID[id].vet)return;wiInit(id);whatif()},null);
 $('cmp-chips').addEventListener('click',e=>{const b=e.target.closest('[data-rm]');if(b){state.cmp=state.cmp.filter(x=>x!==b.dataset.rm);compare()}});
 $('cmp-clear').addEventListener('click',()=>{state.cmp=[];compare()});
 $('p-compare').addEventListener('click',()=>{addCompare(state.sel);setTab('compare')});
 $('p-whatif').addEventListener('click',()=>{wiInit(state.sel);setTab('whatif')});
 $('p-csv').addEventListener('click',playerCsv);$('p-print').addEventListener('click',()=>{state.plan=state.sel;setTab('plan');scrollTo({top:0})});
 $('drv-seg').addEventListener('click',e=>{const b=e.target.closest('button');if(b){state.drv=b.dataset.drv;drivers()}});
 $('w-kind').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;state.wkind=b.dataset.wkind;for(const x of $('w-kind').children)x.setAttribute('aria-pressed',x===b);watch()});
 $('w-org').addEventListener('change',e=>{state.worg=e.target.value;watch()});
 $('wi-sliders').addEventListener('input',e=>{const t=e.target.dataset.wi;if(!t)return;const v=+e.target.value;if(t==='lv'||t==='age'||t==='nt')state.wiv[t]=v;else state.wiv.perf[t]=v;whatif();const el=document.querySelector('[data-wi="'+t+'"]');if(el&&el.focus)el.focus()});
 $('wi-reset').addEventListener('click',()=>{wiInit(state.wi);whatif()});
 $('dc-org').addEventListener('change',e=>{state.dco=e.target.value;depth();setHash()});
 $('dc-kind').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;state.dck=b.dataset.dck;depth()});
 $('rp-org').addEventListener('change',e=>{state.rpo=e.target.value;reports()});
 $('rp-print').addEventListener('click',reportPrint);$('rp-csv').addEventListener('click',reportCsv);
 picker($('dq'),$('dq-list'),id=>{state.plan=id;plan();setHash()});
 $('plan-profile').addEventListener('click',()=>openPlayer(state.plan));$('plan-sim').addEventListener('click',()=>{wiInit(state.plan);setTab('whatif')});
 $('plan-csv').addEventListener('click',planCsv);$('plan-print').addEventListener('click',planPrint);
 $('m-seg').addEventListener('change',e=>{if(e.target.id==='m-sel'){state.mseg=e.target.value;model()}});
}
function route(){
 const h=decodeURIComponent((location.hash||'').slice(1));
 const pm=h.match(/^player-(\d+)(?:-([hp]))?$/);if(pm){const u=pm[2]&&BYID[pm[2]+pm[1]]?pm[2]+pm[1]:resolve(pm[1]);if(u){state.sel=u;return 'profile'}}
 if(/^org-[A-Z]+$/.test(h)&&D.meta.orgs[h.slice(4)]){state.forg=h.slice(4);return 'farm'}
 if(['board','farm','depth','profile','plan','whatif','compare','watch','reports','model','validation','method'].includes(h))return h;
 const dm=h.match(/^depth-([A-Z]+)$/);if(dm&&D.meta.orgs[dm[1]]){state.dco=dm[1];return 'depth'}
 const pl=h.match(/^plan-(\d+)(?:-([hp]))?$/);if(pl){const u=pl[2]&&BYID[pl[2]+pl[1]]?pl[2]+pl[1]:resolve(pl[1]);if(u){state.plan=u;state.sel=u;return 'plan'}}
 return 'board';
}
async function main(){
 try{D=await unpack()}catch(e){$('loading').textContent='The data could not be unpacked. '+e.message;return}
 TEAMS=D.team_names;
 for(const k of ['h','p']){LL[k]={};for(const a of D.level_league[k])LL[k][a[0]*10+a[1]]=a;HR[k]={};for(const z of D.hist_rates[k])HR[k][z.level+'|'+z.bin]=z}
 PL=D.players;for(const r of PL){prep(r);BYID[r.u]=r;(BYPID[r.id]||(BYPID[r.id]=[])).push(r)}
 const first=boardList()[0];state.sel=first?first.u:PL[0].u;
 $('loading').hidden=true;fillControls();wire();
 let rz;window.addEventListener('resize',()=>{clearTimeout(rz);rz=setTimeout(render,200)});
 window.addEventListener('hashchange',()=>setTab(route()));
 setTab(route());
 window.__lab={D,PL,BYID,BYPID,resolve,farmRows,objectives,milestones,simDelta,scenarios,depthScreens,riskOf,reportHtml,commonness,planTarget,state,score,feats,liveCheck,setTab,openPlayer,season,flagItems,compsOf,baseRate};
}
main();
