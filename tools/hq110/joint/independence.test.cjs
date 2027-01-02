'use strict';
const a=require('node:assert/strict'),test=require('node:test'),path=require('node:path');
const {spawnSync}=require('node:child_process');
const {check,make,bookFor}=require('./independence.cjs');
const {inspect}=require('./bridge.cjs'),{analyze}=require('../residual/residual.cjs');
const cli=c=>spawnSync(process.execPath,[path.join(__dirname,'../residual/cli.cjs'),'-'],
 {input:JSON.stringify(c),encoding:'utf8'});
test('Check v2 and the stricter inventory policy separately. Keep the original disagreements visible',()=>{
 const {totals:t,examples}=check();
 a.equal(t.direct,5832);a.equal(t.strict,5832);a.equal(t.original,216);a.equal(t.strictOriginal,216);
 a.equal(t.oneToZero+t.twoToZero,42);a.equal(t.wrongDirect,0);a.equal(t.wrongStrict,0);
 a.equal(t.conflicts,7);a.deepEqual(examples,{});
});
test('A v1 key was not necessarily a physical question. Refuse silent migration',()=>{
 const c=make(['x','x','x'],[false,false,false],0);c.schema='hq110.residual.input/1';
 a.throws(()=>inspect(c),/schema/);a.throws(()=>analyze(c),/schema/);
 const child=cli(c);a.equal(child.status,2);a.match(child.stderr,/schema/);a.equal(child.stdout,'');
});
test('Disputed observation, unstable answer and control overlap. Lack of an answer is not proof against all rules',()=>{
 for(const kind of ['conflict','unstable','control']){
  const keys=['x','x','x'],c=make(keys,[false,false,false],0);
  if(kind==='conflict'){c.observations[0].value=0;c.observations[1].value=1}
  if(kind==='unstable')c.answers.zero.o1=1;
  if(kind==='control')c.observations[0].control=true;
  const r=analyze(c),child=cli(c);a.equal(child.status,0);a.deepEqual(JSON.parse(child.stdout),r);
  a.equal(r.unexplained.variants.noRule,false);
  if(kind==='control'){
   a.deepEqual(r.repeats.control[0].observations,['o0']);a.deepEqual(r.repeats.control[0].main,['o1','o2']);
  }else{
   a.ok(r.gaps.some(g=>g.kind===kind));
   if(kind==='unstable')a.deepEqual(r.repeats.list[0].hard,['zero']);
   else a.deepEqual(r.repeats.list[0].sides,[['o0'],['o1']]);
  }
  const z=inspect(c,undefined,bookFor(keys));a.equal(z.report,null);a.equal(z.accepted,false);
  a.deepEqual(z.conflicts[0].ids,['o0','o1','o2']);a.equal(z.conflicts[0].leakage,kind==='control');
 }
});
test('Partial proof must never split a repeated display key into apparently independent evidence',()=>{
 const keys=['x','x','x'],book=bookFor(keys);
 for(let mask=1;mask<7;mask++)for(let bits=0;bits<8;bits++){
  const c=make(keys,[false,false,false],0);
  c.observations[0].situation=' cafe\u0301 ';
  c.observations[1].situation=c.observations[2].situation='caf\u00e9';
  if(bits&1){c.observations[0].value=0;c.observations[1].value=1}
  if(bits&2)c.answers.one.o1=null;
  if(bits&4)c.observations[1].control=true;
  const partial=book.filter((_,i)=>mask&(1<<i)),before=structuredClone(c);
  const z=inspect(c,undefined,partial);
  a.deepEqual(c,before);a.equal(z.report===null,true);
  a.deepEqual(z.claimedFreshGroups,['g0','g1','g2']);
  a.deepEqual(z.unresolved,[{label:'caf\u00e9',verified:partial.map(r=>r.id),unverified:z.unverified}]);
  c.observations.reverse();a.deepEqual(inspect(c,undefined,partial.reverse()).unresolved,z.unresolved);
  if(!bits){
   const full=inspect(c,undefined,book);
   a.deepEqual(full.unresolved,[]);a.deepEqual(full.report.distinguish.pairs.byFresh,{1:1});
  }
 }
 const c=make(keys,[false,false,false],0);
 for(const bad of [7,{},null,false,'','   ']){
  c.observations[0].situation=bad;
  a.throws(()=>inspect(c,undefined,book),/situation/);
 }
});
