'use strict';
// Контроль разногласий преподавателей на открытых примерах. Никаких ключей, весов и отбора заданий.
const {AllPaths}=require('./allpaths'),fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const {Whole,deep}=require(path.resolve(process.argv[2],'tools/hq19/l1_4/source/variants.js'));
const readings=[0,4,5,6,7];
function setup(start){
 const sets=[];
 for(const t of readings)for(const first of [false,true])for(const any of [false,true]){
  const B=t?deep(t/10):Whole;
  const C=class extends B{constructor(){super({first,any});}};
  sets.push({start,t,first,any,p:new AllPaths(C,1024,true)});
 }
 return sets;
}
function answer(c){
 const stamp=x=>x?[c.bars[x.k][0],x.price]:null;
 const line=x=>x?[stamp(x),c.bars[x.since][0],x.hit.map(i=>c.bars[i][0])]:null;
 const g=c.legs.at(-1),e=c.log.at(-1);
 return [c.side,c.direction(),line(c.lead),line(c.guard),g&&[stamp(g.begin),stamp(g.end),stamp(g.pull)],e&&[e.kind,c.bars[e.at][0]]];
}
console.log('name bars versions anyBranch directionDiff levelDiff lastLegDiff held maxStates');
for(const [name,rows,start] of JSON.parse(fs.readFileSync(0))){
 const sets=[...setup(rows[0][0]),...setup(start)];
 assert(rows[0][0]<start&&rows.some(r=>r[0]===start));
 let total=0,branch=0,dir=0,line=0,leg=0,held=0,max=0;
 for(const row of rows){
  let pending=false;const answers=[];
  for(const {start:from,p} of sets){
   if(row[0]<from)continue;
   const r=p.add(row);
   assert(!p.overflow);
   if(row[0]<start)continue;
   max=Math.max(max,p.states.length);
   if(!r.answer||p.states.some(c=>c.guard?.short))pending=true;
   for(const c of p.states)answers.push(answer(c));
  }
  if(row[0]<start)continue;
  const diff=(a,b)=>new Set(answers.map(x=>JSON.stringify(x.slice(a,b)))).size>1;
  total++;branch+=pending;dir+=diff(0,2);line+=diff(2,4);leg+=diff(4,5);held+=pending||diff(0,6);
 }
 console.log(name,total,sets.length,branch,dir,line,leg,held,max);
}
