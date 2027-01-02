'use strict';
const a=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const {snapshot,incompleteProbe}=require('./observer.cjs');
const {sample}=require('./prefix-check.cjs');
const root=process.argv[2],learning=path.resolve(root,'tools/hq110/learning');
const {enroll,attach}=require(path.join(learning,'custodian.cjs'));
const {open,restore}=require(path.join(learning,'learner.cjs'));
const dir=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'queue-audit-'));
let checked=0,disputed=0;
try{
 for(const drain of [false,true])for(const flip of [false,true]){
  const {cfg,ask,fb}=sample({old:'none',drain});
  const mode=drain?'drain':'watch4',file=path.join(dir,mode+String(flip)+'.db');
  enroll(file,cfg);
  const w=attach(file,cfg),other=attach(file,cfg);
  const check=pending=>{
   const before=other.status(),view=snapshot(root,file,cfg,mode);
   a.deepEqual(view,{policy:mode,pending,...before,execution:false});
   a.deepEqual(w.status(),before);checked++;
  };
  for(const bad of [undefined,'unknown',drain?'watch4':'drain'])a.throws(()=>snapshot(root,file,cfg,bad),/explicit policy/);
  check(false);
  for(const [id,x,y] of [['one',15,0],['two',41,1]]){
   a.equal(w.ask(ask(id,x)).value,null);check(true);
   other.verify(fb(id,y));check(false);
  }
  a.equal(w.ask(ask('shown',11)).value,0);check(true);
  const hidden=other.ask(ask('queued',37));a.equal(hidden.value,null);
  a.equal(hidden.reason,drain?'pending_reviews':'awaiting_verdict');check(true);
  w.verify(fb('shown',Number(flip)));check(true);
  a.throws(()=>other.ask(ask('repeat',37)),/repeated vector/);check(true);
  other.verify(fb('queued',1));check(false);
  a.equal(snapshot(root,file,cfg,mode).state,flip?'quarantine':'observing');
  const different=drain?{...cfg}:{...cfg,backlog:'drain'};
  if(drain)delete different.backlog;
  a.throws(()=>snapshot(root,file,different,drain?'watch4':'drain'),/version/);
 }
}finally{fs.rmSync(dir,{recursive:true,force:true})}
for(const complete of [false,true])for(const invert of [false,true]){
 const m=open(['one'],{features:['one'],sources:['teacher']});
 let at=0;
 const submit=(id,one,split='learn')=>{
  const t=++at;
  return m.append({kind:'observe',id,family:id,skill:'box',x:{one},split,at:t,available:t}).answer;
 };
 for(const [i,x] of [1,2,complete?1.5:null,5,6].entries()){
  submit('o'+i,x);m.append({kind:'feedback',id:'o'+i,at:++at,y:(i>=3)^Number(invert),source:'teacher'});
 }
 a.equal(submit('probe',null,'probe').reason,'missing');
 a.deepEqual(incompleteProbe(root,m.save(),m.head()),{missingProbe:true,probeAloneInsufficient:!complete,execution:false});
 for(const value of [-2,1,1.5,2,3.5,5,6,10]){
  const trial=restore(m.save(),m.head());
  const r=trial.append({kind:'measure',id:'probe',at:at+1,available:at+1,field:'one',source:'teacher',value}).answer;
  // With complete training, extrapolation admits a second boundary beyond both extremes.
  const expected=value>2&&value<5?'unresolved_interval':!complete?'training_gap':
    value<1||value>6?'alternative_fit':'consensus';
  a.equal(r.reason,expected);
  if(expected==='consensus')a.equal(r.value,Number(value>=5)^Number(invert));
  if(!complete){a.equal(r.value,null);disputed++}
  a.throws(()=>incompleteProbe(root,trial.save(),trial.head()),/original probe/);
 }
}
console.log({checked,disputed});
