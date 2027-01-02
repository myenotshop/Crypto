'use strict';
const a=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os');
const {join,resolve}=require('node:path'),{DatabaseSync}=require('node:sqlite');
const {spawnSync,execFile}=require('node:child_process'),exec=require('node:util').promisify(execFile);
const {load,create,link}=require('./receipt.cjs');
if(!process.argv[2])throw Error('node check-receipt.cjs ENGINEERING_ROOT');
const root=resolve(process.argv[2]),lib=load(root);
const obs=(at,size,split='probe')=>({at,available:at,id:'q'+at,family:'f'+at,kind:'observe',skill:'toy',split,x:{size}});
const fb=(at,id,y,source='judge')=>({at,id:'q'+id,y,kind:'feedback',source});
const request=obs(13,31);
function inspect(file,fn){
 const db=new DatabaseSync(file);
 try{return fn(db)}finally{db.close()}
}
const rows=(file,table)=>inspect(file,db=>db.prepare('SELECT * FROM '+table).all());
const mutate=(file,sql)=>inspect(file,db=>db.exec(sql));
function prepare(dir,drain){
 const m=lib.open(['size'],{features:['size'],sources:['teacher']});
 for(const [i,x] of [10,20,30,40].entries()){
  m.append(obs(i*2+1,x,'learn'));m.append(fb(i*2+2,i*2+1,Number(x>25),'teacher'));
 }
 const config={text:m.save(),receipt:m.head(),skill:'toy',judge:'judge',expires:100,...(drain?{backlog:'drain'}:{})};
 const temp=fs.mkdtempSync(join(dir,'case-'));
 const s={server:join(temp,'state.db'),client:join(temp,'receiver.db'),config,run:'run_a',destination:'client_a'};
 create(lib,s);const h=link(lib,s);
 for(const e of [obs(9,11),fb(10,9,0),obs(11,39),fb(12,11,1)])a.equal(h.post(e).queued,false);
 a.equal(h.summary().state,'observing');a.equal(h.summary().recorded,0);
 return s;
}
function cut(settings,phase){
 const p=spawnSync(process.execPath,[__filename,root,phase,JSON.stringify(settings)],{encoding:'utf8'});
 a.equal(p.status,86,p.stderr);a.equal(p.stdout,'');
}
function proof(h,s,drain){
 const summary=h.summary();
 a.deepEqual(summary,{head:summary.head,state:'observing',confirmed:0,unknown:1,recorded:1,humanViewed:null,execution:false,accepted:false});
 const queued=rows(s.server,'outbox');a.equal(queued.length,1);
 const packet=JSON.parse(queued[0].packet);
 a.equal(packet.receipt,summary.head);a.equal(packet.response.value,1);a.equal(packet.response.execution,false);
 a.equal(packet.response.id,'q13');a.equal(packet.destination,s.destination);a.equal(packet.run,s.run);
 a.equal(summary.head.slice(0,16),drain?'68e31fbd65f3141f':'3c80b071099cc7b3');
 a.deepEqual(lib.attach(s.server,s.config).status(),{state:summary.state,receipt:summary.head});
 return packet;
}
async function exercise(dir,drain){
 const setup=()=>prepare(dir,drain);
 const s=setup(),h=link(lib,s),initial=h.summary();
 // Both writes executed, process ended before COMMIT.
 cut(s,'before');a.deepEqual(link(lib,s).summary(),initial);
 a.deepEqual(rows(s.server,'outbox'),[]);a.deepEqual(rows(s.client,'inbox'),[]);
 // Rejected insert must also roll back the checkpoint.
 mutate(s.server,"CREATE TRIGGER reject BEFORE INSERT ON outbox BEGIN SELECT RAISE(ABORT,'intentional'); END;");
 a.throws(()=>h.post(request),/intentional/);a.deepEqual(h.summary(),initial);
 mutate(s.server,'DROP TRIGGER reject');
 // COMMIT succeeded but no packet was transmitted.
 cut(s,'after');const pkt=proof(h,s,drain);
 a.equal(rows(s.client,'inbox').length,0);
 a.throws(()=>h.post(request),/repeated vector/);
 a.throws(()=>h.post({...obs(14,31),family:request.family}),/repeated vector/);
 a.throws(()=>h.post({...obs(14,32),family:request.family}),/reuse/);
 a.throws(()=>h.confirm({id:'q13',registration:pkt.registration,destination:s.destination,run:s.run,receipt:pkt.receipt,received:13},13),/receiver evidence/);
 a.throws(()=>h.deliver('q13',12));a.throws(()=>h.deliver('q13',100));
 // An intervening observer changes the current head. The envelope keeps the old one.
 const later=h.post(obs(14,14));a.equal(later.queued,false);a.notEqual(later.receipt,pkt.receipt);
 a.throws(()=>link(lib,{...s,destination:'another'}).deliver('q13',15),/route mismatch/);
 const foreign=setup();mutate(foreign.client,"UPDATE route SET address='different'");
 a.throws(()=>link(lib,{...s,client:foreign.client}).deliver('q13',15),/route mismatch/);
 // Receiver COMMIT succeeded, process exited before confirmation.
 cut(s,'receiver');a.equal(h.summary().unknown,1);a.equal(rows(s.client,'inbox').length,1);
 const ack=link(lib,s).deliver('q13',16);a.equal(ack.duplicate,true);a.equal(ack.received,15);
 a.equal(ack.receipt,pkt.receipt);a.equal(ack.registration,pkt.registration);a.equal(rows(s.client,'inbox').length,1);
 for(const edit of [{id:'q14'},{receipt:later.receipt},{run:'run_b'},{registration:'bogus'},{destination:'client_b'},{received:12},{received:16},{received:17}])
  a.throws(()=>h.confirm({...ack,...edit},16));
 a.equal(h.summary().unknown,1);
 // A contrary verdict closes the packet to dispatch but does not erase the old delivery.
 a.equal(h.post(fb(17,13,0)).state,'quarantine');
 a.throws(()=>h.deliver('q13',18),/not dispatchable/);
 a.throws(()=>h.recover('q13',16),/stale cutoff/);a.throws(()=>h.confirm(ack,16),/stale cutoff/);
 const recovery=link(lib,s).recover('q13',18);a.equal(recovery.received,15);
 a.equal(h.confirm(recovery,18),'confirmed');a.equal(h.confirm(ack,19),'duplicate');
 const final=h.summary();a.deepEqual([final.confirmed,final.unknown,final.recorded,final.state],[1,0,1,'quarantine']);
 // No delivery in this second series. Same checkpoint, different confirmation state.
 const t=setup(),second=link(lib,t);
 second.post(request);second.post(obs(14,14));second.post(fb(17,13,0));
 a.deepEqual(rows(t.server,'checkpoint'),rows(s.server,'checkpoint'));
 const otherPacket=JSON.parse(rows(t.server,'outbox')[0].packet);
 a.notEqual(otherPacket.registration,pkt.registration);
 a.deepEqual({...otherPacket,registration:pkt.registration},pkt);
 a.throws(()=>link(lib,{...t,client:s.client}).confirm(ack,18),/registration mismatch/);
 a.throws(()=>second.confirm({...ack,registration:otherPacket.registration},18),/receiver evidence/);
 a.throws(()=>second.recover('q13',18));a.throws(()=>second.confirm(ack,18));
 a.throws(()=>second.deliver('q13',18));a.equal(second.summary().unknown,1);
 mutate(t.server,'UPDATE outbox SET ack=15');a.throws(()=>second.summary(),/receiver evidence/);
 mutate(s.client,"UPDATE inbox SET packet='wrong'");a.throws(()=>h.summary(),/receiver evidence/);
 mutate(s.client,"DELETE FROM inbox");a.throws(()=>h.summary(),/receiver evidence/);
 a.throws(()=>h.confirm(ack,21),/receiver evidence/);a.throws(()=>h.deliver('q13',21),/receiver evidence/);
 // Timely receipt, late acknowledgement. A stale timestamp cannot be backfilled.
 const z=setup(),late=link(lib,z);late.post(request);
 const receipt=late.deliver('q13',99);a.equal(receipt.received,99);
 a.throws(()=>late.confirm(receipt,98));a.equal(late.summary().unknown,1);
 a.equal(late.confirm(receipt,101),'confirmed');
 mutate(z.client,'UPDATE inbox SET received=12');a.throws(()=>late.summary(),/receiver evidence/);
 mutate(z.client,'UPDATE inbox SET received=100');a.throws(()=>late.summary(),/receiver evidence/);
 mutate(z.client,'DELETE FROM inbox');a.throws(()=>late.summary(),/receiver evidence/);
 const gap=setup(),waiting=link(lib,gap);waiting.post(request);waiting.deliver('q13',14);
 a.equal(waiting.summary().unknown,1);mutate(gap.client,'DELETE FROM inbox');
 a.throws(()=>waiting.summary(),/receiver evidence/);a.throws(()=>waiting.deliver('q13',15),/receiver evidence/);
 const w=setup(),wrong=link(lib,w);wrong.post(request);
 mutate(w.server,"UPDATE outbox SET packet='wrong'");a.throws(()=>wrong.deliver('q13',13),/outbox mismatch/);
 a.deepEqual(rows(w.client,'inbox'),[]);
 mutate(w.server,'DELETE FROM outbox');a.throws(()=>wrong.summary(),/outbox mismatch/);
 const race=setup();
 const run=async phase=>JSON.parse((await exec(process.execPath,[__filename,root,phase,JSON.stringify(race)])).stdout);
 const raceAll=phase=>Promise.all(Array.from({length:4},()=>run(phase)));
 const votes=await raceAll('race'),delivered=await raceAll('deliver'),confirmed=await raceAll('confirm');
 a.equal(votes.filter(Boolean).length,1);
 a.equal(delivered.filter(v=>!v.duplicate).length,1);
 a.equal(confirmed.filter(v=>v==='confirmed').length,1);
 a.equal(rows(race.server,'outbox').length,1);a.equal(rows(race.client,'inbox').length,1);
 const raceFinal=link(lib,race).summary();a.equal(raceFinal.confirmed,1);a.equal(raceFinal.unknown,0);
 console.log(JSON.stringify({mode:drain?'watch5-drain':'watch4',cuts:['beforeCommit','afterCommit','afterReceive'],
  issue:pkt.receipt,matchedCheckpoint:true,confirmed:[1,0],unknown:[0,1],race:{clients:4,issued:1,received:1,confirmed:1},
  state:final.state,humanViewed:final.humanViewed,execution:false,accepted:false}));
}
if(process.argv[3]){
 const which=process.argv[3],s=JSON.parse(process.argv[4]);
 const h=link(lib,s);
 if(which==='before')h.post(request,()=>process.exit(86));
 else if(which==='after'){h.post(request);process.exit(86)}
 else if(which==='receiver'){h.deliver('q13',15,()=>process.exit(86))}
 else if(which==='race'){
  try{console.log(h.post(request).queued)}
  catch(e){a.match(e.message,/repeated vector/);console.log(false)}
 }else if(which==='deliver')console.log(JSON.stringify(h.deliver('q13',14)));
 else if(which==='confirm')console.log(JSON.stringify(h.confirm(h.recover('q13',15),15)));
 else throw Error('unknown phase');
}else{
 const dir=fs.mkdtempSync(join(os.tmpdir(),'hq111-receipt-'));
 (async()=>{try{for(const drain of [false,true])await exercise(dir,drain)}
 finally{fs.rmSync(dir,{recursive:true,force:true})}})().catch(err=>{console.error(err);process.exitCode=1});
}
