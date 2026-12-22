'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs');
const sim=require('./execution'),B=require('./blind'),A=require('./detect'),F=require('./context');
const plan={entry:100,stop:98,target:104,half:102,fee:0.1};
const bar=(o,h=o,l=o,c=o)=>[o,h,l,c];
const both=bar(100,105,97),enter=bar(101,101,99,100),half=bar(101,103,100,102);
const near=(actual,expected)=>assert(Math.abs(actual-expected)<1e-9,actual+' vs '+expected);
for(const d of [1,-1]){
  const price=n=>100+d*(n-100);
  const p={...plan,target:price(104),half:price(102),stop:price(98)};
  const reflect=([o,h,l,c])=>[price(o),price(d>0?h:l),price(d>0?l:h),price(c)];
  const run=(rs,expiry=15,end=rs.length+1)=>sim.run(p,d,100,[both,...rs].map(reflect),expiry,end);
  sim.validate(p,d,price(101));
  for(const bad of [{fee:NaN},{half:price(105)},{entry:price(102)},{stop:100}]){
    assert.throws(()=>sim.validate({...p,...bad},d,price(101)));
  }
  assert.equal(run([bar(101),enter],2).state,'miss');
  assert.equal(run([enter],2).state,'open');
  assert.equal(run([enter],2,1).state,'waiting');
  assert.equal(run([enter],2,3).state,'missing');
  for(const cases of [[both],[enter,both],[bar(101,105,99)],[bar(97)],[enter,half,both]]){
    const r=run(cases);assert.equal(r.state,'unclear');assert.equal(r.netR,null);
  }
  const stopped=run([enter,half,bar(97)],2);
  assert.deepEqual(stopped.events.map(x=>x.kind),['entry','half','stop']);
  near(stopped.netR,(-.5-.001*(100+.5*price(102)+.5*price(97)))/2);
  const hit=run([enter,bar(101,105,99)],2);
  near(hit.netR,(3-.001*(100+price(103)))/2);
  const known=run([enter,bar(105,105,97,97)]);
  near(known.netR,hit.netR);
  const expiry=run([enter,...Array(238).fill(bar(101)),both]);
  assert.equal(expiry.events.at(-1).i,239);assert.equal(expiry.events.at(-1).kind,'time');
  near(expiry.netR,(1-.001*(100+price(101)))/2);
}
console.log('OK · long + short, partial, gaps, fees, expiry, uncertain order, time boundaries');
const src=fs.readFileSync(process.argv[2],'utf8');
const raw=JSON.parse(src.split('const raw=').at(-1).split(', $=id=>')[0]);
const minutes=JSON.parse(src.split('mountBlind(raw,').at(-1).split(');')[0]);
assert.equal(Object.keys(minutes).length,30);
const first=minutes['BTC:1741172400000'];
assert.equal(first.findIndex(x=>x[2]<=89498.3),145);
assert.deepEqual(first[145],[89600,89667.2,89349.4,89456.8]);
assert.equal(first[239][3],88477.3);
assert.equal(Math.min(...first.map(r=>r[2])),88100);
let comparisons=0,plans=0;
for(const rows of Object.values(minutes)){
  assert.equal(rows.length,240);
  for(let elapsed=0;elapsed<=240;elapsed+=15){
    const mid=rows[0][0];
    for(const d of [1,-1]){
      const p={entry:100,stop:100-d,half:100+d,target:100+2*d,fee:0};
      const full=sim.run(p,d,mid,rows,240,elapsed);
      const partial=sim.run(p,d,mid,rows.slice(0,elapsed),240,elapsed);
      assert.deepEqual(full,partial);
      assert(full.events.every(e=>e.i>0&&e.i<elapsed));comparisons++;
    }
  }
}
const engine=B.make(raw,A,F,minutes),ops=[];
let s=engine.fresh(),v;
function record(op){s=engine.advance(s,op);ops.push(op)}
for(;;){
  v=engine.frame(s,15);
  if(v.needs){
    const confirm=v.stage==='confirm',d=v.side;
    let p=null;
    if(confirm){
      plans++;
      const entry=v.local[d===1?1:0];
      p={entry,stop:entry-2*d,half:entry+.25*d,target:entry+2*d,fee:.04};
      if(plans===1)p={entry:103.147618,stop:99.493818,half:103.5,target:106,fee:.04};
    }
    assert.equal(v.execution,null);
    record({type:'answer',id:v.id,stage:v.stage,choice:p?'plan':'watch',why:'fixture',known:false,tf:15,plan:p,at:1});
    assert.equal(engine.frame(s,15).execution,null);
  }
  if(v.finished)break;
  record({type:'next'});
}
assert.equal(plans,30);
const all=[...v.history,v].filter(row=>row.execution);
assert.equal(all.length,30);
assert(all.every(row=>['miss','done','unclear'].includes(row.execution.state)));
const r=all.find(row=>row.id===6).execution;
assert.equal(r.events[0].i,145);assert.equal(r.state,'done');assert(Number.isFinite(r.fullR));
assert.deepEqual(engine.restore({format:B.fmt,ops}),s);
console.log('OK · 30 complete M1 windows, '+comparisons+' causal comparisons, 30 saved plans, full replay');
