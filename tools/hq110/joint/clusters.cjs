'use strict';
// node clusters.cjs ROOT PATH_TO_B96F7842 [--baseline]
// Preserve the ordinary projection. Contacts and independent support have a separate oracle.
const assert=require('node:assert/strict'),path=require('node:path');
const load=root=>require(path.resolve(root,'tools/hq110/joint/bridge.cjs')).inspect;
const test=load(process.argv[2]),prior=load(process.argv[3]);
const modes=['apart','declared','chain','overlap','controlGroup','point','alias','seen'];
function data(mode,owner,key,pos,q,reverse,add){
 const ids=['a','b','c','d','e'];
 const groups=ids.map(id=>({id,seen:mode==='seen'&&id==='a',dependsOn:[]}));
 if(mode==='declared')groups[0].dependsOn=['c'];
 if(mode==='chain'){groups[0].dependsOn=['c'];groups[2].dependsOn=['e','d']}
 if(mode==='controlGroup')groups[4].dependsOn=['b'];
 const w=mode==='overlap'?groups.map(({id},i)=>({id,asset:i%2?'X':'Y',start:i,end:i+5})):undefined;
 const o=[],book=[],answers={v0:{},v1:{}};
 function row(id,group,situation,offset,question,value,control){
  o.push({id,group,situation,value,control});
  book.push({id,origin:'a'.repeat(64),offset,question});
  answers.v0[id]=0;answers.v1[id]=1;
 }
 ids.slice(0,4).forEach((id,i)=>row('o'+id,id,mode==='alias'&&i===2?'a':id,mode==='point'&&i===2?0:i,i===2?3:1,i%2,false));
 if(add)row('ctrl',owner,key,pos,q,1,true);
 if(reverse){groups.reverse();book.reverse();o.reverse()}
 return [{schema:'hq110.residual.input/2',groups,observations:o,variants:[{id:'v0'},{id:'v1'}],answers},w,book];
}
function project(r){
 const {clusters,gaps,unexplained}=r.report;
 const name=c=>c.groups.filter(x=>x!=='e').sort().join('');
 const byId=id=>name(clusters.find(c=>c.id===id));
 const parts=clusters.filter(c=>c.observations).map(name).sort();
 const rejected=gaps.filter(g=>g.kind==='no-rule-cluster').map(g=>byId(g.address.cluster)).sort();
 assert.deepEqual(rejected,unexplained.byCluster.filter(c=>c.variants.noRule).map(c=>byId(c.cluster)).sort());
 return {parts,rejected};
}
function protection(r){
 const p=r.report;
 return {contacts:r.controlContacts,conflicts:r.conflicts,blocked:p===null,
 fresh:p&&p.clusters.filter(c=>c.fresh).flatMap(c=>c.groups).filter(x=>x!=='e').sort(),
 confirmed:p?.repeats.fresh.confirmed,byFresh:p?.distinguish.pairs.byFresh};
}
const out={checks:0,blocked:0,changed:0,rejections:0,shared:0,sharedChanged:0,sharedRejections:0};
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
let example;
for(const mode of modes){
 const before=prior(...data(mode,null,null,null,null,false,false)),ideal=project(before);
 assert.deepEqual(project(test(...data(mode,null,null,null,null,false,false))),ideal);
 for(const owner of ['a','b','e'])for(const key of ['a','b','x'])for(const pos of [0,1,5])for(const q of [1,2])for(const rev of [false,true]){
  const args=data(mode,owner,key,pos,q,rev,true),r=test(...args),base=prior(...args);
  out.checks++;
  assert.deepEqual(protection(r),protection(base));
  assert.equal(r.accepted,false);assert.equal(r.execution,false);
  assert.equal(r.report===null,pos!==5&&q===1);
  if(!r.report){assert.equal(r.conflicts[0].leakage,true);out.blocked++;continue}
  const after=project(r),changed=!eq(ideal.parts,after.parts),rejected=!eq(ideal.rejected,after.rejected);
  out.changed+=+changed;out.rejections+=+rejected;
  if(owner!=='e'){out.shared++;out.sharedChanged+=+changed;out.sharedRejections+=+rejected}
  if(rejected&&pos===5&&!example)example={mode,owner,key,pos,q,ideal,after};
 }
}
console.log(JSON.stringify({out,example}));
if(!process.argv.includes('--baseline')){assert.equal(out.changed,0);assert.equal(out.rejections,0)}
