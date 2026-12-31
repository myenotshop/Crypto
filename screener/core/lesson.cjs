'use strict';
// Учебный поток цен для проверки службы: выдуманный рынок с ответами в формате Binance и поломками по заказу.
// node lesson.cjs ПОРТ ЗЕРНО НАЧАЛО,БАЗА,УСКОРЕНИЕ [ШАГ] — отдельный процесс на 127.0.0.1.
const http=require('node:http'),MIN=60000,HOUR=3600000;
function rng(seed){let a=seed>>>0;return()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296}}
// Цена на каждую минуту от from. Свеча собирается из минут, поэтому текущая растёт вместе с часами.
function market(seed,from,minutes,step=.0016){
 const r=rng(seed),cent=x=>Math.round(x*100)/100,p=[cent(1000+r()*500)];
 for(let i=1;i<=minutes;i++)p.push(cent(p[i-1]*(1+step*(r()+r()+r()-1.5)*1.2)));
 const at=t=>p[Math.floor((t-from)/MIN)],ready=new Map(),size={'5m':5*MIN,'15m':15*MIN,'1h':HOUR,'4h':4*HOUR};
 const m={from,now:from,fail:'',stale:0,calls:0,flip:0,at,
  bar(tf,t,now=m.now){
   const key=tf+t,done=t+size[tf]<=now;if(done&&ready.has(key))return ready.get(key);
   const end=Math.min(now,t+size[tf]),a=(t-from)/MIN,b=Math.floor((end-from)/MIN);let h=p[a],l=p[a];
   for(let i=a;i<=b;i++){h=Math.max(h,p[i]);l=Math.min(l,p[i])}
   const row=[t,String(p[a]),String(h),String(l),String(p[b]),'10',t+size[tf]-1,'900000',done?80:80+Math.floor((now-t)/1000)];if(done)ready.set(key,row);return row;
  },
  rows(tf,first,limit,now=m.now){const out=[];for(let t=Math.max(from,Math.ceil(first/size[tf])*size[tf]);t<=now&&out.length<limit;t+=size[tf])out.push(m.bar(tf,t,now));return out},
  rate:t=>((t/HOUR/8*7)%11-5)/50000,
  rates(first,limit){const out=[];for(let t=Math.ceil((first-3)/8/HOUR)*8*HOUR;t+3<=m.now&&out.length<limit;t+=8*HOUR)out.push({fundingTime:t+3,fundingRate:String(m.rate(t))});return out},
  // Ответ или код ошибки. Поломка держится, пока её не снимут.
  answer(route){
   m.calls++;const u=new URL(route,'http://x'),q=u.searchParams,kind=u.pathname.slice(1),f=m.fail,now=m.now-(f==='stale'?m.stale:0);
   if(f==='offline'||f==='half'&&m.flip++%4>1)throw new TypeError('fetch failed');
   if(f==='hang')return 'hang';
   if(f==='forbidden')return 403;if(f==='limit')return 429;if(f==='error')return 500;if(f==='garbage')return {code:0};
   if(kind==='time')return {serverTime:now};
   if(kind==='klines'){
    if(f==='nolines')return 500;
    const out=m.rows(q.get('interval'),+q.get('startTime'),+q.get('limit'),now);
    if(f==='hole')out.splice(out.length>>1,1);
    if(f==='short')out.splice(-3);
    return out;
   }
   if(kind==='fundingRate')return f==='norates'?500:f==='cutrates'?[]:m.rates(+q.get('startTime'),+q.get('limit'));
   return 404;
  },
  // Для проверок без сети.
  get:async route=>{const x=m.answer(route);if(typeof x==='number')throw Error('Источник ответил ошибкой '+x+'.');if(x==='hang')throw Object.assign(Error('x'),{name:'TimeoutError'});return x}};
 return m;
}
// Рынок вокруг выбранного мига: до него хватает свечей на расчёт, после — на несколько суток.
const stage=(seed,base,step)=>market(seed,Math.floor(base/4/HOUR)*4*HOUR-300*4*HOUR,300*240+9000,step);
module.exports={market,rng,stage};
if(require.main===module){
 const [port,seed,clock,step]=process.argv.slice(2),[t0,base,speed]=clock.split(',').map(Number),m=stage(+seed,base,step?+step:undefined);
 http.createServer((q,r)=>{
  // Управление поломками есть только у учебного рынка.
  if(q.url.startsWith('/fail/')){m.fail=q.url.slice(6);return r.end('ok')}
  m.now=Math.round(base+(Date.now()-t0)*speed);let x;
  try{x=m.answer(q.url)}catch{return q.socket.destroy()}
  if(x==='hang')return;
  if(typeof x==='number')return r.writeHead(x).end('{}');
  r.writeHead(200,{'content-type':'application/json'}).end(JSON.stringify(x));
 }).listen(+port,'127.0.0.1',()=>console.log('готов'));
}
