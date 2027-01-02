'use strict';
const a=require('node:assert/strict');
const {sample,direct}=require('./prefix-check.cjs');
const {readPrior}=require('./prior.cjs');
const root=process.argv[2];
const totals={n:0,held:0,matched:0,conflict:0,historical:0,no_prediction:0,pending:0,other:0};
for(const drain of [false,true])for(const old of ['pending','same','opposite'])
 for(const other of [false,true])for(const later of [false,true])for(const measure of [false,true])
  for(const size of [12,25,39]){
   const options={drain,old,other,later,measure,size};
   const {cfg}=sample(options),saved=structuredClone(cfg);
   const out=readPrior(root,cfg);
   a.deepEqual(cfg,saved);a.equal(out.execution,false);a.equal(out.accepted,false);
   a.deepEqual(out,readPrior(root,cfg));
   const expected=other?'other':old==='pending'?'pending':size===25?'no_prediction':
     old==='same'?'matched':later?'historical':'conflict';
   const disputed=expected==='conflict'||expected==='historical';
   a.equal(out.hold,disputed||expected==='pending');
   a.deepEqual(out.review,disputed?['p']:[]);
   a.deepEqual(out.pending,expected==='pending'?['p']:[]);
   if(other||old==='pending')a.deepEqual(out.comparisons,[]);
   else{
    a.equal(out.comparisons.length,1);
    const q=out.comparisons[0];
    a.equal(q.result,expected);a.equal(q.changedSinceLast,later);
    a.equal(q.assessments,measure?2:1);a.deepEqual(q.disputedAt,disputed?[measure?10:9]:[]);
   }
   totals[expected]++;totals.n++;totals.held+=Number(out.hold);
   if(drain&&old==='pending')a.throws(()=>direct(options),/pending prefix/);
   else a.equal(direct(options).value,0);
  }
for(const drain of [false,true])for(const size of [12,39]){
 const z=direct({drain,size,old:'none'});
 a.equal(z.state,'quarantine');a.equal(z.value,null);
}
const {cfg}=sample();
for(const broken of [{receipt:'x'},{text:'{}'},{skill:'other'}])a.throws(()=>readPrior(root,{...cfg,...broken}));
a.equal(totals.n,144);
console.log(JSON.stringify(totals));
