'use strict';
// Positive counterpart of restart-test.cjs. Every phase runs in a separate
// process with only its configuration and the same two temporary databases.
const a=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os');
const {resolve,join}=require('node:path'),{spawnSync}=require('node:child_process');
const {load,create,link}=require('./receipt.cjs');
if(!process.argv[2])throw Error('node booking-test.cjs ENGINEERING_ROOT');
const root=resolve(process.argv[2]),lib=load(root);
const obs=(id,at,size=null,split='probe')=>({id,family:'f'+id,kind:'observe',split,at,available:at,skill:'box',x:{size}});
const fb=(id,at,y,source='judge')=>({kind:'feedback',id,at,y,source});
const measure=(id,available)=>({kind:'measure',id,family:'f'+id,source:'teacher',field:'size',available,value:12});
function setup(dir,policy){
 const features=['size'],m=lib.open(features,{features,sources:['teacher']});
 for(const [i,v] of [0,20,30,50].entries()){
  const id='t'+v;
  m.append(obs(id,2*i+1,v,'learn'));m.append(fb(id,2*i+2,Number(v>25),'teacher'));
 }
 const config={text:m.save(),receipt:m.head(),judge:'judge',skill:'box',expires:100,...(policy==='drain'?{backlog:'drain'}:{})};
 const s={server:join(dir,'state.db'),client:join(dir,'receiver.db'),run:'run_a',destination:'client_a',
  config,timing:{policy,source:'teacher',budget:3}};
 create(lib,s);
 return s;
}
function counts(h,expected){
 const {recorded,unknown,confirmed}=h.summary();
 a.deepEqual([recorded,unknown,confirmed],expected);
}
function run(phase,s){
 let now={reserve:9,timeout:17,renew:18,submit:21,receive:21,check:21}[phase];
 const reconnect=cfg=>link(lib,cfg,()=>now);
 const h=reconnect(s);
 if(phase==='reserve'){
  for(const e of [obs('first',9,15),fb('first',10,0),obs('second',11,41),fb('second',12,1)]){
   now=e.at;a.equal(h.post(e).queued,false);
  }
  a.equal(h.summary().state,'observing');
  now=13;h.reserve(obs('original',now));
  counts(h,[0,0,0]);
 }else if(phase==='timeout'){
  const r=h.expire();
  a.equal(r.id,'original');a.equal(r.stage,'expired');
  counts(h,[0,0,0]);
 }else if(phase==='renew'){
  const {timing,...withoutTiming}=s,{policy,...implicit}=timing;
  const initial=h.summary();
  // Reopening with a different budget, missing policy or legacy path must
  // fail even on a clean address that would otherwise be accepted at t=18.
  for(const altered of [withoutTiming,{...s,timing:implicit},{...s,timing:{...timing,budget:4}},
    {...s,timing:{...timing,policy:policy==='drain'?'watch4':'drain'}},
    {...s,timing:{...timing,source:'judge'}}]){
   a.throws(()=>reconnect(altered).reserve(obs('fresh',now)));
   a.throws(()=>reconnect(altered).post(obs('fresh',now,12)));
  }
  // Challenge each identity component separately. A complete vector would
  // otherwise pass the monitor, so checking only reserve() is insufficient.
  for(const request of [obs('original',now),{...obs('original',now),family:'fother'},
                         {...obs('other',now),family:'foriginal'}]){
   a.throws(()=>h.reserve(request));
   a.throws(()=>h.post({...request,x:{size:12}}));
  }
  a.deepEqual(h.summary(),initial);
  h.reserve(obs('fresh',now));
  counts(h,[0,0,0]);
 }else if(phase==='submit'){
  // Preserve both the original deadline and the only reserved address.
  a.throws(()=>h.complete(measure('original',now)));
  const r=h.complete(measure('fresh',now));
  a.equal(r.id,'fresh');a.equal(r.stage,'submitted');a.equal(r.queued,true);
  for(const key of ['value','answer','response'])a.ok(!Object.hasOwn(r,key));
  counts(h,[1,1,0]);
 }else if(phase==='receive'){
  a.throws(()=>h.complete(measure('fresh',now)));
  a.throws(()=>h.deliver('original',now));
  counts(h,[1,1,0]);
  const ack=h.deliver('fresh',now);
  a.equal(ack.id,'fresh');a.equal(ack.received,21);
  counts(h,[1,1,0]);
  h.confirm(ack,now);
  counts(h,[1,0,1]);
 }else if(phase==='check'){
  counts(h,[1,0,1]);
 }else throw Error('phase');
}
if(process.argv[3]){
 run(process.argv[3],JSON.parse(fs.readFileSync(0,'utf8')));
}else{
 for(const policy of ['watch4','drain']){
  const dir=fs.mkdtempSync(join(os.tmpdir(),'hq111-booking-'));
  try{
   const s=setup(dir,policy);
   for(const phase of ['reserve','timeout','renew','submit','receive','check']){
    const child=spawnSync(process.execPath,[__filename,root,phase],{input:JSON.stringify(s),encoding:'utf8'});
    a.equal(child.status,0,phase+' '+child.stderr);
   }
   console.log(JSON.stringify({policy,processes:6,opened:13,expired:17,reuse:'blocked',
    fresh:18,submitted:21,recorded:1,unknown:0,confirmed:1}));
  }finally{fs.rmSync(dir,{recursive:true,force:true})}
 }
}
