'use strict';
// Synthetic observation of the delivery boundary. No process kill or network call.
const {tally}=require('./delivery-audit.cjs');
const a=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os');
const {join,resolve}=require('node:path'),{DatabaseSync}=require('node:sqlite');
const digest=s=>require('node:crypto').createHash('sha256').update(s).digest('hex');
if(!process.argv[2]) throw Error('node delivery.cjs ENGINEERING_ROOT');
const dir=join(resolve(process.argv[2]),'tools/hq110/learning');
for(const [name,expected] of Object.entries({
  learner:'1db80248a14c673988665349ee9f02c44f3a77b0301bb8b0c5f506ed0e226f3d',
  sentinel:'0db9923f83b1dfcaa65ed049bbc6edbbe9f70f01043dce1f56c62fe399358097',
  custodian:'76874558fded38d5d8e937f44c1d7f7de9dbdf2de2798858c22217843a31b425'
}))a.equal(digest(fs.readFileSync(join(dir,name+'.cjs'))),expected);
const {open}=require(join(dir,'learner.cjs'));
const {enroll,attach}=require(join(dir,'custodian.cjs'));
const obs=(at,size,split='probe')=>({at,available:at,id:'q'+at,family:'f'+at,kind:'observe',skill:'toy',split,x:{size}});
const fb=(at,id,y,source='judge')=>({at,id:'q'+id,y,kind:'feedback',source});
const m=open(['size'],{features:['size'],sources:['teacher']});
for(const [i,x] of [10,20,30,40].entries()){
  m.append(obs(i*2+1,x,'learn'));m.append(fb(i*2+2,i*2+1,Number(x>25),'teacher'));
}
const cfg={text:m.save(),receipt:m.head(),skill:'toy',judge:'judge',expires:100};
function checkpoint(file){
  const db=new DatabaseSync(file,{readOnly:true});
  try{return db.prepare('SELECT log,head FROM checkpoint WHERE slot=1').get()}
  finally{db.close()}
}
function trial(root,config,deliver){
  const file=join(fs.mkdtempSync(join(root,'case-')),'state.db');
  enroll(file,config);
  const first=attach(file,config);
  first.ask(obs(9,11));first.verify(fb(10,9,0));
  first.ask(obs(11,39));first.verify(fb(12,11,1));
  const client=[],acks=[];
  const receive=bytes=>{
    const {response,receipt}=JSON.parse(bytes);
    client.push(response);
    a.equal(response.id,'q13');
    acks.push({id:response.id,destination:'client',receipt,at:14});
  };
  const req=obs(13,31);
  const response=first.ask(req); // Returned to the local adapter only, after COMMIT.
  a.equal(response.value,1);a.equal(response.execution,false);
  const saved=checkpoint(file); // Independent read-only connection before delivery.
  a.deepEqual(JSON.parse(saved.log).events.at(-1),req);
  // A single writer and a separate delivery adapter in the simulation only.
  const issued=[{id:response.id,destination:'client',receipt:saved.head,at:13}];
  if(deliver) receive(JSON.stringify({response,receipt:saved.head}));
  const delivery=tally(issued,acks,14);
  a.equal(delivery.confirmed,Number(deliver));
  a.equal(delivery.unknown,Number(!deliver));
  a.equal(delivery.humanViewed,null);
  if(deliver){
   a.equal(tally(issued,[...acks,...acks],14).confirmed,1);
   a.equal(tally(issued,[...acks,...acks],14).duplicates,1);
   for(const edit of [{id:'q14'},{receipt:'0'.repeat(64)},{destination:'another'},{at:12},{at:15}])
    a.throws(()=>tally(issued,[{...acks[0],...edit}],14));
   a.throws(()=>tally(issued.concat(issued),acks,14));
  }
  a.deepEqual(checkpoint(file),saved);
  const next=attach(file,config);
  a.deepEqual(next.status(),{state:'observing',receipt:saved.head});
  a.throws(()=>next.ask(req),/repeated vector/);
  a.deepEqual(checkpoint(file),saved);
  const held=next.ask(obs(14,14));
  a.equal(held.value,null);
  a.equal(held.reason,config.backlog?'pending_reviews':'awaiting_verdict');
  const actual=0; // Deliberately contrary, identical verification even if delivery failed.
  a.equal(next.verify(fb(15,13,actual)),'quarantine');
  return {delivery,clientWrong:client.filter(r=>r.value!==actual).length,
    observed:{response,saved,held,final:checkpoint(file),status:next.status()}};
}
const tmp=fs.mkdtempSync(join(os.tmpdir(),'hq111-delivery-'));
try{
  for(const config of [cfg,{...cfg,backlog:'drain'}]){
    const yes=trial(tmp,config,true),no=trial(tmp,config,false);
    a.deepEqual(yes.observed,no.observed);
    a.deepEqual([yes.clientWrong,no.clientWrong],[1,0]);
    const {saved,held,status}=yes.observed;
    console.log(JSON.stringify({mode:JSON.parse(saved.log).format,receipt:saved.head,logHash:digest(saved.log),
      wrongReceived:[yes.clientWrong,no.clientWrong],delivery:[yes.delivery,no.delivery],afterReconnect:held.reason,final:status}));
  }
}finally{fs.rmSync(tmp,{recursive:true,force:true})}
