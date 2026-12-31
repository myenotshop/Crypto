'use strict';
// Для screen.py: свечи и ожидаемые метки из stdin, настоящая страница в Chromium.
const {chromium}=require('playwright'),path=require('node:path'),{pathToFileURL}=require('node:url');
(async()=>{
 const jobs=JSON.parse(require('node:fs').readFileSync(0,'utf8')),b=await chromium.launch(),c={};
 const add=(k,n=1)=>{c[k]=(c[k]||0)+n},bad=[],errors=[];
 const one=async job=>{
  const p=await b.newPage(),now=job.raw.at(-1)[0]+1000;p.on('pageerror',e=>errors.push(job.coin+' '+e.message));
  await p.addInitScript(([now,coin,tf])=>{const real=Date.now.bind(Date),t0=real();Date.now=()=>now+real()-t0;localStorage.setItem('enot-chart-v1',JSON.stringify({symbol:coin,tf,layer:true,swings:true}))},[now,job.coin,job.tf]);
  await p.route(/^https:/,r=>{const u=new URL(r.request().url()),headers={'access-control-allow-origin':'*'};
   if(u.pathname.endsWith('/time'))return p.evaluate(()=>Date.now()).then(serverTime=>r.fulfill({headers,json:{serverTime}})).catch(()=>{});
   if(u.pathname.endsWith('/klines'))return r.fulfill({headers,json:job.raw.slice(-u.searchParams.get('limit'))});
   return r.abort()});
  await p.goto(pathToFileURL(path.join(__dirname,'../../../screener/core/Enot.html')).href);
  await p.waitForFunction(()=>document.getElementById('enotChart').dataset.source==='live',null,{timeout:15000});
  for(const w of [...job.want].reverse()){
   if(w.n<job.raw.length-1)await p.evaluate(n=>{const r=document.getElementById('chRange');r.value=n;r.dispatchEvent(new Event('input'))},w.n);
   const d=await p.evaluate(()=>({...document.getElementById('enotChart').dataset,text:document.getElementById('chSay').textContent}));
   const marks=d.marks?d.marks.split(' '):[],rest=marks.filter(x=>!w.marks.includes(x));
   add('положений');add('меток',marks.length);add('направление названо',+(d.say!=='0'));
   // Равные края: сданный Енот не называет свечу, экран ставит на последнюю. Таких лишних меток ровно столько же.
   const good=+d.closed===w.n&&w.marks.every(x=>marks.includes(x))&&rest.length===w.equal&&(d.say==='0'?d.text.startsWith('Жду · '):+d.say===w.direction);
   const list=x=>x?x.split(' '):[],same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
   const more={события:same(list(d.events),w.events),'ложные пробои':same(list(d.fakes).sort(),w.fakes),свинги:same(list(d.swings).sort(),w.swings)};
   add('событий',w.events.length);add('ложных пробоев',w.fakes.length);add('свингов',w.swings.length);
   for(const k in more)if(!more[k]){add('разошлись '+k);bad.push([job.coin,job.tf,w.n,k])}
   // Подписи против свечей по точкам экрана: координаты берём у самого графика.
   const box=await p.locator('#chPlot').boundingBox();
   for(const turn of [0,400,-900]){
    if(turn){await p.mouse.move(box.x+box.width/2,box.y+box.height/2);await p.mouse.wheel(0,turn)}
    await p.waitForTimeout(90);
    const over=await p.evaluate(()=>{const {labels,hidden,bars}=EnotChart.picture(),x=(a,b)=>a.x<b.x+b.w&&b.x<a.x+a.w&&a.y<b.y+b.h&&b.y<a.y+a.h;
     return {n:labels.length,hidden,bad:labels.filter((a,i)=>labels.some((b,j)=>i!==j&&x(a,b))||bars.some(b=>x(a,b))||/CONF|BOS/.test(a.text)&&!(a.line!==null&&Math.max(a.y-a.line,a.line-a.y-a.h)<=25)).map(a=>a.text)}});
    add('подписей',over.n);add('подписей без места',over.hidden);if(over.bad.length){add('наложений',over.bad.length);bad.push([job.coin,job.tf,w.n,'наложение',over.bad])}
   }
   if(!good){add('разошлось');bad.push([job.coin,job.tf,w.n,d.closed,d.say,w.direction,rest,w.marks.filter(x=>!marks.includes(x))])}
  }
  await p.close();add('экранов');
 };
 const queue=[...jobs];await Promise.all([1,2,3].map(async()=>{while(queue.length)await one(queue.shift())}));
 console.log(c,'ошибок страницы',errors.length,...errors.slice(0,3));for(const x of bad.slice(0,5))console.log(JSON.stringify(x));
 await b.close();process.exitCode=bad.length||errors.length?1:0;
})();
