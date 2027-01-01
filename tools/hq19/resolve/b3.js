'use strict';
// Уже раскрытый пример линии после слома. Только проверка развилки, вне авторской выборки и вне баллов.
const path=require('path'),assert=require('node:assert/strict');
const {AllPaths}=require('./allpaths'),root=path.resolve(process.argv[2]);
const {Whole,deep}=require(root+'/tools/hq19/l1_4/source/variants.js');
const raw=require(root+'/screener/core/lesson1.b3.json').свечи.map((r,i)=>[i,...r]);
for(const rows of [raw,raw.map(([t,o,h,l,c])=>[t,-o,-l,-h,-c])]){
 const all=[];
 for(const t of [0,4,5,6,7])for(const first of [false,true])for(const any of [false,true]){
  const B=t?deep(t/10):Whole;
  const C=class extends B{constructor(){super({first,any});}};
  all.push([new AllPaths(C,1024,true),new AllPaths(C,1024,false)]);
 }
 const found=[],leak=[];
 for(const r of rows){
  const checks=all.map(([p,q])=>{
   const a=p.add(r),b=q.add(r);
   assert(!p.overflow&&!q.overflow);
   const flag=p.states.some(c=>c.guard?.short);
   if(flag)assert(!a.answer);
   return [flag,flag&&b.answer!=null];
  });
  if(checks.some(x=>x[0]))found.push(r[0]);
  if(checks.some(x=>x[1]))leak.push(r[0]);
 }
 console.log(rows===raw?'YGG':'mirror',rows.length,'bars. B3 dispute',found.length,'from',found[0],'through',found.at(-1),'missed with B3 off',leak.length);
 assert(found.length&&leak.length);
}
