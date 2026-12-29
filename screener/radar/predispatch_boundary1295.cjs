'use strict';
// Isolated invented malformed worker frames (never actual market/transport)
// plus seeded terminal histories; tests structural refusal, not authenticity.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),crypto=require('node:crypto'),cp=require('node:child_process'),net=require('node:net'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs');
const html=path.resolve(process.argv[2]),sha=s=>crypto.createHash('sha256').update(s).digest('hex');
const validFrame={outcome_committed:false,observed_status:null,reason:'hold:not-dispatched',packet:null,rejection:null,blocked:'hold'};
async function frameCase(name,mutate,expected){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-am-frame-'));
 // Copy exact client, substitute our own test-only worker in disposable directory.
 fs.copyFileSync(path.join(__dirname,'pipe_client1260.cjs'),path.join(dir,'pipe_client1260.cjs'));
 const frame=mutate({...validFrame});
 fs.writeFileSync(path.join(dir,'pipe_worker1260.py'),`import json,sys,time\nreq=json.loads(sys.stdin.readline())\nseq=req.pop("seq")\ntime.sleep(0.03)\nf=json.loads(${JSON.stringify(JSON.stringify(frame))})\nf.update(seq=seq,intent=req)\nprint(json.dumps(f),flush=True)\nfor _ in sys.stdin: pass\n`);
 const {PipeOwner,NotDispatchedError}=require(path.join(dir,'pipe_client1260.cjs'));let o;
 try{
  o=new PipeOwner(path.join(dir,'unused'),1,{boundRoute:true});const h=o.setContext(1,'SYNUSDT'),p=h.read('time');
  if(expected==='stale')o.setContext(1,'ALTUSDT');
  await A.rejects(p,e=>{
   if(expected==='hold'||expected==='unknown'){
    A.ok(e instanceof NotDispatchedError);A.ok(Object.isFrozen(e.evidence));A.deepEqual(e.evidence,{endpoint:'time',reason:'authority-'+expected,source:'synthetic_loopback',routeMode:'bound_fixture'});
   }else{
    A.ok(!(e instanceof NotDispatchedError));
    A.match(e.message,expected==='stale'?/stale-context/:expected==='opaque'?/body-truncated/:/invalid-worker-frame/);
   }
   return true;
  });
  if(expected==='invalid')A.throws(()=>o.setContext(2,'ALTUSDT'),/invalid-context/);
  console.log('PASS worker frame',name,expected);
 }finally{o?.close();fs.rmSync(dir,{recursive:true,force:true})}
}
const id='00000000-0000-4000-8000-000000000001',time={endpoint:'time',sha256:sha('{}'),bytes:2,source:'synthetic_loopback',routeMode:'bound_fixture'};
const good={endpoint:'klines',reason:'authority-hold',source:'synthetic_loopback',routeMode:'bound_fixture'};
async function receiptCase([name,phase,e,legacy],invalid){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'enot-am-schema-')),receipt=path.join(root,'receipt.sqlite'),gate=path.join(root,'gate'),tfile=path.join(gate,'gate.sqlite');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys;import transport_authority1254 as T;T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);provisionReceipt(receipt);
 const db=new DatabaseSync(receipt),ins=db.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)');
 const prefix=[['started','synthetic_loopback'],['read_intent','time'],['read_delivered',legacy?'time':JSON.stringify(time)],['read_intent','klines'],['read_delivered',JSON.stringify({...time,endpoint:'klines'})]];
 for(const [event,detail] of [...prefix.slice(0,phase+1),['failed_not_dispatched',typeof e==='string'?e:JSON.stringify(e)]])ins.run(id,1,'SYNUSDT',event,detail);db.close();
 const beforeR=fs.readFileSync(receipt),beforeT=fs.readFileSync(tfile);let s,connections=0,sockets=new Set();
 const server=net.createServer(x=>{connections++;sockets.add(x);x.on('close',()=>sockets.delete(x));x.on('error',()=>{})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const open=()=>new GraphSession({receipt,gate,port:server.address().port,html,boundRoute:true});
 try{
  if(invalid)A.throws(open,/receipt-(terminal|not-dispatched)/);
  else{s=open();s.setContext(1,'ALTUSDT');A.equal(s.history()[0].phase,phase);A.equal(s.history()[0].done,true);A.equal(s.view.state,'no_current_snapshot');s.close();s=null}
  A.equal(connections,0);A.deepEqual(fs.readFileSync(receipt),beforeR);A.deepEqual(fs.readFileSync(tfile),beforeT);
  console.log('PASS receipt',name,invalid?'refused':'structural control accepted','connections0, byte-identical receipt/T');
 }finally{try{s?.close()}catch{};sockets.forEach(x=>x.destroy());await new Promise(r=>server.close(r));fs.rmSync(root,{recursive:true,force:true})}
}
async function rendererCases(){
 const vm=require('node:vm'),{performance}=require('node:perf_hooks'),{buildPilot}=require('./browser_pilot1264.cjs');
 const doc=buildPilot(html),script=doc.match(/<script>([\s\S]+)<\/script>/)[1],el={};
 for(const m of doc.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
 Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
 let ops=[],change=v=>v;
 const view=()=>({state:'failed_not_dispatched',source:'synthetic_loopback',context:{generation:1,symbol:'SYNUSDT',interval:'1m'},snapshot:null,dispatchDenial:{endpoint:'time',reason:'authority-hold',source:'synthetic_loopback',routeMode:'bound_fixture'}});
 vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:s=>el[s.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{ops.push(m.op);let v=view();return {doc:m.doc,rev:m.rev,view:m.op==='open'?{state:'no_current_snapshot',source:v.source,context:v.context,snapshot:null}:change(v)}}}},{timeout:1000});
 for(let i=0;i<100&&el.Status.dataset.state!=='no_current_snapshot';i++)await new Promise(r=>setTimeout(r,10));
 A.equal(el.Status.dataset.state,'no_current_snapshot');A.deepEqual(ops,['open']);
 const invalid=[v=>{delete v.dispatchDenial;return v},v=>({...v,source:'market'}),v=>({...v,context:{...v.context,symbol:'ALTUSDT'}}),
  v=>({...v,context:{...v.context,generation:-1}}),v=>({...v,context:null}),v=>({...v,snapshot:{}}),
  v=>({...v,dispatchDenial:{...v.dispatchDenial,reason:'transport-opaque'}}),v=>({...v,dispatchDenial:{...v.dispatchDenial,endpoint:'all'}}),
  v=>({...v,dispatchDenial:{...v.dispatchDenial,routeMode:'market'}}),v=>({...v,dispatchDenial:{...v.dispatchDenial,noEarlierGET:true}})];
 for(const f of invalid){change=f;await el.Refresh.onclick();A.equal(el.Status.dataset.state,'bridge_fault');A.equal(el.Canvas.innerHTML,'');A.equal(el.Ack.disabled,true)}
 change=v=>v;await el.Refresh.onclick();A.equal(el.Status.dataset.state,'failed_not_dispatched');A.match(el.Status.textContent,/Последний GET не отправлен.*время; действует ограничение T/);
 change=v=>({...v,dispatchDenial:{...v.dispatchDenial,endpoint:'klines',reason:'authority-unknown'}});await el.Refresh.onclick();A.equal(el.Status.dataset.state,'failed_not_dispatched');A.match(el.Status.textContent,/свечи; предыдущая доставка T неизвестна/);
 A.equal(el.Canvas.innerHTML,'');for(const x of ['Meta','Count','Wait','Note'])A.equal(el[x].textContent,'');
 await new Promise(r=>setTimeout(r,50));A.deepEqual(ops,['open',...Array(12).fill('refresh')]);
 console.log('PASS VM 10 malformed denial projections declined, 2 structural controls labelled exact read and reason; no automatic bridge calls. Stub host, not native/authentication');
}
(async()=>{
 const badFrames=[
 ['wrong enum',f=>({...f,blocked:'ready'})],['missing block',f=>({...f,blocked:null})],
 ['no field',f=>{delete f.blocked;return f}],['wrong reason',f=>({...f,reason:'unknown:transport-opaque:not-dispatched'})],
 ['callback entered',f=>({...f,reason:'unknown:transport-opaque:body-truncated',blocked:'unknown'})],
 ['observed status',f=>({...f,observed_status:503})],['outcome committed',f=>({...f,outcome_committed:true})],
 ['packet present',f=>({...f,packet:{}})],['rejection present',f=>({...f,rejection:{}})],
 ['trailing line break',f=>({...f,reason:'unknown:transport-opaque:not-dispatched\n',blocked:'unknown'})]
 ];
 for(const [n,m] of badFrames)await frameCase(n,m,'invalid');
 await frameCase('hold valid',f=>f,'hold');await frameCase('unknown valid',f=>({...f,blocked:'unknown',reason:'unknown:transport-opaque:not-dispatched'}),'unknown');
 await frameCase('real transport error remains generic',f=>({...f,blocked:null,reason:'unknown:transport-opaque:body-truncated',observed_status:200}),'opaque');
 await frameCase('old context',f=>f,'stale');
 const badRows=[['phase0',0,good],['phase2',2,good],['phase4',4,good],['wrong endpoint',3,{...good,endpoint:'time'}],['bad reason',3,{...good,reason:'transport-opaque'}],['wrong source',3,{...good,source:'market'}],['mixed route',3,{...good,routeMode:'legacy_fixture'}],['old time detail',3,good,true],['extra claim',3,{...good,noEarlierGET:true}],['noncanonical',3,JSON.stringify(good,null,2)]];
 for(const c of badRows)await receiptCase(c,true);
 for(const c of [['time hold',1,{...good,endpoint:'time'}],['klines hold',3,good],['unknown',1,{...good,endpoint:'time',reason:'authority-unknown'}]])await receiptCase(c,false);
 console.log('PASS 10 malformed fake worker frames denied, 4 controls incl stale context and generic opaque; 10 contradictory receipt seeds refused, 3 structural accepted.');
 await rendererCases();
})().catch(e=>{console.error(e);process.exitCode=1});
