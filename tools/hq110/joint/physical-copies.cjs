'use strict';
// node physical-copies.cjs ROOT [--baseline]. Only synthetic records.
const a=require('node:assert/strict'),path=require('node:path');
const {inspect}=require(path.resolve(process.argv[2],'tools/hq110/joint/bridge.cjs'));
const baseline=process.argv[3]==='--baseline';
const result={cases:0,split:0,missingView:0,wrongCopies:0,missed:0,spurious:0,example:{}};
const ids=['a','b','c'],variants=[{id:'zero'},{id:'one'}];
const values=[undefined,false,0,'0',1];
for(const keys of ['xxx','xxy','xyx','xyy','xyz'])
for(const change of ['none','origin','offset','question'])
for(const controls of ['c','bc','a','ab']){
 const book=ids.map(id=>({id,origin:'a'.repeat(64),offset:7,question:1}));
 if(change!=='none')book[1][change]=change==='origin'?'b'.repeat(64):8;
 // A and C share a full address and opposite roles. B can differ on one field.
 const physical=change==='none'?ids:['a','c'];
 for(const x of values)for(const y of values)for(const z of values){
  const observations=ids.map((id,i)=>({id,group:id,situation:keys[i],control:controls.includes(id)}));
  [x,y,z].forEach((v,i)=>{if(v!==undefined)observations[i].value=v});
  const expected=observations.filter(o=>o.control&&physical.includes(o.id)&&o.value!==undefined&&
   observations.some(p=>!p.control&&physical.includes(p.id)&&p.value===o.value)).map(o=>o.id);
  if(result.cases++%2){observations.reverse();book.reverse()}
  const r=inspect({schema:'hq110.residual.input/2',observations,variants,
   groups:ids.map(id=>({id,seen:false})),answers:{zero:{a:0,b:0,c:0},one:{a:1,b:1,c:1}}},undefined,book);
  a.equal(r.report,null);a.equal(r.execution,false);a.equal(r.accepted,false);
  a.deepEqual(r.conflicts.filter(f=>f.leakage).map(f=>f.ids),[physical]);
  const split=change!=='none'&&(keys[1]===keys[0]||keys[1]===keys[2]);
  a.equal(r.keySplits.length,Number(split));
  if(split)result.split++;
  if(split&&!r.physicalDiagnostics)result.missingView++;
  const view=split?(r.physicalDiagnostics??r.blockedDiagnostics):r.blockedDiagnostics;
  const actual=view.copies;
  if(expected.join()!==actual.join()){
   result.wrongCopies++;
   for(const [kind,list,other] of [['missed',expected,actual],['spurious',actual,expected]]){
    const diff=list.filter(id=>!other.includes(id));
    result[kind]+=diff.length;
    if(diff.length)result.example[kind]??={keys,change,controls,values:[x,y,z].map(v=>v===undefined?'(missing)':v),expected,actual};
   }
  }
 }
}
console.log(JSON.stringify(result));
a.equal(result.cases,10000);a.equal(result.split,4500);
if(!baseline){a.equal(result.missingView,0);a.equal(result.wrongCopies,0)}
