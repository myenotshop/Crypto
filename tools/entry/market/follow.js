'use strict';
// Post-hoc follow-up on the first close only. Keep the original scores unchanged.
const assert=require('node:assert/strict'),fs=require('node:fs'),z=require('node:zlib');
const {pack}=require('./simulate'),{simulate}=require('../entry');
const data=JSON.parse(z.gunzipSync(fs.readFileSync('strk.json.gz')));
const baseline=JSON.parse(fs.readFileSync('results.json'));
const out=[];
for(const g of baseline.groups.filter(x=>x.offset===0 && x.lag===100)){
 for(const r of g.results) {
  if(!Object.values(r.variants).some(v=>v.status==='open'))continue;
  const {start,end}=data.info.segment, later=r.time.end+300000;
  if(end<later)continue;
  const input={id:r.id+'-post',format:'entry-1',symbol:data.symbol,rule:r.rule,
    quantity_scale:data.quantity_scale,price_scale:data.price_scale,
    time:{...r.time,end:later},segments:{book:[[start,end]],trades:[[start,end]]},
    fees:{taker_ppm:400,maker_ppm:400},
    events:pack(data.events,0).filter(e=>e.type==='bar'?e.open+e.ms<=later:e.t>=r.time.start-550 && e.t<=later)};
  const x=simulate(input);
  for(const k of 'ABC'){
   assert.deepEqual(x.variants[k].decision,r.variants[k].decision);
   assert.deepEqual(x.variants[k].entries,r.variants[k].entries);
  }
  out.push({...x,rule:input.rule,time:input.time});
 }
}
fs.writeFileSync('follow.json',JSON.stringify(out,null,1)+'\n');
for(const r of out)console.log(r.id,Object.values(r.variants).map(v=>[v.status,v.net,v.exits[0]?.why,v.exits[0]?.t]));
