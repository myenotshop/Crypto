'use strict';
const a=require('node:assert/strict'),test=require('node:test');
const {inspect}=require('./bridge.cjs'),{make}=require('./independence.cjs');
function sample(){
 const c=make(['k','k','z'],[false,false,false],0);
 c.observations[0].value=0;c.observations[1].value=1;
 const book=c.observations.map(({id},i)=>({id,origin:'abc'[i].repeat(64),offset:7,question:1}));
 return [c,book];
}
test('Key contradicts the inventory. Keep the dispute, avoid a false rejection, protect unrelated support',()=>{
 for(const known of [true,false])for(const unstable of [true,false])for(const reverse of [true,false]){
  const [c,book]=sample();c.groups[0].seen=known;
  if(unstable)c.answers.zero.o1=1;
  const split={label:'k',addresses:structuredClone(book.slice(0,2))};
  if(reverse){book.reverse();c.observations.reverse();c.groups.reverse()}
  const before=structuredClone([c,book]),r=inspect(c,undefined,book);
  a.deepEqual([c,book],before);a.deepEqual(r.keySplits,[split]);
  a.deepEqual(r.report.clusters.filter(g=>g.fresh).map(g=>g.groups),[['g2']]);
  a.deepEqual(r.report.distinguish.pairs.byFresh,{1:1});
  a.equal(r.report.unexplained.variants.noRule,false);
  a.equal(r.report.repeats.conflicts,1);a.equal(r.report.repeats.unstable,+unstable);
  a.ok(r.inputDiagnostics.gaps.some(g=>g.id==='C:k'));
  a.equal(r.inputDiagnostics.gaps.some(g=>g.id==='A:k'),unstable);
  a.equal(r.accepted,false);a.equal(r.execution,false);
 }
});
test('Aliases propagate holds through positions, dependencies and overlapping windows',()=>{
 for(const mode of ['alias','dependency','overlap','different question','different spelling']){
  const [c,b]=sample();let w;
  if(mode==='alias')b[2].origin=b[1].origin;
  if(mode==='dependency')c.groups[2].dependsOn=['g0'];
  if(mode==='overlap')w=c.groups.map(({id},i)=>({id,asset:i===1?'B':'A',start:i,end:4+i}));
  if(mode==='different question'){b[2].origin=b[1].origin;b[2].question++}
  if(mode==='different spelling'){c.observations[0].situation=' e\u0301 ';c.observations[1].situation='é';c.groups[2].dependsOn=['g1']}
  const r=inspect(c,w,b);
  a.equal(r.keySplits.length,1);a.equal(r.report.repeats.fresh.confirmed,0);
  a.equal(r.report.repeats.conflicts,1);a.equal(r.report.unexplained.variants.noRule,false);
 }
});
test('Different numbered questions never compare targets. Withhold conflicting declarations including aliases',()=>{
 const [c,b]=sample();b[1].question=2;b[2].origin=b[0].origin;c.observations[2].value=0;
 const r=inspect(c,undefined,b);
 a.deepEqual(r.withheldTargets,['o0','o1','o2']);
 a.equal(r.report.repeats.conflicts,0);a.equal(r.report.unexplained.variants.noRule,false);
 a.equal(r.report.counts.valued,0);a.equal(r.report.repeats.fresh.confirmed,0);
 a.ok(r.inputDiagnostics.gaps.some(g=>g.id==='C:k'));
 c.observations[2].value=1;
 const z=inspect(c,undefined,b);a.equal(z.report,null);a.equal(z.conflicts[0].disagree,true);
 c.observations[2].value=0;c.observations[1].situation='other';b[1].origin=b[0].origin;
 const u=inspect(c,undefined,b);a.deepEqual(u.withheldTargets,[]);a.equal(u.report.counts.valued,3);
 a.equal(u.report.repeats.fresh.confirmed,1);
});
test('Control values are synthetic. Same point leakage still blocks. Preserve copies and control answer differences',()=>{
 for(const exact of [false,true])for(const copy of [false,true])for(const differingAnswer of [false,true]){
  const [c,b]=sample();c.observations[1].control=true;
  if(exact)b[1].origin=b[0].origin;
  if(copy)c.observations[1].value=0;
  if(differingAnswer)c.answers.one.o1=0;
  const r=inspect(c,undefined,b);
  a.deepEqual(r.inputDiagnostics.copies,copy?['o1']:[]);
  a.deepEqual(r.inputDiagnostics.control[0].hard,differingAnswer?['one']:[]);
  a.equal(r.inputDiagnostics.gaps.some(g=>g.id==='P:k'),copy||differingAnswer);
  if(exact){
   a.equal(r.report,null);a.equal(r.conflicts[0].leakage,true);
   a.equal(r.conflicts[0].disagree,false);a.deepEqual(r.conflicts[0].divergent,[]);
   a.deepEqual(r.blockedDiagnostics.copies,copy?['o1']:[]);
  }else{
   a.deepEqual(r.report.controls.copies,copy?['o1']:[]);
   a.equal(r.report.controls.valued,copy?0:1);a.equal(r.report.repeats.fresh.confirmed,1);
  }
 }
 const [c,b]=sample();c.observations[0].control=c.observations[1].control=true;
 b[1].origin=b[0].origin;c.answers.zero.o1=1;
 const t=inspect(c,undefined,b);a.deepEqual(t.conflicts,[]);
 a.deepEqual(t.report.repeats.control[0].hard,['zero']);
});
test('Blocked report retains R and S without offering a second verdict or a score',()=>{
 for(const partial of [false,true]){
  const [c,b]=sample();c.sources=[{id:'unused'}];c.observations[2].value=2;
  if(partial)b.splice(1,1);else b[1].origin=b[0].origin;
  const r=inspect(c,undefined,b);a.equal(r.report,null);
  for(const d of [r.inputDiagnostics,r.blockedDiagnostics]){
   a.ok(d.gaps.some(g=>g.id==='R:o2'));a.ok(d.gaps.some(g=>g.id==='S:unused'));
   a.ok(!d.gaps.some(g=>g.kind.startsWith('no-rule')));
   for(const name of ['distinguish','unexplained','accepted','execution','clusters'])a.ok(!Object.hasOwn(d,name));
  }
 }
});
test('Preserve similar raw keys, original declarations and unconfirmed factors across an incomplete inventory',()=>{
 const [c,b]=sample();
 c.observations[0].situation='18.06';c.observations[1].situation='18.6';
 delete c.observations[2].situation;
 c.groups[0].dependsOn=['g1','g2'];c.options={minClusters:1};
 c.variants.forEach((v,i)=>v.factors={f:i});
 const r=inspect(c,undefined,b.slice(0,1)),d=r.inputDiagnostics;
 a.ok(d.issues.some(i=>i.code==='similarSituations'));
 a.equal(d.claims.declared,1);a.equal(d.claims.unkeyed.length,1);
 a.ok(d.gaps.some(g=>g.kind==='factor-unconfirmed'));
 a.equal(r.report.repeats.fresh.confirmed,0);a.deepEqual(r.unverified,['o1','o2']);
});
