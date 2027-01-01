'use strict';
// node readings.js points.json СВЕЧИ.json SUI_BTC.json — прочтения HL и LH на четырёх независимых эпизодах автора, каждый один раз (второй вид эпизода 2023 показан отдельно).
const fs=require('node:fs'),L=require('../../../../screener/core/lesson1.js'),{Whole,deep}=require('../source/variants.js'),[P,Q,R]=process.argv.slice(2).map(f=>JSON.parse(fs.readFileSync(f))),T=Date.parse;
// Укол одной тенью точку не двигает: новый край принимается, только если за прежний вышла часть тела. Чисел нет.
const body=B=>class extends B{
 peak(from,s){
  let x=this.seen[s];if(x?.from!==from)x=this.seen[s]={from,next:from,k:from,one:true,chain:0,prev:null};
  for(;x.next<this.bars.length;x.next++){const j=x.next,o=s*this.bars[j][1],c=s*this.bars[j][4],top=this.far(x.k,s);
   if(j===from||this.far(j,s)>top&&(Math.max(o,c)>top||j-x.k<=1)||j!==from&&this.far(j,s)===top){x.k=j;x.chain=0;x.prev=null}
   if(c>=o||x.chain===3)continue;x.chain=x.prev===null||c<x.prev?x.chain+1:1;x.prev=c}
  return x;
 }};
const ep=[];
const cut=(rows,a,b)=>rows.filter(r=>r[0]>=T(a)&&r[0]<=T(b)),at=(rows,l)=>l.map(s=>rows.findIndex(r=>r[0]===T(s)));
for(const [n,name] of [['02.4 рост','BTC 30м, 05.2023'],['02.5 снижение','BTC 8ч, 04–06.2023'],['02.5 рост','тот же эпизод, 6ч']]){const rows=cut(Q[n],P[n].начало,P[n].конец);ep.push([name,rows,at(rows,P[n].точки.map(t=>t[1]))])}
{const rows=cut(R.SUI4h,'2024-11-01','2025-01-13T08:00Z');ep.push(['SUI 4ч, 12.2024',rows,at(rows,['2024-12-06T08:00Z','2024-12-09T20:00Z','2024-12-16T00:00Z','2024-12-20T12:00Z','2025-01-06T16:00Z'])])}
{const rows=cut(R.BTC,'2020-09-01','2021-05-18');ep.push(['BTC 1Д, 2021',rows,at(rows,['01-08','01-22','02-21','02-28','03-13','03-25','04-14','04-25','05-10'].map(s=>'2021-'+s))])}
const day=(rows,k)=>new Date(rows[k][0]).toISOString().slice(5,16);
for(const [name,C] of Object.entries({'сейчас, А9':L.Count,'№1376 от первой признанной':Whole,'укол тенью не двигает':body(L.Count),'оба':body(Whole),'№1376 и резкий откат 0,5 (наше число)':deep(.5)})){
 console.log('\n'+name);
 for(const [n,rows,want] of ep){const c=new C();rows.forEach(r=>c.add(r));const got=new Set();let back=null;
  for(const q of c.log){if(q.kind==='точка'){if(q.moved)got.delete(back);back=q.k;got.add(q.k)}else if(q.kind==='продолжение'){if(q.from!==back){got.delete(back);got.add(q.from)}got.add(q.k);back=null}else{if(q.kind==='начало')got.add(q.k);back=null}}
  const miss=want.filter(k=>!got.has(k)),extra=[...got].filter(k=>k>want[0]&&k<want.at(-1)&&!want.includes(k));
  console.log('  '+n+': '+(want.length-miss.length)+' из '+want.length,miss.length?'· нет '+miss.map(k=>day(rows,k)).join(', '):'',extra.length?'· лишние '+extra.map(k=>day(rows,k)).join(', '):'','· BOS',c.log.filter(q=>q.kind==='слом'&&q.at>want[0]+25).map(q=>day(rows,q.from)+'→'+day(rows,q.at)).join(', ')||'нет')}
}
