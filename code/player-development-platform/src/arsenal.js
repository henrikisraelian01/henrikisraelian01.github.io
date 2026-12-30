'use strict';
const D=JSON.parse(document.getElementById('lab').textContent),$=id=>document.getElementById(id);
const NAMES=D.names,ORDER=D.order,HEX={FF:'#257de0',SI:'#f47230',FC:'#00b894',SL:'#f2a600',ST:'#ee7fac',CU:'#008a17',CH:'#6a4ce2',FS:'#ec4647'};
const color=t=>HEX[t]||'#8a8a8a',nm=t=>NAMES[t]||t;
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f1=(n,d=1)=>n==null||!isFinite(n)?'—':Number(n).toFixed(d);
const sg=(n,d=1)=>n==null||!isFinite(n)?'—':(n>0?'+':n<0?'−':'')+Math.abs(n).toFixed(d);
const pc=(a,b,d=1)=>b?(100*a/b).toFixed(d):'—';
const ord=n=>n==null?'—':n+(n%100>=11&&n%100<=13?'th':['th','st','nd','rd'][n%10]||'th');
const HAND={R:'right-handed',L:'left-handed'},HANDP={R:'RHP',L:'LHP'};
const RESULT={B:'Ball',C:'Called strike',S:'Whiff',T:'Foul tip (whiff)',F:'Foul',X:'In play',H:'Hit by pitch'};
const EVN={K:'Strikeout',BB:'Walk',HBP:'Hit by pitch','1B':'Single','2B':'Double','3B':'Triple',HR:'Home run',OUT:'Out in play',SAC:'Sacrifice'};
const pitcherBy=Object.fromEntries(D.pitchers.map(p=>[p.key,p]));
const state={pitcher:'scott',season:2026,side:'A',count:'all',tab:'arsenal',hidden:new Set(),colorBy:'type',loc:'all',metric:'velo',pairA:null,pairB:null,sb:null,sbv:{velo:0,ivb:0,hb:0,spin:0},platAll:false,relcmp:'none',relMetric:'height'};
const cache={};
const key=()=>state.pitcher+'-'+state.season,cur=()=>D.seasons[key()],who=()=>pitcherBy[state.pitcher];

// ---------- data ----------
function pitches(k){
 if(cache[k])return cache[k];
 const P=D.seasons[k].pitches,n=P.t.length,out=new Array(n),div=(v,s)=>v==null?null:v/s;
 for(let i=0;i<n;i++)out[i]={i,t:ORDER[P.t[i]],d:P.d[i],b:P.b[i],s:P.s[i],side:P.side[i],code:P.code[i],ev:P.ev[i],z:P.z[i],v:P.v[i]/10,spin:P.spin[i],
  ivb:div(P.ivb[i],100),hb:div(P.hb[i],100),px:div(P.px[i],100),pz:div(P.pz[i],100),ls:div(P.ls[i],10),xw:div(P.xw[i],1000),rv:P.rv[i]==null?0:P.rv[i]/1000,pw:div(P.pw[i],1000),pl:div(P.pl[i],1000),inn:P.inn[i],rx:div(P.rx[i],100),rz:div(P.rz[i],100),ext:div(P.ext[i],100),arm:div(P.arm[i],10),vaa:div(P.vaa[i],100),sax:P.sax[i]};
 return cache[k]=out;
}
function inCount(p,c){return c==='all'||(c==='first'?p.b===0&&p.s===0:c==='ahead'?p.s>p.b:c==='behind'?p.b>p.s:c==='even'?p.b===p.s&&p.b+p.s>0:p.s===2)}
const filtered=(side=state.side,count=state.count)=>pitches(key()).filter(p=>(side==='A'||p.side===side)&&inCount(p,count));
function agg(list){
 const by={},all=mk('ALL');
 function mk(t){return {t,n:0,vs:0,vn:0,top:null,sp:0,spn:0,ivb:0,hb:0,mn:0,sw:0,wh:0,cl:0,cs:0,iz:0,oz:0,ch:0,two:0,k2:0,bip:0,xws:0,xwn:0,hard:0,evn:0,rv:0,pa:0,k:0,bb:0}}
 for(const p of list){for(const g of [by[p.t]||(by[p.t]=mk(p.t)),all]){
  g.n++;if(p.v!=null){g.vs+=p.v;g.vn++;if(g.top==null||p.v>g.top)g.top=p.v}
  if(p.spin!=null){g.sp+=p.spin;g.spn++}
  if(p.ivb!=null&&p.hb!=null){g.ivb+=p.ivb;g.hb+=p.hb;g.mn++}
  const sw='STFX'.includes(p.code);if(sw)g.sw++;if(p.code==='S'||p.code==='T')g.wh++;if(p.code==='S')g.cl++;if(p.code==='C')g.cs++;
  if(p.z>=1&&p.z<=9)g.iz++;else if(p.z>=11&&p.z<=14){g.oz++;if(sw)g.ch++}
  if(p.s===2){g.two++;if(p.ev==='K')g.k2++}
  if(p.code==='X'){g.bip++;if(p.xw!=null){g.xws+=p.xw;g.xwn++}if(p.ls!=null){g.evn++;if(p.ls>=95)g.hard++}}
  g.rv+=p.rv;if(p.ev){g.pa++;if(p.ev==='K')g.k++;if(p.ev==='BB')g.bb++}
 }}
 const rows=Object.values(by).map(g=>stat(g,all.n)).sort((a,b)=>b.n-a.n);
 return {rows,all:stat(all,all.n),by:Object.fromEntries(rows.map(r=>[r.t,r]))};
}
function stat(g,tot){return {t:g.t,n:g.n,usage:tot?100*g.n/tot:0,velo:g.vn?g.vs/g.vn:null,top:g.top,spin:g.spn?g.sp/g.spn:null,ivb:g.mn?g.ivb/g.mn:null,hb:g.mn?g.hb/g.mn:null,
 sw:g.sw,wh:g.wh,whiff:g.sw?100*g.wh/g.sw:null,clean:g.sw?100*g.cl/g.sw:null,csw:g.n?100*(g.cs+g.wh)/g.n:null,cs:g.n?100*g.cs/g.n:null,zone:g.n?100*g.iz/g.n:null,
 chase:g.oz?100*g.ch/g.oz:null,putaway:g.two?100*g.k2/g.two:null,bip:g.bip,xwoba:g.xwn?g.xws/g.xwn:null,hard:g.evn?100*g.hard/g.evn:null,rv100:g.n?100*g.rv/g.n:null,
 pa:g.pa,k:g.k,bb:g.bb}}
function wilson(k,n){if(!n)return [null,null];const z=1.96,p=k/n,den=1+z*z/n,c=(p+z*z/(2*n))/den,h=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den;return [100*(c-h),100*(c+h)]}
function prob(g,x){const m=D.model.groups[g],z=m.features.map((f,i)=>(x[f]-m.mean[i])/m.scale[i]);let eta=m.intercept;
 m.powers.forEach((pw,j)=>{let v=1;for(let i=0;i<pw.length;i++)if(pw[i])v*=Math.pow(z[i],pw[i]);eta+=m.coef[j]*v});return 1/(1+Math.exp(-eta))}
function prevSeason(){const p=who();const i=p.seasons.indexOf(state.season);return i>0?p.seasons[i-1]:null}
function primaryFB(mix){let best=null;for(const t of ['FF','SI'])if(mix[t]!=null&&(best==null||mix[t]>mix[best]))best=t;return best||(mix.FC!=null?'FC':null)}

// ---------- svg helpers ----------
const lin=(d0,d1,r0,r1)=>v=>r0+(v-d0)*(r1-r0)/(d1-d0);
function ticks(a,b,n=6){const span=b-a,step0=span/n,mag=Math.pow(10,Math.floor(Math.log10(step0))),err=step0/mag,step=(err>=7.5?10:err>=3.5?5:err>=1.5?2:1)*mag,out=[];
 for(let v=Math.ceil(a/step)*step;v<=b+1e-9;v+=step)out.push(+v.toFixed(10));return out}
const tip=$('tip');
function showTip(html,ev){tip.innerHTML=html;tip.hidden=false;const w=tip.offsetWidth,h=tip.offsetHeight;let x=ev.clientX+14,y=ev.clientY+14;
 if(x+w>innerWidth-8)x=ev.clientX-w-14;if(y+h>innerHeight-8)y=ev.clientY-h-14;tip.style.left=Math.max(6,x)+'px';tip.style.top=Math.max(6,y)+'px'}
const hideTip=()=>{tip.hidden=true};
function svgPoint(svg,ev){const r=svg.getBoundingClientRect(),vb=svg.viewBox.baseVal;return [(ev.clientX-r.left)*vb.width/r.width,(ev.clientY-r.top)*vb.height/r.height]}

// ---------- controls ----------
function fillPitchers(){
 const g=(label,grp)=>'<optgroup label="'+label+'">'+D.pitchers.filter(p=>p.group===grp).map(p=>'<option value="'+p.key+'">'+esc(p.name)+'</option>').join('')+'</optgroup>';
 $('pitcher').innerHTML=g('Platform pitchers','platform')+g('Moved to relief in 2025','relief2025')+g('Moved to relief in 2022','relief2022');
}
function fillSeasons(){const p=who();$('season').innerHTML=p.seasons.map(y=>'<option value="'+y+'">'+y+(p.teams[y]?' · '+p.teams[y]:'')+'</option>').join('');
 if(!p.seasons.includes(state.season))state.season=p.seasons[p.seasons.length-1];$('season').value=String(state.season)}
function filterText(){const s={A:'both sides',L:'left-handed batters',R:'right-handed batters'}[state.side],c=$('count').selectedOptions[0].textContent.toLowerCase();
 return (state.side==='A'&&state.count==='all')?'':'Filtered to '+s+', '+c+'.'}

// ---------- KPIs ----------
function kpis(){
 const s=cur(),T=s.totals,a=agg(filtered()).all,pr=who();
 const mini=(l,v,c)=>'<div><span>'+l+'</span><b>'+v+'</b><small>'+c+'</small></div>';
 $('kpis').innerHTML=mini('Pitches',a.n.toLocaleString('en-US'),T.games+' games · '+T.starts+' starts')+mini('Strikeout rate',a.pa?pc(a.k,a.pa)+'%':'—',a.k+' of '+a.pa+' batters')+
  mini('Walk rate',a.pa?pc(a.bb,a.pa)+'%':'—',a.bb+' walks')+mini('Whiff rate',a.sw?f1(a.whiff)+'%':'—',a.wh+' of '+a.sw+' swings')+mini('CSW',f1(a.csw)+'%','called strikes plus whiffs');
 $('filterline').textContent=(['trends','relief','method'].includes(state.tab)||(state.tab==='release')?'This page uses full seasons, so the batter and count filters do not apply. ':'')+filterText();
 $('lede').textContent=pr.name+', '+state.season+(pr.teams[state.season]?' ('+pr.teams[state.season]+')':'')+': '+T.pitches.toLocaleString('en-US')+' regular-season pitches'+(s.league_ok?', each compared with every '+HAND[s.hand]+' pitcher in the league who threw the same pitch type that season.':'. League comparisons in this lab cover 2024 to 2026, so this season stands on its own.');
}

// ---------- arsenal ----------
function arsenal(){
 const s=cur(),A=agg(filtered()),L=agg(filtered('L')),R=agg(filtered('R'));
 $('ars-over').textContent=who().name+' · '+state.season;
 $('ars-note').innerHTML=s.totals.unclassified?'<span class="badge n">'+s.totals.unclassified+' unclassified pitch'+(s.totals.unclassified>1?'es':'')+' left out</span>':'';
 const head=['Pitch','Pitches','Usage','vs LHB','vs RHB','Velo','Top','Spin','IVB','HB','Zone %','Chase %','Whiff %','CSW %','xwOBA con','RV/100'];
 $('ars-table').innerHTML='<table><thead><tr>'+head.map((h,i)=>'<th'+(i?'':' class="l"')+'>'+h+'</th>').join('')+'</tr></thead><tbody>'+A.rows.filter(r=>r.n>=10).map(r=>'<tr data-type="'+r.t+'"><td class="l"><span class="sw" style="background:'+color(r.t)+'"></span>'+esc(nm(r.t))+'</td><td>'+r.n+'</td><td>'+f1(r.usage)+'%</td><td>'+f1(L.by[r.t]?L.by[r.t].usage:0)+'%</td><td>'+f1(R.by[r.t]?R.by[r.t].usage:0)+'%</td><td>'+f1(r.velo)+'</td><td>'+f1(r.top)+'</td><td>'+(r.spin==null?'—':Math.round(r.spin))+'</td><td>'+f1(r.ivb)+'</td><td>'+sg(r.hb)+'</td><td>'+f1(r.zone)+'</td><td>'+f1(r.chase)+'</td><td>'+(r.sw>=1?f1(r.whiff):'—')+'</td><td>'+f1(r.csw)+'</td><td>'+(r.xwoba==null?'—':r.xwoba.toFixed(3))+'</td><td>'+sg(r.rv100,2)+'</td></tr>').join('')+
  '<tr class="tot"><td class="l"><b>All pitches</b></td><td><b>'+A.all.n+'</b></td><td>100%</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td>'+f1(A.all.zone)+'</td><td>'+f1(A.all.chase)+'</td><td>'+f1(A.all.whiff)+'</td><td>'+f1(A.all.csw)+'</td><td>'+(A.all.xwoba==null?'—':A.all.xwoba.toFixed(3))+'</td><td>'+sg(A.all.rv100,2)+'</td></tr></tbody></table>'+fewNote(A.rows);
 // percentile strips (full season)
 const hand=HANDP[s.hand];
 $('pct-title').textContent='Where each pitch ranks among '+s.hand+'HP, '+state.season;
 $('pct-note').textContent='Each gray dot marks 2.5% of '+HAND[s.hand]+' pitchers who threw that pitch at least 100 times in '+state.season+'. The colored mark is '+who().name.split(' ').slice(-1)[0]+'. These use the full season, both batter sides and all counts.';
 $('pct-strips').innerHTML=s.shown.filter(t=>s.quant[t]&&s.quant[t].velo.length).map(t=>{
  const me=s.arsenal.find(r=>r.pitch_type===t),P=s.pct[t],Q=s.quant[t];
  const cell=(m,label,val,unit)=>{const q=Q[m];if(!q.length)return '<div class="m">'+label+'<br><b>—</b></div>';const med=q[19];let p=P[m],txt;
   if((m==='hb'||m==='ivb')&&med<0){p=p==null?null:100-p;txt=ord(p)+' pct for '+(m==='hb'?'glove-side break':'drop')}
   else txt=ord(p)+' pct'+(m==='hb'?' for arm-side run':m==='ivb'?' for ride':'');
   return '<div class="m">'+label+' <b>'+(m==='hb'?sg(val):m==='spin'?Math.round(val):f1(val))+unit+'</b><br>'+txt+strip(q,val,color(t))+'</div>'};
  return '<div class="strip"><div class="nm"><span class="sw" style="background:'+color(t)+'"></span>'+esc(nm(t))+'<small>'+P.n_pitchers+' '+hand+' with 100+</small></div>'+
   cell('velo','Velo',me.velo,' mph')+cell('ivb','IVB',me.ivb,' in')+cell('hb','HB',me.hb,' in')+cell('spin','Spin',me.spin,' rpm')+'</div>'}).join('')||'<p class="muted">'+(s.league_ok?'Not enough league pitches to rank.':'The league files in this lab start in 2024, so '+state.season+' pitches are not ranked.')+'</p>';
 // season change
 const prev=prevSeason();$('change-card').hidden=!prev;
 if(prev){const a=D.seasons[state.pitcher+'-'+prev].arsenal,b=s.arsenal,ta=Object.fromEntries(a.map(r=>[r.pitch_type,r])),tb=Object.fromEntries(b.map(r=>[r.pitch_type,r]));
  const types=ORDER.filter(t=>(ta[t]&&ta[t].n>=10)||(tb[t]&&tb[t].n>=10));
  $('change-title').textContent='What changed from '+prev+' to '+state.season;
  const ok=r=>r&&r.n>=10,d=(x,y,k,dec=1)=>ok(x)&&ok(y)&&x[k]!=null&&y[k]!=null?sg(y[k]-x[k],dec):'—',wf=r=>ok(r)&&r.whiff!=null?f1(r.whiff):'—';
  $('change-table').innerHTML='<table><thead><tr><th class="l">Pitch</th><th>Usage '+prev+'</th><th>Usage '+state.season+'</th><th>Change</th><th>Velo change</th><th>IVB change</th><th>HB change</th><th>Whiff '+prev+'</th><th>Whiff '+state.season+'</th></tr></thead><tbody>'+
   types.map(t=>{const x=ta[t],y=tb[t];return '<tr><td class="l"><span class="sw" style="background:'+color(t)+'"></span>'+esc(nm(t))+'</td><td>'+(x?f1(x.usage)+'%':'—')+'</td><td>'+(y?f1(y.usage)+'%':'—')+'</td><td>'+sg((y?y.usage:0)-(x?x.usage:0))+'</td><td>'+d(x,y,'velo')+'</td><td>'+d(x,y,'ivb')+'</td><td>'+d(x,y,'hb')+'</td><td>'+wf(x)+'</td><td>'+wf(y)+'</td></tr>'}).join('')+'</tbody></table><p class="small muted">Full seasons, both batter sides and all counts. A pitch shows if he threw it at least 10 times in either season, and its changes show only when he threw it 10 or more times in both. Statcast names can change between seasons.'+(state.pitcher==='scott'&&state.season===2026?' MLB.com describes Scott\'s 2026 cutter as 1.5 mph harder than his former slider.':'')+'</p>'}
}
function strip(q,val,col){const lo=Math.min(q[0],val),hi=Math.max(q[38],val),pad=(hi-lo)*0.06||1,x=lin(lo-pad,hi+pad,4,196);
 return '<svg viewBox="0 0 200 26" aria-hidden="true"><path d="M4 13H196" stroke="#e3ebe8" stroke-width="1"/>'+q.map(v=>'<circle cx="'+x(v).toFixed(1)+'" cy="13" r="2.3" fill="#b9c9c5"/>').join('')+
  '<circle cx="'+x(q[19]).toFixed(1)+'" cy="13" r="2.6" fill="#7b918d"/><path d="M'+x(val).toFixed(1)+' 3V23" stroke="#0b303b" stroke-width="1.5"/><circle cx="'+x(val).toFixed(1)+'" cy="13" r="5.5" fill="'+col+'" stroke="#0b303b" stroke-width="1.5"/></svg>'}

// ---------- movement ----------
function movement(){
 const s=cur(),list=filtered(),A=agg(list),types=s.shown.filter(t=>A.by[t]);
 $('type-chips').innerHTML=types.map(t=>'<button data-chip="'+t+'" aria-pressed="'+!state.hidden.has(t)+'"><span class="sw" style="background:'+color(t)+'"></span>'+esc(nm(t))+' · '+A.by[t].n+'</button>').join('');
 document.querySelectorAll('[data-color]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.color===state.colorBy)));
 const vis=list.filter(p=>!state.hidden.has(p.t)&&p.ivb!=null&&p.hb!=null&&types.includes(p.t));
 const env=t=>D.env[state.season+'-'+s.hand+'-'+t];
 let xs=vis.map(p=>p.hb),ys=vis.map(p=>p.ivb);
 for(const t of types)if(!state.hidden.has(t)&&env(t))for(const l of env(t).p90)for(const [a,b] of l){xs.push(a);ys.push(b)}
 if(!xs.length){xs=[-20,20];ys=[-20,20]}
 const xmin=Math.max(-30,Math.min(...xs)),xmax=Math.min(30,Math.max(...xs)),ymin=Math.max(-30,Math.min(...ys)),ymax=Math.min(30,Math.max(...ys));
 const span=Math.max(xmax-xmin,ymax-ymin)+4,cx=(xmin+xmax)/2,cy=(ymin+ymax)/2;
 const W=620,H=580,L=52,R=14,T=16,B=48,size=Math.min(W-L-R,H-T-B);
 const X=lin(cx-span/2,cx+span/2,L,L+size),Y=lin(cy-span/2,cy+span/2,T+size,T);
 let g='<svg viewBox="0 0 '+(L+size+R)+' '+(T+size+B)+'" role="img" aria-label="Pitch movement: horizontal break against induced vertical break for each pitch"><rect x="'+L+'" y="'+T+'" width="'+size+'" height="'+size+'" fill="#fff"/>';
 for(const v of ticks(cx-span/2,cx+span/2,8))g+='<path d="M'+X(v).toFixed(1)+' '+T+'V'+(T+size)+'" stroke="'+(v===0?'#9fb2ad':'#e3ebe8')+'"/><text x="'+X(v).toFixed(1)+'" y="'+(T+size+17)+'" class="charttext" text-anchor="middle">'+v+'</text>';
 for(const v of ticks(cy-span/2,cy+span/2,8))g+='<path d="M'+L+' '+Y(v).toFixed(1)+'H'+(L+size)+'" stroke="'+(v===0?'#9fb2ad':'#e3ebe8')+'"/><text x="'+(L-7)+'" y="'+(Y(v)+4).toFixed(1)+'" class="charttext" text-anchor="end">'+v+'</text>';
 g+='<text x="'+(L+size/2)+'" y="'+(T+size+38)+'" class="axislabel" text-anchor="middle">← Glove side &nbsp; Horizontal break (in) &nbsp; Arm side →</text><text transform="translate(14 '+(T+size/2)+') rotate(-90)" class="axislabel" text-anchor="middle">Induced vertical break (in)</text>';
 for(const t of types){if(state.hidden.has(t)||!env(t))continue;const e=env(t),path=ls=>ls.map(l=>'M'+l.map(([a,b])=>X(a).toFixed(1)+' '+Y(b).toFixed(1)).join('L')+'Z').join('');
  g+='<path d="'+path(e.p90)+'" fill="none" stroke="'+color(t)+'" stroke-width="1.3" stroke-dasharray="5 4" opacity=".75"/><path d="'+path(e.p50)+'" fill="'+color(t)+'" fill-opacity=".07" stroke="'+color(t)+'" stroke-width="1.6" opacity=".9"/>'}
 const RC={S:'#257de0',T:'#257de0',C:'#f47230',X:'#00b894'};
 const pc_=p=>state.colorBy==='type'?color(p.t):(RC[p.code]||'#c3ccca');
 const order=state.colorBy==='type'?vis:vis.slice().sort((a,b)=>Number(!!RC[a.code])-Number(!!RC[b.code]));
 g+='<g>'+order.map(p=>'<circle cx="'+X(p.hb).toFixed(1)+'" cy="'+Y(p.ivb).toFixed(1)+'" r="3.1" fill="'+pc_(p)+'" fill-opacity="'+(state.colorBy==='type'||RC[p.code]?.55:.35)+'"/>').join('')+'</g>';
 // centroid labels, nudged apart
 const labs=types.filter(t=>!state.hidden.has(t)&&A.by[t].mn!==0&&A.by[t].ivb!=null).map(t=>({t,x:X(A.by[t].hb),y:Y(A.by[t].ivb)})).sort((a,b)=>a.y-b.y);
 for(let i=1;i<labs.length;i++)for(let j=0;j<i;j++)if(Math.abs(labs[i].x-labs[j].x)<70&&Math.abs(labs[i].y-labs[j].y)<15)labs[i].y=labs[j].y+15;
 g+=labs.map(l=>'<circle cx="'+X(A.by[l.t].hb).toFixed(1)+'" cy="'+Y(A.by[l.t].ivb).toFixed(1)+'" r="5" fill="'+color(l.t)+'" stroke="#0b303b" stroke-width="1.6"/><text x="'+(l.x+9).toFixed(1)+'" y="'+(l.y+4).toFixed(1)+'" class="ptlabel">'+esc(nm(l.t))+'</text>').join('');
 g+='<circle id="mov-ring" r="7" fill="none" stroke="#0b303b" stroke-width="2" visibility="hidden"/></svg>';
 if(state.colorBy==='result')g+='<div class="legend small" style="margin-top:6px"><span><span class="sw" style="background:#257de0"></span>Whiff</span><span><span class="sw" style="background:#f47230"></span>Called strike</span><span><span class="sw" style="background:#00b894"></span>In play</span><span><span class="sw" style="background:#c3ccca"></span>Ball or foul</span></div>';
 $('mov-chart').innerHTML=g;
 const svg=$('mov-chart').querySelector('svg'),ring=svg.querySelector('#mov-ring'),pts=vis.map(p=>[X(p.hb),Y(p.ivb),p]);
 $('mov-cap').textContent=vis.length.toLocaleString('en-US')+' pitches shown. Hover or tap a dot for its details.'+(s.league_ok?'':' The league outlines start in 2024, so none are drawn for '+state.season+'.');
 const pick=ev=>{const [mx,my]=svgPoint(svg,ev);let best=null,bd=196;for(const q of pts){const dd=(q[0]-mx)**2+(q[1]-my)**2;if(dd<bd){bd=dd;best=q}}
  if(!best){ring.setAttribute('visibility','hidden');hideTip();return}
  ring.setAttribute('cx',best[0]);ring.setAttribute('cy',best[1]);ring.setAttribute('visibility','visible');showTip(pitchTip(best[2]),ev)};
 svg.addEventListener('pointermove',pick);svg.addEventListener('pointerdown',pick);svg.addEventListener('pointerleave',()=>{ring.setAttribute('visibility','hidden');hideTip()});
 pairs();shapeTable(A);
}
function pitchTip(p){const s=cur();return '<b>'+esc(nm(p.t))+'</b> · '+s.dates[p.d]+'<br>'+p.b+'-'+p.s+' count, inning '+p.inn+', '+(p.side==='L'?'left':'right')+'-handed batter<br>'+f1(p.v)+' mph · '+(p.spin==null?'—':p.spin)+' rpm<br>IVB '+f1(p.ivb)+' in · HB '+sg(p.hb)+' in<br>'+RESULT[p.code]+(p.ev?' · '+EVN[p.ev]:'')+(p.ls!=null?' · '+f1(p.ls)+' mph EV':'')}
function pairs(){
 const s=cur(),types=s.shown.filter(t=>s.arsenal.find(r=>r.pitch_type===t&&r.n>=25));
 if(types.length<2){$('pair-chart').innerHTML='<p class="muted">He threw fewer than two pitch types at least 25 times.</p>';$('pair-table').innerHTML='';$('pairA').innerHTML=$('pairB').innerHTML='';return}
 if(!types.includes(state.pairA))state.pairA=types[0];if(!types.includes(state.pairB)||state.pairB===state.pairA)state.pairB=types.find(t=>t!==state.pairA);
 const opts=sel=>types.map(t=>'<option value="'+t+'"'+(t===sel?' selected':'')+'>'+esc(nm(t))+'</option>').join('');
 $('pairA').innerHTML=opts(state.pairA);$('pairB').innerHTML=opts(state.pairB);
 const a=state.pairA,b=state.pairB;if(a===b){$('pair-table').innerHTML='<p class="muted">Pick two different pitches.</p>';$('pair-chart').innerHTML='';return}
 let pr=s.pairs.find(x=>x.a===a&&x.b===b),flip=false;if(!pr){pr=s.pairs.find(x=>x.a===b&&x.b===a);flip=true}
 const m=k=>pr[k]==null?null:(flip?-pr[k]:pr[k]),ma=s.arsenal.find(r=>r.pitch_type===a),mb=s.arsenal.find(r=>r.pitch_type===b);
 // mini chart: two averages and the league's typical gap from the first pitch
 const W=320,H=220,xs=[ma.hb,mb.hb,ma.hb+(m('med_dhb')||0)],ys=[ma.ivb,mb.ivb,ma.ivb+(m('med_divb')||0)],span=Math.max(Math.max(...xs)-Math.min(...xs),Math.max(...ys)-Math.min(...ys))+8;
 const cx=(Math.max(...xs)+Math.min(...xs))/2,cy=(Math.max(...ys)+Math.min(...ys))/2,X=lin(cx-span/2,cx+span/2,30,W-30),Y=lin(cy-span/2,cy+span/2,H-26,10);
 let g='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Average movement of the two pitches">';
 for(const v of ticks(cx-span/2,cx+span/2,5))g+='<path d="M'+X(v).toFixed(1)+' 10V'+(H-26)+'" stroke="#eef3f1"/><text x="'+X(v).toFixed(1)+'" y="'+(H-10)+'" class="charttext" text-anchor="middle">'+v+'</text>';
 g+='<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#0b303b"/></marker></defs>';
 if(m('med_dhb')!=null)g+='<path d="M'+X(ma.hb).toFixed(1)+' '+Y(ma.ivb).toFixed(1)+'L'+X(ma.hb+m('med_dhb')).toFixed(1)+' '+Y(ma.ivb+m('med_divb')).toFixed(1)+'" stroke="#9fb2ad" stroke-width="2" stroke-dasharray="5 4"/><circle cx="'+X(ma.hb+m('med_dhb')).toFixed(1)+'" cy="'+Y(ma.ivb+m('med_divb')).toFixed(1)+'" r="4" fill="#fff" stroke="#7b918d" stroke-width="1.5"/>';
 g+='<path d="M'+X(ma.hb).toFixed(1)+' '+Y(ma.ivb).toFixed(1)+'L'+X(mb.hb).toFixed(1)+' '+Y(mb.ivb).toFixed(1)+'" stroke="#0b303b" stroke-width="2" marker-end="url(#arr)"/>';
 for(const [t,r,o] of [[a,ma,mb],[b,mb,ma]]){const right=X(r.hb)>W*0.55,low=Y(r.ivb)>Y(o.ivb);g+='<circle cx="'+X(r.hb).toFixed(1)+'" cy="'+Y(r.ivb).toFixed(1)+'" r="7" fill="'+color(t)+'" stroke="#0b303b" stroke-width="1.6"/><text x="'+(X(r.hb)+(right?-11:11)).toFixed(1)+'" y="'+(Y(r.ivb)+(low?22:-10)).toFixed(1)+'" class="ptlabel" text-anchor="'+(right?'end':'start')+'">'+esc(nm(t))+'</text>'}
 $('pair-chart').innerHTML=g+'</svg><p class="small muted">Solid arrow: his gap. Dashed: the median gap for same-handed pitchers who throw both.</p>';
 const row=(l,v,med,p,u)=>'<tr><td class="l">'+l+'</td><td>'+sg(v)+u+'</td><td>'+(med==null?'—':sg(med)+u)+'</td><td>'+(p==null?'—':ord(p))+'</td></tr>';
 $('pair-table').innerHTML='<div class="clip"><table><thead><tr><th class="l">Second minus first</th><th>His gap</th><th>League median</th><th>Percentile</th></tr></thead><tbody>'+
  row('Velocity',m('dvelo'),m('med_dvelo'),pr.pct_dvelo,' mph')+row('Induced vertical break',m('divb'),m('med_divb'),null,' in')+row('Horizontal break',m('dhb'),m('med_dhb'),null,' in')+
  '<tr><td class="l">Total movement apart</td><td>'+f1(pr.sep)+' in</td><td>'+(pr.med_sep==null?'—':f1(pr.med_sep)+' in')+'</td><td>'+(pr.pct_sep==null?'—':ord(pr.pct_sep))+'</td></tr></tbody></table></div><p class="small muted">'+pr.n_pitchers+' league pitchers threw both. Percentiles rank the size of the gap, so a higher number means the two pitches finish farther apart.</p>';
}
function shapeTable(A){const s=cur();
 $('shape-table').innerHTML='<table><thead><tr><th class="l">Pitch</th><th>Pitches</th><th>Velo</th><th>Spin</th><th>IVB</th><th>HB</th><th>League velo</th><th>League IVB</th><th>League HB</th></tr></thead><tbody>'+
 s.shown.filter(t=>A.by[t]).map(t=>{const r=A.by[t],l=s.league[t]||{};return '<tr><td class="l"><span class="sw" style="background:'+color(t)+'"></span>'+esc(nm(t))+'</td><td>'+r.n+'</td><td>'+f1(r.velo)+'</td><td>'+(r.spin==null?'—':Math.round(r.spin))+'</td><td>'+f1(r.ivb)+'</td><td>'+sg(r.hb)+'</td><td>'+f1(l.velo)+'</td><td>'+f1(l.ivb)+'</td><td>'+sg(l.hb)+'</td></tr>'}).join('')+'</tbody></table><p class="small muted">League columns average every pitch of that type by '+HAND[s.hand]+' pitchers in '+state.season+'.</p>'}

// ---------- locations ----------
const RAMP=['#cce3fd','#9dc8f7','#6aabf1','#338ced','#257de0','#1b64be','#1757ac','#0f4a96'];
function locations(){
 const s=cur(),list=filtered().filter(p=>p.px!=null&&p.pz!=null),mode=state.loc;
 document.querySelectorAll('[data-loc]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.loc===mode)));
 const keep=p=>mode==='all'||(mode==='whiff'?p.code==='S'||p.code==='T':mode==='called'?p.code==='C':p.code==='X');
 $('loc-note').innerHTML=state.season>=2026?'<b>2026 is measured differently.</b> From 2026, Statcast records location at the middle of the plate and uses each batter\'s ABS strike zone. Through 2025 it measured at the front of the plate, so locations are not directly comparable across those years (<a href="https://baseballsavant.mlb.com/csv-docs" target="_blank" rel="noopener">Savant documentation ↗</a>).':'Locations through 2025 are measured at the front of the plate. From 2026 Statcast measures at the middle of the plate and uses ABS strike zones, so compare 2026 locations with caution.';
 const bins=20,x0=-2,x1=2,y0=0.5,y1=4.5,W=200,H=210,X=lin(x0,x1,4,W-4),Y=lin(y0,y1,H-4,4),cw=(W-8)/bins,ch=(H-8)/bins;
 $('loc-grid').innerHTML=s.shown.map(t=>{
  const pts=list.filter(p=>p.t===t&&keep(p));if(pts.length<5)return '';
  const G=Array.from({length:bins},()=>new Array(bins).fill(0));
  for(const p of pts){const i=Math.floor((p.px-x0)/(x1-x0)*bins),j=Math.floor((p.pz-y0)/(y1-y0)*bins);if(i>=0&&i<bins&&j>=0&&j<bins)G[i][j]++}
  const S=G.map((col,i)=>col.map((_,j)=>{let v=0,w=0;for(let a=-1;a<=1;a++)for(let b=-1;b<=1;b++){const k=(a?1:2)*(b?1:2),ii=i+a,jj=j+b;if(ii>=0&&ii<bins&&jj>=0&&jj<bins){v+=G[ii][jj]*k;w+=k}}return v/w}));
  const mx=Math.max(...S.flat())||1;let g='';
  S.forEach((col,i)=>col.forEach((v,j)=>{const r=v/mx;if(r<0.08)return;g+='<rect x="'+(4+i*cw).toFixed(1)+'" y="'+(H-4-(j+1)*ch).toFixed(1)+'" width="'+(cw+0.3).toFixed(1)+'" height="'+(ch+0.3).toFixed(1)+'" fill="'+RAMP[Math.min(7,Math.floor(r*8))]+'"/>'}));
  const zt=s.totals.sz_top,zb=s.totals.sz_bot,zw=17/24+0.12;
  g+='<rect x="'+X(-zw).toFixed(1)+'" y="'+Y(zt).toFixed(1)+'" width="'+(X(zw)-X(-zw)).toFixed(1)+'" height="'+(Y(zb)-Y(zt)).toFixed(1)+'" fill="none" stroke="#0b303b" stroke-width="1.6"/>';
  for(const k of [1,2]){g+='<path d="M'+X(-zw+k*2*zw/3).toFixed(1)+' '+Y(zt).toFixed(1)+'V'+Y(zb).toFixed(1)+'M'+X(-zw).toFixed(1)+' '+Y(zt-k*(zt-zb)/3).toFixed(1)+'H'+X(zw).toFixed(1)+'" stroke="#0b303b" stroke-width=".6" opacity=".45"/>'}
  g+='<path d="M'+X(-0.708)+' '+(H-10)+'H'+X(0.708)+'L'+X(0.708)+' '+(H-6)+'L'+X(0)+' '+(H-2)+'L'+X(-0.708)+' '+(H-6)+'Z" fill="#fff" stroke="#7b918d"/>';
  const inZ=pts.filter(p=>p.z>=1&&p.z<=9).length;
  return '<figure><figcaption><span style="font-family:inherit;color:inherit;font-weight:650"><span class="sw" style="background:'+color(t)+'"></span>'+esc(nm(t))+'</span><span>'+pts.length+' · '+pc(inZ,pts.length,0)+'% zone</span></figcaption><svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+esc(nm(t))+' locations"><rect width="'+W+'" height="'+H+'" fill="#fafcfb"/>'+g+'</svg></figure>'}).join('')||'<p class="muted">No pitches match this filter.</p>';
}

// ---------- trends ----------
const shortNm=t=>({FF:'4-seam',SI:'Sinker',FC:'Cutter',SL:'Slider',ST:'Sweeper',SV:'Slurve',CU:'Curve',KC:'Knuckle-curve',CS:'Slow curve',CH:'Change',FS:'Splitter',FO:'Forkball',SC:'Screwball'})[t]||nm(t);
function trends(){
 const s=cur(),games=s.games,metric=state.metric,lab={velo:'Average velocity (mph)',top:'Top velocity (mph)',ivb:'Induced vertical break (in)',hb:'Horizontal break (in, + arm side)',usage:'Share of pitches (%)'}[metric];
 $('trend-title').textContent=lab.replace(/ \(.*/,'')+', game by game';
 const val=(g,t)=>{const r=g.types[t];if(!r||r[0]<3)return null;return metric==='velo'?r[1]:metric==='top'?r[2]:metric==='ivb'?r[3]:metric==='hb'?r[4]:100*r[0]/g.n};
 const types=s.shown.filter(t=>games.some(g=>val(g,t)!=null));
 const vals=[];games.forEach(g=>types.forEach(t=>{const v=val(g,t);if(v!=null)vals.push(v)}));
 if(!vals.length){$('trend-chart').innerHTML='<p class="muted">No games with enough pitches.</p>';return}
 const nar=innerWidth<600,W=nar?440:900,H=nar?330:380,L=nar?40:52,R=nar?96:128,T=34,B=40,lo=Math.min(...vals),hi=Math.max(...vals),pad=(hi-lo)*0.08||1;
 const X=lin(0,Math.max(1,games.length-1),L,W-R),Y=lin(lo-pad,hi+pad,H-B,T);
 let g='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+esc(lab)+' by game">';
 for(const v of ticks(lo-pad,hi+pad,6))g+='<path d="M'+L+' '+Y(v).toFixed(1)+'H'+(W-R)+'" stroke="#e3ebe8"/><text x="'+(L-7)+'" y="'+(Y(v)+4).toFixed(1)+'" class="charttext" text-anchor="end">'+v+'</text>';
 let lastMonth='',lastX=-99;games.forEach((gm,i)=>{const mo=gm.date.slice(0,7);if(mo!==lastMonth&&X(i)-lastX>34){lastMonth=mo;lastX=X(i);g+='<path d="M'+X(i).toFixed(1)+' '+T+'V'+(H-B)+'" stroke="#eef3f1"/><text x="'+X(i).toFixed(1)+'" y="'+(H-B+18)+'" class="charttext">'+new Date(gm.date+'T12:00').toLocaleString('en-US',{month:'short'})+'</text>'}});
 const bw=Math.max(2,Math.min(14,(W-L-R)/games.length-2));
 games.forEach((gm,i)=>{g+='<rect x="'+(X(i)-bw/2).toFixed(1)+'" y="8" width="'+bw.toFixed(1)+'" height="14" rx="2" fill="'+(gm.started?'#0b303b':'#d3dfdb')+'"/>'+(gm.started&&bw>=9?'<text x="'+X(i).toFixed(1)+'" y="19" text-anchor="middle" style="font:700 9px sans-serif;fill:#fff">S</text>':'')});
  const ends=[];
 for(const t of types){let d='',prev=false;games.forEach((gm,i)=>{const v=val(gm,t);if(v==null){prev=false;return}d+=(prev?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1);prev=true});
  g+='<path d="'+d+'" fill="none" stroke="'+color(t)+'" stroke-width="2" stroke-linejoin="round"/>';
  games.forEach((gm,i)=>{const v=val(gm,t);if(v!=null)g+='<circle cx="'+X(i).toFixed(1)+'" cy="'+Y(v).toFixed(1)+'" r="2.6" fill="'+color(t)+'" stroke="#fff" stroke-width=".8"/>'});
  for(let i=games.length-1;i>=0;i--){const v=val(games[i],t);if(v!=null){ends.push({t,y:Y(v),x:X(i)});break}}}
 ends.sort((a,b)=>a.y-b.y);for(let i=1;i<ends.length;i++)if(ends[i].y-ends[i-1].y<14)ends[i].y=ends[i-1].y+14;
 g+=ends.map(e=>'<text x="'+(W-R+8)+'" y="'+(e.y+4).toFixed(1)+'" class="ptlabel">'+esc(nar?shortNm(e.t):nm(e.t))+'</text>').join('');
 g+='<path id="tr-x" d="M0 '+T+'V'+(H-B)+'" stroke="#0b303b" stroke-width="1" visibility="hidden"/><text transform="translate(14 '+((T+H-B)/2)+') rotate(-90)" class="axislabel" text-anchor="middle">'+esc(lab)+'</text></svg>';
 $('trend-chart').innerHTML=g;
 const svg=$('trend-chart').querySelector('svg'),xl=svg.querySelector('#tr-x');
 const move=ev=>{const [mx]=svgPoint(svg,ev);const i=Math.max(0,Math.min(games.length-1,Math.round((mx-L)/((W-R-L)/Math.max(1,games.length-1)))));const gm=games[i];
  xl.setAttribute('transform','translate('+X(i).toFixed(1)+' 0)');xl.setAttribute('visibility','visible');
  showTip('<b>'+gm.date+'</b> · '+(gm.started?'Start':'Relief')+' · '+gm.n+' pitches<br>'+types.map(t=>{const v=val(gm,t);return v==null?'':'<span class="sw" style="background:'+color(t)+'"></span>'+esc(nm(t))+': '+(metric==='hb'?sg(v):f1(v))}).filter(Boolean).join('<br>'),ev)};
 svg.addEventListener('pointermove',move);svg.addEventListener('pointerdown',move);svg.addEventListener('pointerleave',()=>{xl.setAttribute('visibility','hidden');hideTip()});
 const st=games.filter(x=>x.started).length;$('trend-cap').textContent=games.length+' games from '+games[0].date+' to '+games[games.length-1].date+': '+st+' start'+(st===1?'':'s')+' and '+(games.length-st)+' relief appearance'+(games.length-st===1?'':'s')+'.';
 const fb=s.totals.fb;
 $('game-table').innerHTML='<table><thead><tr><th class="l">Date</th><th class="l">Role</th><th>Pitches</th>'+(fb?'<th>'+esc(nm(fb))+' velo</th><th>'+esc(nm(fb))+' top</th>':'')+'<th class="l">Mix</th></tr></thead><tbody>'+games.map(gm=>{const r=fb&&gm.types[fb];
  return '<tr><td class="l">'+gm.date+'</td><td class="l">'+(gm.started?'Start':'Relief')+'</td><td>'+gm.n+'</td>'+(fb?'<td>'+(r?f1(r[1]):'—')+'</td><td>'+(r?f1(r[2]):'—')+'</td>':'')+'<td class="l">'+Object.entries(gm.types).sort((a,b)=>b[1][0]-a[1][0]).map(([t,v])=>t+' '+v[0]).join(' · ')+'</td></tr>'}).join('')+'</tbody></table>';
}

// ---------- release and spin ----------
const clock=a=>{if(a==null)return '—';let h=((a/30)+6)%12,hh=Math.floor(h),mm=Math.round((h-hh)*60);if(mm===60){hh+=1;mm=0}return (hh===0?12:hh)+':'+String(mm).padStart(2,'0')};
const ft=v=>v==null?'—':Number(v).toFixed(2);
function release(){
 const s=cur(),R=s.release,list=filtered().filter(p=>p.rx!=null&&p.rz!=null&&!state.hidden.has(p.t)),types=s.shown.filter(t=>R.types[t]);
 const prev=prevSeason(),P=prev?D.seasons[state.pitcher+'-'+prev].release:null,cmp=state.relcmp==='prev'&&P;
 $('rel-over').textContent=who().name+' · '+state.season;
 document.querySelectorAll('[data-relcmp]').forEach(b=>{b.setAttribute('aria-pressed',String(b.dataset.relcmp===(cmp?'prev':'none')));b.disabled=b.dataset.relcmp==='prev'&&!P});
 // release point scatter, from behind the pitcher (arm side to the right)
 const q=(a,f)=>{const v=a.slice().sort((x,y)=>x-y);return v.length?v[Math.min(v.length-1,Math.max(0,Math.round(f*(v.length-1))))]:0};
 const xs=list.map(p=>p.rx),ys=list.map(p=>p.rz),cxs=types.map(t=>R.types[t].side),cys=types.map(t=>R.types[t].height);
 if(cmp)for(const t in P.types){cxs.push(P.types[t].side);cys.push(P.types[t].height)}
 // Frame the middle 99% of release points so one stray pitch cannot squeeze the chart.
 const x0=Math.min(q(xs,0.005),...cxs)-0.15,x1=Math.max(q(xs,0.995),...cxs)+0.15,y0=Math.min(q(ys,0.005),...cys)-0.15,y1=Math.max(q(ys,0.995),...cys)+0.15,span=Math.max(x1-x0,y1-y0,1);
 const W=600,H=440,L=50,Rr=150,T=14,B=44,size=Math.min(W-L-Rr,H-T-B),cx=(x0+x1)/2,cy=(y0+y1)/2;
 const X=lin(cx-span/2,cx+span/2,L,L+size),Y=lin(cy-span/2,cy+span/2,T+size,T);
 let g='<svg viewBox="0 0 '+(L+size+Rr)+' '+(T+size+B)+'" role="img" aria-label="Release point of each pitch, release side against release height"><rect x="'+L+'" y="'+T+'" width="'+size+'" height="'+size+'" fill="#fff"/>';
 for(const v of ticks(cx-span/2,cx+span/2,6))g+='<path d="M'+X(v).toFixed(1)+' '+T+'V'+(T+size)+'" stroke="'+(Math.abs(v)<1e-9?'#9fb2ad':'#e3ebe8')+'"/><text x="'+X(v).toFixed(1)+'" y="'+(T+size+16)+'" class="charttext" text-anchor="middle">'+v+'</text>';
 for(const v of ticks(cy-span/2,cy+span/2,6))g+='<path d="M'+L+' '+Y(v).toFixed(1)+'H'+(L+size)+'" stroke="#e3ebe8"/><text x="'+(L-7)+'" y="'+(Y(v)+4).toFixed(1)+'" class="charttext" text-anchor="end">'+v+'</text>';
 g+='<text x="'+(L+size/2)+'" y="'+(T+size+36)+'" class="axislabel" text-anchor="middle">Release side (ft from center of rubber, arm side +)</text><text transform="translate(13 '+(T+size/2)+') rotate(-90)" class="axislabel" text-anchor="middle">Release height (ft)</text>';
 const inb=p=>X(p.rx)>=L&&X(p.rx)<=L+size&&Y(p.rz)>=T&&Y(p.rz)<=T+size;
 g+='<clipPath id="relclip"><rect x="'+L+'" y="'+T+'" width="'+size+'" height="'+size+'"/></clipPath><g clip-path="url(#relclip)">'+list.filter(inb).map(p=>'<circle cx="'+X(p.rx).toFixed(1)+'" cy="'+Y(p.rz).toFixed(1)+'" r="2.2" fill="'+color(p.t)+'" opacity=".4"/>').join('')+'</g>';
 const lab=[];for(const t of types){if(state.hidden.has(t))continue;const r=R.types[t];
  if(cmp&&P.types[t]){const q=P.types[t];g+='<path d="M'+X(q.side).toFixed(1)+' '+Y(q.height).toFixed(1)+'L'+X(r.side).toFixed(1)+' '+Y(r.height).toFixed(1)+'" stroke="#0b303b" stroke-width="1.4"/><circle cx="'+X(q.side).toFixed(1)+'" cy="'+Y(q.height).toFixed(1)+'" r="6" fill="#fff" stroke="'+color(t)+'" stroke-width="2.4"/>'}
  g+='<circle cx="'+X(r.side).toFixed(1)+'" cy="'+Y(r.height).toFixed(1)+'" r="7" fill="'+color(t)+'" stroke="#0b303b" stroke-width="1.6"/>';lab.push({t,x:X(r.side),y:Y(r.height)})}
 // Labels sit in a column to the right with leader lines, since release points cluster tightly.
 lab.sort((a,b)=>a.y-b.y);lab.forEach(l=>l.ly=l.y);for(let i=1;i<lab.length;i++)if(lab[i].ly-lab[i-1].ly<16)lab[i].ly=lab[i-1].ly+16;
 const over=lab.length?Math.max(0,lab[lab.length-1].ly-(T+size-6)):0;lab.forEach(l=>l.ly-=over);
 const lx=L+size+14;g+=lab.map(l=>'<path d="M'+l.x.toFixed(1)+' '+l.y.toFixed(1)+'L'+(lx-4)+' '+l.ly.toFixed(1)+'" stroke="#9fb2ad" stroke-width="1"/><circle cx="'+(lx+2)+'" cy="'+l.ly.toFixed(1)+'" r="4" fill="'+color(l.t)+'"/><text x="'+(lx+10)+'" y="'+(l.ly+4).toFixed(1)+'" class="ptlabel">'+esc(nm(l.t))+'</text>').join('');
 $('rel-chart').innerHTML=g+'</svg>'+(cmp?'<div class="legend small"><span>○ '+prev+' average</span><span>● '+state.season+' average</span></div>':'');
 // summary
 const a=R.all,fb=R.fb&&R.types[R.fb],pa=P&&P.all,pfb=P&&P.fb&&P.types[P.fb];
 const d=(v,w,k=2,u='')=>w==null||v==null?'':'<small>'+sg(v-w,k)+u+' from '+prev+'</small>';
 const gauge=ang=>{if(ang==null)return '';const r=34,cx0=40,cy0=40,rad=Math.PI*ang/180;return '<svg viewBox="0 0 80 46" width="80" height="46" aria-hidden="true"><path d="M6 40A34 34 0 0 1 74 40" fill="none" stroke="#d3dfdb" stroke-width="3"/><path d="M'+cx0+' '+cy0+'L'+(cx0+r*Math.cos(rad)).toFixed(1)+' '+(cy0-r*Math.sin(rad)).toFixed(1)+'" stroke="#086950" stroke-width="3" stroke-linecap="round"/><circle cx="'+cx0+'" cy="'+cy0+'" r="3" fill="#0b303b"/></svg>'};
 $('rel-kpis').innerHTML='<dl class="relk"><dt>Extension</dt><dd><b>'+ft(a.ext)+' ft</b>'+d(a.ext,pa&&pa.ext)+'</dd><dt>Release height</dt><dd><b>'+ft(a.height)+' ft</b>'+d(a.height,pa&&pa.height)+'</dd>'+
  '<dt>Release side</dt><dd><b>'+ft(a.side)+' ft</b>'+d(a.side,pa&&pa.side)+'</dd><dt>Arm angle</dt><dd>'+gauge(a.arm)+'<b>'+f1(a.arm)+'°</b>'+d(a.arm,pa&&pa.arm,1,'°')+'<small>0° is sidearm, 90° straight over the top</small></dd>'+
  (fb?'<dt>'+esc(nm(R.fb))+' approach angle</dt><dd><b>'+f1(fb.vaa,2)+'°</b>'+d(fb.vaa,pfb&&P.fb===R.fb?pfb.vaa:null,2,'°')+'<small>Flatter (closer to 0) usually plays up at the top of the zone</small></dd>':'')+'</dl>';
 // table
 $('rel-table').innerHTML='<table><thead><tr><th class="l">Pitch</th><th>Height</th><th>Side</th><th>Extension</th><th>Arm angle</th><th>Gap from '+esc(R.fb?shortNm(R.fb).toLowerCase():'fastball')+'</th><th>Approach</th><th>Total drop</th><th>Perceived velo</th><th>Spin axis</th><th>Moved like</th><th>Gap</th></tr></thead><tbody>'+
  types.map(t=>{const r=R.types[t];return '<tr><td class="l"><span class="sw" style="background:'+color(t)+'"></span>'+esc(nm(t))+'</td><td>'+ft(r.height)+'</td><td>'+ft(r.side)+'</td><td>'+ft(r.ext)+'</td><td>'+f1(r.arm)+'°</td><td>'+(r.sep_fb==null?'—':f1(r.sep_fb))+'</td><td>'+f1(r.vaa,2)+'°</td><td>'+f1(r.drop)+'</td><td>'+f1(r.eff)+'</td><td>'+clock(r.sax)+'</td><td>'+clock(r.oax)+'</td><td>'+(r.dev==null?'—':(Math.abs(r.dev)<0.5?'0':Math.round(Math.abs(r.dev*2)))+' min')+'</td></tr>'}).join('')+'</tbody></table>';
 // spin axis dial
 const DW=300,c0=DW/2,rr=112;let k='<svg viewBox="0 0 '+DW+' '+(DW+6)+'" role="img" aria-label="Spin axis and movement axis by pitch on a clock face"><circle cx="'+c0+'" cy="'+c0+'" r="'+rr+'" fill="#fff" stroke="#c8d6d2" stroke-width="1.5"/>';
 for(let h=1;h<=12;h++){const an=(h*30-90)*Math.PI/180;k+='<text x="'+(c0+(rr+16)*Math.cos(an)).toFixed(1)+'" y="'+(c0+(rr+16)*Math.sin(an)+4).toFixed(1)+'" class="charttext" text-anchor="middle">'+h+'</text><path d="M'+(c0+(rr-6)*Math.cos(an)).toFixed(1)+' '+(c0+(rr-6)*Math.sin(an)).toFixed(1)+'L'+(c0+rr*Math.cos(an)).toFixed(1)+' '+(c0+rr*Math.sin(an)).toFixed(1)+'" stroke="#c8d6d2"/>'}
 const pos=(ax,rad)=>{const an=(((ax/30)+6)%12*30-90)*Math.PI/180;return [c0+rad*Math.cos(an),c0+rad*Math.sin(an)]};
 types.forEach((t,i)=>{const r=R.types[t];if(r.sax==null)return;const rad=rr-22-i*13,[sx,sy]=pos(r.sax,rad),[ox,oy]=pos(r.oax,rad);
  k+='<path d="M'+c0+' '+c0+'L'+sx.toFixed(1)+' '+sy.toFixed(1)+'" stroke="'+color(t)+'" stroke-width="2.4" stroke-linecap="round"/><circle cx="'+ox.toFixed(1)+'" cy="'+oy.toFixed(1)+'" r="5" fill="#fff" stroke="'+color(t)+'" stroke-width="2.2"/><circle cx="'+sx.toFixed(1)+'" cy="'+sy.toFixed(1)+'" r="4" fill="'+color(t)+'"/>'});
 k+='<circle cx="'+c0+'" cy="'+c0+'" r="3" fill="#0b303b"/></svg>';
 $('axis-chart').innerHTML=k+'<div class="legend small">'+types.map(t=>'<span><span class="sw" style="background:'+color(t)+'"></span>'+esc(nm(t))+'</span>').join('')+'</div><div class="legend small"><span>● Spin direction</span><span>○ Direction the pitch actually moved</span></div>';
 // consistency
 const PT=P?P.types:{},cell=(v,w,dec=1)=>f1(v,dec)+(w!=null&&v!=null&&cmp?' <small class="'+(v<=w?'pos':'neg')+'">'+sg(v-w,dec)+'</small>':'');
 $('cons-table').innerHTML='<table><thead><tr><th class="l">Pitch</th><th>Velo (mph)</th><th>IVB (in)</th><th>HB (in)</th><th>Release height (in)</th><th>Release side (in)</th><th>Extension (in)</th><th>Spin axis (°)</th></tr></thead><tbody>'+
  types.map(t=>{const r=R.types[t],q=PT[t]||{};return '<tr><td class="l"><span class="sw" style="background:'+color(t)+'"></span>'+esc(nm(t))+'</td><td>'+cell(r.sd_velo,q.sd_velo,2)+'</td><td>'+cell(r.sd_ivb,q.sd_ivb,2)+'</td><td>'+cell(r.sd_hb,q.sd_hb,2)+'</td><td>'+cell(r.sd_height,q.sd_height)+'</td><td>'+cell(r.sd_side,q.sd_side)+'</td><td>'+cell(r.sd_ext,q.sd_ext)+'</td><td>'+cell(r.sd_sax,q.sd_sax)+'</td></tr>'}).join('')+'</tbody></table>';
 releaseTrend();
}
function releaseTrend(){
 const s=cur(),G=s.release.games,m=state.relMetric,idx={height:1,side:2,ext:3,arm:4,vaa:7}[m],lab={height:'Release height (ft)',side:'Release side (ft, arm side +)',ext:'Extension (ft)',arm:'Arm angle (°)',vaa:'Fastball approach angle (°)'}[m];
 $('rel-trend-title').textContent=lab.replace(/ \(.*/,'')+', game by game';
 const pts=G.map((g,i)=>({i,date:g[0],v:g[idx],st:s.games[i]&&s.games[i].started})).filter(p=>p.v!=null);
 if(!pts.length){$('rel-trend').innerHTML='<p class="muted">No measurements.</p>';return}
 const nar=innerWidth<600,W=nar?440:900,H=nar?300:320,L=nar?44:56,R=20,T=16,B=36,vals=pts.map(p=>p.v),lo=Math.min(...vals),hi=Math.max(...vals),pad=(hi-lo)*0.15||0.1;
 const X=lin(0,Math.max(1,G.length-1),L,W-R),Y=lin(lo-pad,hi+pad,H-B,T);
 let g='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+esc(lab)+' by game">';
 for(const v of ticks(lo-pad,hi+pad,5))g+='<path d="M'+L+' '+Y(v).toFixed(1)+'H'+(W-R)+'" stroke="#e3ebe8"/><text x="'+(L-7)+'" y="'+(Y(v)+4).toFixed(1)+'" class="charttext" text-anchor="end">'+v+'</text>';
 const mean=vals.reduce((a,b)=>a+b,0)/vals.length;g+='<path d="M'+L+' '+Y(mean).toFixed(1)+'H'+(W-R)+'" stroke="#9fb2ad" stroke-dasharray="4 4"/>';
 g+='<path d="'+pts.map((p,j)=>(j?'L':'M')+X(p.i).toFixed(1)+' '+Y(p.v).toFixed(1)).join('')+'" fill="none" stroke="#086950" stroke-width="2"/>'+pts.map(p=>'<circle cx="'+X(p.i).toFixed(1)+'" cy="'+Y(p.v).toFixed(1)+'" r="'+(p.st?4:3)+'" fill="'+(p.st?'#0b303b':'#fff')+'" stroke="#0b303b" stroke-width="1.4"><title>'+p.date+(p.st?' (start)':'')+': '+p.v.toFixed(2)+'</title></circle>').join('');
 $('rel-trend').innerHTML=g+'</svg><div class="legend small"><span>● Start</span><span>○ Relief</span><span>- - Season average</span></div>';
 const sd=Math.sqrt(vals.reduce((a,b)=>a+(b-mean)**2,0)/Math.max(1,vals.length-1));
 $('rel-trend-cap').textContent=pts.length+' games. Average '+mean.toFixed(2)+', game-to-game standard deviation '+sd.toFixed(2)+(m==='vaa'?'. Approach angle depends on where the pitch is thrown as well as the release, so a game with more pitches up in the zone reads flatter.':'.');
}

// ---------- results ----------
function fewNote(rows){const few=rows.filter(r=>r.n<10);return few.length?'<p class="small muted">Not listed because he threw them fewer than 10 times here: '+few.map(r=>r.n+' '+nm(r.t).toLowerCase()+(r.n>1?'s':'')).join(', ')+'. They are in the totals and the download.</p>':''}
function results(){
 const s=cur(),A=agg(filtered());
 $('res-over').textContent=filterText()||'Full season, both sides, all counts';
 const head=['Pitch','Pitches','Swings','Whiff %','League whiff %','Clean miss %','CSW %','Zone %','Chase %','Called str. %','Put-away %','In play','xwOBA con','Hard-hit %','RV/100'];
 $('res-table').innerHTML='<table><thead><tr>'+head.map((h,i)=>'<th'+(i?'':' class="l"')+'>'+h+'</th>').join('')+'</tr></thead><tbody>'+A.rows.filter(r=>r.n>=10).map(r=>{const l=s.league[r.t]||{};
  return '<tr><td class="l"><span class="sw" style="background:'+color(r.t)+'"></span>'+esc(nm(r.t))+'</td><td>'+r.n+'</td><td>'+r.sw+'</td><td>'+f1(r.whiff)+'</td><td>'+f1(l.whiff)+'</td><td>'+f1(r.clean)+'</td><td>'+f1(r.csw)+'</td><td>'+f1(r.zone)+'</td><td>'+f1(r.chase)+'</td><td>'+f1(r.cs)+'</td><td>'+f1(r.putaway)+'</td><td>'+r.bip+'</td><td>'+(r.xwoba==null?'—':r.xwoba.toFixed(3))+'</td><td>'+f1(r.hard)+'</td><td>'+sg(r.rv100,2)+'</td></tr>'}).join('')+'</tbody></table>'+fewNote(A.rows);
 // whiff dot plot
 const rows=A.rows.filter(r=>r.sw>=15),W=560,rh=34,T=26,H=T+rows.length*rh+30,L=130,R=20,X=lin(0,80,L,W-R);
 let g='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Whiff rate by pitch with 95% intervals and league rates">';
 for(const v of [0,20,40,60,80])g+='<path d="M'+X(v)+' '+(T-6)+'V'+(H-30)+'" stroke="#e3ebe8"/><text x="'+X(v)+'" y="'+(H-12)+'" class="charttext" text-anchor="middle">'+v+'%</text>';
 const cl=v=>Math.max(0,Math.min(80,v));
 rows.forEach((r,i)=>{const y=T+i*rh+rh/2,[lo0,hi0]=wilson(r.wh,r.sw),lo=cl(lo0),hi=cl(hi0),l=(s.league[r.t]||{}).whiff;
  g+='<text x="'+(L-10)+'" y="'+(y+4)+'" class="axislabel" text-anchor="end">'+esc(nm(r.t))+'</text><path d="M'+X(lo).toFixed(1)+' '+y+'H'+X(hi).toFixed(1)+'" stroke="'+color(r.t)+'" stroke-width="7" stroke-linecap="round" opacity=".35"/>'+
   (l!=null?'<path d="M'+X(l).toFixed(1)+' '+(y-10)+'V'+(y+10)+'" stroke="#0b303b" stroke-width="2"/>':'')+'<circle cx="'+X(r.whiff).toFixed(1)+'" cy="'+y+'" r="6" fill="'+color(r.t)+'" stroke="#0b303b" stroke-width="1.5"/><text x="'+(Math.max(X(hi),l!=null?X(cl(l)):0)+8).toFixed(1)+'" y="'+(y+4)+'" class="charttext">'+f1(r.whiff)+'% · '+r.sw+' sw</text>'});
 $('whiff-chart').innerHTML=rows.length?g+'</svg>':'<p class="muted">No pitch has 15 swings in this filter.</p>';
 countChart();
}
function countChart(){
 const s=cur(),groups=[['first','0-0'],['ahead','Ahead'],['even','Even'],['behind','Behind'],['two','Two strikes']];
 let html='';
 for(const side of ['L','R']){
  const W=520,rh=30,T=22,H=T+groups.length*rh+6,L=92,R=8,X=lin(0,100,L,W-R);
  let g='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Pitch mix by count against '+(side==='L'?'left':'right')+'-handed batters"><text x="0" y="14" class="axislabel">vs '+(side==='L'?'left':'right')+'-handed batters</text>';
  groups.forEach(([c,label],i)=>{const a=agg(filtered(side,c)),y=T+i*rh;let x0=0;
   g+='<text x="'+(L-8)+'" y="'+(y+17)+'" class="charttext" text-anchor="end">'+label+'</text>';
   a.rows.forEach(r=>{const w=r.usage;if(w<=0)return;const x=X(x0),xe=X(x0+w);
    g+='<rect x="'+(x+1).toFixed(1)+'" y="'+(y+4)+'" width="'+Math.max(0,xe-x-2).toFixed(1)+'" height="'+(rh-8)+'" rx="3" fill="'+color(r.t)+'" data-tip="'+esc(nm(r.t))+': '+f1(w)+'% ('+r.n+' of '+a.all.n+') · '+label+'"/>'+
     (xe-x>34?'<text x="'+((x+xe)/2).toFixed(1)+'" y="'+(y+19)+'" text-anchor="middle" style="font:700 11px sans-serif;fill:'+(['SL','SI','FC','ST'].includes(r.t)?'#0b0b0b':'#fff')+'">'+r.t+' '+Math.round(w)+'</text>':'');x0+=w});
   if(!a.all.n)g+='<text x="'+L+'" y="'+(y+18)+'" class="charttext">No pitches</text>'});
  html+=g+'</svg>';
 }
 $('count-chart').innerHTML=html;
 $('count-chart').querySelectorAll('[data-tip]').forEach(el=>{el.addEventListener('pointermove',ev=>showTip(el.dataset.tip,ev));el.addEventListener('pointerleave',hideTip)});
}

// ---------- rotation to relief ----------
function relief(){
 const T=D.transitions,fb=r=>primaryFB(r.mix);
 $('relief-cards').innerHTML='<div class="relief-grid">'+T.map(t=>{const a=t.seasons[t.before],b=t.seasons[t.after],fa=fb(a),fbb=fb(b),c=t.seasons[t.after+1];
  return '<div class="rcard"><h3>'+esc(t.name)+' <small>'+t.before+' → '+t.after+'</small></h3><div class="line">'+t.from_team+(t.to_team!==t.from_team?' → '+t.to_team:'')+' · '+t.gs_before+' of '+t.g_before+' games started, then '+t.gs_after+' of '+t.g_after+'</div><dl>'+
   '<dt>FIP</dt><dd>'+f1(t.fip_before,2)+' → '+f1(t.fip_after,2)+'</dd><dt>3.2 forecast</dt><dd>'+(t.forecast==null?'—':f1(t.forecast,2))+'</dd>'+
   '<dt>Pitches per game</dt><dd>'+f1(a.per_game)+' → '+f1(b.per_game)+'</dd><dt>'+(fa===fbb?nm(fa):nm(fa)+' → '+nm(fbb))+'</dt><dd>'+f1(a.velo[fa])+' → '+f1(b.velo[fbb])+'</dd>'+
   '<dt>Whiff rate</dt><dd>'+f1(a.whiff)+' → '+f1(b.whiff)+'</dd><dt>Pitches used 5%+</dt><dd>'+a.types_5pct+' → '+b.types_5pct+'</dd>'+
   '<dt>'+(t.after+1)+'</dt><dd>'+(c?c.starts+' GS / '+c.games+' G':t.after===2025?'no MLB pitches':'not in these files')+'</dd>'+'</dl><button class="plain" data-goto="'+t.key+'-'+t.after+'">Open '+t.after+' arsenal →</button></div>'}).join('')+'</div>';
 const dumb=(el,rows,unit,lowerBetter,fmt)=>{const W=560,rh=40,Tp=16,H=Tp+rows.length*rh+30,L=140,R=60,vals=rows.flatMap(r=>[r.a,r.b]),lo=Math.min(...vals),hi=Math.max(...vals),pad=(hi-lo)*0.12||1,X=lin(lo-pad,hi+pad,L,W-R);
  let g='<svg viewBox="0 0 '+W+' '+H+'" role="img">';for(const v of ticks(lo-pad,hi+pad,5))g+='<path d="M'+X(v).toFixed(1)+' '+(Tp-4)+'V'+(H-30)+'" stroke="#e3ebe8"/><text x="'+X(v).toFixed(1)+'" y="'+(H-12)+'" class="charttext" text-anchor="middle">'+v+'</text>';
  rows.forEach((r,i)=>{const y=Tp+i*rh+rh/2,good=lowerBetter?r.b<r.a:r.b>r.a;
   g+='<text x="'+(L-10)+'" y="'+(y-2)+'" class="axislabel" text-anchor="end">'+esc(r.name)+'</text><text x="'+(L-10)+'" y="'+(y+12)+'" class="charttext" text-anchor="end">'+esc(r.sub||'')+'</text><path d="M'+X(r.a).toFixed(1)+' '+y+'H'+X(r.b).toFixed(1)+'" stroke="#9fb2ad" stroke-width="3"/><circle cx="'+X(r.a).toFixed(1)+'" cy="'+y+'" r="6" fill="#fff" stroke="#51676c" stroke-width="2"/><circle cx="'+X(r.b).toFixed(1)+'" cy="'+y+'" r="6.5" fill="'+(good?'#086950':'#ab452d')+'"/><text x="'+(Math.max(X(r.a),X(r.b))+12).toFixed(1)+'" y="'+(y+4)+'" class="charttext">'+fmt(r.b-r.a)+unit+'</text>'});
  el.innerHTML=g+'</svg><div class="legend small"><span>○ Season before the move</span><span class="pos">● After, better</span><span class="neg">● After, worse</span></div>'};
 dumb($('relief-velo'),T.map(t=>{const a=t.seasons[t.before],b=t.seasons[t.after],fa=fb(a),fbb=fb(b);return {name:t.name,sub:fa===fbb?nm(fa):fa+' → '+fbb,a:a.velo[fa],b:b.velo[fbb]}}),' mph',false,v=>sg(v));
 dumb($('relief-fip'),T.map(t=>({name:t.name,sub:'3.2 study',a:t.fip_before,b:t.fip_after})),'',true,v=>sg(v,2));
 $('relief-mix').innerHTML='<table><thead><tr><th class="l">Pitcher</th><th class="l">Pitch</th><th>Usage before</th><th>Usage after</th><th>Change</th><th>Velo change</th><th>IVB change</th><th>HB change</th><th>Whiff before</th><th>Whiff after</th></tr></thead><tbody>'+T.map(t=>{const a=t.seasons[t.before],b=t.seasons[t.after],types=ORDER.filter(x=>a.mix[x]!=null||b.mix[x]!=null);
  return types.map((x,i)=>{const d=k=>a[k][x]!=null&&b[k][x]!=null?sg(b[k][x]-a[k][x]):'—';return '<tr><td class="l">'+(i?'':'<b>'+esc(t.name)+'</b> <small>'+t.before+'→'+t.after+'</small>')+'</td><td class="l"><span class="sw" style="background:'+color(x)+'"></span>'+esc(nm(x))+'</td><td>'+(a.mix[x]!=null?f1(a.mix[x])+'%':'—')+'</td><td>'+(b.mix[x]!=null?f1(b.mix[x])+'%':'—')+'</td><td>'+sg((b.mix[x]||0)-(a.mix[x]||0))+'</td><td>'+d('velo')+'</td><td>'+d('ivb')+'</td><td>'+d('hb')+'</td><td>'+(a.whiff_by[x]!=null?f1(a.whiff_by[x]):'—')+'</td><td>'+(b.whiff_by[x]!=null?f1(b.whiff_by[x]):'—')+'</td></tr>'}).join('')}).join('')+'</tbody></table><p class="small muted">A pitch is listed if he threw it at least 10 times in a season.</p>';
 const up=T.filter(t=>{const a=t.seasons[t.before],b=t.seasons[t.after];return b.velo[fb(b)]>a.velo[fb(a)]}).length,fewer=T.filter(t=>t.seasons[t.after].types_5pct<t.seasons[t.before].types_5pct).length,
  lower=T.filter(t=>t.fip_after<t.fip_before).length,ash=T.find(t=>t.key==='ashcraft'),back=T.filter(t=>t.seasons[t.after+1]&&t.seasons[t.after+1].starts>=10);
 const word=n=>['none','one','two','three','four','five','six','seven'][n]||String(n),N=T.length,of5=n=>n===N?'all '+word(N):word(n)+' of the '+word(N);
 let txt='<b>What the pitches add.</b> Primary fastball velocity rose for '+of5(up)+' pitchers, '+of5(fewer)+' leaned on fewer pitch types, and FIP fell for '+of5(lower)+' in the 3.2 study.';
 const swap=T.filter(t=>fb(t.seasons[t.before])!==fb(t.seasons[t.after]));
 swap.forEach(t=>{txt+=' For '+t.name.split(' ').slice(-1)[0]+' the main fastball itself changed, from a '+nm(fb(t.seasons[t.before])).toLowerCase()+' to a '+nm(fb(t.seasons[t.after])).toLowerCase()+', so that comparison spans two pitches.'});
 if(ash){const a=ash.seasons[ash.before],b=ash.seasons[ash.after];const dv=b.velo.FC-a.velo.FC,di=b.ivb.SL-a.ivb.SL;txt+=' Ashcraft\'s cutter '+(dv>=0?'gained ':'lost ')+f1(Math.abs(dv))+' mph and his slider '+(di<0?'lost ':'gained ')+f1(Math.abs(di))+' inches of induced vertical break, while his sinker and changeup dropped out of the mix.'}
 if(back.length)txt+=' '+back.map(t=>t.name.split(' ').slice(-1)[0]+' went back to starting in '+(t.after+1)+' ('+t.seasons[t.after+1].starts+' starts)').join('; ')+'.';
 txt+=' '+word(N).replace(/^./,c=>c.toUpperCase())+' pitchers cannot show what a move to relief causes. These changes line up with the move, and each one is worth checking on video with the pitching staff.';
 $('relief-take').innerHTML=txt;
}

// ---------- whiff model ----------
function model(){
 const s=cur(),M=s.model,types=Object.keys(M);
 $('mx-title').textContent='Expected and actual whiffs, '+who().name+' '+state.season;
 const ins=D.model.train_seasons.includes(state.season),cb=types.some(t=>D.groups[t]==='CB');
 $('mx-note').textContent=(ins?state.season+' was part of the training data, so these expected rates are in-sample. ':state.season<D.model.train_seasons[0]?state.season+' came before the training years, so these rates apply 2024–25 models to an earlier league. ':state.season+' was held out of training, so these are out-of-sample tests. ')+
  'The diamond uses only pitch shape and batter side. The square also knows where each pitch crossed the plate, so the gap between them is roughly what location added or cost. Bars are 95% intervals for the actual rate.'+(cb?' Curveball estimates did not hold up on pitchers the model had not seen, so read them loosely.':'');
 const W=560,rh=38,T=24,H=T+types.length*rh+34,L=130,R=24,X=lin(0,70,L,W-R);
 let g='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Expected and actual whiff rates by pitch">';
 for(const v of [0,10,20,30,40,50,60,70])g+='<path d="M'+X(v)+' '+(T-8)+'V'+(H-34)+'" stroke="#e3ebe8"/><text x="'+X(v)+'" y="'+(H-16)+'" class="charttext" text-anchor="middle">'+v+'%</text>';
 types.forEach((t,i)=>{const m=M[t],y=T+i*rh+rh/2;
  g+='<text x="'+(L-10)+'" y="'+(y-1)+'" class="axislabel" text-anchor="end">'+esc(nm(t))+'</text><text x="'+(L-10)+'" y="'+(y+12)+'" class="charttext" text-anchor="end">'+m.swings+' swings</text><path d="M'+X(m.ci[0]).toFixed(1)+' '+y+'H'+X(m.ci[1]).toFixed(1)+'" stroke="'+color(t)+'" stroke-width="7" stroke-linecap="round" opacity=".35"/>'+
   (m.expected_loc!=null?'<rect x="'+(X(m.expected_loc)-5.5).toFixed(1)+'" y="'+(y-5.5)+'" width="11" height="11" fill="#0b303b" opacity=".85"/>':'')+
   '<path d="M'+X(m.expected).toFixed(1)+' '+(y-8)+'l7 8l-7 8l-7-8z" fill="#fff" stroke="#0b303b" stroke-width="1.6"/><circle cx="'+X(m.actual).toFixed(1)+'" cy="'+y+'" r="6" fill="'+color(t)+'" stroke="#0b303b" stroke-width="1.5"/>'});
 $('mx-chart').innerHTML=types.length?g+'</svg><div class="legend small"><span>● Actual</span><span>◇ Expected from shape</span><span>■ Expected from shape and location</span></div>'+
  '<div class="clip"><table class="mini"><thead><tr><th class="l">Pitch</th><th>Swings</th><th>Actual</th><th>Shape</th><th>Shape + location</th><th class="l">Reading</th></tr></thead><tbody>'+types.map(t=>{const m=M[t],dS=m.actual-m.expected,dL=m.expected_loc==null?null:m.actual-m.expected_loc;
   const read=Math.abs(dS)<3?'Close to its shape':dL!=null&&Math.abs(dL)<Math.abs(dS)/2?(dS>0?'Above shape, location explains most':'Below shape, location explains most'):(dS>0?'Above shape and location':'Below shape and location');
   return '<tr><td class="l"><span class="sw" style="background:'+color(t)+'"></span>'+esc(nm(t))+'</td><td>'+m.swings+'</td><td>'+f1(m.actual)+'%</td><td>'+f1(m.expected)+'%</td><td>'+(m.expected_loc==null?'—':f1(m.expected_loc)+'%')+'</td><td class="l">'+read+(m.swings<60?' (small sample)':'')+'</td></tr>'}).join('')+'</tbody></table></div>'
  :'<p class="muted">No pitch has 15 swings with complete measurements.</p>';
 // sandbox
 const sbTypes=types.filter(t=>M[t].shape);
 if(!sbTypes.includes(state.sb))state.sb=sbTypes[0]||null;
 $('sb-type').innerHTML=sbTypes.map(t=>'<option value="'+t+'"'+(t===state.sb?' selected':'')+'>'+esc(nm(t))+'</option>').join('');
 if(!state.sb){$('sb-sliders').innerHTML='';$('sb-out').textContent='No pitch qualifies.';}else{
  const rng={velo:[-3,3,0.1,'mph'],ivb:[-5,5,0.1,'in'],hb:[-5,5,0.1,'in'],spin:[-400,400,10,'rpm']},lbl={velo:'Velocity',ivb:'Induced vertical break',hb:'Horizontal break (+ arm side)',spin:'Spin rate'};
  $('sb-sliders').innerHTML=Object.entries(rng).map(([k,[a,b,st,u]])=>'<label>'+lbl[k]+'<input type="range" id="sb-'+k+'" min="'+a+'" max="'+b+'" step="'+st+'" value="'+state.sbv[k]+'"><output id="sbo-'+k+'">'+sg(state.sbv[k],k==='spin'?0:1)+' '+u+'</output></label>').join('')+'<button class="plain" id="sb-reset" type="button">Reset changes</button>';
  sandbox()}
 card();
}
function sandbox(){
 const s=cur(),t=state.sb,m=s.model[t],g=D.groups[t],spec=D.model.groups[g],v=state.sbv;
 const base=Object.assign({},m.shape),adj=Object.assign({},m.shape);
 adj.velo+=v.velo;adj.ivb+=v.ivb;adj.hb+=v.hb;adj.spin_k+=v.spin/1000;
 if('dvelo' in adj){adj.dvelo+=v.velo;adj.divb+=v.ivb;adj.dhb+=v.hb}
 const p=x=>m.same_share*prob(g,Object.assign({},x,{same:1}))+(1-m.same_share)*prob(g,Object.assign({},x,{same:0}));
 const p0=100*p(base),p1=100*p(adj),out=spec.features.filter(f=>f!=='same'&&(adj[f]<spec.q01[f]||adj[f]>spec.q99[f]));
 for(const k of ['velo','ivb','hb','spin'])$('sbo-'+k).textContent=sg(v[k],k==='spin'?0:1)+' '+{velo:'mph',ivb:'in',hb:'in',spin:'rpm'}[k];
 $('sb-out').innerHTML='<div class="small muted">Expected whiffs per swing at his average '+esc(nm(t)).toLowerCase()+' shape</div><div class="big">'+f1(p0)+'% → '+f1(p1)+'%</div><div>'+(Math.abs(p1-p0)<0.05?'No change':sg(p1-p0)+' points, about '+sg((p1-p0),1)+' whiffs per 100 swings')+'</div>'+
  '<div class="small muted" style="margin-top:6px">Shape now: '+f1(adj.velo)+' mph, IVB '+f1(adj.ivb)+' in, HB '+sg(adj.hb)+' in, '+Math.round(adj.spin_k*1000)+' rpm. '+(g==='FB'?'':'His primary fastball is held constant.')+'</div>'+
  (out.length?'<div class="warn">⚠ Outside the middle 98% of league '+esc(D.model.eval[g].name.toLowerCase())+' on '+out.map(f=>({velo:'velocity',ivb:'IVB',hb:'HB',spin_k:'spin',dvelo:'velocity gap',divb:'IVB gap',dhb:'HB gap'})[f]).join(', ')+'. Treat this estimate as a guess.</div>':'');
}
function card(){
 const E=D.model.eval,gs=Object.keys(E),ci=(g,lo,hi,dec=4)=>g.toFixed(dec)+' <small>('+lo.toFixed(dec)+' to '+hi.toFixed(dec)+')</small> '+(lo>0?'<span class="badge">better</span>':hi<0?'<span class="badge n">worse</span>':'<span class="badge n">within noise</span>');
 let h='<p>The shape model estimates each swing\'s chance of a whiff from velocity, spin, induced vertical break, horizontal break and batter side. For pitches other than fastballs it adds the gap from the pitcher\'s main fastball as it stood before that game ('+esc(D.model.fastball_rule)+'), so nothing from later in the season leaks in. It was fit on '+D.model.train_seasons.join(' and ')+' swings and tested on '+D.model.test_season+' swings it never saw. It runs in this page, which is what the sandbox uses.</p>';
 h+='<h3>Test 1. Does it beat a pitch-type average?</h3><div class="clip"><table><thead><tr><th class="l">Pitch group</th><th>Fit on</th><th>Tested on</th><th>Log loss: type avg.</th><th>Model</th><th>Trees</th><th>AUC: avg. → model</th><th class="l">Gain per swing on 2026, 95% interval</th></tr></thead><tbody>'+
  gs.map(k=>{const e=E[k];return '<tr><td class="l">'+esc(e.name)+'</td><td>'+e.train_swings.toLocaleString('en-US')+'</td><td>'+e.test_swings.toLocaleString('en-US')+'</td><td>'+e.logloss_type_avg.toFixed(4)+'</td><td>'+e.logloss_model.toFixed(4)+'</td><td>'+e.logloss_gbm.toFixed(4)+'</td><td>'+e.auc_type_avg.toFixed(3)+' → '+e.auc_model.toFixed(3)+'</td><td class="l">'+ci(e.gain,e.gain_lo,e.gain_hi)+'</td></tr>'}).join('')+'</tbody></table></div>';
 h+='<h3>Test 2. Does it work on pitchers it has never seen?</h3><p class="small">Every 2026 pitcher also pitched in the training years, so test 1 alone could reward a model that memorized pitchers. Two stricter tests: pitchers who threw no pitch of that group in 2024–25, and a five-fold split where each fifth of pitchers is left out of fitting and then scored on 2026.</p><div class="clip"><table><thead><tr><th class="l">Pitch group</th><th>New pitchers</th><th class="l">Gain on new pitchers</th><th class="l">Gain with pitchers held out</th></tr></thead><tbody>'+
  gs.map(k=>{const e=E[k],n=e.new_pitchers,o=e.pitcher_holdout;return '<tr><td class="l">'+esc(e.name)+'</td><td>'+(n?n.pitchers+' <small>('+n.swings.toLocaleString('en-US')+' swings)</small>':'—')+'</td><td class="l">'+(n?ci(n.gain,n.gain_lo,n.gain_hi):'—')+'</td><td class="l">'+ci(o.gain,o.gain_lo,o.gain_hi)+'</td></tr>'}).join('')+'</tbody></table></div>';
 const weak=gs.filter(k=>E[k].pitcher_holdout.gain_lo<=0).map(k=>E[k].name.toLowerCase());
 h+='<p>'+(weak.length?'The model held up on unseen pitchers except for '+weak.join(' and ')+', where it did no better than the pitch-type average. Treat those estimates as rough.':'The model held up on unseen pitchers in every group.')+'</p>';
 h+='<h3>Test 3. Are the probabilities honest?</h3><p class="small">Calibration error is the average gap between predicted and actual whiff rates across ten groups of swings, in percentage points. A slope of 1 means the model is neither too bold nor too timid. Below 1 means it spreads its predictions too far.</p><div class="clip"><table><thead><tr><th class="l">Pitch group</th><th>Calibration error</th><th>Slope</th></tr></thead><tbody>'+
  gs.map(k=>{const e=E[k];return '<tr><td class="l">'+esc(e.name)+'</td><td>'+f1(100*e.ece,2)+'</td><td>'+e.cal_slope.toFixed(2)+'</td></tr>'}).join('')+'</tbody></table></div>';
 h+='<div class="multiples">'+gs.map(k=>{const c=D.model.calibration[k],W=220,H=200,X=lin(0,0.6,30,W-8),Y=lin(0,0.6,H-24,8);
  let g='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Calibration, '+esc(E[k].name)+'">';for(const v of [0,0.2,0.4,0.6])g+='<path d="M'+X(v)+' 8V'+(H-24)+'M30 '+Y(v)+'H'+(W-8)+'" stroke="#eef3f1"/><text x="'+X(v)+'" y="'+(H-8)+'" class="charttext" text-anchor="middle">'+(v*100)+'</text><text x="26" y="'+(Y(v)+4)+'" class="charttext" text-anchor="end">'+(v*100)+'</text>';
  g+='<path d="M'+X(0)+' '+Y(0)+'L'+X(0.6)+' '+Y(0.6)+'" stroke="#9fb2ad" stroke-dasharray="4 4"/>'+c.map(([p,a])=>'<circle cx="'+X(p).toFixed(1)+'" cy="'+Y(a).toFixed(1)+'" r="3.5" fill="#086950"/>').join('');
  return '<figure><figcaption>'+esc(E[k].name)+'<span>2026</span></figcaption>'+g+'</svg></figure>'}).join('')+'</div><p class="small muted">Each dot is a tenth of 2026 swings, sorted by predicted chance. Points on the dashed line mean predicted and actual whiff rates agree. Axes are in percent.</p>';
 h+='<h3>Test 4. How much does location add?</h3><p class="small">A second model adds where the pitch crossed the plate, measured from the batter\'s side and scaled to his strike zone. It uses boosted trees, so it does not run in the page. Its estimates for these pitchers were computed ahead of time and appear as squares above.</p><div class="clip"><table><thead><tr><th class="l">Pitch group</th><th>AUC: shape → shape + location</th><th>Log loss: shape → shape + location</th><th class="l">Gain per swing over shape</th><th>Calibration error</th></tr></thead><tbody>'+
  gs.map(k=>{const e=E[k],l=e.location;return '<tr><td class="l">'+esc(e.name)+'</td><td>'+e.auc_model.toFixed(3)+' → '+l.auc_location.toFixed(3)+'</td><td>'+l.logloss_shape.toFixed(4)+' → '+l.logloss_location.toFixed(4)+'</td><td class="l">'+ci(l.gain_over_shape,l.gain_lo,l.gain_hi)+'</td><td>'+f1(100*l.ece,2)+'</td></tr>'}).join('')+'</tbody></table></div>';
 h+='<p>Location matters far more than shape for a single swing. A pitch in the dirt that gets a swing is usually a miss whatever its shape. The location model is less well calibrated on 2026, which fits with Statcast moving plate location to the middle of the plate and adopting ABS strike zones that season.</p>';
 const PL=D.model.pitcher_level,YY=D.model.year_to_year;
 h+='<h3>Test 5. Does it get each pitcher\'s pitch right?</h3><p class="small">For every 2026 pitch type with at least '+PL.min_swings+' swings ('+PL.pitch_types.toLocaleString('en-US')+' in all), the average miss between the estimate and the actual whiff rate, weighted by swings, and the correlation.</p><div class="clip"><table><thead><tr><th class="l">Estimate</th><th>Average miss (points)</th><th>Correlation</th></tr></thead><tbody>'+
  [['Pitch-type average','avg'],['Shape model','shape'],['Shape and location','loc']].map(([l,k])=>'<tr><td class="l">'+l+'</td><td>'+f1(PL['mae_'+k],2)+'</td><td>'+PL['r_'+k].toFixed(2)+'</td></tr>').join('')+'</tbody></table></div>';
 h+='<h3>Test 6. Does it predict next season?</h3><p class="small">Models fit on '+YY.fit+' only, applied to '+YY.scored+' pitches, then compared with each pitch type\'s '+YY.compared+' whiff rate ('+YY.pitch_types.toLocaleString('en-US')+' pitch types with '+YY.min_swings+'+ swings in both years).</p><div class="clip"><table><thead><tr><th class="l">'+YY.scored+' figure used</th><th>Average miss on '+YY.compared+' (points)</th><th>Correlation</th></tr></thead><tbody>'+
  [['Pitch-type average','avg'],['Actual '+YY.scored+' whiff rate','actual'],['Shape model','shape'],['Shape and location','loc']].map(([l,k])=>'<tr><td class="l">'+l+'</td><td>'+f1(YY['mae_'+k],2)+'</td><td>'+(YY['r_'+k]==null?'—':YY['r_'+k].toFixed(2))+'</td></tr>').join('')+'</tbody></table></div>';
 h+='<p>'+(YY.mae_actual<YY.mae_shape?'Last season\'s actual whiff rate predicted the next season better than the shape estimate did ('+f1(YY.mae_actual,2)+' against '+f1(YY.mae_shape,2)+' points). ':'The shape estimate predicted the next season better than last season\'s actual rate. ')+
  (Math.abs(YY.mae_loc-YY.mae_actual)<0.1?'The shape-and-location estimate and last season\'s rate finished within '+Math.abs(YY.mae_loc-YY.mae_actual).toFixed(2)+' points of each other, too close to call without more testing. ':'')+'The shape model is most useful for a pitch with few swings, a new pitch, or a change in shape, where there is no track record to lean on. For an established pitch, its own results say more.</p>';
 $('model-card').innerHTML=h;
}

// ---------- method ----------
function method(){
 const C=D.checks,S=D.snapshot,V=C.savant,M=V.manifest,ints=C.integrity,sg2=C.study_games;
 const npass=ints.filter(r=>r.passed).length,gpass=sg2.filter(r=>r.passed).length;
 $('method-lede').textContent=C.n_passed+' of '+C.n_reference+' published figures from Baseball Savant, MLB.com and Metsmerized match the pitch data. All '+V.matched.toLocaleString('en-US')+' pitches the two pitch sources share agree on speed, spin, movement and location. Games and starts match the Lahman totals in '+gpass+' of '+sg2.length+' study seasons. Every number in the lab is computed from the pitches on this page.';
 const sha=x=>'<span style="font:11px var(--mono);word-break:break-all">'+x+'</span>';
 $('m-source').innerHTML='<p><b>The eight pitchers.</b> Exports from <a href="https://baseballsavant.mlb.com/statcast_search" target="_blank" rel="noopener">Baseball Savant\'s Statcast Search ↗</a>, regular season, downloaded '+Object.values(M)[0].downloaded+'. They carry release point, extension, arm angle, spin axis and the pitch trajectory, which the release views use.</p><div class="clip"><table><thead><tr><th class="l">Export</th><th>Rows</th><th class="l">SHA-256 of the download</th></tr></thead><tbody>'+
  Object.values(M).map(f=>'<tr><td class="l">'+esc(f.original_name)+'<br><small>'+esc(f.query)+'</small></td><td>'+f.rows.toLocaleString('en-US')+'</td><td class="l">'+sha(f.original_sha256)+'</td></tr>').join('')+'</tbody></table></div>'+
  '<p><b>League baselines.</b> A public copy of Savant\'s pitch-level export for 2024, 2025 and 2026, committed to <a href="'+S.repo+'" target="_blank" rel="noopener">aidaneichman/the-tell ↗</a> (MIT License). The build checks every file against its published SHA-256. It has no release fields, so league comparisons cover shape, results and location only.</p><div class="clip"><table><thead><tr><th class="l">File</th><th class="l">SHA-256</th></tr></thead><tbody>'+S.files.map(f=>'<tr><td class="l">'+f.file+'</td><td class="l">'+sha(f.sha256)+'</td></tr>').join('')+'</tbody></table></div><p class="small muted">Commit '+S.commit+'. League pitches: '+Object.entries(D.league_pitches).map(([y,n])=>y+' '+n.toLocaleString('en-US')).join(', ')+'.</p>';
 const F=V.fields,ex=k=>F[k].examples.map(e=>e.date+' '+esc(e.pitcher.split(',')[0])+' ('+e.savant+' in Savant, '+e.pinned+' in the copy)').join('; ');
 $('m-savant').innerHTML='<p>Both sources cover the seven 2024–2026 pitchers, so the build lines them up pitch by pitch on game, plate appearance and pitch number.</p><div class="clip"><table><thead><tr><th class="l">Check</th><th class="l">Result</th></tr></thead><tbody>'+
  [['Pitches in both',V.matched.toLocaleString('en-US')+' of '+V.pinned_rows.toLocaleString('en-US')+' in the copy'],
   ['Only in Savant\'s export',V.only_savant+' rows, all '+Object.entries(V.only_savant_by_description).map(([k,n])=>n+' '+k.replace(/_/g,' ')).join(' and ')+'. No pitch was thrown, but an intentional walk among them still counts as a plate appearance.'],
   ['Speed, spin, movement, location, exit velocity',['release_speed','release_spin_rate','pfx_x','pfx_z','plate_x','plate_z','launch_speed'].every(k=>F[k].differ===0)?'Identical on every shared pitch':'Some differ'],
   ['Pitch type',F.pitch_type.differ+' differ: '+ex('pitch_type')],['Zone',F.zone.differ+' differ: '+ex('zone')],
   ['Run value',F.delta_run_exp.differ.toLocaleString('en-US')+' pitches differ, by '+F.delta_run_exp.mean_abs_diff.toFixed(3)+' runs on average, which suggests Savant recalculated run values after the copy was taken. The lab uses the export.'],
   ['Starts',V.starts_differ?V.starts_differ+' games disagree':'The rule gives the same starter as the full-league copy in every game']].map(([a,b])=>'<tr><td class="l">'+a+'</td><td class="l">'+b+'</td></tr>').join('')+'</tbody></table></div>'+
  '<h3 style="margin-top:14px">Games and starts against the 3.2 study</h3><div class="clip"><table><thead><tr><th class="l">Pitcher</th><th>Season</th><th>Games (Lahman)</th><th>Games (Savant)</th><th>Starts (Lahman)</th><th>Starts (Savant)</th><th class="l">Result</th></tr></thead><tbody>'+
  sg2.map(r=>'<tr><td class="l">'+esc(r.pitcher)+'</td><td>'+r.season+'</td><td>'+r.games_lahman+'</td><td>'+(r.games_savant??'—')+'</td><td>'+r.starts_lahman+'</td><td>'+(r.starts_savant??'—')+'</td><td class="l">'+(r.passed?'<span class="pass">✓ Match</span>':'<span class="fail">✗ Differs</span>')+'</td></tr>').join('')+'</tbody></table></div>';
 const defs=[['Velocity','Release speed in mph, the peak speed out of the hand.'],['Induced vertical break (IVB)','Statcast\'s spin-induced vertical movement, pfx_z × 12, in inches. Positive numbers mean the pitch dropped less than a spinless pitch would.'],['Horizontal break (HB)','pfx_x × 12 in inches, flipped so positive always means toward the pitcher\'s arm side. Savant records pfx_x from the catcher\'s view.'],['Whiff rate','Swinging strikes, including foul tips, per swing. This matches MLB\'s figure for Scott in 2026, 27.0%. Clean miss rate leaves foul tips out.'],['CSW','Called strikes plus whiffs, per pitch.'],['Zone and chase','Zone is Statcast zones 1 to 9. Chase is swings at zones 11 to 14 per pitch in those zones.'],['Put-away','Strikeouts per two-strike pitch.'],['xwOBA on contact','Statcast\'s expected wOBA from exit velocity and launch angle, averaged over balls in play.'],['Run value per 100','Minus the change in run expectancy on each pitch, so positive numbers are good for the pitcher, per 100 pitches.'],
  ['Release height and side','Savant\'s release_pos_z and release_pos_x in feet. Side is flipped so positive is toward the pitcher\'s arm side.'],['Extension','How far in front of the rubber he lets go, in feet (release_extension).'],['Arm angle','Savant\'s arm_angle in degrees: 0 is sidearm, 90 straight over the top.'],['Approach angle','The angle the pitch enters the zone at the front of the plate, worked out from Statcast\'s trajectory (vy0, vz0, ay, az at 50 feet). 0° is flat.'],['Total drop','api_break_z_with_gravity in inches: how far the pitch fell, gravity included.'],['Spin axis and movement axis','spin_axis is the direction of spin, where 180° is pure backspin. The movement axis is the same scale worked out from pfx_x and pfx_z. Both are shown as clock time from behind the pitcher. A large gap between them is possible evidence of seam-shifted wake, but measurement error in either axis can also produce one.'],
  ['Main fastball','The more-used four-seamer or sinker, or the cutter if he throws neither. The whiff model uses it as it stood before each game.'],['Starts','His first pitch of the game opened a first-inning plate appearance with nobody out and the bases empty, and in the top of the first it was the game\'s first plate appearance.']];
 $('m-defs').innerHTML='<dl class="defs">'+defs.map(([a,b])=>'<dt>'+a+'</dt><dd>'+b+'</dd>').join('')+'</dl>';
 $('ref-title').textContent=C.n_passed+' of '+C.n_reference+' published figures match';
 $('m-ref').innerHTML='<table><thead><tr><th class="l">Source</th><th>Season</th><th class="l">Figure</th><th>Published</th><th>From the pitches</th><th>Allowed</th><th class="l">Result</th></tr></thead><tbody>'+C.reference.map(r=>'<tr><td class="l"><a href="'+esc(r.url)+'" target="_blank" rel="noopener">'+esc(r.title.replace(/,? (MLB\.com|Metsmerized Online).*$/,'').replace('Baseball Savant, ',''))+' ↗</a></td><td>'+r.season+'</td><td class="l">'+esc(r.item)+'</td><td>'+r.published+'</td><td>'+r.computed+'</td><td>'+(r.tolerance!=null?'±'+r.tolerance:'rounding')+'</td><td class="l">'+(r.passed?'<span class="pass">✓ Match</span>':'<span class="fail">✗ Differs</span>')+'</td></tr>').join('')+'</tbody></table>'+
  '<p class="small muted">'+D.notes.map(n=>esc(n.text)).join(' ')+'</p>';
 $('m-int').innerHTML='<table><thead><tr><th class="l">Pitcher</th><th>Season</th><th>Rows</th><th>Duplicates</th><th>Missing a measure</th><th>Missing release</th><th>Out of range</th><th>No pitch thrown</th><th>Unclassified</th><th class="l">Result</th></tr></thead><tbody>'+ints.map(r=>'<tr><td class="l">'+esc(r.pitcher)+'</td><td>'+r.season+'</td><td>'+r.pitches+'</td><td>'+r.duplicates+'</td><td>'+r.missing+'</td><td>'+r.release_missing+'</td><td>'+(r.out_of_range+r.release_out_of_range)+'</td><td>'+r.automatic+'</td><td>'+r.unclassified+'</td><td class="l">'+(r.passed?'<span class="pass">✓ Pass</span>':'<span class="fail">✗ Check</span>')+'</td></tr>').join('')+'</tbody></table><p class="small muted">Duplicates are repeated game, plate appearance and pitch numbers. Out of range means a speed outside 60 to 106 mph, spin over 3,800 rpm, more than 3 feet of movement, a release height outside 3 to 8 feet, extension outside 4 to 8.5 feet or a release side more than 4.5 feet from center. No pitch thrown counts automatic balls and strikes, such as intentional walks and pitch-timer calls. Unclassified pitches have no Statcast pitch type. Pitches missing a measure drop out of those charts only.</p>';
 $('m-change').innerHTML='<ul class="source"><li><b>Plate location and strike zones.</b> Through 2025 Statcast measured location at the front of the plate. From 2026 it measures at the middle of the plate and uses each batter\'s ABS strike zone (<a href="https://baseballsavant.mlb.com/csv-docs" target="_blank" rel="noopener">Savant CSV documentation ↗</a>). Zone and chase rates shift slightly for that reason alone, and the location model is less well calibrated on 2026.</li><li><b>Before 2024.</b> Eli Morgan\'s 2021 and 2022 seasons come before the league files, so they have no percentiles, league outlines or league rates. The whiff models fit on 2024–25 still score them.</li><li><b>Pitch names.</b> These are Statcast\'s classifications, which can differ from the pitcher\'s own name for a pitch. Statcast calls Scott\'s offspeed pitch a split-finger.</li><li><b>Release fields</b> come only from Savant\'s exports, so they have no league comparison here.</li><li><b>Horizontal break</b> is pfx_x. Savant\'s pages describe vertical movement with gravity included, which is the total drop column, not IVB.</li></ul>';
 // profile audit
 const A=D.platform,flds={usage:'Usage %',usage_vs_l:'Usage vs LHB %',usage_vs_r:'Usage vs RHB %',velo:'Velocity',ivb:'IVB',hb:'HB',rv100:'RV/100',whiff:'Whiff %',whiffPct:'Season whiff %',chasePct:'Season chase %',gbPct:'Ground-ball %',ffVelo:'Four-seam velocity',extension:'Extension (ft)'};
 const rows=Object.entries(A.players).flatMap(([k,p])=>p.rows.map(r=>Object.assign({who:k},r))),changed=rows.filter(r=>r.corrected!=null),tot=Object.values(A.players);
 const nCheck=tot.reduce((a,p)=>a+p.checked,0),nOut=tot.reduce((a,p)=>a+p.outside,0),nFix=tot.reduce((a,p)=>a+p.corrected,0),nOpen=tot.reduce((a,p)=>a+p.open,0);
 $('plat-title').textContent='3.3.1 corrected '+nFix+' of '+nCheck+' stored values. '+(nOpen?nOpen+' still differ.':'None still differ.');
 $('plat-note').innerHTML='The platform\'s player profiles stored a hand-entered 2026 pitching profile for Scott and Slaten. Each value was compared with the same measure from his 2026 pitches in Savant\'s export. '+nOut+' were outside the tolerance and were replaced with the pitch-data value. Scott\'s usage column was rebased so it still sums to 100%, which moved four values that were inside tolerance. The old values stay here and in the platform\'s reports. Not checked: '+esc(A.fields_not_checked.join('; '))+'.';
 const showAll=state.platAll,nm2=r=>r.pitch?esc(r.pitch):'<i>Season</i>';
 $('m-plat').innerHTML='<p><button class="plain" id="plat-toggle" type="button">'+(showAll?'Show only the '+changed.length+' changes':'Show all '+rows.length+' values')+'</button></p><table><thead><tr><th class="l">Pitcher</th><th class="l">Pitch</th><th class="l">Field</th><th>Stored in 3.2</th><th>Pitch data</th><th>Now</th><th>Tolerance</th><th class="l">Basis</th></tr></thead><tbody>'+
  rows.filter(r=>showAll||r.corrected!=null).map(r=>'<tr class="'+(r.within?'':'flag')+'"><td class="l">'+(r.who==='scott'?'Scott':'Slaten')+'</td><td class="l">'+nm2(r)+'</td><td class="l">'+(flds[r.field]||r.field)+'</td><td>'+f1(r.previous,r.field==='rv100'?2:1)+'</td><td>'+f1(r.observed,2)+'</td><td><b>'+f1(r.current,r.field==='rv100'?2:1)+'</b></td><td>±'+r.tolerance+'</td><td class="l"><small>'+esc(r.basis)+'. '+esc(r.sample)+(r.small_sample?', a small sample':'')+'.</small></td></tr>').join('')+'</tbody></table>';
 $('m-limits').innerHTML='<ul class="source"><li>Eight pitchers is a teaching sample, not a study of what makes pitches work. The league comparisons use every pitcher.</li><li>The shape model leaves out location on purpose, and the location model leaves out count, sequencing and deception. Neither can say what a change would do for one pitcher.</li><li>Season samples are small for some pitches. Rates show their swing counts, and the whiff chart shows 95% intervals.</li><li>Release figures have no league comparison here because the league copy lacks them.</li><li>Statcast revises data from time to time. The league copy was pulled on Sept. 30, 2026, and the eight pitchers\' exports on Dec. 30, 2026.</li></ul><h3 style="margin-top:14px">Sources</h3><ul class="source">'+
  Object.values(D.sources).map(s=>'<li><a href="'+esc(s.url)+'" target="_blank" rel="noopener">'+esc(s.title)+' ↗</a> · read '+s.retrieved+'</li>').join('')+
  '<li><a href="https://baseballsavant.mlb.com/statcast_search" target="_blank" rel="noopener">Baseball Savant, Statcast Search ↗</a> · exports downloaded '+Object.values(M)[0].downloaded+'</li><li><a href="https://baseballsavant.mlb.com/csv-docs" target="_blank" rel="noopener">Baseball Savant, Statcast Search CSV Documentation ↗</a></li><li><a href="https://www.mlb.com/glossary/statcast/induced-vertical-break" target="_blank" rel="noopener">MLB.com Glossary, Induced Vertical Break ↗</a></li><li><a href="https://www.mlb.com/glossary/statcast/pitch-movement" target="_blank" rel="noopener">MLB.com Glossary, Pitch Movement ↗</a></li><li><a href="'+S.repo+'" target="_blank" rel="noopener">Aidan Eichman, the-tell, public Statcast copy (MIT License) ↗</a></li></ul>';
}

// ---------- report ----------
function report(){
 const s=cur(),p=who(),A=agg(filtered()),prev=prevSeason(),obs=[],qs=[];
 const best=A.rows.filter(r=>r.sw>=30).sort((a,b)=>b.whiff-a.whiff)[0];
 if(best){const l=(s.league[best.t]||{}).whiff;obs.push(nm(best.t)+' drew the most whiffs: '+f1(best.whiff)+'% on '+best.sw+' swings'+(l!=null?', against '+f1(l)+'% for '+HANDP[s.hand]+' '+nm(best.t).toLowerCase()+'s':'')+'.')}
 const gaps=Object.entries(s.model).map(([t,m])=>({t,m,d:m.actual-m.expected,sig:m.expected<m.ci[0]||m.expected>m.ci[1]})).filter(x=>x.sig).sort((a,b)=>Math.abs(b.d)-Math.abs(a.d));
 if(gaps[0]){const g=gaps[0];obs.push(nm(g.t)+' missed bats '+(g.d>0?'more':'less')+' often than its shape predicts: '+f1(g.m.actual)+'% actual against '+f1(g.m.expected)+'% expected (95% interval '+f1(g.m.ci[0])+' to '+f1(g.m.ci[1])+').');
  if(g.m.expected_loc!=null)obs.push('With location added, the expected rate for the '+nm(g.t).toLowerCase()+' is '+f1(g.m.expected_loc)+'%, so '+(Math.abs(g.m.actual-g.m.expected_loc)<Math.abs(g.d)/2?'where he throws it explains most of that gap.':'location explains only part of that gap.'));
  qs.push(g.d<0?'Where is the '+nm(g.t).toLowerCase()+' being located when hitters make contact, and does it come out of the hand differently from the pitches it pairs with?':'What helps the '+nm(g.t).toLowerCase()+' play above its shape: location, sequencing or something hitters see out of the hand?')}
 const ext=[];for(const t of s.shown){const P=s.pct[t];if(!P)continue;for(const m of ['velo','ivb','hb','spin']){const v=P[m];if(v!=null&&(v>=90||v<=10))ext.push({t,m,v})}}
 if(ext.length){const e=ext.sort((a,b)=>Math.abs(b.v-50)-Math.abs(a.v-50))[0],lab={velo:'velocity',ivb:'induced vertical break',hb:'horizontal break toward his arm side',spin:'spin rate'}[e.m];
  obs.push(nm(e.t)+' '+lab+' ranks in the '+ord(e.v)+' percentile of '+HANDP[s.hand]+' '+nm(e.t).toLowerCase()+'s in '+state.season+'.')}
 if(prev){const a=Object.fromEntries(D.seasons[state.pitcher+'-'+prev].arsenal.map(r=>[r.pitch_type,r])),b=Object.fromEntries(s.arsenal.map(r=>[r.pitch_type,r]));
  const ch=ORDER.filter(t=>a[t]||b[t]).map(t=>({t,d:(b[t]?b[t].usage:0)-(a[t]?a[t].usage:0)})).sort((x,y)=>Math.abs(y.d)-Math.abs(x.d))[0];
  if(ch&&Math.abs(ch.d)>=3)obs.push('Biggest mix change since '+prev+': '+nm(ch.t)+' '+sg(ch.d)+' points of usage ('+(a[ch.t]?f1(a[ch.t].usage):'0.0')+'% to '+(b[ch.t]?f1(b[ch.t].usage):'0.0')+'%).');
  const fb=s.totals.fb;if(fb&&a[fb]&&b[fb])obs.push(nm(fb)+' velocity '+(b[fb].velo>=a[fb].velo?'rose':'fell')+' '+f1(Math.abs(b[fb].velo-a[fb].velo))+' mph from '+prev+' ('+f1(a[fb].velo)+' to '+f1(b[fb].velo)+').')}
 const Rl=s.release;if(Rl&&Rl.all.ext!=null){const far=Object.entries(Rl.types).filter(([t,r])=>r.sep_fb!=null&&r.n>=25).sort((a,b)=>b[1].sep_fb-a[1].sep_fb)[0];
  obs.push('Release: '+Rl.all.ext.toFixed(2)+' ft of extension, '+Rl.all.height.toFixed(2)+' ft high, arm angle '+f1(Rl.all.arm)+'°.'+(far?' The '+nm(far[0]).toLowerCase()+' leaves his hand '+f1(far[1].sep_fb)+' inches from his '+nm(Rl.fb).toLowerCase()+'.':''));
  if(far&&far[1].sep_fb>=3)qs.push('Can the '+nm(far[0]).toLowerCase()+' come from the same release window as the '+nm(Rl.fb).toLowerCase()+', and does he feel the difference?')}
 const L=agg(filtered('L')),R=agg(filtered('R')),pl=s.shown.map(t=>({t,d:(L.by[t]?L.by[t].usage:0)-(R.by[t]?R.by[t].usage:0)})).sort((x,y)=>Math.abs(y.d)-Math.abs(x.d))[0];
 if(pl&&Math.abs(pl.d)>=10){obs.push('Platoon split: '+nm(pl.t).toLowerCase()+' '+f1(L.by[pl.t]?L.by[pl.t].usage:0)+'% of pitches to lefties and '+f1(R.by[pl.t]?R.by[pl.t].usage:0)+'% to righties.');qs.push('Is the '+nm(pl.t).toLowerCase()+' usage split by batter side a plan or a habit, and what does the pitcher feel works?')}
 qs.push('Which one change in shape or usage would the pitcher and pitching coach most like to test next bullpen session?');
 const tab='<table><thead><tr><th class="l">Pitch</th><th>%</th><th>Velo</th><th>IVB</th><th>HB</th><th>Whiff %</th><th>CSW %</th><th>xwOBA con</th><th>RV/100</th></tr></thead><tbody>'+A.rows.filter(r=>r.n>=10).map(r=>'<tr><td class="l">'+esc(nm(r.t))+'</td><td>'+f1(r.usage)+'</td><td>'+f1(r.velo)+'</td><td>'+f1(r.ivb)+'</td><td>'+sg(r.hb)+'</td><td>'+f1(r.whiff)+'</td><td>'+f1(r.csw)+'</td><td>'+(r.xwoba==null?'—':r.xwoba.toFixed(3))+'</td><td>'+sg(r.rv100,2)+'</td></tr>').join('')+'</tbody></table>';
 const keepTab=state.tab;movement();const chart=$('mov-chart').innerHTML;
 $('report').innerHTML='<h1>'+esc(p.name)+' · '+state.season+' arsenal report</h1><div class="sub">'+(p.teams[state.season]||'')+' · '+s.totals.games+' games, '+s.totals.starts+' starts · '+A.all.n+' pitches'+(filterText()?' · '+filterText():'')+' · K '+(A.all.pa?pc(A.all.k,A.all.pa):'—')+'% · BB '+(A.all.pa?pc(A.all.bb,A.all.pa):'—')+'% · Whiff '+f1(A.all.whiff)+'% · CSW '+f1(A.all.csw)+'%</div>'+
  '<div class="cols"><div><h2>Arsenal</h2>'+tab+'<h2>What the pitches show</h2><ul>'+obs.map(o=>'<li>'+esc(o)+'</li>').join('')+'</ul><h2>Questions for the video session</h2><ul>'+qs.map(o=>'<li>'+esc(o)+'</li>').join('')+'</ul></div><div><h2>Movement</h2>'+chart+'</div></div>'+
  '<div class="foot">Henrik Israelian · Player Development 3.3.1 · Statcast pitch data from Baseball Savant\'s Statcast Search exports, downloaded '+Object.values(D.checks.savant.manifest)[0].downloaded+'. League baselines from a checksummed public copy (github.com/aidaneichman/the-tell, commit '+D.snapshot.commit.slice(0,7)+'). HB is positive toward the arm side. Expected whiffs come from the models described in the lab. Printed '+new Date().toISOString().slice(0,10)+'.</div>';
 if(keepTab!=='movement')render();
 return obs;
}

// ---------- export ----------
function exportCsv(){
 const s=cur(),list=filtered(),head=['pitcher','season','game_date','inning','balls','strikes','batter_side','pitch_type','pitch_name','velocity_mph','spin_rpm','ivb_in','hb_arm_side_in','plate_x_ft','plate_z_ft','zone','result','event','exit_velocity_mph','xwoba','run_value_pitcher','shape_whiff_probability','location_whiff_probability','release_side_ft','release_height_ft','extension_ft','arm_angle_deg','approach_angle_deg','spin_axis_deg'];
 const rows=list.map(p=>[who().name,state.season,s.dates[p.d],p.inn,p.b,p.s,p.side,p.t,nm(p.t),p.v,p.spin,p.ivb,p.hb,p.px,p.pz,p.z,RESULT[p.code],p.ev?EVN[p.ev]:'',p.ls,p.xw,p.rv,p.pw,p.pl,p.rx,p.rz,p.ext,p.arm,p.vaa,p.sax]);
 const csv=[head,...rows].map(r=>r.map(v=>'"'+String(v==null?'':v).replaceAll('"','""')+'"').join(',')).join('\r\n');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));a.download=state.pitcher+'-'+state.season+'-pitches.csv';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
 return rows.length;
}

// ---------- wiring ----------
const VIEWS={arsenal,movement,locations,trends,release,results,relief,model,method};
let wasNarrow=innerWidth<600;addEventListener('resize',()=>{const n=innerWidth<600;if(n!==wasNarrow){wasNarrow=n;if(state.tab==='trends')trends();if(state.tab==='release')releaseTrend()}});
function render(){kpis();document.querySelectorAll('[data-view]').forEach(sec=>sec.hidden=sec.dataset.view!==state.tab);document.querySelectorAll('[data-tab]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.tab===state.tab)));VIEWS[state.tab]();hideTip();
 try{history.replaceState(null,'','#'+key()+'/'+state.tab)}catch(e){}}
function setPitcher(k,season){state.pitcher=k;if(season)state.season=season;$('pitcher').value=k;fillSeasons();state.hidden.clear();state.pairA=state.pairB=state.sb=null;state.sbv={velo:0,ivb:0,hb:0,spin:0};render()}
document.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;const d=b.dataset;
 if(d.tab){state.tab=d.tab;render();return}
 if(d.chip){state.hidden.has(d.chip)?state.hidden.delete(d.chip):state.hidden.add(d.chip);movement();return}
 if(d.color){state.colorBy=d.color;movement();return}
 if(d.loc){state.loc=d.loc;locations();return}
 if(d.relcmp){state.relcmp=d.relcmp;release();return}
 if(d.goto){const [k,y]=d.goto.split('-');state.tab='arsenal';setPitcher(k,Number(y));scrollTo({top:0});return}
 switch(b.id){case 'reset':state.side='A';state.count='all';$('side').value='A';$('count').value='all';state.hidden.clear();render();break;
  case 'export':exportCsv();break;case 'print':report();window.print();break;
  case 'plat-toggle':state.platAll=!state.platAll;method();break;case 'sb-reset':state.sbv={velo:0,ivb:0,hb:0,spin:0};model();break}
});
$('pitcher').addEventListener('change',()=>setPitcher($('pitcher').value));
$('season').addEventListener('change',()=>{state.season=Number($('season').value);state.hidden.clear();state.pairA=state.pairB=state.sb=null;render()});
$('side').addEventListener('change',()=>{state.side=$('side').value;render()});
$('count').addEventListener('change',()=>{state.count=$('count').value;render()});
$('trend-metric').addEventListener('change',()=>{state.metric=$('trend-metric').value;trends()});
$('rel-metric').addEventListener('change',()=>{state.relMetric=$('rel-metric').value;releaseTrend()});
$('pairA').addEventListener('change',()=>{state.pairA=$('pairA').value;pairs()});
$('pairB').addEventListener('change',()=>{state.pairB=$('pairB').value;pairs()});
$('sb-type').addEventListener('change',()=>{state.sb=$('sb-type').value;state.sbv={velo:0,ivb:0,hb:0,spin:0};model()});
$('sb-sliders').addEventListener('input',ev=>{const m=/^sb-(\w+)$/.exec(ev.target.id);if(m){state.sbv[m[1]]=Number(ev.target.value);sandbox()}});
fillPitchers();
function fromHash(){const m=/^#(\w+)-(\d{4})(?:\/(\w+))?$/.exec(location.hash||'');if(!m||!pitcherBy[m[1]]||!D.seasons[m[1]+'-'+m[2]])return false;state.pitcher=m[1];state.season=Number(m[2]);if(m[3]&&VIEWS[m[3]])state.tab=m[3];return true}
(function boot(){fromHash();$('pitcher').value=state.pitcher;fillSeasons();render();
 addEventListener('hashchange',()=>{const k=state.pitcher+'-'+state.season+'/'+state.tab;if(location.hash==='#'+k)return;if(fromHash()){$('pitcher').value=state.pitcher;fillSeasons();render()}})})();
