'use strict';
// Контроль ранее открытого points.json. Синтетика проверяет только ёмкость назначения.
const fs=require('node:fs'),A=require('node:assert/strict');
const {inspect}=require('./inspect.cjs'),{match}=require('./match.cjs');
const report=inspect(JSON.parse(fs.readFileSync(process.argv[2],'utf8')));
A.deepEqual(report.summary,{figures:4,rows:33,distinctTimePrice:23,distinctTimePriceRole:25,
 unresolvedAddress:0,zero:0,unknownAvailability:33,overlappingPairs:3,groups:1});
A.deepEqual(report.overlaps.map(p=>[p.figure,p.targets,p.common]),[
 ['02.4 снижение',[170,172],[171,171]],['02.5 рост',[227,229],[228,228]],['02.5 снижение',[167,169],[168,168]]
]);
const synthetic=[];
for(const {figure,targets,common} of report.overlaps){
 const want=targets.map((k,i)=>({id:'w'+i,k,role:'HL',price:1,knownAt:0}));
 const got=[{id:'g',k:common[0],role:'HL',price:1,knownAt:0,at:0}];
 const old=want.filter(a=>got.some(b=>Math.abs(a.k-b.k)<=1)).length;
 const pairs=match(want,got,{asOf:0}).pairs.length;
 A.equal(old,2);A.equal(pairs,1);
 synthetic.push({figure,targets,k:common[0],old,pairs});
}
console.log(JSON.stringify({summary:report.summary,synthetic},null,2));
