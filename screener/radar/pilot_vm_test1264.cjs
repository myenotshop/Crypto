'use strict';
// Actual W/T/V, exact graph math + SVG builder. DOM stub + SVG rasterization;
// NOT a Chromium/real browser or proof of display to a human.
const {performance}=require('node:perf_hooks');
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),sharp=require('sharp'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const levels=[101,106,100,108,102,110,103,999];
const data=n=>JSON.stringify(levels.map((c,i)=>[base-(7-i)*step,String(c+n-1),String(c+n+2),String(c+n-2),String(c+n),'1',base-(7-i)*step+step-1]));
const time=JSON.stringify({serverTime:now}), http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-y-vm-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 const htmlText=buildPilot(html),script=htmlText.match(/<script>([\s\S]+)<\/script>/)[1];
 A.ok(htmlText.includes("connect-src 'none'"));A.ok(!/\b(?:fetch|WebSocket|XMLHttpRequest|setInterval)\s*\(/.test(script));
 const py=cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname});A.equal(py.status,0);provisionReceipt(receipt);
 const db=new DatabaseSync(receipt);db.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)').run('00000000-0000-0000-0000-000000000001',0,'SYNUSDT','started','synthetic_loopback');db.close();
 const responses=[http(time),http(data(0)),http(time),http(data(20)),http(time),http('[1')];
 let hits=0,errors=[],socketSet=new Set(),session,hold;
 const server=net.createServer(s=>{socketSet.add(s);s.on('close',()=>socketSet.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');if(!b.startsWith('GET /fixture HTTP/1.1')){errors.push('unexpected transport');s.destroy();return}const i=hits++;const reply=responses[i];if(i===2){hold=()=>s.end(reply);return}if(!reply){errors.push('unexpected GET');s.destroy();return}s.end(reply)})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 try{
  session=new GraphSession({receipt,gate,port:server.address().port,html});
  const url='file:///synthetic-pilot.html',frame={url:()=>url},page={mainFrame:()=>frame},binding=bindPilot(session,url);
  function model(){
   const el={};for(const m of htmlText.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
   Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
   vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:s=>el[s.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>JSON.parse(JSON.stringify(await binding({frame,page},m))) }},{timeout:2000});
   return el;
  }
  let e=model();const state=async(s)=>{for(let i=0;i<200&&e.Status.dataset.state!==s;i++)await sleep(10);A.equal(e.Status.dataset.state,s)};
  const empty=()=>{A.equal(e.Canvas.innerHTML,'');for(const x of ['Meta','Count','Wait','Note'])A.equal(e[x].textContent,'')};
  await sleep(20);await state('historical_delivery_unresolved');empty();A.equal(hits,0);A.equal(e.Ack.disabled,false);
  await e.Refresh.onclick();await state('historical_delivery_unresolved');empty();A.equal(hits,0);
  await e.Ack.onclick();await state('no_current_snapshot');empty();A.equal(hits,0);A.equal(session.history()[0].events.at(-1).event,'unresolved_on_restart');console.log('PASS ack clears stale historical status, zero GET');
  async function rendered(n,sym){
   await state('current_synthetic');const svg=e.Canvas.innerHTML;A.ok(svg.startsWith('<svg'));const bars=[...svg.matchAll(/<title>([^<]+ UTC · O [^<]+)<\/title>/g)].map(m=>m[1]);A.equal(bars.length,7);A.ok(bars.at(-1).endsWith('C '+(103+n)));A.ok(!bars.some(x=>x.includes('C '+(999+n))));A.ok(!svg.includes('data-open='));
   A.ok(e.Heading.textContent.startsWith(sym+'.P · 1 м'));A.ok(e.Meta.textContent.includes('СИНТЕТИКА · НЕ РЫНОК'));A.equal(e.Count.textContent,'7 / 7');
   const marks=[...svg.matchAll(/data-mark="\d+"[^>]+aria-label="([^"]+)"/g)].map(m=>m[1]);A.deepEqual(marks,['H '+(108+n),'L '+(98+n),'HH '+(110+n),'HL '+(100+n),'HH '+(112+n)]);
   const beforeHits=hits;
   A.ok(e.Note.textContent.includes('Метка доступна с 2026-12-29 08:06 UTC'));
   e.Canvas.onclick({target:{closest:()=>({dataset:{mark:'0'}})}});
   A.ok(e.Note.textContent.includes('Метка доступна с 2026-12-29 08:02 UTC'));
   e.Layer.checked=false;e.Layer.onchange();A.ok(!e.Canvas.innerHTML.includes('data-mark='));
   A.ok(e.Note.textContent.includes('Разметка скрыта'));
   e.Layer.checked=true;e.Layer.onchange();
   A.equal(e.Count.textContent,'7 / 7');A.equal(hits,beforeHits);
   const png=await sharp(Buffer.from(svg)).png().toBuffer();const meta=await sharp(png).metadata();A.equal(meta.width,1100);A.equal(meta.height,414);A.ok(png.length>10000);
   console.log('PASS SVG raster (not browser)',JSON.stringify({symbol:sym,bars,marks,pngBytes:png.length,gets:hits}));
  }
  await e.Refresh.onclick();await rendered(0,'SYNUSDT');A.equal(hits,2);
  e.Symbol.value='ALTUSDT';await e.Symbol.onchange();await state('no_current_snapshot');empty();A.equal(hits,2);
  const pending=e.Refresh.onclick();await state('loading');empty();for(let i=0;i<100&&!hold;i++)await sleep(10);A.ok(hold);A.equal(hits,3);hold();await pending;await rendered(20,'ALTUSDT');A.equal(hits,4);
  await e.Refresh.onclick();await state('failed_unknown_delivery');empty();A.equal(hits,6);console.log('PASS invalid payload clears SVG and labels, no retry');
  e=model();await sleep(30);await state('no_current_snapshot');empty();A.equal(hits,6);A.deepEqual(errors,[]);A.equal(session.history().length,4);console.log('PASS new VM document empty, six total loopback GET, no auto GET; browser still untested');
 }finally{try{session?.close()}catch{};socketSet.forEach(s=>s.destroy());await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
