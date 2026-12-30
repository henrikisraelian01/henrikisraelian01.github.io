import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {existsSync} from 'node:fs';
const {parseHTML}=await import(existsSync('./dev/dom.mjs')?'./dev/dom.mjs':'linkedom');
const {window,document}=parseHTML(readFileSync('public/bullpen-study.html','utf8'));
const select=window.HTMLSelectElement.prototype;
if(!Object.getOwnPropertyDescriptor(select,'value').set)
 Object.defineProperty(select,'value',{get(){return this.getAttribute('data-test-value')},set(v){
   assert.ok([...this.querySelectorAll('option')].some(o=>o.getAttribute('value')===v));
   this.setAttribute('data-test-value',v)
 }});
window.HTMLElement.prototype.scrollIntoView=()=>{};
let printed=0,blob;
window.print=()=>printed++;
const url={createObjectURL:b=>{blob=b;return 'blob:test'},revokeObjectURL:()=>{}};
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
function click(s){const el=$(s);assert.ok(el,s);assert.ok(!el.disabled,s);el.dispatchEvent(new window.Event('click',{bubbles:true}))}
function change(sel,v,kind='change'){const el=$(sel);el.value=v;el.dispatchEvent(new window.Event(kind,{bubbles:true}))}
const app=new Function('document','window','URL','setTimeout',document.querySelectorAll('script')[1].textContent+
 ';return {rows:()=>active,list:()=>listed,current:()=>selected}')(document,window,url,f=>f());
assert.equal(app.rows().length,232);assert.equal($$('[data-pt]').length,232);
assert.match($('#detail').textContent,/Eli Morgan/);assert.match($('#detail').textContent,/5\.14/);
click('#print');assert.equal(printed,1);
click('[data-pt="hollade01-2019"] .pmark');assert.match($('#detail').textContent,/Derek Holland/);
click('#detail [data-case]');assert.match($('#detail').textContent,/Eli Morgan/);
click('#next');assert.match($('#pages').textContent,/11–20/);click('#prev');
change('#q','Rodriguez','input');assert.match($('#records').textContent,/Rodríguez/);
change('#q','Eli Morgan','input');assert.equal(app.list().length,1);click('#export');assert.equal((await blob.text()).split('\r\n').length,2);
change('#q','zzzx','input');assert.ok($('#export').disabled);click('#reset');
change('#direction','worse');assert.ok(app.list().every((t,i,a)=>!i||t.b.fip-t.a.fip<=a[i-1].b.fip-a[i-1].a.fip));
click('#records [data-row] button');assert.equal(app.current(),$('#records tr[data-row]').dataset.row);
click('#toggleIP');assert.equal(app.rows().length,311);
click('[data-panel="models"]');assert.ok($('#explore').hidden);click('#holdout');assert.equal((await blob.text()).split('\r\n').length,62);
click('[data-case="ashcrgr01-2025"]');assert.ok(!$('#explore').hidden);assert.equal(app.current(),'ashcrgr01-2025');
click('[data-panel="method"]');click('[data-check="pure"]');assert.equal(app.rows().length,29);
let combos=0;
for(const p of ['all','early','late','recent'])for(const r of ['80','100'])for(const a of ['0','20','40']){
 change('#period',p);change('#role',r);change('#floor',a);
 assert.equal($$('[data-pt]').length,app.rows().length);
 assert.ok(app.rows().every(t=>t.b.IPouts>=3*Number(a)&&t.a.GS/t.a.G>=r/100&&t.b.GS/t.b.G<=((100-r)/100)));
 assert.doesNotMatch($('main').textContent,/undefined|NaN|Infinity/);combos++;
}
console.log('DOM checks passed. Filter combinations:',combos);
