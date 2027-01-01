'use strict';
// Снимок работы кода Светочки на поданных закрытых барах. При переносе сохраняется исходный момент события.
const fs=require('fs'),path=require('path');
const {Whole,deep}=require(path.resolve(process.argv[2],'tools/hq19/l1_4/source/variants.js'));
const inputs=JSON.parse(fs.readFileSync(0));
const result=inputs.map(([rows,t])=>{
 const x=new (t===0?Whole:deep(t/10))(),log=[];
 for(const r of rows){
  x.add(r);const e=x.log.at(-1);if(!e||e.at!==x.bars.length-1)continue;
  log.push([e.at,e.kind,e.k??null,e.price??null,e.from??null,e.line??null,e.hit??[]]);
 }
 return log;
});
console.log(JSON.stringify(result));
