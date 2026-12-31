'use strict';
// Придуманный рынок для репетиции итоговой проверки: свечи M15 и ставки. Настоящих цен здесь нет.
const B=require('./backtest.js');
const M15=9e5,PAY=8*36e5;
// pull: сила тренда. Направление тренда меняется в случайный момент, в среднем раз в hold свечей. pull 0 — случайное блуждание без пользы.
function coin(symbol,seed,start,end,{pull=0,hold=960,vol=.004,jump=0}={}){
 const u=B.random(seed),rows=[],funding=[],norm=()=>Math.sqrt(-2*Math.log(1-u()))*Math.cos(2*Math.PI*u());
 let p=100,way=u()<.5?1:-1;
 for(let t=start;t<end;t+=M15){
  if(t%PAY===0)funding.push([t,1e-4*norm()]);
  if(u()<1/hold)way=-way;
  // Наибольшая и наименьшая точка пути с заданным концом: точная формула броуновского моста, крупного шага внутри свечи нет.
  const x=vol*(pull*way+norm()),top=(x+Math.sqrt(x*x-2*vol*vol*Math.log(1-u())))/2,low=(x-Math.sqrt(x*x-2*vol*vol*Math.log(1-u())))/2;
  // jump: разрыв между свечами в случайную сторону, в среднем раз в пять тысяч свечей.
  if(jump&&u()<1/5000)p*=u()<.5?1+jump:1/(1+jump);
  const o=p;
  p=o*Math.exp(x);rows.push([t,o,Math.max(o*Math.exp(top),o,p),Math.min(o*Math.exp(low),o,p),p,1e6]);
 }
 return {symbol,rows,funding};
}
const market=(symbols,seed,start,end,how)=>symbols.map((s,i)=>coin(s,seed*100+i,start,end,how));
module.exports={coin,market};
