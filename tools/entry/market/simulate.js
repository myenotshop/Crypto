'use strict';
const fs=require('node:fs'),zlib=require('node:zlib'),assert=require('node:assert/strict');
const {simulate}=require('../entry');
const {summarize}=require('../summary');

function pack(rows,offset=0) {
  return rows.map(([type,received,t,p,q,s,edge])=>{
    const r=received+offset;
    if(type==='bar')return {type,r,open:t,ms:300000,h:p,l:q,c:s};
    if(type==='book')return {type,r,t,bids:p,asks:q,bid_edge:s,ask_edge:edge};
    assert.equal(type,'trade');
    return {type,r,t,price:p,qty:q,side:s};
  });
}

function replay(data,offset,lag,side) {
  const {segment,bars}=data.info, rows=pack(data.events,offset);
  const results=[], skipped=[];
  // Derive scheduled boundaries from coverage, not from the presence of a bar.
  // A missing scheduled bar must not silently remove a bad outcome.
  for(let close=Math.ceil(segment.start/300000)*300000;close<=segment.end;close+=300000){
    const end=close+60000;
    if(segment.start>close-120000||end>segment.end) {
      skipped.push({close,reason:'short_segment'}); continue;
    }
    for(const seconds of [120,60,30]){
      const start=close-seconds*1000;
      const id=[close,seconds,side,lag,offset].join('_');
      const before=rows.findLast(e=>e.type==='trade'&&e.r<start&&e.t>=segment.start);
      if(!before) {results.push({id,error:'no_reference'});continue;}
      const level=before.price;
      const rule={side,level,confirm:level,limit:level,stop:level-side*10,target:level+side*20,qty:10000};
      const time={start,touch_until:close,confirm_until:close+5000,end,
                  latency:lag,exit_latency:lag,limit_ttl:30000,max_age:500};
      const span=[[segment.start,segment.end]];
      const events=rows.filter(e=>e.type==='bar'?e.open+e.ms===close:e.t>=start-550&&e.t<=end);
      const input={format:'entry-1',id,symbol:data.symbol,price_scale:data.price_scale,
          quantity_scale:data.quantity_scale,rule,time,segments:{book:span,trades:span},
          fees:{taker_ppm:400,maker_ppm:400},events};
      const r=simulate(input);
      if(r.touch)assert(r.touch.r>=start&&r.touch.r<close);
      if(r.confirm)assert.equal(r.confirm.closed,close);
      // Replace the future by another valid path only in unit tests, never here.
      results.push({...r,rule,time,reference:{r:before.r,t:before.t},m5:bars.find(b=>b.close===close)??null});
    }
  }
  return {offset,lag,side,skipped,results,summary:results.length?summarize(results):null};
}

function batch(data) {
  assert.equal(data.symbol,'STRKUSDT');
  const [low,high]=data.info.clock_bounds;
  const offsets=new Set([0]);
  // Sensitivity, not an estimated correction. Negative offset must respect all receipts.
  if(low<0)offsets.add(Math.max(low,-data.info.min_receive_minus_E,...data.info.bars.map(b=>b.close-b.received)));
  if(high>0)offsets.add(high);
  const groups=[];
  for(const side of [1,-1])for(const lag of [100,0,300])groups.push(replay(data,0,lag,side));
  for(const offset of offsets)if(offset)for(const side of [1,-1])groups.push(replay(data,offset,100,side));
  return {source:data.info.segment.id,groups};
}
module.exports={batch,pack,replay};
if(require.main===module){
  const data=JSON.parse(zlib.gunzipSync(fs.readFileSync(process.argv[2])));
  const report=batch(data);
  fs.writeFileSync(process.argv[3],JSON.stringify(report,null,1)+'\n');
  for(const g of report.groups) console.log(g.offset,g.lag,g.side,g.results.length,
        g.results.map(r=>r.error||Object.values(r.variants).map(v=>v.net??v.status).join('/')).join(' '));
}
