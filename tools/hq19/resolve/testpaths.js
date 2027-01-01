'use strict';
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const {Paths,state}=require('./paths'),{separate}=require('./anchors');
const {Whole,deep}=require(path.resolve(process.argv[2],'tools/hq19/l1_4/source/variants.js'));
function run(rows,Base,stats,tell){
 const pair=new Paths(Base),ref=new (separate(Base))(),records=[],arr=[];let wait=false;
 for(const [i,r] of rows.entries()){
  const answer=pair.add(r);ref.add(r);
  const {a,b}=pair,split=JSON.stringify(state(a))!==JSON.stringify(state(b));
  const held=answer.status==='спорно';
  assert(!split||held);assert(!wait||held);assert.equal(answer.answer===null,held);
  if(held&&!wait){stats.open++;arr.push([i,null]);}
  if(held&&!split){stats.closed++;arr.at(-1)[1]=i;}
  wait=split;
  for(const e of held?[answer.moved,answer.initial]:[answer.answer.event]){
   if(!e)continue;
   if(held)stats.uncertainEvents++;
   if(e.kind!=='продолжение')continue;
   stats.conf++;
   const col=e.side===1?2:3;
   assert.deepEqual(e.crossed.k,e.from);assert.equal(e.crossed.price,e.line);
   assert.equal(rows[e.from][col],e.line);assert.equal(e.legEnd,e.legMarker.k);
   assert.equal(e.legMarker.at,i);assert(e.legEnd<e.k);
   assert.equal(e.end.price,rows[e.legEnd][col]);
   for(const t of [e.interval,e.end,e.recent,e.crossed])assert(t.known>=t.k&&t.known<=i);
   let expected=[];
   for(let j=e.crossed.known+1;j<=i;j++){
    const [,o,,,c]=rows[j];
    if(o!==c&&Math.max(e.side*(o-e.line),e.side*(c-e.line))>0)expected.push(j);
   }
   assert.deepEqual(expected,e.hit);assert.equal(expected.length,3);
   if(e.end.k!==e.recent.k){stats.changed++;assert(held);}
  }
  if(held||answer.answer.event)records.push(JSON.stringify(answer));
 }
 if(wait)stats.unresolved++;
 assert.deepEqual(pair.a.log.map(({interval,crossed,end,recent,lineStatus,...x})=>x),ref.log.map(({lineStatus,...x})=>x));
 if(tell)tell(arr,pair);
 return records;
}
const stats=()=>({open:0,closed:0,unresolved:0,uncertainEvents:0,conf:0,changed:0});
let S=stats();
for(const [name,rows] of JSON.parse(fs.readFileSync(0))){
 for(const t of [0,4,5,6,7]){
  const C=t?deep(t/10):Whole;
  const out=run(rows,C,S,(arr,pair)=>{
   const tm=k=>k==null?'…':new Date(rows[k][0]).toISOString().slice(0,16);
   if(arr.length)console.log(name,t,arr.map(([j,k])=>tm(j)+' → '+tm(k)).join(', '));
   if(name==='BTC8'&&t===5)for(const c of [pair.a,pair.b]){
    const e=c.log.find(x=>x.kind==='продолжение'&&tm(x.at).startsWith('2023-06-15'));
    assert(e);console.log('BTC8',tm(e.from),e.line,tm(e.crossed.known),tm(e.end.k),tm(e.end.known),tm(e.k),e.hit.map(tm));
   }
  });
  for(const end of [rows.length>>1,rows.length-3]){
   assert.deepEqual(run(rows.slice(0,end),C,stats()),out.filter(r=>JSON.parse(r).at<end));
  }
  run(rows.map(([t,o,h,l,c])=>[t,-o,-l,-h,-c]),C,S);
 }
}
console.log('5 views × 5 variants × 2 incl mirrors / 50 prefix checks',S);
S=stats();
let seed=11;const rnd=()=>(seed=seed*48271%2147483647)/2147483647;
for(let j=0;j<400;j++){let p=1000;const rows=Array.from({length:400},(_,i)=>{const o=p,c=p=Math.max(50,o+Math.round((rnd()-.5)*24));return [i,o,Math.max(o,c)+Math.round(rnd()*12),Math.max(1,Math.min(o,c)-Math.round(rnd()*12)),c]});run(rows,j%2?Whole:deep(.5),S)}
console.log('400 artificial × 400',S);assert(S.closed&&S.unresolved&&S.changed&&S.open===S.closed+S.unresolved);
