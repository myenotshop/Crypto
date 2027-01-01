'use strict';
// Offline independent checks for the virtual UI model. Run from tools/risk01.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const root = '../../../screener/core/';
const T = require(root+'trade.js'), V = require(root+'account.js');
const exit = net => ({type:'exit',net,costs:0});
const base = [exit(-1000), {type:'refill',amount:1000}];
const first = V.summary(base);
assert.deepEqual([first.deposited, first.equity, first.net, first.netShare, first.drop],[2000,1000,-1000,-0.5,1000]);
const second = V.summary(JSON.parse(JSON.stringify([...base,exit(250),exit(-50)])));
assert.deepEqual([second.earned, second.lost, second.equity, second.net],[250,1050,1200,-800]);
const H=3600000;
for (const risk of [.01,.02]) {
  const cfg = {...T.base,fee:0,slip:0,atr:1,buffer:0,risk};
  for (const delta of [-.001,0,.001,-3000,-15000]) {
    const rows=[0,1,2].map(i=>[i*H,100,101,99,100,1]);
    const equity=5*10/(risk*100)+delta, s=T.create(equity,-1,1000);
    const e=T.advance(s,rows,'1h',cfg,{at:new Map([[1,[{trend:true,p:90,d:1}]]])});
    assert.equal(s.refills,delta===-15000?0:Math.max(0,Math.ceil(-delta/1000)));
    if(delta===-15000)assert.equal(e.at(-1).why,'money');
    else assert.ok(Math.abs(s.pos.qty-s.equity*risk/10)<1e-10);
  }
}
for(const d of [1,-1]) {
  for(const bad of [false,true]){
    const s=T.create(), last=100-3*d;
    s.pos={t:H,entry:100,qty:2,d,stop:100-10*d,target:100+20*d,risk:10};
    const rows=[[0,100,112,88,100,10],[H,100,104,96,last,10],[2*H,last,last,last,last,0]];
    const [x]=T.finish(s,rows,'1h',T.base,{},'delisted',bad);
    const p=bad?100-12*d:last;
    assert.equal(x.price,p);
    assert.equal(x.bar,H);
    assert.ok(Math.abs(x.net-((p-100)*2*d-.0007*(p+100)*2))<1e-9);
    assert.equal(s.pos,null);
  }
}
const pending=T.create(); pending.plan={bar:H,d:1,stop:90};
assert.deepEqual(T.finish(pending,[],'1h'),[]);
assert.equal(pending.plan,null);
console.log('V1-V3 OK: deposits, thresholds, multi-refill, delisting and cancellation');
const path=require('node:path').join(__dirname,root,'trials.csv');
const [head,...lines]=fs.readFileSync(path,'utf8').trim().split(/\r?\n/);
const fields=head.split(',');
const seen=new Map();
for(const row of lines){
  const r=Object.fromEntries(row.split(',').map((x,i)=>[fields[i],x]));
  const id=row.split(',').slice(0,6).join(',');
  assert(!seen.has(id));
  seen.set(id,row);
  assert.equal(+r.deposited,1000*(1+Number(r.refills)));
  assert.ok(Math.abs(r.earned-r.lost-r.net)<.00016);
  assert.ok(Math.abs(r.equity-r.deposited-r.net)<.00016);
}
assert.equal(seen.size,4656);
console.log('4656 stored rows checked for duplicate IDs, balances, net and deposits');
if(process.argv[2]){
  const {work}=require(root+'trials.js');
  const fd=fs.openSync(process.argv[2],'wx');
  let runs=0;
  for(let i=0;i<200;i++) work({seed:5000+7*i},(run,x)=>{
    const id=fields.slice(0,6).map(k=>run[k]).join(',');
    assert.equal([id,...fields.slice(6).map(k=>+x.sum[k].toFixed(4))].join(','),seen.get(id));
    seen.delete(id);
    fs.writeSync(fd,JSON.stringify({...run,...x.sum,events:x.events.filter(e=>['exit','refill'].includes(e.type))})+'\n');
    runs++;
  });
  fs.closeSync(fd);
  assert.equal(runs,1200);
  console.log('1200 synthetic runs reproduced');
}
