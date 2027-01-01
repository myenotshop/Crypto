'use strict';
// node window.js series.json — зависит ли ответ урока 1 от начала окна. Один и тот же последний момент, разное число свечей слева.
// Сравниваются направление, причина, обе линии и последняя точка. Правда — 10 страниц истории.
const fs=require('node:fs'),{isMainThread,Worker,parentPort,workerData}=require('node:worker_threads'),L=require('../../../screener/core/lesson1.js');
const PAGE=1000,MAX=10;
const load=rows=>{const e=new L.Enot();for(const r of rows)e.add(r);return e};
const state=e=>{const a=e.sets.flatMap(p=>p.all.map(c=>c.sure?c.state():null));return a.includes(null)?null:a.join('|')};
const line=(c,x)=>x&&[x.price,c.bars[x.k][0]];
const look=e=>{const c=e.main,s=e.say(),t=c.log.filter(L.role).at(-1);return {dir:s.direction,lines:JSON.stringify([line(c,c.lead),line(c,c.guard)]),all:JSON.stringify([s.direction,s.why,line(c,c.lead),line(c,c.guard),t&&[c.bars[t.k][0],t.price]])}};
if(isMainThread){
 const sum={};let left=4;
 for(let w=0;w<4;w++)new Worker(__filename,{argv:process.argv.slice(2),workerData:w}).on('message',m=>{
  for(const k in m)sum[k]=(sum[k]||0)+m[k];
  if(!--left)for(const k of Object.keys(sum).sort())console.log(k,sum[k]);
 });
}else{
 const sum={},hit=k=>sum[k]=(sum[k]||0)+1;
 JSON.parse(fs.readFileSync(process.argv[2])).forEach(([name,step,rows],n)=>{
  if(n%4!==workerData)return;
  const tf=step===900?'15м':'1ч';
  for(let k=1;k<=4;k++){
   const end=PAGE*MAX+Math.floor((rows.length-PAGE*MAX-60)*k/4);if(end<PAGE*MAX||rows.length<PAGE*MAX+60)continue;
   const cut=p=>rows.slice(end-p*PAGE,end),truth=load(cut(MAX)),want=look(truth),one=look(load(cut(1)));
   hit(tf+' моментов');
   if(one.all!==want.all)hit(tf+' · 1000 свечей: что-то другое');
   if(one.lines!==want.lines)hit(tf+' · 1000 свечей: другие линии');
   if(one.dir!==want.dir)hit(tf+' · 1000 свечей: другое направление');
   let was=state(load(cut(1))),p=1,done=false;
   while(p<MAX&&!done){p++;const e=load(cut(p)),s=state(e);done=s!==null&&s===was;was=s;
    if(done){hit(tf+' · сошлось на странице '+p);if(look(e).all!==want.all)hit(tf+' · СОШЛОСЬ, НО ОТВЕТ НЕ ТОТ');
     // Одинаковый отпечаток обещает одинаковое будущее: ещё 50 свечей.
     const a=load(cut(p-1)),b=e;for(const r of rows.slice(end,end+50)){a.add(r);b.add(r);if(look(a).all!==look(b).all){hit(tf+' · РАЗОШЛИСЬ ПОСЛЕ');break}}}}
   if(!done)hit(tf+' · не сошлось за '+MAX);
  }
 });
 parentPort.postMessage(sum);
}
