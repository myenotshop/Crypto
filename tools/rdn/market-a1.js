'use strict';
// Matched conditional experiment on verified Binance M1 archives. No network.
// T=loss at :01, first failure T+1, retry proxy T+2, owner proxies T+5/T+15.
const {load}=require('./market-a'),{open}=require('./auto-a');
const {setup,request,complete}=require('./retry-case');
const {writeFileSync}=require('node:fs'),{join}=require('node:path');
const assert=require('node:assert/strict');
const symbols=['BTC','ETH','SOL','XRP','DOGE','LINK','BNB','SUI'];
function dispatch(db,r,b){
  const cut={...structuredClone(r.secondCut),asOf:b.at+1,received:b.at+2};
  const sent=db.preflight(r.permit,cut,b.at+3,r.log);
  assert.equal(sent.decision,'simulate_dispatch');
  return sent;
}
function run(dir,dest,sym){
  assert.ok(symbols.includes(sym));
  const symbol=sym+'USDT',{bars,hash}=load(dir,symbol);
  const db=open(':memory:',{simulatedRetry:'A1'});
  const header='hour,side,q,first,retry,owner5,owner15,mae2,mae5,mae15';
  const rows=[header];
  for(let i=0;i<bars.length;i+=60){
    const hour=i/60,w=bars.slice(i,i+17),entry=w[0].o,partial=w[1].o;
    const first=w[2].o,retry=w[3].o,p5=w[6].o,p15=w[16].o;
    for(const side of [1,-1]){
      if(w.some(b=>!(b.trades>0&&b.volume>0))){rows.push([hour,side,0].join(','));continue;}
      const stop=entry-side*Math.round(entry/100);
      if(side*(partial-stop)<=0||(side===1?w[0].l<=stop:w[0].h>=stop)){
        rows.push([hour,side,-1].join(','));continue;
      }
      const q=hour%2?50:60;
      for(const n of [0,q/2]){
        const permit=[symbol,hour,side,n].join('_');
        const z=setup(db,{account:permit,side,symbol,permit,entry,partial,late:60-q,repair:hour%4<2?'rejected':'canceled'});
        const r=request(z,{n,price:first,late:hour%3===0});
        assert.equal(db.retry(r,'A2').reason,'wait_for_owner'); // passive counterfactual
        const b=db.retry(r,'A1');
        assert.deepEqual([b.decision,b.qty,b.side,b.reduceOnly,b.blockNew,b.alert],
          ['simulate_retry',q-n,-side,true,true,true]);
        const c=complete(z.x,r,dispatch(db,r,b),retry);
        assert.equal(db.settleRetry(permit,c.events,c.snapshot,c.now).status,'flat');
        assert.equal(db.retry(r,'A1').reason,'retry_spent');
      }
      const mae=d=>Math.max(0,side*(first-w[1+d].o),...w.slice(2,1+d).map(b=>side===1?first-b.l:b.h-first));
      rows.push([hour,side,q,first,retry,p5,p15,mae(2),mae(5),mae(15)].join(','));
    }
  }
  db.close();
  writeFileSync(join(dest,sym+'.csv'),rows.join('\n')+'\n');
  console.log(symbol,rows.length-1,hash);
}
if(require.main===module)run(...process.argv.slice(2));
module.exports={symbols};
