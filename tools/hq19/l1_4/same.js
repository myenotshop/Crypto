'use strict';
// node same.js ПРЕЖНИЙ_lesson1.js rows.json [ДЛИНА] — быстрый счёт против прежнего: всё, что видит экран, на каждой свече.
const fs=require('node:fs'),path=require('node:path'),{isMainThread,Worker,parentPort,workerData}=require('node:worker_threads');
const [,,old,file,cut]=process.argv;
if(isMainThread){let left=4,n=0,bad=[];for(let w=0;w<4;w++)new Worker(__filename,{argv:process.argv.slice(2),workerData:w}).on('message',m=>{n+=m.n;bad.push(...m.bad);if(!--left)console.log('свечей',n,'расхождений',bad.length,bad.slice(0,3))})}
else{
 const A=require(path.resolve(old)),B=require('../../../screener/core/lesson1.js'),bad=[];let n=0;
 const all=e=>JSON.stringify([e.say(),e.moved(),e.sets.map(p=>p.all.map(c=>[c.move(),c.beyond(),c.lead,c.guard,c.log.at(-1),c.fakes.length]))]);
 JSON.parse(fs.readFileSync(file)).forEach((x,i)=>{
  if(i%4!==workerData)return;const rows=cut?x.at(-1).slice(0,+cut):x.at(-1),a=new A.Enot(),b=new B.Enot();
  for(const r of rows){a.add(r);b.add(r);n++;if(all(a)!==all(b)){bad.push([x[0],n,all(a).slice(0,300),all(b).slice(0,300)]);break}}
 });
 parentPort.postMessage({n,bad});
}
