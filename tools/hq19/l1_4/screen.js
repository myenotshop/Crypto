'use strict';
// node screen.js СТАРЫЙ_lesson1.js rows.json ОТВЕТЫ.json — что говорит экран на каждой свече 1209 заданий: до правки и после.
// CUT=1500: из длинных рядов берутся три отдельных участка по столько свечей.
// ОТВЕТЫ.json: направления всех ветвей для нового счёта, их сверяет branches.py кодом ученика.
const fs=require('node:fs'),path=require('node:path'),{isMainThread,Worker,parentPort,workerData}=require('node:worker_threads');
const [,,oldFile,rowsFile,out]=process.argv;
if(isMainThread){
 const sum={},all=[],cases={};let left=4;
 for(let w=0;w<4;w++)new Worker(__filename,{argv:process.argv.slice(2),workerData:w}).on('message',m=>{
  for(const k in m.sum)sum[k]=(sum[k]||0)+m.sum[k];all.push(...m.all);Object.assign(cases,m.cases);
  if(--left)return;
  console.log(sum);console.log('уверенный ответ при расходящихся ветвях Б3, было:',cases);fs.writeFileSync(out,JSON.stringify(all));
 });
}else{
 const Old=require(path.resolve(oldFile)),New=require('../../../screener/core/lesson1.js'),sum={},all=[],cases={},hit=(k,n=1)=>sum[k]=(sum[k]||0)+n;
 const CUT=+process.env.CUT||0,src=JSON.parse(fs.readFileSync(rowsFile)),jobs=!CUT?src:src.flatMap(([id,,rows])=>Array.from({length:Math.min(3,Math.floor(rows.length/CUT))},(_,k)=>{const at=k*Math.floor(rows.length/3);return [id+' +'+at,0,rows.slice(at,at+CUT)]}));
 jobs.forEach(([id,,rows],n)=>{
  if(n%4!==workerData)return;
  const a=new Old.Enot(),b=new New.Enot(),dirs=[];let most=0;
  rows.forEach((r,i)=>{
   a.add(r);b.add(r);const x=a.say(),y=b.say(),p=b.paths;hit('свечей');most=Math.max(most,p.all.length);
   if(x.direction)hit('было названо');if(y.direction)hit('стало названо');
   if(y.direction&&y.direction!==x.direction)hit('новое направление, которого не было');
   if(JSON.stringify(a.main.log)!==JSON.stringify(b.main.log))hit('журнал сданного счёта изменился');
   if(p.rest.length)hit('свечей с живым спором');
   if(x.direction&&!y.direction){hit('уверенность снята');cases[id]=(cases[id]||0)+1}
   dirs.push([...new Set(p.all.map(c=>c.sure?c.direction():0))].sort());
  });
  hit('ветвей до '+most);all.push([id,dirs.map(d=>d.join())]);
 });
 parentPort.postMessage({sum,all,cases});
}
