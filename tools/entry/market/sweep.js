'use strict';
// Sensitivity analysis of a single time offset for all feeds. Not a distribution.
const fs=require('node:fs'), z=require('node:zlib'), assert=require('node:assert/strict');
const {replay}=require('./simulate');

function cost(books,t,buy,quantity) {
  const b=books.findLast(x=>x[2]<=t);
  if(!b||t-b[2]>500)return null;
  let total=0n,left=quantity;
  for(const [p,q] of b[buy?4:3]){
    const n=Math.min(q,left);
    total+=BigInt(n)*BigInt(p);
    left-=n;
    if(!left)return total;
  }
  return null;
}

// A/B only. If an already sent market entry could not have been recalled,
// model an emergency flattening at +100 ms after the assumed fill. Also
// show a delayed flattening after learning both the invalidation and the fill.
function noRecall(books,arm,row){
  const v=row.variants[arm], a=v.arrival, qty=row.rule.qty, buy=row.rule.side===1;
  assert(v.model_cancel && v.decision.action==='send');
  if(arm==='C')return {unsupported:'passive'};
  const entry=cost(books,a,buy,qty);
  const one=t=>{
    const close=cost(books,t,!buy,qty);
    if(entry===null||close===null)return null;
    const scaled=BigInt(row.rule.side)*(close-entry)*10000n-(close+entry)*4n;
    return Number(scaled)/1e10;
  };
  return {quick:one(a+100),delayed:one(Math.max(a+500,v.model_cancel.r??0)+100)};
}

function sweep(data,from,to) {
  const books=data.events.filter(x=>x[0]==='book');
  const intervals={}, cancellations=[], counts={};
  for(let off=from;off<=to;off++){
    for(const side of [1,-1]){
      const g=replay(data,off,100,side);
      for(const x of g.results) {
        assert(!x.error);
        const id=x.id.split('_').slice(0,3).join('_');
        const path=intervals[id]??=[];
        const status=['A','B','C'].map(k=>{
          const v=x.variants[k];
          const label=[k,v.status,v.reason??'-'].join('/');
          counts[label]=(counts[label]??0)+1;
          if(v.model_cancel)cancellations.push({id,off,k,arrival:v.arrival,reason:v.reason,
            sent:v.decision.at,hit:v.model_cancel.t,observed:v.model_cancel.r,...noRecall(books,k,x)});
          return [v.status,v.reason,v.net];
        });
        const result=[x.rule.level,x.confirmed,...status];
        if(path.length&&JSON.stringify(path.at(-1)[2])===JSON.stringify(result)) path.at(-1)[1]=off;
        else path.push([off,off,result]);
      }
    }
  }
  return {capture:data.info.segment.id,from,to,counts,intervals,cancellations};
}
if(require.main===module) {
  const d=JSON.parse(z.gunzipSync(fs.readFileSync('strk.json.gz')));
  const [lo,hi]=d.info.clock_bounds;
  const from=Math.max(lo,-d.info.min_receive_minus_E,...d.info.bars.map(b=>b.close-b.received));
  const out=sweep(d,from,hi);
  fs.writeFileSync('sweep.json.gz',z.gzipSync(JSON.stringify(out)+'\n'));
  console.log(out.counts,out.cancellations.length);
}
module.exports={sweep,cost,noRecall};
