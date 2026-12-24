'use strict';
const test=require('node:test'), assert=require('node:assert/strict');
const {cost,noRecall,sweep}=require('./sweep');
const fs=require('node:fs'), z=require('node:zlib');
const sample=JSON.parse(z.gunzipSync(fs.readFileSync('strk.json.gz')));
const book=[['book',1020,1000,[[100,8],[99,4]],[[101,9],[102,2]]],
            ['book',1620,1600,[[103,10]],[[104,10]]]];
const row=side=>({rule:{side,qty:10},variants:{A:{decision:{action:'send'},arrival:1000,model_cancel:{r:1300}}}});
test('time and depth must cover both sides',()=>{
  assert.equal(cost(book,999,true,1),null);
  assert.equal(cost(book,1501,false,1),null);
  assert.equal(cost(book,1500,false,10),998n);
  assert.equal(cost(book,1000,true,10),1011n);
  assert.equal(cost(book,1000,true,12),null);
});
test('unrecalled order pays costs and both sides of spread',()=>{
  const long=noRecall(book,'A',row(1));
  const short=noRecall(book,'A',row(-1));
  assert.equal(long.quick,(-13-2009*0.0004)/1e6);
  assert.equal(short.quick,long.quick);
  assert.ok(long.delayed>0 && short.delayed<0);
});
test('insufficient book is unknown',()=>{
  assert.deepEqual(noRecall([],'A',row(1)),{quick:null,delayed:null});
});
test('observed counterexample with an intermediate offset',()=>{
  const x=sweep(sample,1700,1700);
  assert.equal(x.cancellations.length,1);
  const f=x.cancellations[0];
  assert.equal(f.k,'A');
  assert.equal(f.quick,-0.05862);
  assert.ok(f.hit<f.sent && f.sent<f.arrival && f.arrival<f.observed);
});
