'use strict';
// node start.js ПАПКА_ЦЕН — 02.3, средний рисунок, BTC 2 ч. Правый край закреплён, меняется только начало счёта. В папке BTC-2h-2023-01..04.zip, Binance USD-M.
const {execFileSync}=require('node:child_process'),L=require('../../../../screener/core/lesson1.js'),{Whole,deep}=require('../source/variants.js'),T=Date.parse;
const all=['01','02','03','04'].flatMap(m=>execFileSync('unzip',['-p',process.argv[2]+'/BTC-2h-2023-'+m+'.zip'],{encoding:'utf8'}).split('\n').filter(l=>/^\d/.test(l)).map(l=>{const r=l.split(',').slice(0,5).map(Number);return [r[0],...r.slice(1).map(v=>Math.round(v*10))]}));
const D=t=>new Date(t).toISOString().slice(5,16).replace(/(\d+)-(\d+)T/,'$2.$1 '),R=T('2023-04-10T08:00Z'),A=T('2023-03-19T10:00Z'),end=all.findIndex(r=>r[0]===R),a=all.findIndex(r=>r[0]===A);
if(all.some((r,i)=>i&&r[0]-all[i-1][0]!==72e5))throw Error('пропуск');
const hi=x=>Math.max(...x.map(r=>r[2])),lo=x=>Math.min(...x.map(r=>r[3]));
const halves=x=>{const m=x.length>>1,p=x.slice(0,m),q=x.slice(m),w=hi(x)-lo(x);return [(hi(q)-hi(p))/w,(lo(q)-lo(p))/w,(x.at(-1)[4]-x[0][1])/w]},pc=v=>(v>0?'+':'')+Math.round(100*v)+'%';
const answer=(C,x)=>{const c=new C();for(const r of x)c.add(r);const m=c.move(),d=c.direction();return [d>0?'рост':d<0?'снижение':'нет направления',m.type?m.type+(m.part?' '+Math.round(m.part)+'%':''):'ждать '+m.wait,c.guard?.price/10];};
const V={'сданный счёт':L.Count,'по всему отрезку, №1376':Whole,'и резкий откат 0,5':deep(.5)};
console.log('правый край: свеча',D(R),'закрытие',D(R+72e5),'| начало автора',D(A),'| свечей',end-a+1);
{const x=all.slice(a,end+1);console.log('рисунок автора: верх',hi(x)/10,'низ',lo(x)/10,'ширина от низа',(100*(hi(x)/lo(x)-1)).toFixed(1)+'%','| верх и низ второй половины, ход:',halves(x).map(pc).join(' '));}
for(const [n,C] of Object.entries(V)){
 // начала от 1 января до 50 свечей перед правым краем
 const runs=[];for(let i=0;i<=end-50;i++){const k=answer(C,all.slice(i,end+1)),s=k.slice(0,2).join(' · ');if(runs.at(-1)?.s===s)runs.at(-1).b=i;else runs.push({s,a:i,b:i});}
 const sum={};for(const r of runs)sum[r.s]=(sum[r.s]||0)+r.b-r.a+1;
 console.log('\n'+n+': начал',end-49,'| на начале автора:',answer(C,all.slice(a,end+1)).join(' · '));console.log('  ',Object.entries(sum).sort((p,q)=>q[1]-p[1]).map(([k,v])=>k+': '+v).join('; '));
 console.log('   смены ответа у начала автора:',runs.filter(r=>r.b>=a-60&&r.a<=a+150).map(r=>D(all[r.a][0])+'–'+D(all[r.b][0])+' '+r.s).join(' | '));
}
{ // половины: какое начало даёт «в разные стороны»
 const s=[];for(let i=0;i<=end-50;i++){const [u,v]=halves(all.slice(i,end+1));s.push(u*v<0?'в разные':u>0&&v>0?'оба вверх':u<0&&v<0?'оба вниз':'край не сдвинут');}
 const c={};s.forEach(k=>c[k]=(c[k]||0)+1);console.log('\nполовины, все начала:',JSON.stringify(c));const near=s.slice(a-24,a+25),n={};near.forEach(k=>n[k]=(n[k]||0)+1);console.log('   начала в пределах ±2 суток от авторского:',JSON.stringify(n));
 const runs=[];s.forEach((k,i)=>{if(runs.at(-1)?.k===k)runs.at(-1).b=i;else runs.push({k,a:i,b:i})});console.log('   отрезки начал:',runs.filter(r=>r.b-r.a>=5).map(r=>D(all[r.a][0])+'–'+D(all[r.b][0])+' '+r.k).join(' | '));
}
