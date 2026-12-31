'use strict'
// On an immediate pair of closes p must equal j. Use the first touch to price an exit.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {primary,save,fmt,sum}=require('./report.cjs')
const {net,three}=require('./sim.cjs')
const rows=primary.filter(e=>e.p===e.j&&e.delta2),quotes=new Map()
function series(e){
 let key=(e.block==='older'?'older':'')+e.coin+(e.tf==='3m'?'1m':e.tf)+'.json'
 if(!quotes.has(key))quotes.set(key,JSON.parse(fs.readFileSync(path.join(process.argv[2],key))))
 if(e.tf==='3m'&&!quotes.has(key+'3'))quotes.set(key+'3',three(quotes.get(key)))
 return quotes.get(key+(e.tf==='3m'?'3':''))
}
const keys=['base','close3','body3','body3sum','later4','either4','later6','either6','later9','either9','later12','either12']
function clock(e,b){
 let {p,direction:d,ref}=e,side=i=>d*(b.c[p+i]-ref)
 assert(side(0)>0&&side(1)>0)
 let h={base:1,close3:e.s.close3,body3:e.s.body3,body3sum:e.s.body3sum}
 for(let cap of [4,6,9,12]){
   if(side(2)>0)h['either'+cap]=2
   if(side(2)<0)for(let i=3;i<cap;i++)if(side(i)>0){h['later'+cap]=i;h['either'+cap]=i;break}
 }
 return h
}
function calc(e,b,k){
 if(k===undefined)return {why:'absent'}
 assert(k>=1&&k<=11)
 if(e.when<=k)return {why:'past'}
 const {p,direction:d,goal,stop}=e,start=p+k+1,to=p+12
 const entry=b.o[start]
 if(d*(entry-goal)>=0||d*(entry-stop)<=0)return {why:'gap'}
 const out=(kind,i,price)=>({why:'filled',kind,entryIndex:start,endIndex:i,entry,price,raw:d*10000*(price-entry)/entry})
 if(e.when===13)return out('time',to,b.c[to])
 let i=p+e.when,open=b.o[i]
 if(d*(open-stop)<=0)return out('stopGap',i,open)
 if(d*(open-goal)>=0)return out('goalGap',i,goal)
 return e.terminal==='target'?out('goal',i,goal):out(e.terminal==='both'?'ambiguous':'stop',i,stop)
}
for(let e of rows){
 let b=series(e),h=clock(e,b)
 e.trial=Object.fromEntries(keys.map(k=>[k,calc(e,b,h[k])]))
}
for(let k of keys){
 let last=new Map()
 for(let e of rows.filter(e=>e.trial[k].why==='filled').sort((a,b)=>a.trial[k].entryIndex-b.trial[k].entryIndex||a.p-b.p||a.direction-b.direction)){
   let key=[e.coin,e.tf,e.block].join('/'),x=e.trial[k]
   if(x.entryIndex<=last.get(key))e.trial[k]={why:'busy'}
   else last.set(key,x.endIndex)
 }
}
let table=[['tf','scope','test','n','matched','past','gap','busy','filled','goal','stop','both','timeout','positive','gross_bp_fill','net6_bp_fill','net6_bp_event','net10_bp_event']]
for(let tf of ['all','15m','1h','1m','3m'])for(let per of ['combined','older','recent']){
 let z=rows.filter(e=>(tf==='all'||tf===e.tf)&&(per==='combined'||e.block===per))
 if(!z.length)continue
 for(let k of keys){
  let q=z.map(e=>e.trial[k]),v=q.filter(x=>x.why==='filled'),n=v.length
  let total=c=>sum(v.map(x=>net(x,c)))
  table.push([tf,per,k,z.length,q.filter(x=>x.why!=='absent').length,...['past','gap','busy'].map(w=>q.filter(x=>x.why===w).length),n,...['goal','stop','ambiguous','time'].map(w=>v.filter(x=>x.kind.startsWith(w)).length),v.filter(x=>net(x,6)>0).length,...[total(0)/n,total(6)/n,total(6)/z.length,total(10)/z.length].map(fmt)])
 }
}
save('first_pair',table)
