'use strict';
// Fixed paths from the earlier STRK capture. Artificial order and transport
// timing, immediate best quote proxy, no actual orders and no P&L inference.
const fs=require('node:fs'),zlib=require('node:zlib'),crypto=require('node:crypto');
const assert=require('node:assert/strict');
const L=require('./ledger'),{inspectParts}=require('./safe-cut');
const digest='01a9377929f61a27beef935c539a3cfe2ec4dbf427cf86e4a8985873dfc9d63b';
const E='A:entry', P='A:protect:1', X='A:exit:1';
const qty=10, first=4, end=5000;
function run(file){
  const raw=fs.readFileSync(file);
  assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),digest);
  const d=JSON.parse(zlib.gunzipSync(raw)),seg=d.info.segment;
  assert.deepEqual([d.symbol,d.price_scale,d.quantity_scale],['STRKUSDT',100000,10]);
  const list=k=>d.events.filter(e=>e[0]===k).sort((a,b)=>a[2]-b[2]);
  const tape=list('trade'),books=list('book');
  const cases=[];
  for(let t0=(Math.floor(seg.start/30000)+1)*30000;t0+end<=seg.end;t0+=30000){
    const reference=tape.findLast(e=>e[2]<t0 && e[2]>=seg.start);
    assert.ok(reference);
    for(const side of [1,-1]){
      const entry=reference[3],stop=entry-10*side;
      const trigger=tape.find(e=>e[2]>=t0 && e[2]<=t0+end && side*(e[3]-stop)<=0);
      const hit=trigger?trigger[2]-t0:null;
      const price=(ms,q)=>{
        const book=books.findLast(b=>b[2]<=t0+ms);
        const [p,size]=book[side===1?3:4][0];
        assert.ok(book[2]>=seg.start && t0+ms-book[2]<=500 && size>=q);
        return p;
      };
      for(const delay of [100,300]) for(const fault of [false,true]){
        const plan={permit:'A',requireTradeId:true,side,qty,entry,stop,feePpm:400,priceScale:100000,
          qtyScale:10,protectMs:250};
        const order=(order,status,fields={})=>({type:'order',order,status,...fields});
        const fill=(id,order,qty,price)=>({type:'fill',id,tradeId:id,order,qty,price});
        const initial=[{type:'confirmed'},{type:'sent',command:E},fill('in',E,qty,entry),
          {type:'sent',command:P},order(P,'accepted'),{type:'early_exit',qty},{type:'sent',command:X}];
        const feed=(s,e)=>L.step(s,{id:'m'+s.t,t:s.t+1,...e}).state;
        const start=initial.reduce(feed,L.create(plan));
        assert.deepEqual(L.pending(start),{send:[],query:[X]});
        assert.equal(L.report(start).protected,1);
        // Independent remote timeline. Ties go to the stop. The old stop
        // covers the residual under an explicit reduce-only assumption.
        const actions=[],fills=[initial[2]];
        const exit=(id,order,q,ms)=>{
          const f=fill(id,order,q,price(ms,q));fills.push(f);actions.push([ms,f]);
        };
        const before=hit!==null && hit<=delay;
        const lost=fault && !before;
        const stopWins=hit!==null && !lost;
        if(before){
          exit('stop',P,qty,hit);
          actions.push([delay,order(X,'canceled',{filled:0})]);
        }else{
          actions.push([delay,order(X,'accepted')]);
          exit('part',X,first,delay);
          if(lost)actions.push([delay+1,order(P,'canceled',{filled:0})]);
          if(stopWins){
            exit('stop',P,qty-first,hit);
            actions.push([hit,order(X,'canceled',{filled:first})]);
          }else{
            exit('rest',X,qty-first,end);
            if(!lost)actions.push([end,order(P,'canceled',{filled:0})]);
          }
        }
        const close=stopWins?hit:end;
        assert.equal(fills.slice(1).reduce((a,f)=>a+f.qty,0),qty);
        const remoteDone=actions.at(-1)[0];
        for(const outage of [250,2500,6000]){
          // Link down immediately after sent. Local journal remains unchanged
          // until the first catch-up, then ordered events arrive at their time.
          let s=L.restore(L.dump(start),plan);
          const delivery=[];
          for(const [at,event] of actions){
            const received=Math.max(outage,at);
            const step=L.step(s,{id:'r'+s.t,...event,t:received+10});
            s=step.state;
            delivery.push(received);
            assert.equal(L.pending(s).send.some(c=>c.kind==='entry'||c.id===X),false);
            const r=L.report(s);
            if(!lost && r.position!==0)assert.equal(Math.abs(r.position),r.protected);
            // No new commands are dispatched while the cycle is unverified.
          }
          const r=L.report(s);
          assert.deepEqual([r.position===0,r.exited,r.entries,r.status],[true,1,1,'closed']);
          const ready=Math.max(outage,remoteDone);
          // First complete poll after the last fill/cancel. Discard a torn
          // read or an expired one. Fresh retry starts 50 ms after failure.
          for(const profile of ['coherent','mixed','expired']){
            const poll=(base,kind,retry)=>{
              const scope={cut:'round'+retry,account:'sim',symbol:d.symbol,
                host:'exchange',trigger:'last',start:base,maxAge:250};
              const parts=['position','orders','trades'].map((name,i)=>({
                ...scope,kind:name,complete:true,permit:'A',asOf:base,
                version:kind==='mixed'&&i===1?'previous':'settled',
                received:base+[20,kind==='expired'?300:100,50][i],data:[0,[],fills][i]
              }));
              const now=Math.max(...parts.map(p=>p.received));
              const result=inspectParts(L.dump(s),plan,scope,parts,now);
              assert.deepEqual(result.send,[]);
              return {result,now};
            };
            const a=poll(ready,profile,0);
            if(profile!=='coherent')assert.equal(a.result.status,'unverified');
            const last=profile==='coherent'?a:poll(a.now+50,'coherent',1);
            assert.equal(last.result.status,'flat');
            const unprotected=lost?end-delay-1:0;
            // Count only time with a nonzero actual position and missing stop.
            const stale=lost?Math.max(0,Math.min(outage,end)-delay-1):0;
            cases.push({t0,side,entry,delay,hit,fault,lost,stopWins,close,outage,profile,
              unprotected,stale,unknown:last.now,afterClose:last.now-close,
              firstStatus:a.result.status,finalStatus:last.result.status});
          }
        }
      }
    }
  }
  return {digest,source:seg.id,books:books.length,trades:tape.length,cases};
}
if(require.main===module)console.log(JSON.stringify(run(process.argv[2])));
module.exports={run};
