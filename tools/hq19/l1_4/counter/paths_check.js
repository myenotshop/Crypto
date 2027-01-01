'use strict';
// node paths_check.js ПАПКА_RESOLVE < cases.json — что выбор из двух линий в paths.js ловит, а что нет.
// Третья линия: перенос на n-ю точку и остановка (n=1 это «первая точка», n=∞ «перенос»). Проверяем, лежит ли она между двумя путями.
const fs=require('node:fs'),{Paths,tracked,state}=require(process.argv[2]+'/paths.js'),{separate}=require(process.argv[2]+'/anchors.js'),{Whole,deep}=require('../source/variants.js');
const J=JSON.stringify,stay=(Base,n)=>class extends tracked(Base,false){
 look(i){const old=this.lead;super.look(i);if(old&&this.lead!==old&&this.tries.length>n)this.lead=old}
};
// Одинаковые состояния должны давать одинаковое будущее: после схождения второй путь доигрываем по первому правилу.
const until=(Base,at)=>class extends tracked(Base,false){look(i){const old=this.lead;super.look(i);if(i<=at&&old&&this.lead!==old)this.lead=old}};
const ev=e=>e&&J([e.kind,e.side,e.k,e.price,e.line,e.hit]);
function one(rows,Base,S){
 const p=new Paths(Base),mids=[2,3].map(n=>new (stay(Base,n))()),out=[],log=[],before=S.средняя_вне_спора;
 rows.forEach((r,i)=>{
  const a=p.add(r),held=a.status==='спорно';S.свечей++;if(held)S.спорных++;
  for(const m of mids){
   const n=m.log.length;m.add(r);const e=m.log.length>n?m.log.at(-1):null,same=J(state(m))===J(state(p.a));
   if(!held&&(!same||ev(e)!==ev(a.answer.event)))S.средняя_вне_спора++;
   if(held&&a.converged&&!same)S.схождение_раньше_средней++;
   if(held&&e&&e.kind==='продолжение'&&ev(e)!==ev(a.moved)&&ev(e)!==ev(a.initial))S.средняя_третье_событие++;
  }
  if(held&&a.converged)out.push(i);
  for(const e of held?[a.moved]:[a.answer.event])if(e?.kind==='продолжение'){S.conf++;if(e.end.k!==e.interval.k&&e.end.k!==e.recent.k)S.конец_хода_на_средней++}
  log.push(a);
 });
 if(S.средняя_вне_спора>before)S.рядов_со_сбоем++;
 const ends=out;
 for(const at of ends){                                  // будущее после схождения
  const x=new (tracked(Base,false))(),y=new (until(Base,at))();rows.forEach(r=>{x.add(r);y.add(r)});
  const f=c=>J(c.log.filter(e=>e.at>at).map(ev));S.схождений++;if(f(x)!==f(y))S.будущее_разошлось++;
 }
 return log;
}
const zero=()=>({свечей:0,спорных:0,средняя_вне_спора:0,схождение_раньше_средней:0,средняя_третье_событие:0,рядов_со_сбоем:0,conf:0,конец_хода_на_средней:0,схождений:0,будущее_разошлось:0});
const cases=JSON.parse(fs.readFileSync(0)),tm=(rows,k)=>new Date(rows[k][0]).toISOString().slice(0,13);
let S=zero();
for(const [name,rows] of cases){
 const by=[0,4,5,6,7].map(t=>[t,one(rows,t?deep(t/10):Whole,S)]);
 // Где каждый порог сам по себе «совпало», а между порогами ответ разный.
 const key=a=>J([a.answer.event&&ev(a.answer.event),a.answer.side,a.answer.direction]);let n=0,all=0,first=[];
 rows.forEach((_,i)=>{const A=by.map(x=>x[1][i]);if(A.some(a=>a.status==='спорно'))return;all++;if(new Set(A.map(a=>J([a.answer.side,a.answer.direction]))).size>1){n++;first.push(i)}});
 console.log(name,'свечей',rows.length,'| спорно при 0,5:',by[2][1].filter(a=>a.status==='спорно').length,'| линия «совпало» у всех порогов:',all,', но сторона или направление разные:',n,first.length?tm(rows,first[0])+' … '+tm(rows,first.at(-1)):'');
 for(const [t,l] of by)for(const a of l)if(name==='BTC8'&&a.answer?.event?.kind==='слом')console.log('   BTC8 порог',t/10,'слом',tm(rows,a.at),'статус:',a.status);
}
console.log('примеры',S);
S=zero();let seed=29;const rnd=()=>(seed=seed*48271%2147483647)/2147483647;
for(let j=0;j<400;j++){let p=1000;const rows=Array.from({length:400},(_,i)=>{const o=p,c=p=Math.max(50,o+Math.round((rnd()-.5)*24));return [i,o,Math.max(o,c)+Math.round(rnd()*12),Math.max(1,Math.min(o,c)-Math.round(rnd()*12)),c]});one(rows,j%2?Whole:deep(.5),S)}
console.log('400 искусственных',S);
