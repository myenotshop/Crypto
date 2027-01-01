'use strict';
// node depth.js series.json — на сколько ответ отличается от ответа по 30 страницам (30 000 свечей) при меньшей глубине.
const fs=require('node:fs'),{isMainThread,Worker,parentPort,workerData}=require('node:worker_threads'),L=require('../../../screener/core/lesson1.js');
const PAGE=1000,MAX=+process.env.MAX||30,line=(c,x)=>x&&[x.price,c.bars[x.k][0]];
const look=e=>{const c=e.main,s=e.say();return [s.direction,JSON.stringify([line(c,c.lead),line(c,c.guard)]),s.doubt.join(),c.side]};
if(isMainThread){
 const sum={};let left=4;
 for(let w=0;w<4;w++)new Worker(__filename,{argv:process.argv.slice(2),workerData:w}).on('message',m=>{
  for(const k in m){const a=sum[k]??=m[k].map(()=>0);m[k].forEach((v,i)=>a[i]+=v)}
  if(!--left){console.log('глубина: моментов · другое направление · другие линии · другие сомнения · другая сторона · противоположное направление');for(const k of Object.keys(sum).sort())console.log(k,sum[k].join(' · '))}
 });
}else{
 const sum={};
 JSON.parse(fs.readFileSync(process.argv[2])).filter(x=>x[2].length>PAGE*MAX).forEach(([,step,rows],n)=>{
  if(n%4!==workerData)return;
  const ends=[];for(let e=rows.length;e>=PAGE*MAX;e-=+process.env.STEP||1e9)ends.push(e);if(!process.env.STEP)ends.push(PAGE*MAX);
  for(const end of ends){
   const at=p=>{const e=new L.Enot();for(const r of rows.slice(end-p*PAGE,end))e.add(r);return look(e)},want=at(MAX);
   for(const p of [1,2,3,5,7,10,15,20,30,40].filter(p=>p<MAX&&(!process.env.FROM||p>=+process.env.FROM))){
    const got=at(p),a=sum[(step===900?'15м ':'1ч ')+String(p).padStart(2)]??=[0,0,0,0,0,0];a[0]++;
    for(let i=0;i<4;i++)a[i+1]+=got[i]!==want[i];
    a[5]+=got[0]*want[0]<0;
   }
  }
 });
 parentPort.postMessage(sum);
}
