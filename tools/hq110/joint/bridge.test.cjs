'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {inspect}=require('./bridge.cjs'),{analyze}=require('../residual/residual.cjs');
const {contract}=require('./fixtures.cjs'),{oracle}=require('./oracle.cjs'),{cases,self}=require('./checks.cjs');
const inventory=c=>c.observations.map(o=>({id:o.id,origin:'b'.repeat(64),offset:42,question:1}));
const agree=c=>{for(const a of Object.values(c.answers))a.conf=a.day=a.tick};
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
 // In v1 the historical test reproduced two false votes. Under v2 the answers are unstable.
 const raw=analyze(input);assert.equal(raw.counts.situations,1);assert.equal(raw.counts.clusters,1);
 assert.equal(raw.repeats.unstable,1);assert.equal(raw.counts.unstableAnswers,12);
 assert.deepEqual(raw.distinguish.pairs.byFresh,{});
 // In this historical fixture one variant supplies different values for the same question.
 assert.equal(inspect(input).report,null);
 agree(input);
 assert.deepEqual(analyze(input).distinguish.pairs.byFresh,{1:3});
 const {report,links}=inspect(input,undefined,inventory(input));
 assert.equal(links.length,1);assert.equal(report.counts.clusters,1);assert.deepEqual(report.distinguish.pairs.byFresh,{1:3});
 input.groups[0].seen=true;
 assert.deepEqual(analyze(input).distinguish.pairs.byFresh,{0:3});
 assert.deepEqual(inspect(input,undefined,inventory(input)).report.distinguish.pairs.byFresh,{0:3});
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

test('A repeated situation with conflicting targets or control reuse freezes the table',()=>{
 const c=contract(),[a,b,d]=c.observations;
 a.situation=' cafe\u0301 ';d.situation='caf\u00e9';
 agree(c);a.value=false;d.value=0;
 const frozen=structuredClone(c),r=inspect(c);
 assert.deepEqual(c,frozen);
 assert.deepEqual(r.conflicts,[{situation:'label:caf\u00e9',ids:['conf','tick'],disagree:true,leakage:false,divergent:[]}]);
 assert.equal(r.report,null);assert.equal(r.accepted,false);
 c.observations.reverse();assert.deepEqual(inspect(c).conflicts,r.conflicts);
 d.value=false;assert.equal(inspect(c).report.counts.valued,2);
 delete d.value;assert.equal(inspect(c).report.counts.valued,1);
 d.control=true;const z=inspect(c);
 assert.equal(z.report,null);assert.equal(z.conflicts[0].leakage,true);
 b.value=null;assert.throws(()=>inspect(c));
});
test('All typed pairs, separated and touching groups, and late dissent after two identical answers',()=>{
 const values=[undefined,false,true,0,1,'0','1',''];
 for(const x of values)for(const y of values)for(const same of [true,false]){
  const c=contract();agree(c);
  for(const [i,o] of c.observations.entries()){
   o.situation='a';if(same)o.group='seen';
   if((i===2?y:x)!==undefined)o.value=i===2?y:x;
  }
  const blocked=x!==undefined&&y!==undefined&&x!==y;
  const r=inspect(c);assert.equal(r.report===null,blocked);
  assert.equal(r.conflicts.length,Number(blocked));
 }
});

test('Omitted or misleading display keys never grant freshness, external identity can link aliases',()=>{
 const c=contract();agree(c);const book=inventory(c);
 for(const g of c.groups){g.dependsOn=[];g.seen=false}
 c.groups[0].seen=true;
 for(const name of ['One','ONE','1','001','a\\u200b','а','e','ё',undefined]){
  for(const o of c.observations)o.situation=o.group==='seen'?'one':name;
  for(const records of [[],book.slice(2),book]){
   const z=inspect(c,undefined,records);
   assert.deepEqual(z.report.distinguish.pairs.byFresh,{0:3});
   assert.equal(z.unverified.length,3-records.length);
  }
 }
 for(const invalid of [[book[0],book[0]],[{...book[0],origin:'one'}],[{...book[0],question:-1}],
  [{...book[0],id:'no_id'}],[{...book[0],extra:true}]])assert.throws(()=>inspect(c,undefined,invalid));
});
test('Repeated v2 key across independent positions, variant mismatch, control contamination and missing value',()=>{
 const c=contract();agree(c);const book=inventory(c);
 for(const g of c.groups){g.dependsOn=[];g.seen=false}
 for(const o of c.observations)o.situation='1';
 book[2].offset++;const check=()=>inspect(c,undefined,book);
 assert.deepEqual(check().report.distinguish.pairs.byFresh,{0:3});
 assert.equal(check().keySplits.length,1);
 c.observations[2].situation='other';
 assert.deepEqual(check().report.distinguish.pairs.byFresh,{2:3});
 c.observations[2].situation='1';
 book[2].offset--;c.answers.v0.tick=null;
 assert.deepEqual(check().conflicts[0].divergent,['v0']);
 assert.equal(check().report,null);delete c.answers.v0.tick;
 assert.equal(check().report.counts.missingAnswers,1);
 c.observations[2].control=true;assert.equal(check().report,null);
});
