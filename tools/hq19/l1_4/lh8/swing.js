'use strict';
// node swing.js points.json СВЕЧИ.json SUI_BTC.json — контрпримеры к «наибольшему встречному ходу между CONF».
const {swing,whole,Whole,sets,F}=require('./lh.js'),fs=require('node:fs');
const run=(C,rows)=>{const c=new C();rows.forEach(r=>c.add(r));return c};
console.log('1) Где на примерах автора он расходится с его точками');
for(const [q,C] of [['между CONF',swing],['от прошлого отката',whole]])for(const [n,rows,want] of sets){const tf=rows[1][0]-rows[0][0],S=n.startsWith('BTC')?100:10;
 for(const e of run(C,rows).log)if(e.kind==='продолжение'){const a=rows[e.from][0],b=rows[e.k][0],end=e.legEnd??e.from;
  const bad=[a,b].filter(t=>t>=want[0]&&t<=want.at(-1)&&!want.includes(t));if(bad.length)console.log('  ',q+':',n,'CONF',F(rows[e.at][0]+tf),'конец хода',F(a),'откат',F(b),e.price/S,'| не точки автора:',bad.map(F).join(', '));}}
console.log('2) Построенный контрпример: тот же резкий отскок, что на 8 ч, но без второй опоры перед падением');
{
 const rows8=JSON.parse(fs.readFileSync(process.argv[3]))['02.5 снижение'].filter(r=>r[0]>=Date.parse('2023-04-11T16:00Z')&&r[0]<=Date.parse('2023-06-22T08:00Z'));
 const at=s=>rows8.findIndex(r=>r[0]===Date.parse(s)),a=at('2023-06-08T00:00Z'),b=at('2023-06-14T16:00Z');
 const rows=[...rows8.slice(0,a),...rows8.slice(b)];          // вырезан участок 08.06–14.06 08:00, где появилась опора 25 300
 for(const [q,C] of [['рабочее',Whole],['между CONF',swing],['от прошлого отката',whole]]){const l=run(C,rows).log.filter(e=>rows[e.at][0]>=Date.parse('2023-06-07T00:00Z'));console.log('  ',q+':',l.map(e=>(e.kind==='слом'?'BOS':e.kind==='продолжение'?'CONF':'точка')+' '+F(rows[e.at][0]+288e5)+(e.line?' по '+e.line/10:'')+(e.price?' → '+e.price/10:'')).join('; ')||'событий нет');}
}
console.log('3) Открытая история до июня 2023: все CONF, сравнение с рабочим');
const Q=JSON.parse(fs.readFileSync(process.argv[3]));
for(const [n,l] of [['02.4 рост','30 м, апрель–май'],['02.5 рост','6 ч (перевёрнут), январь–июнь'],['02.5 снижение','8 ч, январь–июнь']]){
 const rows=Q[n],a=run(Whole,rows).log.filter(e=>e.kind==='продолжение'),b=run(whole,rows).log.filter(e=>e.kind==='продолжение'),m=new Map(a.map(e=>[e.at+'/'+e.side,e]));let same=0,diff=0,lone=0,deeper=0;
 for(const e of b){const w=m.get(e.at+'/'+e.side);if(!w)lone++;else if(w.k===e.k)same++;else{diff++;if(e.side*(e.price-w.price)>0)deeper++}}
 console.log('  ',l,'CONF рабочих',a.length,'| опора та же',same,'| другая',diff,'(из них ближе к цене',deeper+')','| события с иным временем',lone);
}
