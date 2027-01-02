'use strict';
// node wick.js points.json СВЕЧИ.json SUI_BTC.json — пара 29 380 и 28 660 на BTC 30 м: объясняет ли её продолжение по одной тени, и что тогда с другими рисунками автора.
const {Whole,sets,F}=require('./lh.js'),T=Date.parse;
const wick=need=>class extends Whole{
 step(o,c){
  const i=this.bars.length-1,l=this.lead,s=this.side;
  if(s&&l){const tip=need==='тень'?this.far(i,s):s*c;if(tip>s*l.price&&i>l.since){l.hit=[i,i,i];return this.confirm(i);}}
  super.step(o,c);
 }
};
for(const [name,C] of [['три тела',Whole],['одна тень',wick('тень')],['одно закрытие',wick('закрытие')]]){
 let ok=0,all=0;console.log(name);
 for(const [n,rows,want] of sets){
  const tf=rows[1][0]-rows[0][0],S=n.startsWith('BTC')?100:10,c=new C();rows.forEach(r=>c.add(r));const pts=new Set();
  for(const [j,e] of c.log.entries()){if(e.kind==='точка'&&c.log[j+1]?.kind!=='точка')pts.add(e.k);if(e.kind==='продолжение'){pts.add(e.k);pts.add(e.from)}if(e.kind==='начало')pts.add(e.k)}
  const w=want.map(t=>rows.findIndex(r=>r[0]===t)).filter(k=>k>0),miss=w.filter(k=>!pts.has(k)),ex=[...pts].filter(k=>k>=w[0]&&k<=w.at(-1)&&!w.includes(k));ok+=w.length-miss.length;all+=w.length;
  console.log('  ',n,(w.length-miss.length)+'/'+w.length,miss.length?'нет '+miss.map(k=>F(rows[k][0])).join(', '):'',ex.length?'| лишние '+ex.map(k=>F(rows[k][0])).join(', '):'');
  if(n.startsWith('02.4'))for(const e of c.log.filter(e=>e.kind==='продолжение'&&rows[e.at][0]>=T('2023-05-04T10:30Z')))console.log('      CONF',F(rows[e.at][0]+tf),'по',e.line/S,'→ HL',F(rows[e.k][0]),e.price/S);
 }
 console.log('   всего',ok+'/'+all);
}
