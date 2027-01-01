'use strict';
// node left.js rows.json — оценка на окнах Э82 (ответы и ключи не читаются): сколько заданий остаётся, если убрать те, где прочтения HL/LH расходятся. rows.json: [[id, вопрос, свечи], ...]
const fs=require('node:fs'),L=require('../../../../screener/core/lesson1.js'),{Whole,deep}=require('../source/variants.js'),S={},G=q=>({'12':'02.2','02.3':'02.3','график':'02.7'})[q]||'02.4–02.6',MIN={'02.2':60,'02.3':200,'02.7':80,'02.4–02.6':300};
const hours=rows=>{const h=[];for(let i=0;i+3<rows.length;i++)if(rows[i][0]%3600===0){const q=rows.slice(i,i+4);h.push([q[0][0],q[0][1],Math.max(...q.map(r=>r[2])),Math.min(...q.map(r=>r[3])),q[3][4]]);i+=3}return h};
const key=c=>{const m=c.move(),p=c.log.filter(x=>x.kind!=='начало').slice(-6).map(x=>[x.kind,x.at,x.price,x.line]);return JSON.stringify([c.sure&&c.direction(),c.side,c.lead?.price,c.guard?.price,m.type,m.wait,p])};
const keyEnd=c=>{const m=c.move();return JSON.stringify([c.sure&&c.direction(),c.side,c.lead?.price,c.guard?.price,m.type,m.wait])};
const hit=(g,k)=>{(S[g]??={})[k]=(S[g][k]||0)+1};
const run=(C,rows)=>{const c=new C();for(const r of rows)c.add(r);return c};
for(const [id,q,rows] of JSON.parse(fs.readFileSync(process.argv[2]))){
 const g=G(q),sets=q==='12'?[rows,hours(rows)]:[rows],k=q==='график'||q==='10'?key:keyEnd,same=Cs=>sets.every(s=>{const a=k(run(L.Count,s));return Cs.every(C=>k(run(C,s))===a)});
 hit(g,'было');if(same([Whole]))hit(g,'№1376 то же');if(same([Whole,deep(.5)]))hit(g,'и при 0,5');if(same([Whole,deep(.4),deep(.5),deep(.6),deep(.7)]))hit(g,'и при 0,4–0,7');
}
for(const g of Object.keys(S).sort())console.log(g,'минимум',MIN[g],S[g]);
