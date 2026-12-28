'use strict';
// Isolated real Chromium, all HTTP(S) and WS blocked or answered by local synthetic fixtures.
// Usage: node browser-probe.cjs /path/to/Enot.html
const {chromium}=require('playwright'), A=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const file=pathToFileURL(process.argv[2]).href;
const BASE=Date.UTC(2026,11,28,20,0), STEP=900000;
let now=BASE+50*STEP+3000, offline=false, calls=[], other=[];
let fakeSymbolPrice=100;
let page, context, browser;
const settle=async(s)=>page.waitForFunction(s,undefined,{timeout:4000});
const field=id=>page.locator('#sw'+id);
const status=()=>field('Feed').textContent();
const read=async()=>({heading:await field('Heading').textContent(),meta:await field('Meta').textContent(),feed:await status(),price:await field('Price').textContent(),status:await field('Status').textContent(),drafts:await page.locator('#swCanvas [data-open]').count(),marks:await page.locator('#swCanvas [data-mark]').count(),svg:await page.locator('#swCanvas svg').count()});
const data=(sym,f)=>{
 const step=f==='1m'?60000:STEP, end=Math.floor(now/step)*step;
 const p=sym==='ETHUSDT'?200:fakeSymbolPrice;
 return Array.from({length:51},(_,i)=>[end-(50-i)*step,String(p+i),String(p+i+8),String(p+i-1),String(p+i+2),1,end-(50-i)*step+step-1]);
};
async function route(r){
 const u=new URL(r.request().url());
 if(u.protocol==='file:')return r.continue();
 if(u.hostname!=='fapi.binance.com'){other.push(u.origin);return r.abort()}
 const path=u.pathname.split('/').at(-1);
 calls.push([path,u.searchParams.get('symbol'),u.searchParams.get('interval'),now,offline]);
 if(offline)return r.abort();
 let body;
 if(path==='time')body={serverTime:now};
 else if(path==='klines')body=data(u.searchParams.get('symbol'),u.searchParams.get('interval'));
 else{other.push(path);return r.abort()}
 await r.fulfill({json:body,headers:{'access-control-allow-origin':'*','cache-control':'no-store'}});
}
(async()=>{
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||chromium.executablePath(),headless:true,args:['--no-sandbox','--disable-background-networking']});
 context=await browser.newContext({serviceWorkers:'block',viewport:{width:1280,height:900}});
 await context.route('**/*',route);
 await context.routeWebSocket('**/*',ws=>ws.close());
 page=await context.newPage();
 let errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.clock.setFixedTime(new Date(now));
 await page.goto(file);
 await settle(()=>document.querySelector('#swFeed').textContent.startsWith('Binance · получено'));
 let s=await read();console.log('START',s);
 A.match(s.heading,/BTCUSDT.P · 15/);A.equal(s.drafts,1);A.equal(s.marks,0);A.equal(s.svg,1);A.match(s.price,/BTCUSDT/);
 const meta0=s.meta;
 // Close the old open candle, and verify it moves into closed time range.
 now+=STEP;await page.clock.setFixedTime(new Date(now));await field('Refresh').click();await settle(()=>document.querySelector('#swFeed').textContent.startsWith('Binance · получено'));
 s=await read();console.log('CLOSE',s);A.notEqual(s.meta,meta0);A.equal(s.drafts,1);
 // Switch pair, then resume auto. Old label must not claim ETH prior to new response.
 await field('Symbol').fill('ETH');A.match(await status(),/Пауза/);
 await field('Auto').click();await settle(()=>document.querySelector('#swHeading').textContent.startsWith('ETHUSDT'));
 s=await read();console.log('PAIR',s);A.match(s.price,/ETHUSDT/);A.match(s.heading,/ETHUSDT.P/);
 // Network outage must remove live price and draft, hold the last labeled chart.
 const ethMeta=s.meta;offline=true;await field('Refresh').click();
 await settle(()=>document.querySelector('#swFeed').textContent.startsWith('Нет свежих данных'));
 s=await read();console.log('OUTAGE',s);A.equal(s.price,'');A.equal(s.drafts,0);A.equal(s.meta,ethMeta);A.match(s.status,/Остался прежний график/);
 offline=false;now+=STEP;await page.clock.setFixedTime(new Date(now));await field('Refresh').click();await settle(()=>document.querySelector('#swFeed').textContent.startsWith('Binance · получено'));
 s=await read();console.log('RESTORE',s);A.equal(s.drafts,1);A.notEqual(s.meta,ethMeta);
 // Replayed pair/interval response with internally coherent but older exchange clock.
 const freshMeta=s.meta;now-=STEP*3;await field('Refresh').click();
 await settle(()=>!document.querySelector('#swFeed').textContent.startsWith('Проверяю'));
 s=await read();console.log('REPLAY',s);
 const replayRefused=s.meta===freshMeta && s.price==='' && /Нет свежих данных|остановлено/.test(s.feed);
 console.log('replay_refused',replayRefused);
 // Explicit archive remains archived, no network needed, no current price.
 offline=true;const n=calls.length;await field('Archive').click();s=await read();console.log('ARCHIVE',s);
 A.match(s.meta,/Архив/);A.equal(s.price,'');A.equal(s.drafts,0);A.equal(calls.length,n);A.deepEqual(errors,[]);A.deepEqual(other,[]);
 console.log('PASS 5 baseline cases; replay guard',replayRefused?'PASS':'FAIL');
 if(!replayRefused)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{if(browser)await browser.close()});
