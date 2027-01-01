'use strict';
// Десять настоящих минут без экранов: сделка открыта, оба экрана закрыты, внутри стоп или цель. node ten.cjs, около 14 минут.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),{chromium}=require('playwright'),{serve}=require('./service.cjs'),{stage}=require('./lesson.cjs'),Trade=require('./trade.js'),{parse}=require('./market.js'),{spawn}=require('node:child_process');
const M5=3e5,STEP=.006,say=x=>console.log(new Date().toISOString(),x);
(async()=>{
 let sc;
 for(let seed=1;!sc;seed++){const base=Date.UTC(2026,1,2,3),m=stage(seed,base,STEP);m.now=base+20*M5;const e=Trade.advance(Trade.create(1000,base-M5),parse(m.rows('5m',base-250*M5,1000),'5m',m.now).closed,'5m'),i=e.findIndex(x=>x.type==='enter'),out=e[i+1];if(i>=0&&out?.type==='exit'&&out.t-e[i].t===2*M5)sc={seed,base:e[i].t-40000,out}}
 const t0=Date.now(),port=18997,dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ten-')),clock=[t0,sc.base,1].join();
 const m=spawn(process.execPath,[path.join(__dirname,'lesson.cjs'),port,sc.seed,clock,STEP]);await new Promise(ok=>m.stdout.once('data',ok));
 const s=await serve({dir,port:0,plan:{symbol:'BTCUSDT',tf:'5m',risk:.01,refill:false},source:'http://127.0.0.1:'+port+'/',local:()=>sc.base+Date.now()-t0,say});
 const b=await chromium.launch(),pages=[];
 for(let i=0;i<2;i++){const p=await(await b.newContext()).newPage();await p.route(/^https:/,r=>r.abort());await p.goto(s.url+'#code='+(i?s.users.code('owner'):s.code));pages.push(p)}
 await Promise.all(pages.map(p=>p.waitForFunction(()=>/Защита стоит/.test(document.getElementById('kpGuard').textContent),null,{timeout:120000})));
 say('Сделка открыта, экранов '+pages.length);await b.close();const from=Date.now();
 await new Promise(ok=>setTimeout(ok,630000));
 const v=s.keeper.view(),out=v.events.find(e=>e.type==='exit');
 const r={minutes:(Date.now()-from)/60000,screens:v.screens,steady:v.steady,exit:out&&{why:out.why,price:out.price,late:(out.seen-out.t)/1000,intime:out.intime},expected:{why:sc.out.why,price:sc.out.price},crashes:v.crashes};
 console.log(JSON.stringify(r));await s.stop();m.kill();
 process.exitCode=r.steady&&r.screens===0&&out?.why===sc.out.why&&out.price===sc.out.price&&out.intime?0:1;
})().catch(e=>{console.error(e);process.exit(1)});
