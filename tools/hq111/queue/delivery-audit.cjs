'use strict';
// Count only receipts of a particular recorded envelope. Outside this
// experiment the recipient and its own durable log must be verified separately.
const assert=require('node:assert/strict');
const timestamp=x=>Number.isSafeInteger(x)&&x>=0&&!Object.is(x,-0);
const token=s=>typeof s==='string'&&/^[a-z][a-z_0-9]{0,47}$/.test(s);
function tally(issued,acks,cutoff){
 assert.ok(timestamp(cutoff));
 const byKey=new Map(),delivered=new Set();
 let duplicates=0;
 for(const record of issued){
  const {receipt,id,destination,at}=record;
  assert.ok(token(id)&&token(destination)&&timestamp(at)&&at<=cutoff);
  assert.ok(typeof receipt==='string'&&/^[a-f0-9]{64}$/.test(receipt)&&!byKey.has(receipt));
  byKey.set(receipt,{id,destination,at});
 }
 for(const {receipt,id,destination,at} of acks){
  const r=byKey.get(receipt);
  assert.ok(r&&r.id===id&&r.destination===destination&&timestamp(at)&&r.at<=at&&at<=cutoff);
  if(delivered.has(receipt))duplicates++;
  delivered.add(receipt);
 }
 return {recorded:byKey.size,confirmed:delivered.size,unknown:byKey.size-delivered.size,duplicates,
         humanViewed:null,execution:false,accepted:false};
}
module.exports={tally};
