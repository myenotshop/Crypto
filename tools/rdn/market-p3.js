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
const {registered,send,stages}=require('./p3-case'),L=require('./ledger');
const db=open(':memory:',{simulatedRetry:'A1',verifyFirst:true});
const rows=['hour,side,price,mark5,mark15,adverse15,n,remaining,pause,takeover,between,late,unknown'];
const hold=b=>assert.deepEqual([b.decision,b.blockNew,b.alert],['hold',true,true]);
for(let hour=0;hour<744;hour++){
  // New windows starting at :40 UTC. The prior incident is synthetic.
  const w=bars.slice(hour*12+8,hour*12+12),p=w[0].o;
  for(const side of [1,-1]){
    if(w.some(bar=>!bar.traded)){rows.push([hour,side,'gap'].join(','));continue;}
    const n=[1,20,40,59][hour%4],q=60-n,answer=[];
    for(const mode of ['pause','takeover','between','late','unknown']){
      const permit=[sym,hour,side,mode].join('_'),account=permit;
      const x=registered(db,{account,permit,symbol,side,entry:p,partial:p,late:0});
      const logs=stages(x),manual=mode==='takeover';
      const button=db.control(account,manual?'takeover':'pause');
      assert.ok(button.saved&&button.blockNew);
      assert.equal(db.pendingFor(permit,logs.entry).send.length,0);
      assert.equal(db.pendingFor(permit,logs.protect).send.length,manual?0:1);
      assert.equal(db.pendingFor(permit,logs.protected).send.length,0);
      assert.equal(L.report(L.restore(logs.protected,x.plan)).protected,100);
      const first=db.claim(x.request);
      if(manual){hold(first);answer.push(0);continue;}
      assert.deepEqual([first.decision,first.qty,first.reduceOnly],['simulate_once',60,true]);
      if(mode==='between')assert.ok(db.control(account,'takeover').saved);
      const a=send(db,x,first);
      if(mode==='between'){hold(a);answer.push(0);continue;}
      assert.equal(a.decision,'simulate_dispatch');
      const r=request({x,a},{at:step,n,price:w[1].o,cause:mode==='unknown'?null:'technical'});
      const retry=db.retry(r,'A1');
      if(mode==='unknown'){hold(retry);assert.equal(db.alertStatus(permit).reason,'cause_missing');answer.push(0);continue;}
      assert.deepEqual([retry.qty,retry.side,retry.reduceOnly],[q,-side,true]);
      if(mode==='late')assert.ok(db.control(account,'takeover').saved);
      const sent=db.preflight(permit,{...r.secondCut,asOf:r.now+1,received:r.now+2},r.now+3,r.log);
      if(mode==='late'){hold(sent);answer.push(0);continue;}
      assert.equal(sent.decision,'simulate_dispatch');
      const f=complete(x,r,sent,w[3].o,step*3);
      assert.equal(db.settleRetry(permit,f.events,f.snapshot,f.now).status,'flat');
      hold(db.retry(r,'A1'));answer.push(sent.qty);
    }
    const adverse=Math.max(0,side*(p-w[3].o),...w.slice(0,3).map(r=>side===1?p-r.lo:r.h-p));
    rows.push([hour,side,p,w[1].o,w[3].o,adverse,n,q,...answer].join(','));
  }
}
db.close();
fs.writeFileSync(path.join(dest,sym+'.csv'),rows.join('\n')+'\n');
console.log(sym,rows.length-1);
