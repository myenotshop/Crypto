'use strict';
// Offline, fixed M1 stress grid. Requires Node and unzip. No quote data exported.
const {readFileSync}=require('node:fs');
const {execFileSync}=require('node:child_process');
const {join}=require('node:path');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {simulateLimit}=require('../../screener/workspace/plan-engine');
const start=Date.UTC(2025,9,1), M=60000;
const symbols=['BTC','ETH','SOL','XRP','DOGE','LINK','STRK'];
const check=require("./check-ledger");let checked=0;
// Optional, artificial status loss on the same set of eligible paths.
const fault=process.argv.includes('--faults') ?
  {cases:0,stops:0,stillOpen:0,claimedAfterUnknown:0,claimedAfterLateAck:0,
   queryMissing:0,resends:0,confirmedAfterSnapshot:0,confirmedExit:0} : null;
const result={month:'2025-10',files:{},bySymbol:{},total:{},stops:[]};
function tally(a,x){
  const inc=k=>a[k]=(a[k]||0)+1;
  inc('plans');
  if(x.confirmed!==null)inc('confirmed');
  inc(x.state);
  if(x.state==='closed'&&x.reason.startsWith('stop')){
    assert.ok(x.net<0);
    inc('stops');
    inc('stop_'+x.observer);
  }
  if(x.state==='unknown')inc('unknown_'+x.reason);
}
for(const coin of symbols){
  const file=join(process.argv[2],coin+'USDT-1m-2025-10.zip');
  const digest=createHash('sha256').update(readFileSync(file)).digest('hex');
  assert.equal(digest,readFileSync(file+'.CHECKSUM','utf8').trim().split(/\s+/)[0]);
  result.files[coin]=digest;
  const csv=execFileSync('unzip',['-p',file],{encoding:'utf8',maxBuffer:20000000});
  const bars=csv.trim().split('\n').slice(1).map((line,i)=>{
    const b=line.split(',').slice(0,5).map(Number);
    const [t,o,h,l,c]=b;
    assert.equal(t,start+i*M);
    assert.ok(b.length===5&&b.every(Number.isFinite)&&l>0&&l<=Math.min(o,c)&&h>=Math.max(o,c));
    return b;
  });
  assert.equal(bars.length,31*1440);
  const counts=result.bySymbol[coin]={};
  for(let i=0;i<bars.length;i+=60){
    const rows=bars.slice(i,i+60),[t,entry]=rows[0];
    for(const side of [1,-1]){
      const p={start:t,ttl:30,side,low:entry,high:entry,trigger:entry*(1+side*.001),
        stop:entry*(1-side*.003),t1:entry*(1+side*.006),t2:entry*(1+side*.009),fee:.2};
      const x=simulateLimit(p,rows,t+60*M,{entry,delay:1});
      tally(counts,x);
      if(check(p,x,fault))checked++;
      tally(result.total,x);
      if(x.state==='closed'&&x.reason.startsWith('stop')&&x.observer!=='touch'){
        const [a,b]=x.events;
        assert.ok(a.bar>=x.eligibleAt&&a.bar<t+30*M&&b.bar>=a.bar);
        result.stops.push([coin,t,side,x.observer,x.confirmed,a.bar,b.bar,x.net]);
      }
    }
  }
}
const a=result.total;
assert.equal(a.plans,7*31*24*2);
assert.equal(a.plans,a.none+a.closed+a.open+(a.waiting||0)+(a.unknown||0));
assert.equal(result.stops.length,a.stops-a.stop_touch);
assert.equal(checked,a.stops+a.open); console.error("ledger checks:",checked);
if(fault){
  assert.equal(fault.cases,checked);
  assert.equal(fault.stops,a.stops);
  assert.equal(fault.stillOpen,a.open);
  assert.equal(fault.confirmedExit,a.stops);
  result.injected=fault;
}
console.log(JSON.stringify(result,null,2));
