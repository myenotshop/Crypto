'use strict';
const {validate,ratio,evaluate}=require('./plan-engine.js');
const assert=require('node:assert/strict');
const M=60000;
let n=0;
function eq(a,b){assert.equal(a,b);n++}
for(const side of [1,-1]){
  const val=x=>side===1?x:200-x;
  const p={start:0,side,ttl:30,low:side===1?99:100,high:side===1?100:101,trigger:100,stop:val(97),t1:val(104),t2:val(106),fee:.1};
  const bar=(i,o=99,h=102,l=98,c=100)=>[i*M,val(o),val(side===1?h:l),val(side===1?l:h),val(c),1];
  const rows=Array.from({length:5},(_,i)=>bar(i));
  function check(a,target,asOf=a.length*M,plan=p){eq(evaluate(plan,a,asOf).state,target)}
  check(rows,'wait'); // equality + earlier wicks
  rows[4]=bar(4,99,102,97,101);
  check(rows,'return');
  check(rows,'wait',5*M-1);
  check(rows,'expired',5*M,{...p,ttl:5});
  check(rows.slice(1),'wait',5*M,{...p,start:M});
  check([...rows,bar(5,101,102,100,101)],'touch');
  check([...rows,bar(5,101,102,96,100)],'cancel');
  check([...rows,bar(5,96,102,95,101)],'cancel');
  check([...rows,bar(5,98,102,98,99)],'jump');
  check([...rows,bar(5,101,104,100,102)],'unclear');
  check([...rows,bar(5,101,104,101,103)],'miss');
  check([bar(0,99,104,98,100)],'miss');
  check([bar(0,99,105,96,101)],'unclear');
  check([bar(0,99,102,97,100)],'wait');
  check([bar(0,99,102,96,101)],'cancel');
  check([...rows.slice(0,4),bar(4,99,102,96,101),bar(5,101,105,98,104)],'cancel');
  check([bar(0),bar(0)],'gap');
  check([bar(0),bar(2)],'gap',3*M);
  check([bar(0)],'gap',2*M);
  check([bar(0,98,93,92,94)],'gap');
  check([bar(0,NaN)],'gap');
  check([bar(0),bar(1,99,102,96,101)],'expired',2*M,{...p,ttl:1});
  eq(ratio(p,100,p.t1).toFixed(3),'1.258');
  for(const bad of [{start:1},{ttl:0},{fee:-1},{stop:100},{t2:p.t1},{low:102},{side:0},{trigger:NaN}]){
    assert.throws(()=>validate({...p,...bad}));n++;
  }
}
const strk={side:1,start:0,ttl:30,trigger:.05468,low:.0546,high:.05468,stop:.05419,t1:.05505,t2:.05555,fee:.1};
eq(ratio(strk,strk.high,strk.t1).toFixed(2),'0.58');
eq(ratio(strk,strk.high,strk.t2).toFixed(2),'1.50');
eq(ratio(strk,strk.low,strk.t1).toFixed(2),'0.85');
eq(ratio(strk,strk.low,strk.t2).toFixed(2),'1.93');
console.log(n,'checks OK');
