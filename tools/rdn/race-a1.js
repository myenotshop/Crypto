'use strict';
// What if the position changes AFTER the second snapshot? Hypothetical venue
// semantics. Never use this model as a guarantee about an exchange.
const assert=require('node:assert/strict'),{open}=require('./auto-a'),{setup,request}=require('./retry-case');
const rows=[];
for(const side of [1,-1])for(const filled of [0,20]){
  const db=open(':memory:',{simulatedRetry:'A1'}),z=setup(db,{side,late:0});
  const r=request(z,{n:filled}),a=db.retry(r,'A1'),q=60-filled;
  assert.equal(a.qty,q);assert.equal(a.reduceOnly,true);
  for(const [event,own,other] of [
    ['unchanged',q,0],['late_fill',q-10,0],['manual_flat',0,0],
    ['manual_reopen',0,q],['flipped',0,-q],['mixed',q-20,20]]){
    const remaining=own+other;
    // All counts below use the direction of the original position.
    const reduceFill=Math.min(Math.max(remaining,0),q);
    const unrestrictedAfter=remaining-q,reduceAfter=remaining-reduceFill;
    const possibleOtherFill=Math.min(Math.max(other,0),reduceFill);
    const conditionalFill=event==='unchanged'?q:0; // ideal atomic owner+version predicate
    assert.ok(Math.abs(reduceAfter)<=Math.abs(remaining));
    assert.ok(conditionalFill<=own);
    assert.equal(db.retry(r,'A1').decision,'hold');
    rows.push({side,filled,requested:q,event,own,other,unrestrictedAfter,reduceFill,reduceAfter,
      possibleOtherFill,conditionalFill});
  }
  db.close();
}
console.log(JSON.stringify({kind:'hypothetical venue, no API',rows},null,1));
