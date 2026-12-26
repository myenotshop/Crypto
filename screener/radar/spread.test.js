'use strict';
const {page,T,key}=require('./scan_fixture.js');
const assert=require('node:assert/strict'),vm=require('node:vm'),{test}=require('node:test');

async function sample(bidPrice,askPrice,side=1,two=false){
 const p=page(),original=p.ctx.fetch;
 p.ctx.fetch=async url=>{
   const response=await original(url);
   if(!url.endsWith('bookTicker'))return response;
   const list=await response.json();
   Object.assign(list[0],{bidPrice,askPrice});
   return {...response,json:async()=>list};
 };
 p.els.mode.value='all';
 p.ctx.document.getElementById('liquid').checked=true;
 const row=await p.scan(two?{XUSDT:.35*side,YUSDT:.17*side}:{XUSDT:.35*side});
 const x=vm.runInContext("data.find(x=>x.symbol==='XUSDT')",p.ctx);
 const reloaded=page(null,T,new Map(p.data));
 assert.equal(reloaded.data.get(key),p.data.get(key));
 assert.equal(reloaded.els.paperStatus.textContent,p.els.paperStatus.textContent);
 assert.equal(reloaded.els.paperRows.innerHTML,p.els.paperRows.innerHTML);
 assert.equal(p.els.rows.innerHTML.includes('XUSDT'),x.ok);
 return {row,x,p};
}

const quote=vm.runInContext('Radar.quote',page().ctx);
const spread=(bidPrice,askPrice,time=T)=>quote({bidPrice,askPrice,time},T);

test('exact midpoint threshold and four adjacent prices at each scale',()=>{
 for(let d=0;d<=8;d++)for(const k of [1,3,5,25,9999,250000]){
   for(const [i,j] of [[0,0],[1,0],[-1,0],[0,1],[0,-1]]){
     const b=3999*k+i,a=4001*k+j;
     const v=spread((b/10**d).toFixed(d),(a/10**d).toFixed(d));
     assert.ok(Number.isFinite(v));
     assert.equal(Math.sign(v-.05),Math.sign(4000*(a-b)-(a+b)));
   }
 }
});

test('decimal quotes retain their order, validity and freshness',()=>{
 assert.equal(spread(.3999,.4001),.05);
 assert.equal(spread('39990e-4','4.001000'),.05);
 assert.equal(spread('3.999e300','4001E297'),.05);
 assert.equal(spread('3.999e-300','4001E-303'),.05);
 assert.equal(spread('4','4.00'),0);
 assert.equal(spread('4.000000000000000001','4'),null);
 assert.equal(spread('4','4.001',T-5001),null);
 assert.equal(spread('4','4.001',T+1001),null);
 for(const bad of [null,0,-1,true,Infinity,'0x1','1e999','1'.repeat(129),['1']])
   assert.equal(spread(bad,'5'),null);
});

test('table limits keep both exact equality and sub-ULP neighbours',()=>{
 for(let tick=1;tick<=2000;tick++){
   const a=200000+tick,b=200000-tick;
   assert.equal(spread(b,a),tick/1000);
   assert.ok(spread(b,a+'.000000000000000001')>tick/1000);
   const inside=spread(b+'.000000000000000001',a);
   assert.ok(inside>0&&inside<tick/1000);
 }
});

test('full scan, ranking, table and restored plan agree at the boundary',async()=>{
 for(const side of [1,-1])for(const two of [false,true]){
   for(const [bid,ask] of [['3.999','4.001'],['39.99','40.01']]){
     const {x,row,p}=await sample(bid,ask,side,two);
     assert.equal(row.status,'planned');
     assert.equal(row.symbol,'XUSDT');
     assert.equal(row.side,side);
     assert.equal(row.eligible,two?2:1);
     assert.equal(x.spread,.05);
     assert.equal(row.spread,.05);
     assert.match(p.els.paperStatus.textContent,/спред 0,050%/);
     assert.match(p.els.rows.innerHTML,/0,050%/);
   }
 }
});

test('no tolerance above the limit even when the displayed digits coincide',async()=>{
 const above='40.010000000000000001';
 for(const side of [1,-1]){
   const {x,row,p}=await sample('39.99',above,side);
   assert.ok(x.spread>.05);
   assert.equal(row.status,'skip');
   vm.runInContext("$('liquid').checked=false;draw()",p.ctx);
   assert.match(p.els.rows.innerHTML,/выше 0,050%/);
   const runner=await sample('39.99',above,side,true);
   assert.equal(runner.row.symbol,'YUSDT');
   assert.equal(runner.row.eligible,1);
   const below=await sample('39.990000000000000001','40.01',side);
   assert.equal(below.row.status,'planned');
   assert.ok(below.row.spread<.05);
   assert.match(below.p.els.paperStatus.textContent,/ниже 0,050%/);
 }
});
