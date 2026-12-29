'use strict';
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),{pathToFileURL}=require('node:url'),{DatabaseSync}=require('node:sqlite'),{chromium}=require('playwright');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const levels=[101,106,100,108,102,110,103,999];
const data=n=>JSON.stringify(levels.map((c,i)=>[base-(7-i)*step,String(c+n-1),String(c+n+2),String(c+n-2),String(c+n),'1',base-(7-i)*step+step-1]));
const time=JSON.stringify({serverTime:now}), http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-y-')),file=path.join(dir,'pilot.html'),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 fs.writeFileSync(file,buildPilot(html));const url=pathToFileURL(file).href;
 const py=cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname});A.equal(py.status,0);provisionReceipt(receipt);
 let db=new DatabaseSync(receipt);db.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)').run('00000000-0000-0000-0000-000000000001',0,'SYNUSDT','started','synthetic_loopback');db.close();
 const responses=[http(time),http(data(0)),http(time),http(data(20)),http(time),http('[1')];
 let hits=0,errors=[],socketSet=new Set(),session,browser;let hold=null;
 const server=net.createServer(s=>{socketSet.add(s);s.on('close',()=>socketSet.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');if(!b.startsWith('GET /fixture HTTP/1.1')){errors.push('unexpected transport');s.destroy();return}const i=hits++;const reply=responses[i];if(i===2){hold=()=>s.end(reply);return}if(!reply){errors.push('unexpected GET');s.destroy();return}s.end(reply)})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 try{
  session=new GraphSession({receipt,gate,port:server.address().port,html});
  browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-background-networking','--disable-component-update']});
  const context=await browser.newContext({viewport:{width:1280,height:850},serviceWorkers:'block'});
  const attempts=[],pageErrors=[];await context.route('**/*',r=>{if(r.request().url()===url)return r.continue();attempts.push(r.request().url());return r.abort()});
  await context.routeWebSocket('**/*',ws=>{attempts.push(ws.url());ws.close()});
  const page=await context.newPage();page.on('pageerror',e=>pageErrors.push(String(e)));
  await page.exposeBinding('enotPilot',bindPilot(session,url));
  await page.goto(url);const status=page.locator('#swStatus'),refresh=page.locator('#swRefresh'),ack=page.locator('#swAck'),symbol=page.locator('#swSymbol'),svg=page.locator('#swCanvas svg');
  const state=async(s)=>{await page.waitForFunction(s=>document.querySelector('#swStatus').dataset.state===s,s);};
  const enabled=async()=>{await page.waitForFunction(()=>!document.querySelector('#swRefresh').disabled)};
  const empty=async()=>{A.equal(await svg.count(),0);for(const id of ['Meta','Count','Wait','Note'])A.equal(await page.locator('#sw'+id).textContent(),'')};
  await enabled();await state('no_current_snapshot');await empty();A.equal(hits,0);
  await refresh.click();await state('historical_delivery_unresolved');await empty();A.equal(hits,0);
  await ack.click();await enabled();await state('no_current_snapshot');await empty();A.equal(hits,0);A.equal(session.history()[0].events.at(-1).event,'unresolved_on_restart');console.log('PASS explicit historical ack clears stale view label, no GET');
  const painted=async(n,sym)=>{
   await state('current_synthetic');A.equal(await svg.count(),1);A.ok(await svg.isVisible());
   const bars=await svg.locator('g > title').allTextContents();const ohlc=bars.filter(x=>x.includes(' UTC · O '));A.equal(ohlc.length,7);A.ok(ohlc.at(-1).endsWith('C '+(103+n)));A.ok(!ohlc.some(x=>x.includes('C '+(999+n))));A.equal(await svg.locator('[data-open]').count(),0);
   A.ok((await page.locator('#swHeading').textContent()).startsWith(sym+'.P · 1 м'));A.ok((await page.locator('#swMeta').textContent()).includes('СИНТЕТИКА · НЕ РЫНОК'));A.equal(await page.locator('#swCount').textContent(),'7 / 7');
   A.ok(await svg.locator('[data-mark]').count()>=3);const labels=await svg.locator('[data-mark]').allTextContents();
   const png=await svg.screenshot();A.ok(png.length>10000);A.ok((await svg.boundingBox()).width>500);
   A.equal(session.history().at(-1).events.at(-1).event,'validated_candidate');
   console.log('PASS Chromium actual SVG',JSON.stringify({symbol:sym,candles:ohlc,labels,pngBytes:png.length,gets:hits})); 
  };
  await refresh.click();await painted(0,'SYNUSDT');A.equal(hits,2);
  await symbol.selectOption('ALTUSDT');await enabled();await state('no_current_snapshot');await empty();A.equal(hits,2);
  await refresh.click();await state('loading');await empty();for(let i=0;i<100&&!hold;i++)await sleep(10);A.ok(hold);A.equal(hits,3);hold();await painted(20,'ALTUSDT');A.equal(hits,4);
  await refresh.click();await state('failed_unknown_delivery');await empty();A.equal(hits,6);console.log('PASS invalid second payload removes actual SVG, labels, metadata and count; no retry');
  await page.reload();await enabled();await state('no_current_snapshot');await empty();await sleep(250);A.equal(hits,6);A.equal(session.history().length,4);
  A.deepEqual(attempts,[]);A.deepEqual(pageErrors,[]);A.deepEqual(errors,[]);console.log('PASS fresh document empty; zero automatic GET; zero browser external HTTP/WebSocket attempts; six fixture GET total');
 }finally{await browser?.close();try{session?.close()}catch{};socketSet.forEach(s=>s.destroy());await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
