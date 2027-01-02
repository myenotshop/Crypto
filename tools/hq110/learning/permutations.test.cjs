'use strict';
const test=require('node:test'),a=require('node:assert/strict'),{execFileSync}=require('node:child_process');
test('All verdict permutations stay visible, including cases with one feature missing',()=>{
 const report=JSON.parse(execFileSync(process.execPath,[require.resolve('./permutations.cjs')],{encoding:'utf8'}));
 a.deepEqual(report,require('./permutations.json'));
 for(const skill of ['a','b']){
  const s=report[skill].fullDemo;
  a.equal(s.distinctChangedVectors,19);a.equal(s.speaking,108);a.equal(s.changed,684);
 }
 a.equal(report.b.fullDemo.wrong,252);a.equal(report.b.fullDemo.answers,360);
 a.equal(report.b.completeInputsOnly.wrong,216);a.equal(report.b.completeInputsOnly.answers,288);
});
