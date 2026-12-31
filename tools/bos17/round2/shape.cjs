'use strict'
// Descriptive, not an extension of the candidate list. Use only on the pre-existing sample.
const {primary,save,fmt,sum}=require('./report.cjs')
const {order,net,three}=require('./sim.cjs')
const fs=require('node:fs'),path=require('node:path'), assert=require('node:assert/strict')
const cache=new Map()
function data(e){
 let key=(e.block==='older'?'older':'')+e.coin+(e.tf==='3m'?'1m':e.tf)+'.json'
 if(!cache.has(key))cache.set(key,JSON.parse(fs.readFileSync(path.join(process.argv[2],key))))
 if(e.tf==='3m'&&!cache.has(key+'3'))cache.set(key+'3',three(cache.get(key)))
 return cache.get(key+(e.tf==='3m'?'3':''))
}
function classify(b,e){
 let {j,direction:d,ref}=e
 const size=i=>Math.abs(b.o[i]-b.c[i])
 let a=Array.from({length:20},(_,k)=>size(j-1-k)).sort((a,b)=>a-b)
 let med=j>=20?(a[9]+a[10])/2:0
 let y=[0,1,2].map(k=>size(j+k)),h={}
 if(e.s.big15===1)h.strong=1
 if(e.s.close3===2){
  h.three=2
  h[h.strong?'strongHeld':'otherHeld']=2
  if(med>0&&y.every(z=>z>0)){
   if(y.every(z=>z<med))h.weakStrict=2
   if(y.every(z=>z<med*1.5)&&sum(y)<3*med)h.weakMean=2
  }
 }
 assert.equal(h.strongHeld,e.s.big15third)
 if(h.weakStrict)assert.equal(h.weakMean,2)
 if(h.weakMean)assert(!h.strong)
 return h
}
const names=['strong','three','strongHeld','otherHeld','weakStrict','weakMean']
let busy=new Map()
let rows=[...primary].sort((a,b)=>a.t-b.t||a.direction-b.direction).map(e=>{
 let b=data(e),h=classify(b,e),trades={}
 for(let k of names){
  let key=[e.coin,e.block,e.tf,k].join('/'),q=order(b,e,h[k])
  if(q.why==='filled'){
    if(q.entryIndex<=busy.get(key))q={why:'busy'}
    else busy.set(key,q.endIndex)
  }
  trades[k]=q
 }
 for(let [x,y] of [['strong','big15'],['strongHeld','big15third'],['three','close3']])assert.deepEqual(trades[x],e.orders[y])
 return {e,trades,h}
})
let a=[['tf','block','rule','events','signals','late','gap','overlap','fills','goal','stop','both','time','positive','gross_bp_fill','net6_bp_fill','net6_bp_event']]
for(let tf of ['15m','1h','1m','3m'])for(let part of ['combined','older','recent']){
 let x=rows.filter(({e})=>e.tf===tf&&(part==='combined'||e.block===part))
 if(!x.length)continue
 for(let k of names){
  let t=x.map(z=>z.trades[k]),v=t.filter(z=>z.why==='filled'),n=v.length
  let total=sum(v.map(q=>net(q,6)))
  a.push([tf,part,k,x.length,x.filter(z=>z.h[k]).length,...['past','gap','busy'].map(w=>t.filter(q=>q.why.startsWith(w)).length),n,...['goal','stop','ambiguous','time'].map(w=>v.filter(q=>q.kind.startsWith(w)).length),v.filter(q=>net(q,6)>0).length,fmt(sum(v.map(q=>q.raw))/n),fmt(total/n),fmt(total/x.length)])
 }
}
save('shape',a)
