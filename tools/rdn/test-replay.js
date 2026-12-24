'use strict';
const assert=require('node:assert/strict');
const {simulateLimit}=require('../../screener/workspace/plan-engine');
const a1=require('../../screener/workspace/a1/execution');
const M=60000;
for(const side of [1,-1]){
  const price=x=>side===1?x:200-x;
  const plan={side,start:0,ttl:30,fee:.2,low:100,high:100,
    stop:price(98),trigger:price(101),t1:price(105),t2:price(110)};
  const bar=(i,o=102,h=103,l=101,c=102)=>[i*M,price(o),price(side===1?h:l),price(side===1?l:h),price(c),1];
  const prefix=Array.from({length:6},(_,i)=>bar(i));
  const loss=bar(6,102,103,97,101),exact=bar(6,102,103,98,101),fill=bar(6,102,103,100,101);
  const win=bar(7,101,106,100,104),both=bar(7,101,106,96,104);
  const sim=(tail,asOf=(6+tail.length)*M,delay=1,p=plan)=>
    simulateLimit(p,prefix.concat(tail),asOf,{entry:100,delay});
  const expected=-2-(100+price(98))*.001;
  for(const b of [loss,exact]){
    const x=sim([b]);
    assert.equal(x.observer,b===loss?'cancel':'touch');
    assert.equal(x.net,expected);
    assert.equal(x.reason,'stop');
    assert.deepEqual(x.events.map(e=>e.kind),['entry','stop']);
    const control=a1.run({entry:100,stop:plan.stop,target:plan.t1,half:null,fee:.1},
      side,100,[prefix[5].slice(1,5),b.slice(1,5)],30,2);
    assert.equal(control.netR,expected/2);
  }
  assert.equal(sim([loss],7*M-1).state,'waiting');
  assert.equal(sim([loss],7*M,2).reason,'before-active');
  assert.equal(sim([loss],7*M,1,{...plan,ttl:6}).reason,'expired');
  assert.equal(sim([fill,win],8*M,1,{...plan,ttl:7}).net,5-(100+price(105))*.001);
  assert.equal(sim([fill]).state,'open');
  assert.equal(sim([fill,both]).reason,'exit-order');
  assert.equal(sim([fill,both]).possibleNet,expected);
  assert.equal(sim([bar(6,102,105,97)]).reason,'entry-order');
  assert.equal(sim([bar(6,102,105,97)]).net,null);
  assert.equal(sim([bar(6,97,103,96)]).reason,'gap-through-stop');
  assert.equal(sim([fill,bar(7,97,103,96)]).events[1].price,price(97));
  assert.equal(sim([bar(6,102,105,101),bar(7,102,103,97)]).reason,'target-first');
  assert.equal(sim([bar(6,99,102,98)]).observer,'jump');
  assert.equal(sim([bar(6,99,102,98)]).net,expected);
  assert.equal(sim([fill,bar(8)]).reason,'gap');
  assert.equal(sim([fill],8*M).state,'unknown');
  assert.equal(sim([fill,bar(7,102,99,101)]).reason,'bad-bar');
  assert.equal(sim([loss],5*M-1).confirmed,null);
  assert.equal(sim([loss],7*M,1,{...plan,trigger:price(103)}).state,'none');
  assert.throws(()=>sim([fill],7*M,-1));
  assert.throws(()=>simulateLimit(plan,prefix,6*M,{entry:101,delay:1}));
  console.log({side,observer:sim([loss]).observer,net:sim([loss]).net,checks:'OK'});
}
