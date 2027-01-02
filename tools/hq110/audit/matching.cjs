'use strict';
// Audit the addressing metric, never import or execute the learner.
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const root=process.argv[2],src=fs.readFileSync(path.join(root,'variants.js'),'utf8');
const docs=JSON.parse(fs.readFileSync(path.join(root,'points.json'),'utf8'));
assert.ok(src.includes('const near=(a,b)=>Math.abs(a-b)<=1;'));
assert.ok(src.includes('miss=want.filter(k=>![...got].some(g=>near(g,k)))'));
const count=(want,got)=>want.filter(k=>got.some(g=>Math.abs(g-k)<=1)).length;
// Maximum ordered one-to-one matches for equal tolerances on sorted scalar positions.
function unique(want,got){
 let i=0,j=0,n=0;
 while(i<want.length&&j<got.length){
  if(want[i]<got[j]-1)i++;
  else if(got[j]<want[i]-1)j++;
  else{i++;j++;n++}
 }
 return n;
}
const window=docs['02.4 рост'];
let exposed=0;
for(const [name,doc] of Object.entries(docs)){
 const frame=parseInt(doc.период)*(doc.период.endsWith('h')?36e5:6e4);
 const keys=doc.точки.map(t=>(Date.parse(t[1])-Date.parse(doc.начало))/frame);
 assert.ok(keys.every(Number.isInteger));
 assert.ok(Date.parse(doc.начало)<=Date.parse(window.начало)&&Date.parse(doc.конец)>=Date.parse(window.конец));
 for(let i=1;i<keys.length;i++)if(keys[i]-keys[i-1]===2){
   const want=keys.slice(i-1,i+1),got=[keys[i]-1];
   console.log(name,want,got,count(want,got),unique(want,got));
   assert.equal(count(want,got),2);assert.equal(unique(want,got),1);
   assert.equal(unique(want,want),2);assert.equal(unique(want,[]),0);
   exposed++;
 }
}
assert.equal(exposed,3);
assert.equal(unique([2,4],[1,2,3,4,5]),2);
console.log('overlapping charts:',Object.keys(docs).length,'vulnerable pairs:',exposed);
const labels=Object.values(docs).flatMap(d=>d.точки);
const address=new Set(labels.map(t=>t[1]+' '+t[2]));
assert.equal(labels.length,33);assert.equal(address.size,23);
assert.ok(Object.values(docs).every(d=>d.точки.every(x=>Date.parse(x[1])>Date.parse(d.начало))));
console.log('source rows',labels.length,'unique time-price pairs',address.size);
