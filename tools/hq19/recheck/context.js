'use strict';
// Слой проверки на копии. Не подменяет решение Э82. Только закрытые свечи.
// node context.js <каталог копии Светочки со screener/ и tools/> <каталог pix.json prices.json points.json>
const path=require('node:path'),assert=require('node:assert/strict');
function shape(rows,parts=4,cut=.30){
 if(rows.length<parts*3)return {kind:'ждать'};
 const bands=Array.from({length:parts},(_,i)=>{
  const s=rows.slice(Math.floor(i*rows.length/parts),Math.floor((i+1)*rows.length/parts));
  return [Math.min(...s.map(r=>r[3])),Math.max(...s.map(r=>r[2]))];
 });
 const side=[1,-1].find(s=>bands.slice(1).every((b,i)=>b.every((v,k)=>s*(v-bands[i][k])>0)));
 const span=Math.max(...bands.map(b=>b[1]))-Math.min(...bands.map(b=>b[0]));
 if(!span)return {kind:'ждать'};
 if(!side){
  const shared=Math.min(...bands.map(b=>b[1]))-Math.max(...bands.map(b=>b[0]));
  const low=Math.min(...bands.map(b=>b[0])),high=low+span;
  let prev=0,visits=0;
  for(const [,,h,l] of rows){
   const edge=Number(high-h<=span/3)-Number(l-low<=span/3);
   if(edge&&edge!==prev){visits++;prev=edge}
  }
  return {kind:shared>0&&visits>=4?'кандидат в боковик':'ждать',visits};
 }
 let peak=-Infinity,pull=0;
 for(const [,,h,l] of rows){
  pull=Math.max(pull,peak-(side>0?l:-h));peak=Math.max(peak,side>0?h:-l);
 }
 const f=pull/span;
 return {kind:f<=cut?'импульсный':f>=.45&&f<=.75?'классический':'ждать',side,ratio:+f.toFixed(4)};
}
function guard(L,V){
 const paths=[L.Count,V.Whole,...[.4,.5,.6].map(V.deep)].map(C=>new C());
 return bar=>{
  const views=paths.map(p=>{
   p.add(bar);const e=p.log.at(-1);
   return {event:e?.at===p.bars.length-1&&e.kind==='слом'?e.line:null,line:p.guard?.price??null,from:p.guard?.k??p.guard?.origin??null,side:p.side};
  });
  const same=views.every(v=>JSON.stringify(v)===JSON.stringify(views[0]));
  return {check:same?'совпало':'ждать',event:same?views[0].event:null,views};
 };
}
// Проверка гипотезы о выносе тенью. До третьего тела над HH нет подтверждённого нового HL.
// Интервал начинается строго после уже известной вершины. Цены в целых шагах.
function sweep(rows,base,tip,side){
 let beyond=0,edge=side*base;
 for(const [time,o,h,l,c] of rows){
  edge=Math.min(edge,side>0?l:-h);
  if(Math.min(side*o,side*c)<side*base)return {check:'проверить тела за прежней опорой'};
  if(o!==c&&Math.max(side*o,side*c)>side*tip&&++beyond===3)
   return {check:edge<side*base?'вынос тенью и продолжение':'нет выноса',edge:edge*side,time};
 }
 return {check:'ждать'};
}
module.exports={shape,guard,sweep};
if(require.main===module){
 const root=path.resolve(process.argv[2]),folder=path.resolve(process.argv[3]);
 const L=require(root+'/screener/core/lesson1.js'),V=require(root+'/tools/hq19/l1_4/source/variants.js');
 const P=require(folder+'/points.json'),Q=require(folder+'/prices.json'),pix=require(folder+'/pix.json');
 const mirror=r=>r.map(([t,o,h,l,c])=>[t,-o,-l,-h,-c]);
 for(const n of ['02.4 рост','02.3 боковик','02.3 импульсный']){
  const rows=pix[n].rows;
  for(const count of [3,4,6]){
   const a=shape(rows,count),b=shape(mirror(rows),count);
   assert.equal(a.kind,b.kind);if(a.side)assert.equal(a.side,-b.side);
   console.log(n,count,JSON.stringify(a));
  }
 }
 assert.equal(shape(Array(100).fill([0,1,1,1,1])).kind,'ждать');
 for(const name of ['02.5 рост','02.5 снижение']){
  const add=guard(L,V);let june=0;
  for(const row of Q[name].filter(r=>r[0]>=Date.parse(P[name].начало)&&r[0]<=Date.parse(P[name].конец))){
   const out=add(row),date=new Date(row[0]).toISOString();
   if(date.startsWith('2023-06')&&out.views.some(x=>x.event!==null)){
    console.log(name,date,out.check,out.views.map(x=>x.event));june++;
    assert.equal(out.event,null);
   }
  }
  assert(june>=2);
 }
 const rows=Q['02.4 рост'].filter(r=>r[0]>Date.parse('2023-05-05T02:00Z')&&r[0]<=Date.parse('2023-05-05T17:30Z'));
 for(const s of [1,-1]){
  const seq=s>0?rows:mirror(rows),run=r=>sweep(r,286600*s,295510*s,s);
  const a=run(seq);assert.equal(a.edge,286183*s);assert.equal(a.time,Date.parse('2023-05-05T17:30Z'));
  assert.equal(run(seq.slice(0,-1)).check,'ждать');
  const fail=seq.map(r=>r.slice());fail.find(r=>r[s>0?3:2]===286183*s)[4]=286599*s;
  assert.match(run(fail).check,/проверить/);console.log(s,a.check,a.edge/10,new Date(a.time).toISOString());
 }
}
