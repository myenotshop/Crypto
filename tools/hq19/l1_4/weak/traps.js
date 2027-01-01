'use strict';
// node traps.js ряды.json — где шесть масок плана 1fa3c196 могут обмануть. Исходы сделок НЕ считаются, только свойства события.
const fs=require('node:fs'),{isMainThread,Worker,parentPort,workerData}=require('node:worker_threads'),L=require('../../../../screener/core/lesson1.js');
const mean=v=>v.reduce((a,b)=>a+b,0)/v.length,month=t=>new Date(t*1000).toISOString().slice(0,7);
// События одного счёта: номера трёх тел, линия, состояние до события.
function events(rows,full){
 const e=full?new L.Enot():null,c=full?e.main:new L.Count(),out=[],dir=[];
 rows.forEach((r,i)=>{
  const lines=[c.lead,c.guard],n=c.log.length,quiet=i&&c.range()?1:0;full?e.add(r):c.add(r);
  const x=c.log.length>n&&c.log.at(-1);dir.push(c.sure?c.direction():0);
  if(!x||x.line==null)return;
  const line=x.kind==='слом'?lines[1]:lines[0],side=line.side,hit=[];
  for(let k=line.since+1;k<=i;k++){const [,o,,,cl]=rows[k];if(o!==cl&&Math.max(side*(o-line.price),side*(cl-line.price))>0)hit.push(k)}
  out.push({i,bos:x.kind==='слом',side,price:line.price,hit,quiet,after:c.range()?1:0,doubt:full&&e.doubt().length?1:0});
 });
 return {out,dir};
}
const hours=rows=>{const h=[];for(let i=0;i+3<rows.length;i++)if(rows[i][0]%3600===0){const q=rows.slice(i,i+4);h.push([q[0][0],q[0][1],Math.max(...q.map(r=>r[2])),Math.min(...q.map(r=>r[3])),q[3][4]]);i+=3}return h};
// Направление Н1 на момент закрытия свечи М15: только полностью закрытые часы.
const big=rows=>{const h=hours(rows),d=events(h).dir,at=new Map(h.map((r,i)=>[r[0],d[i]]));return t=>at.get(Math.floor((t+900)/3600)*3600-3600)??0};
function masks(rows,x){
 const a=x.hit[0],b=x.hit[2],s=x.side;if(a<21)return null;
 const old=rows.slice(a-20,a),three=x.hit.map(k=>rows[k]),body=r=>Math.abs(r[4]-r[1]);
 const tr=old.map((r,j)=>{const p=rows[a-21+j][4];return Math.max(r[2],p)-Math.min(r[3],p)}),atr=mean(tr),B=mean(old.map(body)),V=mean(old.map(r=>r[5]));
 if(!atr||!B||!V)return null;
 const size=three.map(r=>body(r)/B),part=three.map(r=>{const hi=Math.max(s*(r[1]-x.price),s*(r[4]-x.price)),lo=Math.min(s*(r[1]-x.price),s*(r[4]-x.price));return (Math.max(hi,0)-Math.max(lo,0))/(hi-lo)});
 const path=old.slice(1).reduce((q,r,j)=>q+Math.abs(r[4]-old[j][4]),0);
 return {size,part,vol:three.map(r=>r[5]/V),move:s*(rows[b][4]-rows[a][1])/atr,eff:path?Math.abs(old[19][4]-old[0][4])/path:0,inside:three.filter(r=>s*(r[4]-x.price)<=0).length,lastIn:s*(rows[b][4]-x.price)<=0,span:b-a,three,atr,now:mean(rows.slice(b-20,b).map((r,j)=>Math.max(r[2],rows[b-21+j][4])-Math.min(r[3],rows[b-21+j][4])))};
}
module.exports={events,big,masks,hours};
if(isMainThread&&require.main===module){
 const S={};let left=4;
 for(let w=0;w<4;w++)new Worker(__filename,{argv:process.argv.slice(2),workerData:w}).on('message',m=>{
  for(const k in m){if(Array.isArray(m[k]))S[k]=(S[k]||[]).concat(m[k]);else S[k]=(S[k]||0)+m[k]}
  if(--left)return;
  for(const k of Object.keys(S).sort())if(!Array.isArray(S[k])){const base=k.startsWith('BOS')?S['BOS событий']:k.startsWith('CONF')?S['CONF событий']:0;console.log(k,S[k],base?'· '+(100*S[k]/base).toFixed(1)+'%':'')}
  const q=(v,p)=>{const s=[...v].sort((a,b)=>a-b);return s[Math.floor(p*(s.length-1))]};
  for(const k of Object.keys(S).filter(k=>Array.isArray(S[k])&&!k.startsWith('час')))console.log(k,'медиана',q(S[k],.5).toFixed(2),'90%',q(S[k],.9).toFixed(2),'99%',q(S[k],.99).toFixed(2));
  if(S['час'])console.log('оборот ≥1,5 по часам UTC, %:',Array.from({length:24},(_,h)=>{const v=S['час'].filter(x=>x[0]===h);return Math.round(100*mean(v.map(x=>x[1])))}).join(' '));
 });
}else if(!isMainThread&&workerData!=null){
 const S={},hit=(k,n=1)=>{S[k]=(S[k]||0)+n},put=(k,v)=>(S[k]??=[]).push(v);
 JSON.parse(fs.readFileSync(process.argv[2])).forEach(([coin,rows],n)=>{
  if(n%4!==workerData)return;
  const whole=events(rows,true),h1=big(rows),first=new Map();rows.forEach((r,i)=>{const m=month(r[0]);if(!first.has(m))first.set(m,i)});
  const key=x=>rows[x.i][0]+(x.bos?'B':'C')+x.side+':'+x.price,long=new Set(whole.out.map(key));
  const starts=[...first.values()];
  starts.forEach((a,j)=>{
   const end=starts[j+1]??rows.length,part=rows.slice(a,end);if(part.length<1000)return;
   if(part.some(r=>!r[6])){hit('файлов со свечами без сделок');hit('свечей без сделок',part.filter(r=>!r[6]).length)}
   hit('файлов');
   const m=events(part),mh=big(part);
   for(const x of m.out){
    if(x.hit[0]<200)continue;
    const T=x.bos?'BOS ':'CONF ',f=masks(part,x);if(!f)continue;
    hit(T+'событий');
    put(T+'свечей от первого тела до третьего',f.span);put(T+'диапазон у входа к диапазону до первого тела',f.now/f.atr);
    if(f.span>20)hit(T+'третье тело позже чем через 20 свечей');
    if(f.lastIn)hit(T+'третья свеча закрылась обратно');if(f.inside>=2)hit(T+'две или три закрылись обратно');
    const sz=mean(f.size),pt=mean(f.part),vo=mean(f.vol);
    if(sz>=1.25){hit(T+'М1 размер');if(f.size.filter(v=>v<1).length>=2)hit(T+'М1 прошёл из-за одной большой')}
    if(pt>=.5){hit(T+'М2 доля');if(Math.max(...f.size)<.5)hit(T+'М2 прошёл, все три тела меньше половины обычного');if(f.lastIn)hit(T+'М2 прошёл, третья закрылась обратно')}
    if(vo>=1.5){hit(T+'М3 оборот');if(f.vol.filter(v=>v<1).length>=2)hit(T+'М3 прошёл из-за одной')}
    put('час',[new Date(part[x.i][0]*1000).getUTCHours(),vo>=1.5?1:0]);
    if(f.move>=1){hit(T+'М4 импульс');if(sz>=1.25)hit(T+'М4 и М1 вместе')}
    const d=mh(part[x.i][0]);if(d===x.side)hit(T+'М5 Н1 совпал');if(d===0)hit(T+'М5 Н1 ждать');if(d===-x.side)hit(T+'М5 Н1 против');
    if(f.eff>=.3)hit(T+'М6 не боковик');if(x.quiet)hit(T+'боковик урока до события');if(x.quiet&&f.eff>=.3)hit(T+'боковик урока, а М6 пропустил');if(x.after)hit(T+'боковик урока после события');
    if(a>=10000){                                              // есть длинная история: что меняет обрезка по месяцу
     const g=a+x.i;hit(T+'* с длинной историей');
     if(!long.has(key({...x,i:g})))hit(T+'* события нет в длинном счёте');
     if(h1(rows[g][0])!==d)hit(T+'* направление Н1 другое');
     const w=whole.out.find(y=>y.i===g);if(w?.doubt)hit(T+'* на событии спор прочтений');
    }
   }
  });
 });
 parentPort.postMessage(S);
}
