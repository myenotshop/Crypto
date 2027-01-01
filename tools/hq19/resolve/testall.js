'use strict';
const {Paths}=require('./paths'),{AllPaths,key}=require('./allpaths');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const {Whole,deep}=require(path.resolve(process.argv[2],'tools/hq19/l1_4/source/variants.js'));
const stats=()=>({rows:0,maxStates:0,hidden:0,hiddenSeries:0,changed:0,open:0,closed:0,heldAtEnd:0,checked:0,limitTest:0});
function run(rows,C,S,name,cut=false){
 const pair=new Paths(C),all=new AllPaths(C),cap=new AllPaths(C,1),seen=[];
 let prev=false,missed=0;
 for(const [i,r] of rows.entries()){
  const a=all.add(r),b=pair.add(r),c=cap.add(r);
  const states=new Set(all.states.map(key));
  assert.equal(all.overflow,false);
  assert(states.has(key(pair.a))&&states.has(key(pair.b)));
  if(states.size>1)assert.equal(a.answer,null);
  if(c.status==='неполный перебор'){assert.equal(c.answer,null);S.limitTest++;}
  if(!b.answer)assert(!a.answer);
  if(!a.answer&&b.answer){
   if(!missed&&S.hiddenSeries<3)console.log('2 paths missed',name,i,'states',states.size,'from',a.since);
   missed++;S.hidden++;
  }
  if(prev)assert(!a.answer);
  if(!prev&&!a.answer)S.open++;
  if(a.converged)S.closed++;
  prev=states.size>1;
  for(const e of a.events||[a.answer.event]){
   if(e?.kind!=='продолжение')continue;
   const col=e.side===1?2:3;S.checked++;
   assert.equal(e.from,e.crossed.k);assert.equal(rows[e.from][col],e.line);
   assert.equal(e.line,e.crossed.price);assert.equal(e.end.price,rows[e.legEnd][col]);
   assert.equal(e.legMarker.k,e.legEnd);assert.equal(e.legMarker.at,i);
   if(e.legEnd!==e.recent.k)S.changed++;
   for(const t of [e.interval,e.end,e.recent,e.crossed])assert(t.known>=t.k&&t.known<=i);
   let hits=[];
   for(let j=e.crossed.known+1;j<=i;j++){
    const [,o,,,v]=rows[j];
    if(o!==v&&Math.max(e.side*(o-e.line),e.side*(v-e.line))>0)hits.push(j);
   }
   assert.equal(hits.length,3);assert.deepEqual(hits,e.hit);
  }
  S.rows++;S.maxStates=Math.max(S.maxStates,states.size);
  if(cut)seen.push(JSON.stringify(a));
 }
 if(prev)S.heldAtEnd++;
 if(missed)S.hiddenSeries++;
 if(cut)for(const stop of [rows.length>>1,rows.length-4]){
  const f=new AllPaths(C);
  for(let i=0;i<stop;i++)assert.equal(JSON.stringify(f.add(rows[i])),seen[i]);
 }
}
let S=stats();
for(const [name,rows] of JSON.parse(fs.readFileSync(0)))for(const t of [0,4,5,6,7]){
 const C=t?deep(t/10):Whole;
 run(rows,C,S,name+'/'+t,true);run(rows.map(([t,o,h,l,c])=>[t,-o,-l,-h,-c]),C,S,name+'/'+t+' mirrored',true);
}
console.log('5 views × 5 variants × 2 incl mirrors, 100 prefix checks',S);
assert.equal(S.open,S.closed+S.heldAtEnd);
S=stats();
let seed=11;const rnd=()=>(seed=seed*48271%2147483647)/2147483647;
for(let j=0;j<400;j++){let p=1000;const rows=Array.from({length:400},(_,i)=>{const o=p,c=p=Math.max(50,o+Math.round((rnd()-.5)*24));return [i,o,Math.max(o,c)+Math.round(rnd()*12),Math.max(1,Math.min(o,c)-Math.round(rnd()*12)),c]});run(rows,j%2?Whole:deep(.5),S,j)}
console.log('400 artificial × 400',S);assert.equal(S.open,S.closed+S.heldAtEnd);assert(S.limitTest>0&&S.maxStates>=3);
