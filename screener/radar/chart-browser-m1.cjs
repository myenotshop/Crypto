'use strict';
// node chart-browser-m1.cjs Enot.html [снимок.png] · Chromium, внешняя сеть закрыта, ответы искусственные
const {chromium}=require('playwright'),A=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const {next}=require('./structure.js');
const NINE=['1m','3m','5m','15m','1h','4h','1d','1w','1M'],NOW=Date.UTC(2026,11,28,21,7,33);
const calls=[],other=[],errors=[];
function bars(f,p){
 let t=f==='1M'?Date.UTC(2021,10,1):NOW-62*(next(0,f)),a=[];
 if(f!=='1M'){const s=next(0,f),o=f==='1w'?259200000:0;t=Math.floor((t+o)/s)*s-o}
 while(t<=NOW){const i=a.length,q=p+Math.abs(i%6-3)*4+i/10;a.push([t,q,q+6,q-2,q+(i%2?3:-1),1,next(t,f)-1].map((v,k)=>k&&k<5?String(v):v));t=next(t,f)}
 return a;
}
(async()=>{
 const browser=await chromium.launch(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{});
 try{
 const ctx=await browser.newContext({viewport:{width:1280,height:900},serviceWorkers:'block'});
 await ctx.route('**/*',async r=>{
  const u=new URL(r.request().url()),path=u.pathname.split('/').at(-1),q=u.searchParams;
  if(u.protocol==='file:')return r.continue();
  if(u.hostname!=='fapi.binance.com'){other.push(u.href);return r.abort()}
  calls.push([path,q.get('symbol'),q.get('interval')]);
  if(path==='time')return r.fulfill({json:{serverTime:NOW},headers:{'access-control-allow-origin':'*'}});
  if(path==='klines')return r.fulfill({json:bars(q.get('interval'),q.get('symbol')==='ETHUSDT'?200:100),headers:{'access-control-allow-origin':'*'}});
  return r.abort();
 });
 await ctx.routeWebSocket('**/*',w=>w.close());
 const page=await ctx.newPage();page.on('pageerror',e=>errors.push(e.message));
 await page.clock.setFixedTime(new Date(NOW));await page.goto(pathToFileURL(process.argv[2]).href);
 const $=id=>page.locator('#sw'+id),live=()=>page.waitForFunction(()=>document.querySelector('#swFeed').textContent.startsWith('Binance · получено'),undefined,{timeout:5000});
 await live();
 A.equal(await $('Heading').textContent(),'BTCUSDT.P · 15 м');
 const frames=await page.locator('#swPeriods button').evaluateAll(b=>b.map(x=>x.dataset.frame));
 console.log('кнопки',frames.join(' '));A.deepEqual(frames,NINE);
 for(const f of NINE){
  const n=calls.length;await page.locator('#swPeriods button[data-frame="'+f+'"]').click();await live();
  A.deepEqual(calls.slice(n),[['time',null,null],['klines','BTCUSDT',f]]);
  A.equal(await page.locator('#swPeriods button[aria-pressed=true]').getAttribute('data-frame'),f);
  A.equal(await page.locator('#swCanvas [data-open]').count(),1);
 }
 // Подмена подписи кнопки в DOM не открывает секунды: команда закреплена при создании.
 await page.evaluate(()=>{document.querySelector('#swPeriods button[data-frame="1m"]').dataset.frame='15s'});
 let n=calls.length;await page.locator('#swPeriods button[data-frame="15s"]').click();await live();
 A.deepEqual(calls.slice(n).map(c=>c[2]),[null,'1m']);
 await page.evaluate(()=>{document.querySelector('#swPeriods button[data-frame="15s"]').dataset.frame='1m'});
 await page.locator('#swPeriods button[data-frame="15m"]').click();await live();
 await $('Symbol').fill('ETH');A.match(await $('Feed').textContent(),/Пауза/);await $('Auto').click();
 await page.waitForFunction(()=>document.querySelector('#swHeading').textContent==='ETHUSDT.P · 15 м');
 if(process.argv[3])await page.locator('#enotSwing').screenshot({path:process.argv[3]});
 n=calls.length;await $('Archive').click();
 for(const f of NINE){await page.locator('#swPeriods button[data-frame="'+f+'"]').click();A.match(await $('Meta').textContent(),/^Архив/)}
 A.equal(calls.length,n);A.equal(calls.filter(c=>c[0]==='aggTrades').length,0);A.deepEqual(other,[]);A.deepEqual(errors,[]);
 console.log('PASS · запросов',calls.length,'· aggTrades 0 · чужих адресов 0 · Chromium',browser.version());
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message.split('\n').slice(0,6).join(' | '));process.exitCode=1});
