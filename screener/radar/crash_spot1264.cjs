'use strict';
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process');
const {DatabaseSync}=require('node:sqlite'),{GraphSession,provisionReceipt}=require('./graph_session1262.cjs');
const html=path.resolve(process.argv[2]),now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const data=JSON.stringify(Array.from({length:8},(_,i)=>[base-(7-i)*step,'100','105','99','102','1',base-(7-i)*step+step-1]));
const time=JSON.stringify({serverTime:now});
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function sql(file,q){const d=new DatabaseSync(file,{readOnly:true});try{d.exec("PRAGMA busy_timeout=1000");return d.prepare(q).all()}finally{d.close()}}
if(process.argv[3]==='child'){
 const [mode,receipt,gate,port]=process.argv.slice(4);
 if(mode==='boundary'){
  const freeze=Object.freeze;
  Object.freeze=function(v){if(v?.state==='current_synthetic'&&v.snapshot){process.kill(process.pid,'SIGKILL')}return freeze(v)};
 }
 const s=new GraphSession({receipt,gate,port:Number(port),html});s.setContext(1,'SYNUSDT');s.refresh().then(()=>{s.close();process.exit(0)},e=>{console.error(e);process.exit(1)});
}else(async()=>{
 for(const mode of ['held','boundary']){
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'x-crash-')),receipt=path.join(root,'receipt.sqlite'),gate=path.join(root,'gate');
  const rr=cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname});A.equal(rr.status,0);provisionReceipt(receipt);
  let hits=0,held,child,owner;const sockets=new Set();
  const server=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');A.ok(b.startsWith('GET /fixture HTTP/1.1'));hits++;if(mode==='held'&&hits===1){held=s;child.kill('SIGKILL');return}const first=mode==='held'?hits%2===0:hits%2===1;s.end(http(first?time:data))})});
  await new Promise(r=>server.listen(0,'127.0.0.1',r));
  const opts={receipt,gate,port:server.address().port,html};
  const history=()=>sql(receipt,'SELECT event,detail FROM receipts ORDER BY seq').map(x=>x.event);
  const T=()=>sql(path.join(gate,'gate.sqlite'),'SELECT kind,reason FROM events ORDER BY seq').at(-1);
  try{
   child=cp.spawn(process.execPath,[__filename,html,'child',mode,receipt,gate,String(opts.port)],{stdio:'ignore'});
   const exit=await new Promise((r,j)=>{const timer=setTimeout(()=>{child.kill('SIGKILL');j(Error('timeout'))},8000);child.once('exit',(code,signal)=>{clearTimeout(timer);r({code,signal})})});A.equal(exit.signal,'SIGKILL');
   if(mode==='held'){A.equal(hits,1);A.deepEqual(history(),['started','read_intent']);A.equal(T().kind,'pending');held.end(http(time));for(let i=0;i<150&&T().kind==='pending';i++)await sleep(20);A.equal(T().kind,'ready');}
   else{A.equal(hits,2);A.equal(history().at(-1),'validated_candidate');A.equal(T().kind,'ready')}
   const before=hits;owner=new GraphSession(opts);owner.setContext(2,'SYNUSDT');A.equal(owner.view.snapshot,null);await sleep(80);A.equal(hits,before);
   if(mode==='held'){await A.rejects(owner.refresh(),/historical-delivery-unresolved/);A.equal(hits,before);owner.acknowledgeUnknowns();A.equal(history().at(-1),'unresolved_on_restart');A.equal(owner.view.snapshot,null)}
   const v=await owner.refresh();A.equal(v.snapshot.rows.length,7);A.equal(hits,before+2);console.log('PASS',mode,'actual Node SIGKILL',JSON.stringify({exit,before,hits,history:history(),T:T(),newRows:v.snapshot.rows.length}));
  }finally{try{owner?.close()}catch{};child?.kill();sockets.forEach(s=>s.destroy());await new Promise(r=>server.close(r));fs.rmSync(root,{recursive:true,force:true})}
 }
})().catch(e=>{console.error(e);process.exitCode=1});
