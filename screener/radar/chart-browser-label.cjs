'use strict';
// node chart-browser-label.cjs Enot.html [снимок] · Chromium, внешняя сеть закрыта, ответы искусственные
const {chromium}=require('playwright'),A=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const M15=900000,T0=Date.UTC(2026,11,28),B=[110,108,106,100,105,108,112,104,90,94,90,99,104,107,95,101,106,109],NOW=T0+B.length*M15+3000;
const other=[],errors=[];let offline=false;
const rows=k=>B.concat([1]).map((l,i)=>[T0+i*M15,...(i<B.length?[l+2,l+4,l,l+3]:[3,4,1,2]).map(x=>String(x*k)),1,T0+(i+1)*M15-1]);
(async()=>{
 const browser=await chromium.launch(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{});
 try{for(const [name,width,height] of [['desktop',1280,1000],['phone',390,844]]){
  offline=false;
  const ctx=await browser.newContext({viewport:{width,height},serviceWorkers:'block',deviceScaleFactor:2});
  await ctx.route('**/*',async r=>{
   const u=new URL(r.request().url()),path=u.pathname.split('/').at(-1);
   if(u.protocol==='file:')return r.continue();
   if(u.hostname!=='fapi.binance.com'){other.push(u.href);return r.abort()}
   if(offline)return r.abort();
   return r.fulfill({json:path==='time'?{serverTime:NOW}:rows(u.searchParams.get('symbol')==='ETHUSDT'?3:1),headers:{'access-control-allow-origin':'*'}});
  });
  await ctx.routeWebSocket('**/*',w=>w.close());
  const page=await ctx.newPage();page.on('pageerror',e=>errors.push(e.message));
  await page.clock.setFixedTime(new Date(NOW));await page.goto(pathToFileURL(process.argv[2]).href);
  const $=id=>page.locator('#sw'+id),note=()=>$('Note').innerText(),live=()=>page.waitForFunction(()=>document.querySelector('#swFeed').textContent.startsWith('Binance · получено'),undefined,{timeout:5000});
  await live();
  A.equal(await $('Note').isVisible(),false);A.equal(await page.locator('[data-mark]').count(),0);
  await $('Layer').check();
  let t=await note();for(const x of ['LL · ','доступна с 2026-12-28 04:15 UTC','минимум 100 · свеча 2026-12-28 00:45','закрытых свечей 18','Открытая свеча 2026-12-28 04:30 не участвует','Равные минимумы 90'])A.ok(t.includes(x),x+' | '+t);
  A.equal(await page.locator('[data-mark]').count(),2);A.equal(await page.locator('[data-open]').count(),1);
  // Весь текст внутри экрана, без горизонтальной прокрутки пояснения.
  const box=await $('Note').evaluate(n=>[n.scrollWidth<=n.clientWidth+1,n.getBoundingClientRect().right<=innerWidth+1]);A.deepEqual(box,[true,true]);
  if(process.argv[3])await page.locator('#enotSwing').screenshot({path:process.argv[3]+'-'+name+'.png'});
  await page.locator('[data-mark="0"]').focus();await page.keyboard.press('Enter');
  t=await note();A.match(t,/Сравнить не с чем/);A.doesNotMatch(t,/Открытая свеча/);A.equal(await page.locator('[data-open]').count(),0);
  await $('Symbol').fill('ETH');A.match(await note(),/BTCUSDT\.P/);await $('Auto').click();await live();
  t=await note();A.match(t,/ETHUSDT\.P/);A.match(t,/минимум 300/);A.doesNotMatch(t,/BTCUSDT|минимум 100/);
  offline=true;await $('Refresh').click();await page.waitForFunction(()=>document.querySelector('#swFeed').textContent.startsWith('Нет свежих'));
  t=await note();A.match(t,/минимум 300/);A.doesNotMatch(t,/Открытая свеча/);
  await $('Archive').click();A.match(await $('Meta').textContent(),/^Архив/);A.doesNotMatch(await note(),/ETHUSDT|минимум 300/);
  await $('Layer').uncheck();A.equal(await $('Note').isVisible(),false);
  await ctx.close();console.log('PASS',name);
 }
 A.deepEqual(other,[]);A.deepEqual(errors,[]);console.log('PASS · чужих адресов 0 · Chromium',browser.version());
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message.split('\n').slice(0,6).join(' | '));process.exitCode=1});
