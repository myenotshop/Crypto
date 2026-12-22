'use strict';
// Check the bundled A1 panel and its outputs without a browser renderer.
// Only for our own trusted HTML. This is a UI logic test, not visual acceptance.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(process.argv[2],'utf8');
const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
scripts.forEach(s=>new vm.Script(s));
const elements={};
class Element {
  constructor(text='',v=''){this.textContent=text;this.val=String(v);this.children=[];this.dataset={};this.style={};this.classList={toggle(){}};this.selectedIndex=0}
  get options(){return this.children}
  get selectedOptions(){return [this.options[this.selectedIndex]]}
  get value(){return this.children.length?this.selectedOptions[0].val:this.val}
  set value(v){this.selectedIndex=this.options.findIndex(x=>x.val===v);assert(this.selectedIndex>=0)}
  get lastChild(){return this.children.at(-1)}
  add(e){this.append(e)}
  append(...e){this.children.push(...e)}
  replaceChildren(...e){this.children=e;this.selectedIndex=0}
  setAttribute(k,v){this[k]=v}
  showModal(){this.open=true}
  close(){this.open=false}
}
for(const m of html.matchAll(/ id="(a[A-Z][^"]*)"/g))elements[m[1]]=new Element();
const $=id=>{assert(elements[id],id);return elements[id]};
$('aCoin').add(new Element('Все монеты'));
for(const min of [15,60,240]){const el=new Element();el.dataset.min=min;$('aTf').append(el)}
let last,interval,checks=0;
const chart={setData(rows,tf,digits){
  assert(rows.length>0&&rows.length<=160);
  assert([1,2,3,4,5].includes(digits));interval=parseInt(tf)*60000;
  last=rows.at(-1).t+interval;
},study(lines,marks){assert(marks.every(p=>p.time*1000+interval<=last));assert(lines.every(l=>l.price>0))}};
const ctx={document:{getElementById:$,createElement:()=>new Element()},Option:Element,window:{createChart:()=>chart},
  Workspace:{stamp:t=>new Date(t).toISOString().slice(0,16).replace('T',' '),zone:()=>'UTC'}};
vm.runInNewContext(scripts.at(-1),ctx);
$('aShow').onclick();
assert.equal($('aCases').options.length,13);
assert.equal($('aPair').textContent,'ETH / USDT');
assert.equal(last,Date.UTC(2025,4,18,17,30));
for(const [sym,n] of Object.entries({BTC:1,ETH:1,SOL:2,XRP:3,DOGE:1,LINK:5})){
  $('aCoin').value=sym;$('aCoin').onchange();assert.equal($('aCases').options.length,n);
  assert.equal($('aPair').textContent,sym+' / USDT');
}
$('aCoin').value='';$('aCoin').onchange();
for(const [id,n] of Object.entries({reaction:13,test:21,confirm:53,sweep:120,reject:569,all:582})){
  $('aFilter').value=id;$('aFilter').onchange();assert.equal($('aCases').options.length,n);
}
for(let i=0;i<582;i++){
  $('aCases').selectedIndex=i;$('aCases').onchange();
  for(const btn of $('aSteps').children){
    btn.onclick();
    const [d,m,h,mi]=btn.children[1].children[0].textContent.match(/\d+/g).map(Number);
    const end=Date.UTC(2025,m-1,d,h,mi);
    for(const target of $('aTf').children){
        $('aTf').onclick({target});
        assert.equal(last,Math.floor(end/interval)*interval);
        checks++;
    }
  }
}
console.log('Archive panel checks passed, steps x timeframes:',checks);
