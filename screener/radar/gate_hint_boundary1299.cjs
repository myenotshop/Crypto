'use strict';
// Test-only malformed VM projections and disposable actual synthetic histories;
// coherent row mutation is a fault injection, not a security/tamper proof.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs');
const html=path.resolve(process.argv[2]),sleep=ms=>new Promise(r=>setTimeout(r,ms));
const good={attempt:'00000000-0000-4000-8000-000000000001',generation:1,symbol:'SYNUSDT',endpoint:'time',reason:'authority-hold',source:'synthetic_loopback',routeMode:'bound_fixture'};
async function vmCases(){
 const doc=buildPilot(html),script=doc.match(/<script>([\s\S]+)<\/script>/)[1],el={};
 for(const m of doc.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
 Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
 const view=()=>({state:'no_current_snapshot',source:'synthetic_loopback',context:{generation:2,symbol:el.Symbol.value,interval:'1m'},snapshot:null,lastDispatchDenial:{...good}});
 let ops=[],mut=v=>v;
 vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:x=>el[x.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{ops.push(m.op);return {doc:m.doc,rev:m.rev,view:mut(view())}}}},{timeout:1000});
 for(let i=0;i<100&&el.Refresh.disabled;i++)await sleep(10);A.match(el.Status.textContent,/Последний проверенный отказ T/);
 const e=(v,k,x)=>({...v,lastDispatchDenial:{...v.lastDispatchDenial,[k]:x}});
 const bad=[
 v=>({...v,lastDispatchDenial:null}),v=>({...v,lastDispatchDenial:[]}),v=>e(v,'attempt','bad'),
 v=>e(v,'generation',2),v=>e(v,'generation',-1),v=>e(v,'generation',0.5),v=>e(v,'symbol','BTCUSDT'),
 v=>e(v,'endpoint','all'),v=>e(v,'reason','ready'),v=>e(v,'source','market'),v=>e(v,'routeMode','market'),
 v=>e(v,'secondsRemaining',120),v=>({...v,context:null}),v=>({...v,context:{...v.context,symbol:'ALTUSDT'}}),
 v=>({...v,snapshot:{}}),v=>({...v,source:'market'}),v=>({...v,lastDispatchDenial:{...v.lastDispatchDenial,attempt:undefined}})
 ];
 for(const f of bad){mut=f;await el.Symbol.onchange();A.equal(el.Status.dataset.state,'bridge_fault');A.doesNotMatch(el.Status.textContent,/Последний проверенный отказ T/);A.equal(el.Canvas.innerHTML,'');A.equal(el.Ack.disabled,true)}
 mut=v=>e(e(v,'reason','authority-unknown'),'endpoint','klines');await el.Symbol.onchange();A.match(el.Status.textContent,/свечи — предыдущая доставка T была неизвестна/);
 mut=v=>{delete v.lastDispatchDenial;return v};await el.Symbol.onchange();A.equal(el.Status.dataset.state,'no_current_snapshot');A.doesNotMatch(el.Status.textContent,/Последний проверенный отказ T/);
 await sleep(60);A.deepEqual(ops,['open',...Array(bad.length+2).fill('select')]);console.log('PASS VM',bad.length,'invalid hint shapes declined; valid unknown klines + no-hint controls; no auto bridge calls');
}
async function historyCase(){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-an-boundary-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate'),tfile=path.join(gate,'gate.sqlite');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys;import transport_authority1254 as T;T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);provisionReceipt(receipt);
 let hits=0,conn=0,sockets=new Set(),s;
 const srv=net.createServer(x=>{conn++;sockets.add(x);x.on('error',()=>{});x.on('close',()=>sockets.delete(x));x.on('data',()=>{hits++;x.end('HTTP/1.1 503 Fixture\r\nRetry-After: 120\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 const change=fn=>{const d=new DatabaseSync(receipt);try{fn(d)}finally{d.close()}};
 const deny=async()=>{await A.rejects(s.refresh(),/hold:not-dispatched/);A.equal(s.view.state,'failed_not_dispatched')};
 try{
  s=new GraphSession({receipt,gate,port:srv.address().port,html,boundRoute:true});s.setContext(1,'SYNUSDT');await A.rejects(s.refresh(),/non-200-header-only/);A.equal(hits,1);A.equal(s.view.state,'failed_unknown_delivery');
  const t0=fs.readFileSync(tfile);await deny();let denied=s.history().at(-1);s.setContext(2,'ALTUSDT');A.equal(s.view.lastDispatchDenial.attempt,denied.id);
  // Replace terminal by a structurally valid alternate event in the same DB;
  // no inference that this means original observation was false.
  change(d=>d.prepare("UPDATE receipts SET event='failed_unknown_delivery',detail='delivery_unknown_not_no_get' WHERE seq=?").run(denied.events.at(-1).seq));
  s.setContext(3,'SYNUSDT');A.equal(s.view.state,'no_current_snapshot');A.equal(s.view.lastDispatchDenial,undefined);
  await deny();s.setContext(4,'ALTUSDT');A.ok(s.view.lastDispatchDenial);
  // During a new actual denial, a context change invalidates the old attempt;
  // verify nothing can reintroduce the previous projection.
  const p=s.refresh();A.equal(s.view.state,'loading');A.equal(s.view.lastDispatchDenial,undefined);s.setContext(5,'SYNUSDT');await A.rejects(p);A.equal(s.view.state,'no_current_snapshot');A.equal(s.history().at(-1).events.at(-1).event,'superseded');s.setContext(6,'ALTUSDT');A.equal(s.view.lastDispatchDenial,undefined);
  await deny();s.setContext(7,'SYNUSDT');A.ok(s.view.lastDispatchDenial);
  // Seed a structurally valid unfinished historical attempt; it dominates.
  change(d=>d.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)').run(crypto.randomUUID(),7,'ALTUSDT','started','synthetic_loopback'));
  s.setContext(8,'SYNUSDT');A.equal(s.view.state,'historical_delivery_unresolved');A.deepEqual(s.view.unknownHistory,[{symbol:'ALTUSDT',count:1}]);A.equal(s.view.lastDispatchDenial,undefined);
  s.acknowledgeUnknowns();A.equal(s.view.state,'no_current_snapshot');A.equal(s.view.lastDispatchDenial,undefined);await deny();s.setContext(9,'ALTUSDT');A.ok(s.view.lastDispatchDenial);
  // Actual identity fault at view boundary suppresses the hint, no read.
  fs.renameSync(receipt,receipt+'.moved');fs.copyFileSync(receipt+'.moved',receipt);A.equal(s.view.state,'receipt_fault');A.equal(s.view.lastDispatchDenial,undefined);A.throws(()=>s.setContext(10,'SYNUSDT'),/session-unavailable/);
  A.deepEqual(fs.readFileSync(tfile),t0);A.equal(hits,1);A.equal(conn,1);
  console.log('PASS actual local hold + coherent seeded terminal alteration, stale pending denial, seeded unfinished priority, explicit ACK, receipt inode replacement; exactly 1 connection/GET, T byte-identical after initial failure');
 }finally{try{s?.close()}catch{};sockets.forEach(x=>x.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}
(async()=>{await vmCases();await historyCase()})().catch(e=>{console.error(e);process.exitCode=1});
