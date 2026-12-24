'use strict';
// Offline paired stress on new minute offsets of the same verified archives.
// Relative time 120s = first emergency cancel. Prices at +1m and +6m are
// conditional proxies, not fills from a trading account. No live connection.
const {load}=require('./market-a'),{open}=require('./auto-a');
const {symbols}=require('./market-a1'),{setup,request,complete}=require('./retry-case');
const {writeFileSync}=require('node:fs'),{join}=require('node:path');
const assert=require('node:assert/strict');
function run(dir,dest,sym){
  assert.ok(symbols.includes(sym));
  const symbol=sym+'USDT',{bars,hash}=load(dir,symbol);
  const db=open(':memory:',{simulatedRetry:'A1'});
  const rows=['hour,side,q,cancel,p1,p6,mae1,mae6,fast,slow,manual,unknown'];
  const hold=b=>assert.deepEqual([b.decision,b.alert,b.blockNew],['hold',true,true]);
  for(let i=17;i<bars.length;i+=60){
    const hour=(i-17)/60,w=bars.slice(i,i+9),entry=w[0].o,partial=w[1].o;
    const first=w[2].o,fast=w[3].o,slow=w[8].o;
    for(const side of [1,-1]){
      if(w.some(b=>!(b.trades>0&&b.volume>0))){rows.push([hour,side,0].join(','));continue;}
      const stop=entry-side*Math.round(entry/100);
      if(side*(partial-stop)<=0||(side===1?w[0].l<=stop:w[0].h>=stop)){
        rows.push([hour,side,-1].join(','));continue;
      }
      const q=hour%2?50:60,results=[];
      for(const mode of ['fast','slow','manual','unknown']){
        const permit=[symbol,hour,side,mode].join('_');
        const z=setup(db,{account:permit,side,symbol,permit,entry,partial,late:60-q,repair:hour%4<2?'rejected':'canceled'});
        const n=mode==='manual'||mode==='unknown'?(hour%4<2?0:Math.floor(q/2)):0;
        const base={n,price:first,status:'canceled',cause:null};
        if(mode==='slow'||mode==='unknown')hold(db.retry(request(z,base),'A1'));
        if(mode==='unknown'){results.push(n);continue;}
        const delay=mode==='slow'?300000:0;
        const r=request(z,{...base,cause:mode==='manual'?'manual':'technical',delay});
        const b=db.retry(r,'A1');
        if(mode==='manual'){hold(b);results.push(n);continue;}
        assert.deepEqual([b.decision,b.qty,b.side,b.reduceOnly,b.alert,b.blockNew],
          ['simulate_retry',q,-side,true,true,true]);
        const fresh={...structuredClone(r.secondCut),asOf:b.at+1,received:b.at+2};
        const sent=db.preflight(permit,fresh,b.at+3,r.log);
        assert.equal(sent.decision,'simulate_dispatch');
        const c=complete(z.x,r,sent,delay?slow:fast,180000+delay);
        assert.equal(db.settleRetry(permit,c.events,c.snapshot,c.now).status,'flat');
        assert.equal(db.retry(r,'A1').reason,'retry_spent');
        results.push(b.qty);
      }
      const mae=d=>Math.max(0,side*(first-w[2+d].o),...w.slice(2,2+d).map(b=>side===1?first-b.l:b.h-first));
      rows.push([hour,side,q,first,fast,slow,mae(1),mae(6),...results].join(','));
    }
  }
  db.close();
  writeFileSync(join(dest,sym+'.csv'),rows.join('\n')+'\n');
  console.log(symbol,rows.length-1,hash);
}
if(require.main===module)run(...process.argv.slice(2));
