'use strict';
const test=require('node:test'),a=require('node:assert/strict'),{requests}=require('./request.cjs');
const {open}=require('./learner.cjs');
test('Only pending learning measurements are requested. Receipt, partial fills and closed rows matter',()=>{
 const features=['one','two'],m=open(features,{features,sources:['sensor']});
 const q={kind:'observe',at:1,available:1,id:'first',family:'f',skill:'sample',split:'learn',x:{one:null,two:null}};
 m.append(q);const first=m.head();
 m.append({...q,at:2,id:'probe',family:'g',split:'probe'});
 const read=()=>requests(m.save(),m.head());
 a.deepEqual(read(),[{id:'first',field:'one'},{id:'first',field:'two'}]);
 a.throws(()=>requests(m.save(),first));
 m.append({kind:'measure',id:'first',field:'one',available:3,at:3,source:'sensor',value:0});
 a.deepEqual(read(),[{id:'first',field:'two'}]);
 m.append({kind:'feedback',id:'first',at:4,source:'sensor',y:0});
 a.deepEqual(read(),[]);
 const bare=open(features);a.throws(()=>requests(bare.save(),bare.head()));
});
test('All 128 worlds, both measurement paths, causal comparisons including conflicting controls',()=>{
 const rows=require('./recovery.cjs').collect();a.deepEqual(rows,require('./recovery.json'));
 for(const r of rows){
  a.equal(r.received,192);a.equal(r.requestedPerArm,192);a.equal(r.compared,2048);a.equal(r.different,0);
 }
});
