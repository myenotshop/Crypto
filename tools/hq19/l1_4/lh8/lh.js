'use strict';
// node lh.js points.json СВЕЧИ.json SUI_BTC.json — можно ли получить LH 27 394,4 на BTC 8 ч без порога. Все прочтения проверяются на одних и тех же открытых примерах.
const fs=require('node:fs'),{Whole,deep}=require('../source/variants.js'),[P,Q,R]=process.argv.slice(2,5).map(f=>JSON.parse(fs.readFileSync(f))),T=Date.parse;
const F=t=>new Date(t).toISOString().slice(5,16).replace(/(\d+)-(\d+)T/,'$2.$1 ');
const any=class extends Whole{constructor(){super({any:true})}};
// Встречная засчитана, если закрылась дальше закрытия предыдущей свечи любого цвета. Иначе счёт с неё заново.
const prev=class extends Whole{
 peak(from,s){
  let x=this.seen[s];if(x?.from!==from)x=this.seen[s]={from,next:from,k:from,one:true,chain:0};
  for(;x.next<this.bars.length;x.next++){
   const j=x.next,d=j===from?1:this.far(j,s)-this.far(x.k,s);if(d===0)x.one=false;
   if(d>=0){x.k=j;x.chain=0;if(d>0)x.one=true}
   const o=s*this.bars[j][1],c=s*this.bars[j][4];if(c>=o||x.chain===3)continue;
   x.chain=!x.chain||c<s*this.bars[j-1][4]?x.chain+1:1;
  }return x;}
};
// Две встречные вместо трёх: не слова автора, только для сравнения.
const two=class extends Whole{
 peak(from,s){const x=super.peak(from,s);return x}
 turned(from,s){const {k,one,chain}=this.peak(from,s);return chain>=2?{k,one,price:s*this.far(k,s)}:null}
};
// Признание прежнее, по отрезок отката другой: самый большой встречный ход между двумя CONF.
const swing=class extends Whole{
 confirm(i){
  const s=this.side,a=this.last??this.base.k;let x=a,best=null;
  for(let j=a;j<=i;j++){if(this.far(j,s)>this.far(x,s))x=j;const v=this.far(x,s)-this.near(j,s);if(j>x&&(!best||v>best.v))best={v,x,j}}
  if(best){const price=s*this.far(best.x,s);this.tries=[{k:best.x,price}];this.tips[this.tips.length-1]=price;this.tip={k:best.x,price}}
  super.confirm(i);this.last=i;
 }
 reverse(i){super.reverse(i);this.last=null}
};
// То же, но отрезок от прежней точки отката, а не от прошлого CONF.
const whole=class extends swing{confirm(i){this.last=null;super.confirm(i);this.last=null}};
const V={'три, каждая дальше (рабочее)':Whole,'любые три':any,'дальше закрытия прошлой свечи':prev,'две встречные':two,'больший встречный ход между CONF':swing,'больший встречный ход от прошлого отката':whole,'доля 0,4':deep(.4),'доля 0,5':deep(.5),'доля 0,6':deep(.6),'доля 0,66':deep(.66),'доля 0,67':deep(.67)};
const sets=Object.entries(P).filter(([n])=>n!=='02.4 снижение').map(([n,p])=>[n+' '+p.период,Q[n].filter(r=>r[0]>=T(p.начало)&&r[0]<=T(p.конец)),p.точки.map(t=>T(t[1]))]);
sets.push(['SUI 4ч',R.SUI4h.filter(r=>r[0]>=T('2024-11-01')&&r[0]<T('2025-01-13T12:00Z')),['2024-12-06T08:00Z','2024-12-09T20:00Z','2024-12-16T00:00Z','2024-12-20T12:00Z','2025-01-06T16:00Z'].map(T)]);
sets.push(['BTC 1Д',R.BTC.filter(r=>r[0]>=T('2021-01-01')&&r[0]<=T('2021-05-17')),['01-08','01-22','02-21','02-28','03-13','03-25','04-14','04-25','05-10'].map(d=>T('2021-'+d))]);
// Показ автора №2045–2055: после минимума 19.05.2021 коррекция признана на свече 26.05. Раньше он её не признаёт.
const demo=R.BTC.filter(r=>r[0]>=T('2021-05-10')&&r[0]<=T('2021-05-30'));
const seenAt=C=>{const c=new C();c.side=-1;c.base={k:0,price:demo[0][2]};c.start=0;c.sure=true;for(const [i,r] of demo.entries()){c.bars.push(r);const x=c.turned(0,-1);if(x&&demo[x.k][0]===T('2021-05-19'))return F(r[0]).slice(0,5)}return 'нет'};
module.exports={V,Whole,swing,whole,sets,F};
if(require.main===module){
for(const [name,C] of Object.entries(V)){
 let ok=0,all=0;const out=[];let lh='',bos='';
 for(const [n,rows,want] of sets){
  const tf=rows[1][0]-rows[0][0],c=new C();rows.forEach(r=>c.add(r));
  const got=new Set(c.log.filter(e=>e.k!=null).map(e=>e.k)),pts=new Set();
  for(const [j,e] of c.log.entries()){if(e.kind==='точка'&&c.log[j+1]?.kind!=='точка')pts.add(e.k);if(e.kind==='продолжение'){pts.add(e.k);pts.add(e.from)}if(e.kind==='начало')pts.add(e.k)}
  const w=want.map(t=>rows.findIndex(r=>r[0]===t)).filter(k=>k>0),hit=w.filter(k=>pts.has(k)).length,ex=[...pts].filter(k=>k>=w[0]&&k<=w.at(-1)&&!w.includes(k)).length;ok+=hit;all+=w.length;out.push(n+' '+hit+'/'+w.length+(ex?' лишних '+ex:''));
  if(n.startsWith('02.5 снижение')){
   const e=c.log.filter(e=>e.kind==='продолжение'&&rows[e.at][0]>=T('2023-06-07')&&rows[e.at][0]<=T('2023-06-16')).at(-1),b=c.log.find(e=>e.kind==='слом'&&rows[e.at][0]>T('2023-06-10')),p=c.log.find(e=>e.kind==='точка'&&rows[e.k][0]===T('2023-06-06T08:00Z'));
   lh=e?e.price/10+' на CONF '+F(rows[e.at][0]+tf):'нет';bos=(b?'BOS '+F(rows[b.at][0]+tf):'BOS нет')+', LL 25321.6 признана '+(p?F(rows[p.at][0]+tf):'нет');
  }
 }
 console.log(name,'| LH',lh,'|',bos,'| точки автора',ok+'/'+all,'|',out.join('; '),'| показ 19.05.2021:',seenAt(C),seenAt(C)==='26.05'?'сходится':'НЕ сходится');
}
{const a=28442,b=25321.6,c=27394.4;console.log('доля отката 06–07.06 от хода 29.05–06.06:',((c-b)/(a-b)*100).toFixed(1)+'%');}
}
