'use strict';
// Stress exercise only. Historical prices indexed separately from the
// synthetic order clock. No inference of actual cancellations or liquidity.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process'),{createHash}=require('node:crypto');
const {open}=require('./auto-a'),{setup,request,complete}=require('./retry-case');
const [src,dest,sym]=process.argv.slice(2),symbol=sym+'USDT',step=300000;
assert.ok(['BTC','ETH'].includes(sym));
const zip=path.join(src,symbol+'-5m-2025-01.zip');
assert.equal(createHash('sha256').update(fs.readFileSync(zip)).digest('hex'),
  require('./results-n3/qa-sources.json').m5[symbol].sha256);
const lines=execFileSync('unzip',['-p',zip],{encoding:'utf8',maxBuffer:4000000}).trim().split('\n');
assert.ok(lines.shift().startsWith('open_time,open,high,low,close,volume,close_time,'));
assert.equal(lines.length,8928);
const bars=lines.map((l,i)=>{
  const r=l.split(','),t=Date.UTC(2025,0,1)+i*step;
  assert.ok(+r[0]===t&&+r[6]===t+step-1&&+r[5]>=0&&+r[8]>=0);
  const [o,h,lo,c]=r.slice(1,5).map(x=>{assert.match(x,/^\d+(\.\d{1,6})?$/);return Math.round(Number(x)*1e6);});
  assert.ok(lo>0&&lo<=Math.min(o,c)&&h>=Math.max(o,c));
  return {o,h,lo,traded:+r[5]>0&&+r[8]>0};
});
const rows=['hour,side,open,mae5,mae15,mae30,filled,remaining,unknown,manual,late,pause'];
const db=open(':memory:',{simulatedRetry:'A1'});
const hold=b=>assert.deepEqual([b.decision,b.alert,b.blockNew],['hold',true,true]);
for(let hour=0;hour<744;hour++){
  // At :05 the residual is already at risk. No strategy or entry selection.
  const w=bars.slice(hour*12+1,hour*12+8),p=w[0].o;
  for(const side of [1,-1]){
    if(w.some(bar=>!bar.traded)){rows.push([hour,side,"gap"].join(","));continue;}
    const n=[1,20,40,59][hour%4],q=60-n,answer=[];
    const mae=k=>Math.max(0,side*(p-w[k].o),...w.slice(0,k).map(r=>side===1?p-r.lo:r.h-p));
    for(const mode of ['unknown','manual','late','pause']){
      const permit=[sym,hour,side,mode].join('_');
      const z=setup(db,{account:permit,permit,symbol,side,entry:p,partial:p,late:0});
      // Only the mark at cancellation and later prices enter the stress
      // measure. Previous artificial fills are flat-price setup, not PnL.
      const args={n,price:p,status:'canceled',at:step,cause:null};
      const r=request(z,args);hold(db.retry(r,'A1'));
      const a=db.alertStatus(permit);
      assert.deepEqual([a.reason,a.priority,a.remaining,a.seen],['cause_missing','urgent',null,false]);
      assert.ok(db.alertReceipt(a,'channel')&&db.alertReceipt(a,'owner'));
      hold(db.retry(r,'A1'));assert.ok(db.alertStatus(permit).seen);
      if(mode==='unknown'){answer.push(0);continue;}
      const t=request(z,{...args,delay:2*step,cause:mode==='manual'?'manual':'technical'});
      const b=db.retry(t,'A1');
      assert.ok(!db.alertReceipt(a,'owner')&&!db.alertStatus(permit).seen);
      if(mode==='manual'){hold(b);answer.push(0);continue;}
      assert.deepEqual([b.qty,b.reduceOnly,b.side],[q,true,-side]);
      if(mode==='pause')db.pauseRetry(permit);
      const sent=db.preflight(permit,{...t.secondCut,asOf:b.at+1,received:b.at+2},b.at+3,t.log);
      if(mode==='pause'){hold(sent);answer.push(0);continue;}
      assert.equal(sent.decision,'simulate_dispatch');
      const f=complete(z.x,t,sent,w[3].o,4*step);
      assert.equal(db.settleRetry(permit,f.events,f.snapshot,f.now).status,'flat');
      assert.equal(db.alertStatus(permit).reason,'flat_confirmed');
      hold(db.retry(t,'A1'));answer.push(sent.qty);
    }
    rows.push([hour,side,p,mae(1),mae(3),mae(6),n,q,...answer].join(','));
  }
}
db.close();
fs.writeFileSync(path.join(dest,sym+'.csv'),rows.join('\n')+'\n');
console.log(sym,rows.length-1);
