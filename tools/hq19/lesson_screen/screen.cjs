'use strict';
// ENOT_HTML — локальная сборка, CHROMIUM_PATH — путь к Chromium.
// Все сетевые запросы перехвачены. Программа получает только подготовленные ряды.
const {chromium}=require('playwright'),A=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const {core,base,a9,both,bos,b3,rise,b3sure,mirror,quiet,long,eth}=require('./cases.cjs');
const url=pathToFileURL(path.resolve(process.env.ENOT_HTML||path.join(core,'Enot.html'))).href;
const t=Date.UTC(2026,10,9,8),dt=900000,at=i=>t+i*dt;
const checks=[],errors=[],observations={},failed=[];
function expect(name,actual,want){
 try{if(want instanceof RegExp)A.match(actual,want);else A.deepEqual(actual,want);checks.push(name)}
 catch{failed.push({name,actual,want:want instanceof RegExp?String(want):want})}
}
const chromiumLocal=path.resolve('../temp/shell/chromium');
async function main(){
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||(fs.existsSync(chromiumLocal)?chromiumLocal:undefined),args:['--disable-gpu','--disable-dev-shm-usage']});
 async function open(rows,width=1240,start=rows.length,coin='TESTUSDT'){
  const p=await browser.newPage({viewport:{width,height:860},serviceWorkers:'block'});
  p.on('pageerror',e=>errors.push(e.message));p.setDefaultTimeout(6000);
  const raw=rows.concat([[100,150,70,130]]).map((r,i)=>[at(i),...r.map(String),1,at(i+1)-1,100,1]);
  let n=start;
  await p.addInitScript(([coin,now])=>{
   const stamp=Date.now.bind(Date),from=stamp();
   window.simNow=now;Date.now=()=>window.simNow+stamp()-from;
   localStorage.setItem('enot-chart-v1',JSON.stringify({symbol:coin,tf:'15m',layer:true,swings:true}));
  },[coin,at(start)+1000]);
  await p.route(/^https?:/,async r=>{
   const u=new URL(r.request().url()),headers={'access-control-allow-origin':'*'};
   try{
    if(u.pathname.endsWith('/time'))return await r.fulfill({headers,json:{serverTime:await p.evaluate(()=>Date.now())}});
    if(u.pathname.endsWith('/klines')&&u.searchParams.get('interval')==='15m'&&u.searchParams.get('symbol')===coin)return await r.fulfill({headers,json:raw.slice(0,n+1).slice(-Number(u.searchParams.get('limit')))});
    await r.abort();
   }catch(e){if(!p.isClosed())errors.push(String(e))}
  });
  await p.goto(url);const ready=count=>p.waitForFunction(k=>+document.querySelector('#enotChart').dataset.closed===k,count);
  await ready(Math.min(n,999));
  const take=async k=>{
   if(k)await p.locator('#chRange').evaluate((r,n)=>{r.value=n;r.dispatchEvent(new Event('input'))},k);
   return await p.evaluate(()=>{
    const str=x=>document.getElementById('ch'+x).textContent,d=document.getElementById('enotChart').dataset;
    return {closed:Number(d.closed),open:d.open,say:str('Say'),wait:str('Wait'),note:str('Note'),marks:d.marks,events:d.events,fakes:d.fakes,swings:d.swings};
   });
  };
  const inspect=async name=>{
   await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))));
   const result=await p.evaluate(()=>{
     const {labels,bars,hidden}=EnotChart.picture(),over=(a,b)=>a.x<b.x+b.w&&b.x<a.x+a.w&&a.y<b.y+b.h&&b.y<a.y+a.h;
     return {overflow:document.documentElement.scrollWidth-innerWidth,labels:labels.map(x=>x.text),hidden,
     bad:labels.filter((a,i)=>labels.some((b,j)=>i!==j&&over(a,b))||bars.some(b=>over(a,b))).map(a=>a.text)};
   });
   observations[name]=result;expect(name+' наложения',result.bad,[]);expect(name+' ширина',result.overflow,0);
  };
  const extend=async count=>{n=count;await p.evaluate(t=>{window.simNow=t;window.dispatchEvent(new Event('online'))},at(n)+1000);await ready(n)};
  return {p,take,inspect,extend,close:()=>p.close()};
 }
 try{
  for(const width of [1240,390]){
   const q=await open(a9,width),s=await q.take();
   expect(width+' открытая свеча есть',s.open,String(at(9)));expect(width+' открытая свеча не меняет HH',s.marks,'HH:'+at(6));
   expect(width+' нет события из открытой свечи',s.events,'');expect(width+' нет ранней HH',(await q.take(5)).marks,'');
   const old=await q.take(6);expect(width+' первая HH',old.marks,'HH:'+at(3));
   const w=await q.take(8);expect(width+' до переноса',w.marks,old.marks);expect(width+' тень',w.fakes,'CONF:'+at(6));
   expect(width+' объяснение тени',w.wait,/выше последней HH: 114/);
   const moved=await q.take(9);expect(width+' после переноса',moved.marks,'HH:'+at(6));expect(width+' прежняя Fake удалена',moved.fakes,'');
   await q.inspect('А9 '+width);expect(width+' повтор 6',await q.take(6),old);
   await q.p.locator('#chForward').click();expect(width+' время HH',(await q.take()).note,/110 \(09.11 10:45\).*11:30/);
   await q.take(9);await q.p.locator('#chForward').click();const note=(await q.take()).note;
   expect(width+' время А9',note,/114 \(09.11 11:30\).*12:15/);observations['А9 время '+width]=note;
   await q.close();
  }
  for(const [name,rows,event] of [['оба',both,'CONF:'+at(3)+':'+at(10)],['только BOS',bos,'BOS:'+at(0)+':'+at(10)]]){
   const q=await open(rows);expect(name,(await q.take()).events,event);await q.close();
  }
  for(const [name,rows] of [['Б3 до направления',b3],['Б3 после роста',b3sure],['Б3 после снижения',mirror(b3sure)],['77-034',eth()]]){
   const q=await open(rows,390,rows.length,name==='77-034'?'ETHFIUSDT':'TESTUSDT');
   const s=await q.take();observations[name]={say:s.say,wait:s.wait,events:s.events};
   expect(name+' ожидание',s.say,/^Жду/);expect(name+' причина',s.say,/место линии слома не определено/);
   if(name==='77-034'){
    expect('77-034 слом на 126',s.events.split(' ').at(-1),'BOS:'+at(53)+':'+at(126));
    expect('77-034 линии',s.wait,/BOS\? 0,6416.*CONF\? 0,6156/);
    expect('77-034 нет раннего слома',(await q.take(126)).events.includes('BOS'),false);
    expect('77-034 момент спора',(await q.take(127)).say,/место линии слома не определено/);
    await q.take(160);
    expect('77-034 спорная классификация',s.wait,/боковик.*спорн/);
    await q.p.locator('#chBack').click();
    expect('77-034 показ последней LL',(await q.take()).note,/LL .*0,6156/);
   }else if(rows.length>10){
    const d=await q.take(12);expect(name+' тренд',d.say,name.endsWith('роста')?'▲ Рост':'▼ Снижение');
    expect(name+' откат',d.wait,/50%/);await q.take(rows.length);
   }
   await q.inspect(name+' 390');
   if(name==='77-034'){
    expect('77-034 подпись на экране',observations[name+' 390'].labels.includes('LL'),true);
    if(process.env.SNAP){await q.p.evaluate(()=>window.scrollTo(0,0));await q.p.screenshot({path:process.env.SNAP,fullPage:true})}
   }
   await q.close();
  }
  const a=await open(long,1240,999);
  await a.extend(long.length);const s=await a.take();expect('дозагрузка 1021',s.closed,1021);
  expect('HH сохранена',s.marks,'HH:'+at(3));expect('линии сохранены',s.wait,/BOS\? 90.*CONF\? 110/);
  await a.p.locator('#chBack').click();expect('доступ к старой точке',(await a.take()).note,/110 .*11:30/);
  await a.close();const b=await open(long);const fresh=await b.take();await b.close();
  observations['окно']=[s,fresh].map(({closed,marks,wait})=>({closed,marks,wait}));
  expect('новый сеанс ограничен',fresh.closed,999);expect('при новом сеансе опора вне окна',fresh.marks,'');
  const prefix=base.map(row=>row.map(v=>v+0.1234)),samples=[];
  for(const price of [100,100.4321]){
   const q=await open(prefix.concat(quiet(60).map(()=>[price,105,95,price])));
   await q.take(6);await q.p.locator('#chForward').click();const {marks,wait,note}=await q.take();
   samples.push({marks,wait,note});
   if(price===100)expect('старая опора за 60 свечами',(await q.take(66)).wait,/BOS\? 90,1234.*CONF\? 110,1234/);
   await q.close();
  }
  observations['подмена будущего']=samples;
  expect('цена на экране не зависит от последующих 60 свечей',samples[0],samples[1]);
  expect('точность старой опоры',samples[0].wait,/BOS\? 90,1234.*CONF\? 110,1234/);
 }finally{await browser.close()}
 expect('ошибки страницы',errors,[]);
 const report={chromium:browser.version(),passed:checks.length,failed,errors,observations,checks};
 console.log(JSON.stringify(report,null,2));process.exitCode=failed.length?1:0;
}
main().catch(e=>{console.error(e);process.exitCode=2});
