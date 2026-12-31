'use strict';
const {test}=require('node:test'), assert=require('node:assert/strict');
const fs=require('node:fs'), vm=require('node:vm'), path=require('node:path');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const R=vm.runInNewContext(read('radar.js')+'\nRadar');
const T=1800000000000,p={q:25000,m:3,q5:100000,m5:2,h:.35,f:.5,sp:.05};
const series=c=>R.series(c.map((value,i)=>{
  const t=T-(95-i)*60000;
  return [t,0,0,0,value,'1',t+59999,i===94?'40000':'10000'];
}),T);

// Synthetic rows in the order of #80. No market observations.
let seed=7;
const random=()=>((seed=(Math.imul(seed,1103515245)+12345)&0x7fffffff)/2**30-1);
for(let i=0;i<20;i++)random();
const sample=scale=>Array.from({length:94},()=>scale*random());
const btc=sample(.001), alt=sample(.002), noise=sample(.0004);
const linked=(k,lag=0)=>noise.map((v,i)=>v+k*(btc[i-lag]??0));
const spike=(a,v=.02)=>a.slice(0,93).concat(v);
const flat=a=>a.map(()=>0), stop=(a,i)=>a.slice(0,i).concat(flat(a.slice(i)));
const quiet=btc.map(v=>v*.04), direct=linked(2), inverse=linked(-2), delayed=linked(2,1);
function prices(changes,start){
  const c=[start];
  for(const r of changes)c.push(c.at(-1)*(1+r));
  return c.map(x=>x.toFixed(8));
}
const rows=[
  [alt],[direct],[inverse],[delayed],[linked(-2,1)],[linked(2,2)],
  [quiet.map(v=>v*2),quiet],[alt,stop(btc,79)],[stop(alt,86)],[flat(alt)],
  [spike(alt),spike(btc,.01)],[spike(alt,-.02),spike(btc,.01)],
  [spike(direct)],[spike(inverse)],[alt,spike(quiet,.0006)],[spike(delayed)],
  [spike(alt)],[alt,spike(flat(btc),.0005)],[alt,quiet],
  [alt.slice(0,79).concat(linked(-1).slice(79))],[inverse.slice(0,79).concat(alt.slice(79))]
].map(([a,b=btc])=>[prices(a,10),prices(b,100000)]);

// Pairwise differences give an independent covariance calculation.
function pearson(x,y){
  let u=0,v=0,w=0;
  for(let i=0;i<x.length;i++)for(let j=0;j<i;j++){
    const dx=x[i]-x[j],dy=y[i]-y[j];
    u+=dx*dx; v+=dy*dy; w+=dx*dy;
  }
  return Math.min(u,v)<x.length*1e-18?null:w/Math.sqrt(u*v);
}
function expected([a,b],cut){
  const ticks=c=>c.map(v=>BigInt(v.replace('.','')));
  const changes=c=>c.slice(1).map((v,i)=>Number(v-c[i])/Number(c[i]));
  const C=ticks(b),A=changes(ticks(a)),B=changes(C);
  const end=94-cut, short=A.slice(79,end),long=A.slice(34,end);
  const fast=pearson(short,B.slice(79,end)),hour=pearson(long,B.slice(34,end));
  const lag=pearson(long,B.slice(33,end-1));
  const quiet=C.slice(35,end+1).every((v,i)=>{
    const prev=C[34+i];
    return v*2000n>prev*1999n&&v*2000n<prev*2001n;
  });
  const thin=short.filter(Boolean).length<8;
  const weak=!thin&&!quiet&&[fast,hour,lag].every(Number.isFinite)&&
    Math.abs(fast)<.5&&Math.abs(hour)<.35&&Math.abs(lag)<.45;
  return {fast,hour,lag,quiet,thin,weak};
}
const run=([a,b],settings=p)=>R.analyze(series(a),series(b),settings);
function differences(x,y){
  return Object.keys(y).filter(k=>x[k]!==y[k]&&
    !(Number.isFinite(y[k])&&Math.abs(x[k]-y[k])<1e-10&&Number.isFinite(x[k])));
}

test('21 paired windows, independent full and truncated calculations',()=>{
  const flips=[];
  rows.forEach((pair,i)=>{
    const x=run(pair),full=expected(pair,0),short=expected(pair,1);
    assert.deepEqual(differences(x,full),[],String(i+1));
    assert.deepEqual(differences(x.withoutLast,short),[],String(i+1));
    assert.equal(x.weakSensitive,full.weak!==short.weak);
    if(x.weakSensitive)flips.push(i+1);
  });
  assert.deepEqual(flips,[11,12,14,15,16,17]);
  assert.equal(run(rows[5]).weak,true); // two-minute delay is outside the model
  assert.equal(run(rows[17]).weak,false); // undefined lag
});
test('BTC activity threshold includes both exact boundaries at different scales',()=>{
  function check(start,end,quiet){
    const pair=[rows[0][0],Array(94).fill(start).concat(end)];
    assert.equal(run(pair).quiet,quiet,start+' -> '+end);
  }
  for(const [a,b,c] of [[100000,100050,99950],[10400,10405.2,10394.8],
    [2e-8,2.001e-8,1.999e-8],[.01234,.01234617,.01233383]]){
    check(a,b,false);check(a,c,false);
  }
  for(const v of [100049.99999999999,99950.00000000001])check(100000,v,true);
  for(const v of [100050.00000000001,99949.99999999999])check(100000,v,false);
  for(let a=5000;a<=100000;a+=100){
    check(a,a*2001/2000,false);check(a,a*1999/2000,false);
  }
});
test('an exact active BTC step can change eligibility with a defined lag',()=>{
  const c=Array.from({length:94},(_,i)=>i%2?'100000':'99990');
  for(const last of ['100050','99950']){
    const x=run([rows[0][0],c.concat(last)]);
    assert.equal(x.weak,true);
    assert.equal(x.weakSensitive,true);
    assert.equal(x.withoutLast.quiet,true);
    assert.equal(x.lag!==null,true);
  }
  assert.equal(run([rows[0][0],c.concat('100049.99999999')]).weak,false);
});
test('first minute, last minute and preceding minute stay distinct',()=>{
  for(const start of [34,35,94]){
    const b=Array.from({length:95},(_,i)=>i>=start?99950:100000);
    const x=run([rows[0][0],b]);
    assert.equal(x.quiet,start===34);
    assert.equal(x.withoutLast.quiet,start!==35);
  }
  const a=stop(alt,86);a[93]=.001;
  const x=run([prices(a,10),rows[0][1]]);
  assert.equal(x.thin,false);assert.equal(x.withoutLast.thin,true);
});
function page([a,b]){
  const el={},document={hidden:false,addEventListener(){},getElementById(id){
    return el[id]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}}};
  }};
  const ctx=vm.createContext({document,AbortController,setInterval(){},setTimeout(){},
    snapshot:{T,local:T,now:T,books:new Map(),universe:['STRKUSDT'],total:1,attempts:1,
      btc:series(b),res:[['STRKUSDT',series(a)]]}});
  for(const [,script] of read('Enot-Radar.html').matchAll(/<script>([\s\S]*?)<\/script>/g))
    vm.runInContext(script,ctx);
  vm.runInContext("for(const k of Object.keys(fields))$(k).value=fields[k][1]; $('mode').value='all'; snap=snapshot; draw(true)",ctx);
  return el;
}
test('assembled table, pin, history and full-window filter agree',()=>{
  for(const [n,label] of [[1,'Слабая связь'],[2,'Прямая связь'],[3,'Обратная связь'],
    [4,'Лаг 1 мин · 0,98'],[7,'BTC тихий'],[8,'оценка недоступна'],[9,'Редкие тики'],
    [11,'Без неё · Слабая связь'],[14,'Без неё · Обратная связь'],
    [15,'Без неё · BTC тихий'],[16,'Без неё · Лаг 1 мин'],[18,'оценка недоступна']]){
    const pair=rows[n-1],el=page(pair),x=run(pair);
    const cell=el.rows.innerHTML.split('</td>')[0];
    for(const html of [cell,el.watch.innerHTML,el.eventInfo.innerHTML]){
      assert.ok(html.includes(label),n+' '+label);
      assert.equal(html.includes('зависит от последней минуты'),x.weakSensitive);
    }
    if([7,8,9,11,14,15,16,18].includes(n))
      assert.deepEqual(el.rows.innerHTML.split('</td>').slice(7,10).map(c=>c.startsWith('<td class="fade">')),[true,true,true]);
    el.weak.checked=true;el.weak.oninput();
    assert.equal(!!el.rows.innerHTML,x.weak);
    assert.ok(el.watch.innerHTML.includes(label));
  }
});
test('sensitivity follows edited limits but stored event retains its own limits',()=>{
  const el=page(rows[13]),warning=/зависит от последней минуты/;
  el.f.value=.15;el.f.oninput();
  assert.doesNotMatch(el.rows.innerHTML,warning);
  assert.doesNotMatch(el.watch.innerHTML,warning);
  el.newest.onclick();
  assert.match(el.eventInfo.innerHTML,warning);
});
