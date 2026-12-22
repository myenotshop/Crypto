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
  click(){assert.match(this.download,/^A1-.+\.json$/)}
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
let saved;
const ctx={URL:{createObjectURL:b=>{saved=JSON.parse(b.data);return 'blob:test'},revokeObjectURL(){}},
  Blob:class{constructor(parts){this.data=parts.join('')}},setTimeout:f=>f(),document:{getElementById:$,createElement:()=>new Element()},Option:Element,window:{createChart:()=>chart},
  Workspace:{stamp:t=>new Date(t).toISOString().slice(0,16).replace('T',' '),zone:()=>'UTC'}};
vm.runInNewContext(scripts.at(-1),ctx);
$('aShow').onclick();
assert.equal($('aCases').options.length,13);
assert.equal($('aPair').textContent,'ETH / USDT');
assert.equal(last,Date.UTC(2025,4,18,17,30));
function read(){
  saved=null;$('aExport').onclick();assert(saved);
  assert.equal(saved.asOf,Date.parse(new Date(saved.asOf).toISOString()));
  assert.equal(saved.chartClose,last);
  assert.equal(saved.receivedAt,null);
  assert.equal(saved.hourStart,saved.asOf-3600000);
  assert.equal(saved.missing.length,0);
  assert.equal(saved.symbol,$('aAsset').textContent+'USDT');
  assert.equal($('aBenchmark').hidden,saved.symbol==='BTCUSDT');
  return saved;
}
const start=read();
assert.equal(start.asOf,Date.UTC(2025,4,18,17,30));
assert.equal($('aMove').textContent,'-0,91%');
assert.equal($('aBMove').textContent,'+0,07%');
assert.equal($('aVs').textContent,'ETH − BTC  -0,98 п.п.');
const closeTo=(a,b)=>assert(Math.abs(a-b)<1e-5);
closeTo(start.spread,-0.98054246);
closeTo(start.coin.turnover,1330898351.81683);
closeTo(start.coin.delta,-189731850.13597);
closeTo(start.coin.vwap,2528.13372587);
closeTo(start.btc.turnover,1081899401.1547);
closeTo(start.btc.delta,52347811.0913);
closeTo(start.btc.vwap,104514.38730072);
$('aStart').onclick();
const first=read();
assert.equal(first.caseId,start.caseId);
assert.equal(first.asOf,Date.UTC(2025,4,18,12));
assert.notEqual(first.coin.delta,start.coin.delta);
assert(!JSON.stringify(first).includes('reaction'));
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
    const ref=read();assert.equal(ref.asOf,end);
    for(const target of $('aTf').children){
        $('aTf').onclick({target});
        assert.equal(last,Math.floor(end/interval)*interval);
        const record=read();
        assert.equal(record.asOf,end);
        assert.deepEqual(record.coin,ref.coin);
        assert.deepEqual(record.btc,ref.btc);
        assert.equal(record.spread,ref.spread);
        checks++;
    }
  }
}
console.log('Archive panel checks passed, steps x timeframes:',checks);
