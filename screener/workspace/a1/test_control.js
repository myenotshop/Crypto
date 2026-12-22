'use strict';
// Only our trusted standalone HTML. All test actions below are invented.
const fs=require('node:fs'),assert=require('node:assert/strict');
const B=require('./blind'),A=require('./detect'),F=require('./context'),sim=require('./execution');
const src=fs.readFileSync(process.argv[2],'utf8');
const raw=JSON.parse(src.split('const raw=').at(-1).split(', $=id=>')[0]);
const minutes=JSON.parse(src.split('mountBlind(raw,').at(-1).split(');')[0]);
const engine=B.make(raw,A,F,minutes),next={type:'next'};
const wrap=ops=>({format:B.fmt,ops});
const act=(v,choice,why='пример')=>({type:'manage',stage:'manage',minute:v.manageMinute,tf:15,id:v.id,at:1,choice,known:false,why});
const answer=(v,p=null)=>({type:'answer',stage:v.stage,tf:15,id:v.id,choice:p?'plan':'watch',plan:p,known:false,why:'пример',at:1});
const p={entry:103.147618,stop:99.493818,target:106.801418,half:null,fee:.04,policy:'fixed'};
const view=s=>engine.frame(s,15);
let s=engine.fresh(),seed=[];
while(view(s).stage!=='confirm'){
  let v=view(s),op=v.needs?answer(v):next;
  seed.push(op);s=engine.advance(s,op);
}
assert.equal(view(s).id,6);
const start=policy=>seed.concat(answer(view(s),{...p,policy}),next);
const expected={exit:0.055548,auto:-0.344507,reduce:-0.144480};
for(const choice of Object.keys(expected))for(const policy of ['fixed','unset','partial','free']){
  const ops=start(policy);
  let t=engine.restore(wrap(ops)),v=view(t);
  assert.equal(v.stage,'manage');assert.equal(v.manageMinute,150);
  for(const bad of [next,{type:'step'},answer(v),act(v,'fake'),act(v,'exit','  '),{...act(v,'keep'),minute:151}]){
    assert.throws(()=>engine.advance(t,bad));
  }
  const op=act(v,choice);ops.push(op);t=engine.advance(t,op);
  assert.throws(()=>engine.advance(t,op));
  assert.equal(view(t).execution.control.actual.events.length,1);
  assert.equal(view(t).execution.control.diff,null);
  for(let k=0;k<20&&view(t).stage!=='review';k++){
    let v=view(t);
    if(v.needs){
      assert.equal(choice,'reduce');assert.equal(v.manageMinute,165);
      assert.throws(()=>engine.advance(t,act(v,'reduce')));
      ops.push(act(v,'auto'));t=engine.advance(t,ops.at(-1));
    }
    ops.push(next);t=engine.advance(t,next);
  }
  assert.equal(view(t).stage,'review');
  let r=view(t).execution,c=r.control;
  assert.equal(+r.netR.toFixed(6),expected.auto);
  assert.equal(+c.actual.netR.toFixed(6),expected[choice]);
  assert.equal(c.compliance,choice==='auto'?'same':policy==='unset'?'unknown':policy==='free'||(policy==='partial'&&choice==='reduce')?'allowed':'outside');
  assert.equal(c.diff,c.actual.netR-r.netR);
  assert.deepEqual(engine.restore(wrap(ops)),t);
  assert.throws(()=>engine.extend(wrap(ops),wrap(ops.map(a=>a.plan?{...a,plan:{...a.plan,fee:.5}}:a))));
  assert.equal(view(t).history.filter(x=>x.id===6).length,0);
}
// End-of-minute boundaries. A manually requested exit cannot pre-empt a stop at the open.
for(let d of [-1,1]){
  const price=x=>100+d*x,plan={entry:100,stop:price(-2),half:price(2),target:price(4),fee:0};
  const run=(o,choice)=>sim.run(plan,d,100,[[0],[100,100,100,100],[price(o),price(o),price(o),price(o)]],15,3,[{minute:2,choice}]);
  assert.equal(run(-3,'exit').events.at(-1).kind,'stop');
  assert.equal(run(5,'exit').events.at(-1).kind,'target');
  assert.equal(run(3,'reduce').events.length,2);
  assert.equal(run(3,'exit').events.at(-1).part,.5);
  assert.equal(run(1,'exit').netR,.5);
}
let t=engine.fresh(),ops=[],questions=0,compares=0,reviews=0,plans=0;
const schedule=[];
for(let j=0;j<2400;j++){
  const v=view(t),d=v.side;
  if(v.needs){
    let op;
    if(v.stage==='manage'){
      questions++;
      assert.equal(v.execution.control.actual.state,'open');
      assert(v.execution.control.actual.events.every(e=>e.i<v.manageMinute));
      schedule.push([ops.length,t.t,v.id,v.manageMinute]);
      op=act(v,'keep');
    }else if(v.stage==='confirm'){
      plans++;
      let entry=v.local[d>0?1:0];
      op=answer(v,{entry,stop:entry-d*4,target:entry+d*4,half:null,fee:.04,policy:'free'});
    }else op=answer(v);
    ops.push(op);t=engine.advance(t,op);
  }
  if(v.stage==='review')reviews++;
  if(v.finished)break;
  let now=t.t;t=engine.advance(t,next);ops.push(next);assert(t.t>=now);
}
assert.equal(plans,30);assert(questions>0&&reviews>0);assert(view(t).finished);
assert.deepEqual(engine.restore(wrap(ops)),t);
assert.equal(new Set([...view(t).history,view(t)].map(r=>r.id)).size,120);
for(const row of [...view(t).history,view(t)]){
  if(!row.execution)continue;
  const c=row.execution.control;
  assert.equal(c.actual.state,row.execution.state);
  assert.equal(c.actual.netR,row.execution.netR);
}
// For every manual decision, deny all future minute reads on all six instruments.
let cutoff=0;
const guarded=Object.fromEntries(Object.entries(minutes).map(([k,rows])=>[k,new Proxy(rows,{
  get(target,key){if(/^\d+$/.test(key))assert(+k.split(':')[1]+Number(key)*60000<cutoff,'future M1 read');return target[key]}
})]));
const test=B.make(raw,A,F,guarded);
let pos=0,st=test.fresh(),ref=engine.fresh();
for(const [n,time,id,m] of schedule){
  cutoff=time;
  while(pos<n){st=test.advance(st,ops[pos]);ref=engine.advance(ref,ops[pos]);pos++}
  for(const tf of [15,60,240]){
    const actual=test.frame(st,tf);assert.equal(actual.id,id);assert.equal(actual.manageMinute,m);
    assert.deepEqual(actual,engine.frame(ref,tf));compares++;
  }
}
console.log('OK · independent M15 reference x 3, four policies, gap precedence, restore, immutable plan',{plans,questions,reviews,compares});
