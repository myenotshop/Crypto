'use strict';
// Offline check inside the custodian's area only. Never return labels or guesses.
// This is a review request, not a verdict or a monitoring receipt.
const fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const digest='1db80248a14c673988665349ee9f02c44f3a77b0301bb8b0c5f506ed0e226f3d';
function readPrior(root,config){
 const f=path.resolve(root,'tools/hq110/learning/learner.cjs');
 if(createHash('sha256').update(fs.readFileSync(f)).digest('hex')!==digest)throw Error('learner version');
 const {restore}=require(f);
 const {text,receipt,skill}=structuredClone(config);
 if(typeof text!=='string'||typeof receipt!=='string'||typeof skill!=='string'||!skill)throw Error('scope');
 const restored=restore(text,receipt);
 const {ledger,schema}=JSON.parse(restored.save());
 if(!schema.policy)throw Error('policy');
 const track=new Map();
 let version=0;
 for(const {e,answer} of ledger){
  if(e.kind==='observe'){
   if(e.skill!==skill)continue;
   track.set(e.id,{split:e.split,questions:[{value:answer.value,version,at:e.at}],closed:false});
   continue;
  }
  const record=track.get(e.id);
  if(!record)continue;
  if(e.kind==='measure'){
   record.questions.push({value:answer.value,version,at:e.at});
  }else{
   record.closed=true;
   record.feedback=e;
   if(record.split==='learn')version++;
  }
 }
 if(!version)throw Error('no training for skill');
 const comparisons=[],pending=[],review=[];
 for(const [id,r] of track){
  if(!r.closed){pending.push(id);continue}
  if(r.split!=='probe')continue;
  const mismatches=r.questions.filter(row=>row.value!==null&&row.value!==r.feedback.y);
  const same=mismatches.filter(row=>row.version===version);
  // Do not let a later correction or a different candidate overwrite a past disagreement.
  const result=same.length?'conflict':mismatches.length?'historical':
    r.questions.some(row=>row.value!==null)?'matched':'no_prediction';
  if(mismatches.length)review.push(id);
  comparisons.push({id,result,changedSinceFirst:r.questions[0].version!==version,
    historicalAt:mismatches.filter(q=>q.version!==version).map(q=>q.at),
    currentAt:same.map(q=>q.at),changedSinceLast:r.questions.at(-1).version!==version,
    assessments:r.questions.length,disputedAt:mismatches.map(x=>x.at),feedbackAt:r.feedback.at});
 }
 return {skill,receipt,pending,review,comparisons,
   hold:pending.length>0||review.length>0,accepted:false,execution:false};
}
module.exports={readPrior};
