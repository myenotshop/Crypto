'use strict';
// No trading signal, no order-book assumptions. Matched stress windows on real M1.
// Per initial 100 units, 40 or 50 units have already closed. All failures are injected.
const {open}=require('./auto-a'),{sample,settlement}=require('./auto-case'),L=require('./ledger');
const {readFileSync,writeFileSync,mkdirSync}=require('node:fs'),{join}=require('node:path');
const {execFileSync}=require('node:child_process'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const S=1000000,M=60000,start=Date.UTC(2025,9,1),symbols=['BTC','ETH','SOL','XRP','DOGE','LINK'];
const delays=[1,5,15],digest=b=>createHash('sha256').update(b).digest('hex');
function load(dir,symbol){
  const name=symbol+'-1m-2025-10.zip',file=join(dir,name);
  const hash=digest(readFileSync(file));
  assert.equal(hash,readFileSync(file+'.CHECKSUM','utf8').trim().split(/\s+/)[0]);
  const lines=execFileSync('unzip',['-p',file],{encoding:'utf8',maxBuffer:16000000}).trim().split('\n');
  assert.ok(lines.shift().startsWith('open_time,open,high,low,close,volume,close_time,'));
  assert.equal(lines.length,44640);
  const bars=lines.map((row,i)=>{
    const x=row.split(',');
    assert.equal(+x[0],start+i*M);assert.equal(+x[6],start+(i+1)*M-1);
    const [o,h,l,c]=x.slice(1,5).map(v=>{
      assert.ok(/^\d+(\.\d{1,6})?$/.test(v));return Math.round(+v*S);
    });
    assert.ok(l>0&&l<=Math.min(o,c)&&h>=Math.max(o,c)&&Number.isSafeInteger(h));
    return {o,h,l,c,trades:+x[8],volume:+x[5]};
  });
  return {bars,hash,name};
}
function summary(rows){
  const ok=rows.filter(a=>a[2]>0),out={scheduled:rows.length,priorStop:rows.filter(a=>a[2]===-1).length,
    missing:rows.filter(a=>a[2]===0).length,eligible:ok.length};
  for(const [i,d] of delays.entries()){
    const changes=ok.map(a=>a[3+i*3]).sort((a,b)=>a-b);
    const mae=ok.map(a=>a[4+i*3]).sort((a,b)=>a-b);
    const q=(x,p)=>x[Math.ceil(x.length*p)-1];
    out[d]={stopTouched:ok.filter(a=>a[5+i*3]===1).length,worse:changes.filter(x=>x<0).length,
      worstBp:changes[0],medianBp:q(changes,.5),p95AdverseBp:q(mae,.95),maxAdverseBp:mae.at(-1)};
  }
  return out;
}
function run(dir,dest){
  mkdirSync(dest,{recursive:true});
  const report={source:'https://data.binance.vision/data/futures/um/monthly/klines/{symbol}/1m/{file}',
    month:'2025-10 UTC',timeframe:'1m',mode:'A (temporary, simulator only)',simulated:['entry','partial fills','stop failure','repair','confirmation','execution'],
    columns:['hourIndexUTC','side','remaining (-1 prior stop, 0 missing trades)',...delays.flatMap(d=>['signedBp'+d,'adverseBp'+d,'stopTouch'+d])],
    files:{},bySymbol:{}};
  const all=[];
  for(const sym of symbols){
    const symbol=sym+'USDT',{bars,name,hash}=load(dir,symbol),db=open(':memory:');
    const rows=[];
    for(let i=0;i<bars.length;i+=60)for(const side of [1,-1]){
      const hour=i/60,entry=bars[i].o,partial=bars[i+1].o,stop=entry-side*Math.round(entry/100);
      const hit=b=>side===1?b.l<=stop:b.h>=stop;
      const row=[hour,side];rows.push(row);
      if(bars.slice(i,i+17).some(b=>!(b.trades>0&&b.volume>0))){row.push(0);continue;}
      if(hit(bars[i])||side*(partial-stop)<=0){row.push(-1);continue;}
      const permit=[symbol,hour,side].join('_'),late=hour%2?10:0,repair=hour%4<2?'rejected':'canceled';
      const x=sample({side,symbol,permit,entry,partial,late,repair,scale:S});
      db.enroll(x.binding,x.plan);
      assert.ok(db.observe(permit,0,x.log,x.scope,x.packets));
      const a=db.claim(x.request);
      assert.deepEqual([a.decision,a.qty,a.side,a.reduceOnly,a.blockNew,a.alert],['simulate_once',60-late,-side,true,true,true]);
      assert.equal(db.claim(x.request).decision,'hold');
      row.push(a.qty);
      const sent=L.step(x.state,{id:'dispatch',type:'sent',command:a.id,t:x.request.now}).state;
      // Same reserved intent, three alternative execution delays. These are
      // independent branches of one simulation, never three orders.
      for(const delay of delays){
        const next=bars[i+1+delay].o,path=bars.slice(i+1,i+1+delay);
        const end=L.step(sent,{id:'final',type:'fill',tradeId:'end',order:a.id,qty:a.qty,
          price:next,t:M*(1+delay)}).state;
        const at=M*(1+delay);
        assert.equal(db.reconcile(permit,L.dump(end),settlement(x,a,next,at),at+10).status,'flat');
        assert.equal(L.pending(end).send.length,0);
        const net=(side*((100-a.qty)*partial+a.qty*next-100*entry)-
          .0004*(100*entry+(100-a.qty)*partial+a.qty*next))/S;
        assert.ok(Math.abs(L.report(end).net-net)<1e-7);
        const adverse=Math.max(0,side*(partial-next),...path.map(b=>side===1?partial-b.l:b.h-partial));
        const bp=n=>Math.round(n*1e6/partial)/100;
        row.push(bp(side*(next-partial)),bp(adverse),+(path.some(hit)||side*(next-stop)<=0));
      }
    }
    db.close();
    const csv=rows.map(r=>r.join(',')).join('\n')+'\n';
    writeFileSync(join(dest,symbol+'.csv'),csv);
    report.files[symbol]={name,sha256:hash,bars:bars.length,csvSha256:digest(csv)};
    report.bySymbol[symbol]=summary(rows);all.push(...rows);
  }
  report.total=summary(all);report.fillBranches=report.total.eligible*delays.length;
  report.bySide={long:summary(all.filter(r=>r[1]===1)),short:summary(all.filter(r=>r[1]===-1))};
  writeFileSync(join(dest,'summary.json'),JSON.stringify(report,null,2)+'\n');
  console.log(report.total);
}
if(require.main===module)run(process.argv[2],process.argv[3]);
module.exports={run,load};
