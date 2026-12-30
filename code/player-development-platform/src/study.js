'use strict';
const D=JSON.parse(document.getElementById('study').textContent), $=id=>document.getElementById(id);
const fmt=(n,d=2)=>Number(n).toFixed(d),sign=(n,d=2)=>(n<0?'−':n>0?'+':'')+fmt(Math.abs(n),d);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const ip=n=>Math.floor(n/3)+'.'+(n%3), pct=(a,b)=>fmt(100*a/b,1)+'%',dif=t=>t.b.fip-t.a.fip;
const color=n=>n<0?'pos':n>0?'neg':'',key=t=>t.id+'-'+t.year;
const median=a=>{const s=a.slice().sort((a,b)=>a-b),n=s.length;return (s[Math.floor((n-1)/2)]+s[Math.floor(n/2)])/2};
const all=D.rows.concat(D.small),getTeam=t=>t.fromTeam===t.toTeam?t.fromTeam:t.fromTeam+' → '+t.toTeam;
let selected='morgael01-2022',active=[],listed=[],page=0,tab='explore';
const cases=[['morgael01-2022','Eli Morgan · 2022'],['hollade01-2019','Derek Holland · 2019'],['ashcrgr01-2025','Graham Ashcraft · 2025']];
const casesHTML=()=>cases.map(([k,label])=>'<button data-case="'+k+'">'+label+'</button>').join('');
const mini=(label,num,caption,cls='')=>'<div><span>'+label+'</span><b class="'+cls+'">'+num+'</b><small>'+caption+'</small></div>';
function chooseGroup(){
 const period=$('period').value,role=Number($('role').value),min=Number($('floor').value);
 return all.filter(t=>(period==='all'||(period==='early'&&t.year<D.firstTest)||(period==='late'&&t.year>=D.firstTest)||(period==='recent'&&t.year>=2021))&&t.b.IPouts>=3*min&&t.a.GS*100>=role*t.a.G&&(t.b.G-t.b.GS)*100>=role*t.b.G)
}
function showGroup(){
 active=chooseGroup();
 const n=active.length,ds=active.map(dif),better=ds.filter(d=>d<0).length,worse=ds.filter(d=>d>0).length;
 if(!active.some(t=>key(t)===selected))selected=n?key(active[active.length-1]):null;
 $('stats').innerHTML=mini('Transitions',n,new Set(active.map(t=>t.id)).size+' different pitchers')+mini('Lower FIP',n?pct(better,n):'—',better+' improved','pos')+mini('Higher FIP',n?pct(worse,n):'—',worse+' declined','neg')+mini('Median FIP change',n?sign(median(ds)):'—',n?'Mean '+sign(ds.reduce((s,v)=>s+v,0)/n):'No observations');
 $('cutline').innerHTML='<b>The innings cutoff changes the story.</b> Across all years at the 80% role threshold, average FIP changed by <b>'+sign(D.checks.main.mean)+'</b> with a 20-inning minimum. Counting the '+D.counts.short+' shorter second seasons moves that figure to <b>'+sign(D.checks.any.mean)+'</b>. A few innings can produce extreme rates. <button id="toggleIP">'+($('floor').value==='0'?'Restore the 20-inning sample':'Show all workloads')+' →</button>';
 plot();detail();page=0;table();
}
function caption(t){
 return t?esc(t.name)+' · '+(t.year-1)+'–'+String(t.year).slice(-2)+' &nbsp; '+fmt(t.a.fip)+' → '+fmt(t.b.fip)+' &nbsp; ('+sign(dif(t))+')':'No transitions. Change the filters to see more pitchers.'
}
function plot(){
 const chosen=active.find(t=>key(t)===selected), large=active.some(t=>t.b.fip>8||t.b.fip<1);
 const x=v=>54+(v-1)*77,y=v=>319-(Math.max(1,Math.min(8,v))-1)*41;
 let svg='<svg viewBox="0 0 616 374" role="group" aria-label="FIP in the starter season versus the following season. All points are available in the table below."><path d="M54 32H593L54 319Z" fill="#fcf3ee"/><path d="M54 319H593V32Z" fill="#ecf6f2"/>';
 for(let v=1;v<=8;v++)svg+='<path d="M'+x(v)+' 32V319 M54 '+y(v)+'H593" stroke="#dce6e1" stroke-width="1"/><text x="'+x(v)+'" y="340" class="charttext" text-anchor="middle">'+v+'</text><text x="43" y="'+(y(v)+5)+'" class="charttext" text-anchor="end">'+(large&&v===8?'8+':large&&v===1?'≤1':v)+'</text>';
 svg+='<path d="M54 319L593 32" stroke="#758983" stroke-width="1.6" stroke-dasharray="6 4"/><g class="charttext" font-weight="600"><text x="54" y="19">Following season FIP ↑</text><text x="325" y="367" text-anchor="middle">Starter season FIP →</text><text x="69" y="57" fill="#a54c2d">Higher FIP</text><text x="578" y="304" text-anchor="end" fill="#086950">Lower FIP</text></g>';
 for(const t of active.slice().sort((a,b)=>Number(key(a)===selected)-Number(key(b)===selected))){
  const hot=key(t)===selected,dx=x(t.a.fip),dy=y(t.b.fip),rr=hot?6:4.4;
  const shape=dif(t)>0?'<rect x="-'+rr+'" y="-'+rr+'" width="'+2*rr+'" height="'+2*rr+'" transform="rotate(45)" fill="#c85938"':'<circle r="'+(rr+0.6)+'" fill="#098464"';
  svg+='<g transform="translate('+dx+' '+dy+')" data-pt="'+key(t)+'"><title>'+esc(t.name)+' '+t.year+' | '+fmt(t.a.fip)+' → '+fmt(t.b.fip)+'</title>'+(hot?'<circle r="11" fill="#fff" stroke="#0b303b" stroke-width="2.5"/>':'')+shape+' class="pmark" stroke="#fff" stroke-width="1.1" opacity="'+(hot?1:.82)+'"/><circle fill="transparent" r="7"/></g>';
 }
 $('graph').innerHTML=svg+'</svg>';
 $('hover').innerHTML=caption(chosen);
 if(large)$('hover').innerHTML+='<br>Values outside 1–8 sit at the chart edge. Select for exact FIP.';
}
function detail(){
 const t=active.find(x=>key(x)===selected);
 if(!t){$('detail').innerHTML='<p>No cases in this group. Adjust the filters.</p>';return}
 const {a,b,year}=t,delta=dif(t),factors=[['Home runs',s=>39*s.HR/s.IPouts],['Walks and hit batters',s=>9*(s.BB+s.HBP)/s.IPouts],['Strikeouts',s=>-6*s.SO/s.IPouts]];
 const pieces=factors.map(([name,get])=>[name,get(b)-get(a)]),adj=delta-pieces.reduce((s,p)=>s+p[1],0);
 const ranked=pieces.slice().sort((x,y)=>Math.abs(y[1])-Math.abs(x[1])),[name,v]=ranked[0];
 const showRow=(lbl,f)=>'<tr><td>'+lbl+'</td><td>'+f(a)+'</td><td>'+f(b)+'</td></tr>';
 const note=t.pred?'The model projected <b>'+fmt(t.pred.ridge)+'</b> FIP. The actual value was '+fmt(Math.abs(b.fip-t.pred.ridge))+' '+(b.fip<t.pred.ridge?'lower':'higher')+'.':b.IPouts<60?'Under 20 innings. This result is excluded from the main forecast test.':'Training example. No held-out forecast is shown.';
 $('detail').innerHTML='<div class="barlabel"><div><div class="over">Pitcher file &nbsp; / &nbsp; '+(year-1)+'–'+String(year).slice(-2)+'</div><h2>'+esc(t.name)+'</h2></div><span class="jersey">'+esc(t.hand||'—')+'HP</span></div><p class="line">'+esc(getTeam(t))+' &nbsp; · &nbsp; <b class="'+color(delta)+'">'+sign(delta)+' FIP</b></p>'+
 '<table><thead><tr><th>Season totals</th><th>'+(year-1)+'</th><th>'+year+'</th></tr></thead><tbody>'+showRow('Starts / games',s=>s.GS+' / '+s.G)+showRow('Innings',s=>ip(s.IPouts))+showRow('Strikeout rate',s=>pct(s.SO,s.BFP))+showRow('Walk rate',s=>pct(s.BB,s.BFP))+showRow('HR per 9',s=>fmt(27*s.HR/s.IPouts))+showRow('FIP',s=>fmt(s.fip))+'</tbody></table>'+
 '<p class="why"><b>'+name+'</b> accounted for the largest component change, <b>'+sign(v)+'</b> FIP. '+note+'</p>'+
 '<details><summary class="tag">Break down the change</summary>'+pieces.concat([['League constant',adj]]).map(([l,e])=>'<div class="barlabel small"><span>'+l+'</span><b>'+sign(e,3)+'</b></div>').join('')+'<p class="small">Components are calculated per inning. Rounded amounts may differ from the total.</p></details>'+
 '<p class="small">Both columns cover full seasons, including any appearances in the other role.</p><div class="cardfoot"><button data-case="'+(key(t)===cases[0][0]?cases[1][0]:cases[0][0])+'">'+(key(t)===cases[0][0]?'Compare a decline':'See Eli Morgan')+' ↗</button><button id="print">Print pitcher file</button></div>';
}
const simplify=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
function table(){
 const q=simplify($('q').value.trim()),sort=$('direction').value;
 const err=t=>t.pred?Math.abs(t.b.fip-t.pred.ridge):-1;
 listed=active.filter(t=>simplify([t.name,t.fromTeam,t.toTeam,t.year].join(' ')).includes(q)).sort((a,b)=>({last:b.year-a.year,better:dif(a)-dif(b),worse:dif(b)-dif(a),miss:err(b)-err(a)})[sort]||a.name.localeCompare(b.name));
 const n=listed.length;page=Math.max(0,Math.min(page,Math.ceil(n/10)-1));
 $('tabTitle').textContent=n+' transition'+(n===1?'':'s');$('export').disabled=!n;$('export').textContent=q?'CSV · '+n+' rows ↓':'Download CSV ↓';
 $('records').innerHTML=n?'<div class="clip"><table><thead><tr><th>Pitcher</th><th>Year</th><th class="hideSmall">Team</th><th class="hideSmall">Next IP</th><th>Before</th><th>After</th><th>Δ FIP</th><th class="hideSmall">Forecast</th></tr></thead><tbody>'+listed.slice(10*page,10*page+10).map(t=>'<tr data-row="'+key(t)+'" class="'+(key(t)===selected?'on':'')+'"><td><button class="jump">'+esc(t.name)+'</button></td><td>'+t.year+'</td><td class="hideSmall">'+esc(t.toTeam)+'</td><td class="hideSmall">'+ip(t.b.IPouts)+'</td><td>'+fmt(t.a.fip)+'</td><td>'+fmt(t.b.fip)+'</td><td class="'+color(dif(t))+'">'+sign(dif(t))+'</td><td class="hideSmall">'+(t.pred?fmt(t.pred.ridge):'—')+'</td></tr>').join('')+'</tbody></table></div>':'<p class="center">No matches. Try an MLB team code or a pitcher’s last name.</p>';
 $('pages').innerHTML='<span>'+(n?(page*10+1)+'–'+Math.min(n,10*page+10)+' of '+n:'0 results')+'</span><div><button id="prev" '+(!page?'disabled':'')+'>← Previous</button><button id="next" '+(10*(page+1)>=n?'disabled':'')+'>Next →</button></div>';
}
function models(){
 const scores=D.scores,change=scores.ridge.rmse-scores.average.rmse;
 const names={ridge:'Ridge regression',average:'Training average',shift:'Average FIP change',carry:'Prior FIP'};
 const order=Object.keys(names).sort((a,b)=>scores[a].rmse-scores[b].rmse);
 $('models').innerHTML='<div class="sectiontitle"><div class="over">2015–2025 · fixed test sample</div><h2>Could we have seen it coming?</h2><p>For pitchers who made the switch and reached 20 innings, how closely could their next FIP be estimated from the preceding season?</p></div>'+
 '<div class="split"><article class="card"><div class="over">Error in FIP units &nbsp; / &nbsp; lower is better</div><h2>Root mean squared error</h2><p class="note">Trained on '+D.train.n+' earlier transitions. Evaluated on '+D.test.n+' transitions by '+D.test.unique+' pitchers.</p>'+
 order.map(k=>'<div class="barlabel"><span>'+names[k]+'</span><b>'+fmt(scores[k].rmse,3)+'</b></div><div class="bar"><i class="'+(k==='ridge'?'best':'')+'" style="width:'+fmt(100*scores[k].rmse/1.35)+'%"></i></div>').join('')+
 '<div class="clip"><table><thead><tr><th>Forecast</th><th>Mean abs. error</th><th>Bias</th></tr></thead><tbody>'+order.map(k=>'<tr><td>'+names[k]+'</td><td>'+fmt(scores[k].mae,3)+'</td><td>'+sign(scores[k].bias,3)+'</td></tr>').join('')+'</tbody></table></div><p class="small">Bias is forecast minus actual FIP. A positive value means the forecast was too high on average.</p></article>'+
 '<article class="card callout"><div class="over">How much did the model add?</div><h2>A small edge with room for doubt</h2><p>Ridge reduced error by <b>'+fmt(-change,3)+' FIP</b> compared with forecasting the same historical average for every pitcher.</p><p>The 95% bootstrap interval for ridge error minus average error ran from <b>'+sign(D.boot95[0],3)+' to '+sign(D.boot95[1],3)+'</b>. It crosses zero, so this test leaves room for either method to win.</p><p>I would use the forecast to identify what to investigate on video, then check the pitch mix and command with a coach.</p><div class="cases">'+casesHTML()+'</div></article></div>'+
 '<article class="card"><div class="over">Test design</div><h2>What was known before the switch?</h2><p>The model uses the previous season’s FIP relative to league ERA, strikeout rate, walk plus hit-batter rate, home runs per batter faced and log batters faced. It has no access to the following season’s workload, velocity or performance when predicting FIP.</p><p>The qualifying seasons ended in 1971–2014 for training and 2015–2025 for testing. No test pitcher was in training. No live player forecast from the 3.1 workload simulator is being tested here.</p>'+
 '<details><summary class="tag">Model and uncertainty details</summary><p>Features are standardized using training means and population standard deviations. Ridge with a fixed penalty of 25 and an unpenalized intercept predicts next FIP minus the prior league ERA. Each transition has equal weight. To recover FIP we add the prior league ERA.</p>'+
 '<div class="clip"><table><thead><tr><th>Input</th><th>Mean</th><th>SD</th><th>Weight</th></tr></thead><tbody>'+D.fit.features.map((name,i)=>'<tr><td>'+name+'</td><td>'+fmt(D.fit.means[i],3)+'</td><td>'+fmt(D.fit.scales[i],3)+'</td><td>'+sign(D.fit.beta[i],3)+'</td></tr>').join('')+'</tbody></table></div><p>Intercept '+sign(D.fit.intercept,3)+'. The constant forecast is '+fmt(D.fit.average,3)+'. Average change adds '+sign(D.fit.shift,3)+' to each prior FIP. The prior-FIP method carries the previous result forward unchanged.</p><p>For the uncertainty interval, 5,000 bootstrap samples draw pitchers with replacement from the test set, keeping repeated transitions together. Training is held fixed. These estimates do not measure future generalization across eras or the effect of assignment to a role.</p></details><p><button class="primary" id="holdout">Download all test forecasts ↓</button></p></article>';
}
function methods(){
 const c=D.counts,checks=D.checks;
 $('method').innerHTML='<div class="sectiontitle"><div class="over">Cohort design &nbsp; / &nbsp; 1970–2025</div><h2>Who made it into the study?</h2><p>Begin with every AL and NL pitcher-season from 1970 through 2024 with at least 10 starts, 50 innings and starts in at least 80% of appearances. Combine all clubs before counting. Look exactly one year ahead.</p></div>'+
 '<div class="split"><article class="card"><div class="over">'+D.total.toLocaleString('en-US')+' eligible starter seasons</div><h2>What happened the next year</h2><p class="note">The next season counts as a bullpen season when at least 80% of appearances came in relief.</p><table><tbody>'+
 [['No MLB pitching record',c.absent],['Below 80% relief',c.other],['Mostly relief, below 20 IP',c.short],['Mostly relief, at least 20 IP',c.scored]].map(([label,n])=>'<tr><td>'+label+'</td><td>'+n.toLocaleString('en-US')+'</td></tr>').join('')+'</tbody></table><p>Each row in the main study links two full MLB seasons. A pitcher may appear again after returning to the rotation. Short seasons remain in the workload comparison.</p></article>'+
 '<article class="card"><div class="over">Interpretation</div><h2>What FIP captures</h2><p>Fielding independent pitching summarizes strikeouts, walks, hit batters and home runs per inning on an ERA-like scale. Lower values are better.</p><code class="formula">FIP = [13 × HR + 3 × (BB + HBP) − 2 × SO] / IP + C</code><p>Each year’s constant C sets MLB FIP equal to MLB ERA across that season. Innings are stored as outs. A display of 89.1 means 89 innings and one out. Changes use unrounded values.</p></article></div>'+
 '<article class="card"><div class="over">Sensitivity</div><h2>How much do the rules matter?</h2><p>All comparisons below use the full period. Click a rule to see the individual seasons.</p><div class="clip"><table><thead><tr><th>Rule</th><th>Cases</th><th>Lower</th><th>Median Δ</th><th>Mean Δ</th></tr></thead><tbody>'+
 [['main','20+ IP'],['any','Any workload'],['forty','40+ IP'],['pure','Pure starters to pure relievers, 20+ IP'],['no2020','Exclude pairs involving 2020, 20+ IP']].map(([k,l])=>{const v=checks[k];return '<tr><td>'+(k==='no2020'?l:'<button class="jump" data-check="'+k+'">'+l+'</button>')+'</td><td>'+v.n+'</td><td>'+pct(v.lower,v.n)+'</td><td>'+sign(v.median)+'</td><td>'+sign(v.mean)+'</td></tr>'}).join('')+
 '</tbody></table></div><p class="note">Workload is itself an outcome. A performance collapse or injury can shorten the season. The short-season group includes very noisy rates, so the median and individual innings matter.</p></article>'+
 '<article class="card"><h2>Limits and sources</h2><p>These are whole-season totals, including any mixed-role games. A role change can coincide with a new team, injury, new pitches, changes in the league environment or ordinary regression to the mean. We cannot tell how the same pitcher would have performed if he had stayed in the rotation.</p><p>The original 60-case study included minor-league and multi-year transitions. This study builds a separate MLB cohort and does not infer pitch velocity, pitch count or a specific date of conversion from season data.</p>'+
 '<ul class="source"><li><a href="https://sabr.org/lahman-database/" target="_blank" rel="noopener">SABR Lahman Baseball Database</a> · 2025 edition, Pitching and People tables.</li><li><a href="https://github.com/vincentarelbundock/Rdatasets/tree/f91e6ed4824ad5cdb75c3a5495d228294d91a184/csv/Lahman" target="_blank" rel="noopener">Frozen source files via Rdatasets</a> · team codes follow Lahman.</li><li><a href="https://library.fangraphs.com/pitching/fip/" target="_blank" rel="noopener">FanGraphs FIP reference</a> · constants calculated from the same season data.</li></ul></article>';
}
function download(rows,filename){
 const head=['id','name','from_team','to_team','outcome_year','sample'];const cols=['G','GS','IPouts','BFP','SO','BB','HBP','HR','ER','fip'];
 for(const side of ['prior','next'])for(const c of cols)head.push(side+'_'+c);
 head.push('change_fip','prior_forecast','mean_forecast','shift_forecast','ridge_forecast');
 const data=rows.map(t=>[t.id,t.name,t.fromTeam,t.toTeam,t.year,t.b.IPouts<60?'short':t.pred?'test':'train',...cols.map(k=>t.a[k]),...cols.map(k=>t.b[k]),dif(t),...['carry','average','shift','ridge'].map(k=>t.pred?t.pred[k]:'')]);
 const csv=[head,...data].map(row=>row.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n');
 const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));link.download=filename;document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),2000)
}
function setPanel(id){
 tab=id;for(const p of ['explore','models','method'])$(p).hidden=p!==id;
 document.querySelectorAll('[data-panel]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.panel===id)));
}
function reset(floor='20',role='80'){
 $('period').value='all';$('floor').value=floor;$('role').value=role;$('q').value='';$('direction').value='last';selected=cases[0][0];setPanel('explore');showGroup();
}
function viewCase(id,move){
 selected=id;plot();detail();table();if(move)$('detail').scrollIntoView({block:'nearest'});
}
document.addEventListener('click',event=>{
 const target=event.target.closest('[data-pt],[data-row]')||event.target.closest('button');if(!target)return;
 const d=target.dataset;
 if(d.panel){setPanel(d.panel);return}
 if(d.case){if(!active.some(t=>key(t)===d.case)||tab!=='explore')reset();viewCase(d.case,true);return}
 if(d.check){reset(({any:'0',forty:'40'})[d.check]||'20',d.check==='pure'?'100':'80');$('stats').scrollIntoView();return}
 if(d.row||d.pt){viewCase(d.row||d.pt,!!d.row);return}
 switch(target.id){
 case 'toggleIP':reset($('floor').value==='0'?'20':'0');$('stats').scrollIntoView();break;
 case 'reset':reset();break;
 case 'next':page++;table();$('ledger').scrollIntoView();break;
 case 'prev':page--;table();$('ledger').scrollIntoView();break;
 case 'print':window.print();break;
 case 'export':download(listed,'bullpen-transitions.csv');break;
 case 'holdout':download(D.rows.filter(t=>t.pred),'bullpen-test-2015-2025.csv');break;
 }
});
$('graph').addEventListener('mouseover',event=>{const hit=event.target.closest('[data-pt]');if(hit)$('hover').innerHTML=caption(active.find(t=>key(t)===hit.dataset.pt))});
$('graph').addEventListener('mouseleave',()=>{$('hover').innerHTML=caption(active.find(t=>key(t)===selected))});
for(const id of ['floor','period','role'])$(id).addEventListener('change',showGroup);
$('q').addEventListener('input',()=>{page=0;table()});$('direction').addEventListener('change',()=>{page=0;table()});
methods();models();reset();
