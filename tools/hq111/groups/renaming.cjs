'use strict';
// node renaming.cjs ROOT
const a=require('node:assert/strict'),path=require('node:path');
const {inspect}=require(path.resolve(process.argv[2],'tools/hq110/joint/bridge.cjs'));
function trace(ctrl,withControl,reverse){
 const groups=['d','e','f',ctrl].map(id=>({id,seen:false}));
 groups[0].dependsOn=['e'];
 const t={schema:'hq110.residual.input/2',variants:[{id:'zero'},{id:'one'}],groups,
  observations:[],answers:{zero:{},one:{}}},book=[];
 for(const [i,id] of ['d','e','f',ctrl].entries()){
  if(i===3&&!withControl)continue;
  t.observations.push({id,group:id,situation:['k','m','n','k'][i],...(i===3?{control:true}:{value:i===1?1:0})});
  t.answers.zero[id]=0;t.answers.one[id]=1;
  book.push({id,origin:'abcc'[i].repeat(64),offset:7,question:i===3?2:1});
 }
 if(reverse){groups.reverse();t.observations.reverse();book.reverse()}
 const r=inspect(t,undefined,book);
 a.equal(r.accepted,false);a.equal(r.execution,false);
 const gaps=r.report.gaps.filter(g=>g.kind==='no-rule-cluster');
 a.equal(gaps.length,1);
 a.equal(r.report.unexplained.variants.noRule,true);
 a.ok(r.report.unexplained.byGroup.every(g=>!g.variants.noRule));
 const cluster=r.report.clusters.find(c=>c.id===gaps[0].address.cluster);
 if(withControl)a.equal(cluster.fresh,false);
 const members=t.observations.filter(o=>!o.control&&cluster.groups.includes(o.group)).map(o=>o.id).sort();
 return {warning:gaps[0].id,members};
}
for(const id of ['a','z']){
 const before=trace(id,false,false),after=trace(id,true,false);
 a.deepEqual(before,trace(id,false,true));a.deepEqual(after,trace(id,true,true));
 a.deepEqual(before,{warning:'N:d',members:['d','e']});
 a.deepEqual(after,{warning:id==='a'?'N:a':'N:d',members:['d','e','f']});
 console.log(JSON.stringify({id,before,after}));
}
