'use strict'
// Distinct exercise for reviewers. No export, no future outcome targets.
const {inspect,coins}=require('./coins.cjs')
const {readAll}=require('./read17.cjs')
const {input}=readAll(process.argv[2]),assert=require('node:assert/strict')
const cut=(b,i,j)=>Object.fromEntries(Object.entries(b).map(([k,v])=>[k,v.slice(i,j)]))
function pairs(b,coin,block,alt){
 const n=b.c.length,x=cut(b,0,n)
 // Right padding only for the historical code's 12-bar edge condition.
 for(let k=0;k<12;k++){
  const prev=x.c.at(-1),v=alt?(k%2?1.25:.75)*prev:prev
  x.c.push(v);x.o.push(prev);x.h.push(Math.max(prev,v));x.l.push(Math.min(prev,v));x.v.push(0);x.t.push(x.t.at(-1)+900)
 }
 return inspect(x,coin,'15m',block).events.filter(e=>e.j===n-2&&e.hits.two===1&&e.when>1&&e.p===e.j)
}
let windows=[]
for(let block of ['train','control']){
 const xs=[]
 for(let coin of coins){
   const b=input.get(coin+block)
   for(let e of pairsAll(b,coin,block)){
    const j=e.j+2
    if(j<128||[j-128,j-1].some(i=>new Date(1000*b.t[i]).toISOString().startsWith('2026-11-19')))continue
    const same=a=>a.some(z=>z.sign===e.sign&&z.B===e.B)
    const prefix=cut(b,0,j),short=cut(b,j-128,j)
    if(!same(pairs(short,coin,block,false)))continue
    for(let v of [prefix,short])for(let tail of [false,true])assert(same(pairs(v,coin,block,tail)))
    xs.push(b.t[j-1])
   }
 }
 let prev=-Infinity,kept=0
 for(let t of xs.sort((a,b)=>a-b))if(t-prev>=128*900){prev=t;kept++;windows.push(t)}
 console.log(block,'pair windows',xs.length,'nonoverlap',kept)
}
assert(windows.every((t,i)=>!i||t-windows[i-1]>=128*900))
function pairsAll(b,coin,block){
 const n=b.c.length,x=cut(b,0,n)
 for(let k=0;k<12;k++){
  const p=x.c.at(-1)
  for(let tag of 'ohlc')x[tag].push(p)
  x.t.push(x.t.at(-1)+900);x.v.push(0)
 }
 return inspect(x,coin,'15m',block).events.filter(e=>e.j+1<n&&e.hits.two===1&&e.when>1&&e.p===e.j)
}
