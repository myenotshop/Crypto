'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {inspect}=require('./bridge.cjs'),{analyze}=require('../residual/residual.cjs');
const {contract}=require('./fixtures.cjs'),{oracle}=require('./oracle.cjs'),{cases,self}=require('./checks.cjs');
test('128 variants. Compare all pairs to independent set closure and counting',()=>{
 self();let compared=0;
 for(const input of cases()){
  const old=structuredClone(input),{report}=inspect(input),expected=oracle(input);
  const {classes,pairs}=report.distinguish;
  assert.equal(report.counts.clusters,expected.components);assert.equal(pairs.truncated,false);
  const rep=id=>classes.find(c=>c.includes(id))[0];
  for(const row of expected.pairs){
   const [a,b]=[rep(row.left),rep(row.right)].sort();
   const record=pairs.weak.find(p=>p.a===a&&p.b===b);
   if(a===b){assert.equal(row.hard+row.soft,0);assert.equal(record,undefined)}
   else{
    for(const key of ['hard','soft','unknown'])assert.equal(record[key].length,row[key]);
   }
   compared++;
  }
  assert.deepEqual(input,old);
 }
 assert.equal(compared,768);
});
test('One situation in two separate fresh groups must not buy two votes',()=>{
 const input=contract();
 for(const g of input.groups){g.dependsOn=[];g.seen=false}
 for(const o of input.observations)o.situation='one';
 const old=analyze(input);assert.equal(old.counts.situations,1);assert.equal(old.distinguish.pairs.byFresh[2],2);
 const {report,links}=inspect(input);
 assert.equal(links.length,1);assert.equal(report.counts.clusters,1);assert.deepEqual(report.distinguish.pairs.byFresh,{1:3});
 input.groups[0].seen=true;
 assert.deepEqual(inspect(input).report.distinguish.pairs.byFresh,{0:3});
});
test('Overlapping asset windows and absent evidence. Never award a pass',()=>{
 const c=contract();c.groups[1].dependsOn=[];
 const windows=[{id:'seen',asset:'x',start:0,end:12},{id:'detail',asset:'x',start:1,end:2}];
 const z=inspect(c,windows);assert.equal(z.links[0].reason,'overlap');
 assert.equal(z.report.counts.clusters,1);assert.equal(z.report.counts.valued,0);
 assert.equal(z.report.counts.independent,0);assert.equal(z.report.distinguish.classes.length,3);
 assert.equal(z.accepted,false);assert.equal(z.execution,false);
 assert.throws(()=>inspect(c,windows.slice(1)));
});
test('Independent finding omitted from the language and unused source stay visible',()=>{
 const c=contract();c.sources.push({id:'unused'});
 Object.assign(c.observations[0],{value:'not_explained',terms:['outside'],independent:true,observer:'other'});
 const {report}=inspect(c);
 assert.equal(report.outside.list.length,1);
 assert.equal(report.unexplained.list.length,1);
 assert.ok(report.gaps.some(g=>g.address.source==='unused'||g.address.sources?.includes('unused')));
});
test('Missing, withheld, opposite and controlled answers are not interchangeable',()=>{
 const c=contract();
 for(const o of c.observations)o.value=false;
 for(const row of Object.values(c.answers)){row.conf=null;row.day=true;delete row.tick}
 const {report}=inspect(c);
 assert.deepEqual(report.unexplained.list.map(r=>r.kind).sort(),['contradicted','silent']);
 assert.equal(report.unexplained.undetermined.length,1);
 c.observations[1].control=true;
 assert.equal(inspect(c).report.unexplained.list.length,1);
});
