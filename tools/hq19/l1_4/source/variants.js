'use strict';
// node variants.js points.json СВЕЧИ.json SUI_BTC.json — одно правило против всех размеченных примеров автора на настоящих ценах.
// Независимых эпизодов четыре: BTC 30м 05.2023, BTC 04–06.2023 (три рисунка), SUI 4ч (рисунок 02.5), BTC 1Д 2021 (лекция).
const fs=require('node:fs'),L=require('../../../../screener/core/lesson1.js'),main=require.main===module,[P,Q,R]=main?process.argv.slice(2).map(f=>JSON.parse(fs.readFileSync(f))):[{},{},null];
const T=Date.parse,sets=[];
for(const [n,p] of Object.entries(P))for(const from of ['рисунка','января'])if(from==='рисунка'||n!=='02.4 рост'){
 const rows=Q[n].filter(r=>r[0]<=T(p.конец)&&(from==='января'||r[0]>=T(p.начало)));
 sets.push([n+' '+p.период+', счёт с '+from,rows,p.точки.map(t=>rows.findIndex(r=>r[0]===T(t[1]))).filter(k=>k>0)]);
}
if(main){const rows=R.SUI4h.filter(r=>r[0]>=T('2024-11-01')&&r[0]<T('2025-01-13T12:00Z')),at=s=>rows.findIndex(r=>r[0]===T(s));
 sets.push(['SUI 4ч',rows,['2024-12-06T08:00Z','2024-12-09T20:00Z','2024-12-16T00:00Z','2024-12-20T12:00Z','2025-01-06T16:00Z'].map(at)])}
if(main){const rows=R.BTC.filter(r=>r[0]<=T('2021-05-18')),at=s=>rows.findIndex(r=>r[0]===T('2021-'+s));
 sets.push(['BTC 1Д',rows,['01-08','01-22','02-21','02-28','03-13','03-25','04-14','04-25','05-10'].map(at)])}
const day=(rows,k)=>new Date(rows[k][0]).toISOString().slice(5,16).replace('T',' ');
class Base extends L.Count{}
class NoMove extends L.Count{look(i){if(!this.tip)super.look(i)}}                     // точка стоит до CONF или BOS
// Низ отката — по всему отрезку от первого признания вершины, №1376–1377. Вершина тогда та, что до этого низа.
class Whole extends L.Count{
 look(i){const was=this.tip;super.look(i);if(this.tip&&!was)this.tries=[this.tip];else if(this.tip!==was)this.tries.push(this.tip)}
 confirm(i){
  const s=this.side,e=this.edge(this.tries[0].k+1,i,j=>-this.near(j,s)),old=this.tries.filter(t=>t.k<e.k).at(-1);
  if(old&&old!==this.tip){this.swap=(this.swap||0)+1;this.tips[this.tips.length-1]=old.price;this.tip=old;this.late=true}
  super.confirm(i);
 }
}
// Ещё и резкий откат: цена прошла против хода долю DEEP последнего движения, сколько бы ни было свечей, №2060–2068.
const deep=q=>class extends Whole{
 turned(from,s){
  const r=super.turned(from,s);if(r||!this.side||s!==this.side)return r;
  const x=this.peak(from,s),last=this.bars.length-1;if(x.k===last||x.k===from)return null;
  let low=Infinity;for(let k=x.k+1;k<=last;k++)low=Math.min(low,this.near(k,s));
  const top=this.far(x.k,s),begin=s*this.base.price;
  return top>begin&&(top-low)>=q*(top-begin)?{k:x.k,one:x.one,price:s*top}:null;
 }
};
module.exports={Whole,deep};
if(require.main===module){
const near=(a,b)=>Math.abs(a-b)<=1;
for(const [name,C] of Object.entries({'сейчас, А9':Base,'без переноса':NoMove,'низ по всему отрезку':Whole,...Object.fromEntries([.4,.5,.6,.7].map(q=>['низ по всему отрезку и резкий откат от '+q,deep(q)]))})){
 let ok=0,all=0;const out=[];
 for(const [n,rows,want] of sets){
  const c=new C();rows.forEach(r=>c.add(r));
  const got=new Set();let back=null;
  for(const q of c.log){
   if(q.kind==='точка'){if(q.moved)got.delete(back);back=q.k;got.add(q.k)}
   if(q.kind==='продолжение'){if(q.from!==back){got.delete(back);got.add(q.from)}got.add(q.k);back=null}
   if(q.kind==='слом')back=null;
   if(q.kind==='начало')got.add(q.k);
  }
  const miss=want.filter(k=>![...got].some(g=>near(g,k))),extra=[...got].filter(g=>g>=want[0]-1&&g<=want.at(-1)+1&&!want.some(k=>near(g,k)));
  ok+=want.length-miss.length;all+=want.length;out.push('  '+n+': '+(want.length-miss.length)+' из '+want.length+(miss.length?' · нет '+miss.map(k=>day(rows,k)):'')+(extra.length?' · лишние '+extra.map(k=>day(rows,k)):'')+' · BOS '+(c.log.filter(q=>q.kind==='слом'&&q.at>want[0]+25).map(q=>'линия '+day(rows,q.from)+' событие '+day(rows,q.at)).join(', ')||'нет'));
 }
 console.log(name,ok,'из',all);console.log(out.join('\n'));
}
}
