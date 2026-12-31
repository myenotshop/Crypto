'use strict'
const assert=require('node:assert/strict')
const {cells}=require('./read17.cjs')
const bits=n=>n.toString(2).replaceAll('0','').length
const union=xs=>xs.reduce((v,x)=>v|x.bit,0)
const cmp=(a,b)=>a.code<b.code?-1:a.code>b.code?1:0
// A state contains only coverage bits and the objective, never prices or returns.
// For fixed coverage, prefer fewer independent episodes, then more different
// C1 dates and fewer unassigned secondary illustrations on the same episode.
function beats(a,b) {
 if(!b)return true
 return a.n!==b.n?a.n<b.n:a.days!==b.days?a.days>b.days:a.extra!==b.extra?a.extra<b.extra:cmp(a,b)<0
}
function put(states,x){if(beats(x,states.get(x.mask)))states.set(x.mask,x)}
function solve(rows,{single=false,separate=false,pure=false}={}){
 const byDay=new Map()
 for(let e of rows){
   if(pure&&e.total!==1)continue
   assert(e.parts.length<=cells.length)
   if(!byDay.has(e.day))byDay.set(e.day,[])
   byDay.get(e.day).push(e)
 }
 let dp=new Map([[0,{mask:0,n:0,days:0,extra:0,plan:[],code:''}]])
 for(let [day,group] of [...byDay].sort((a,b)=>a[0].localeCompare(b[0]))){
   // Keep skip-day and use-day frontiers separate until the day is finished.
   const used=new Map()
   for(let e of group.sort((a,b)=>a.id.localeCompare(b.id))){
     const base=separate?[...dp.values()]:[...dp.values(),...used.values()]
     for(let v of base){
       let unused=e.parts.filter(q=>!(v.mask&q.bit))
       if(!unused.length)continue
       const options=single?unused.map(q=>[q]):[unused]
       for(let chosen of options)put(used,{
         mask:v.mask|union(chosen),n:v.n+1,days:v.days+Number(v.last!==day),
         extra:v.extra+e.total-chosen.length,last:day,plan:[...v.plan,{e,chosen}],
         code:v.code+e.id+chosen.map(q=>q.chart).join('')
       })
     }
   }
   for(let v of used.values())put(dp,v)
 }
 let best
 for(let v of dp.values()){
   if(!best||bits(v.mask)>bits(best.mask)||(bits(v.mask)===bits(best.mask)&&beats(v,best)))best=v
 }
 const slots=best.plan.flatMap(x=>x.chosen)
 assert.equal(union(slots),best.mask)
 assert.equal(slots.length,bits(best.mask))
 assert.equal(new Set(best.plan.map(p=>p.e.id)).size,best.n)
 assert.equal(new Set(best.plan.map(p=>p.e.day)).size,best.days)
 if(separate)assert.equal(best.days,best.n)
 if(single)assert.equal(slots.length,best.n)
 return best
}
// Independent minimum proof by breadth-first search over the coverage lattice.
// A state is only the union of label bits. A second use of the same episode
// adds no bits, so the first reach of the full mask uses distinct episodes.
function compactBound(rows) {
 const mask=union(rows.flatMap(e=>e.parts))
 const choices=[...new Set(rows.map(e=>union(e.parts)))]
 let reachable=new Set([0])
 for(let n=0;n<=cells.length;n++){
   if(reachable.has(mask))return n
   for(const m of [...reachable])for(const candidate of choices)reachable.add(m|candidate)
 }
 throw Error('cover not found')
}
// Maximum assignment of individual labels to distinct dates or distinct episodes.
function assignment(rows,property) {
 const taken=new Map()
 const edges=cells.map(label=>new Set(rows.filter(e=>e.parts.some(p=>p.label===label)).map(e=>e[property])))
 function visit(i,seen){
  for(let key of edges[i]){
   if(seen.has(key))continue
   seen.add(key)
   if(!taken.has(key)||visit(taken.get(key),seen)){taken.set(key,i);return true}
  }
  return false
 }
 edges.forEach((_,i)=>visit(i,new Set()))
 return taken.size
}
function variants(rows) {
 const outcomes={compact:solve(rows),compact_dates:solve(rows,{separate:true}),one:solve(rows,{single:true}),one_dates:solve(rows,{single:true,separate:true}),pure:solve(rows,{single:true,pure:true})}
 assert.equal(outcomes.compact.n,compactBound(rows))
 assert.equal(outcomes.one.n,assignment(rows,'id'))
 assert.equal(outcomes.one_dates.n,assignment(rows,'day'))
 return outcomes
}
module.exports={bits,variants,solve,compactBound,assignment}
// For the ten one-at-a-time teacher reviews, enforce non-overlap of the
// entire 128-bar windows even across instruments. Intervals are half-open.
function spaced(rows,bars=128){
 const seq=rows.flatMap(e=>e.parts.map(q=>({e,q}))).sort((a,b)=>a.q.close-b.q.close||a.q.chart.localeCompare(b.q.chart))
 const dp=[new Map([[0,{mask:0,n:0,days:0,extra:0,plan:[],code:''}]])]
 for(let i=0;i<seq.length;i++){
   const {e,q}=seq[i]
   let j=i
   while(j>0&&seq[j-1].q.close>q.close-bars*900)j--
   const next=new Map(dp[i])
   for(let s of dp[j].values()){
     if(s.mask&q.bit)continue
     put(next,{mask:s.mask|q.bit,n:s.n+1,days:s.days+1,extra:s.extra+e.total-1,
        plan:[...s.plan,{e,chosen:[q]}],code:s.code+e.id+q.chart})
   }
   dp.push(next)
 }
 let best
 for(let v of dp.at(-1).values())if(!best||bits(v.mask)>bits(best.mask)||(bits(v.mask)===bits(best.mask)&&beats(v,best)))best=v
 assert.equal(new Set(best.plan.map(x=>x.e.day)).size,best.n)
 for(let i=1;i<best.plan.length;i++)assert(best.plan[i].chosen[0].close-best.plan[i-1].chosen[0].close>=bars*900)
 return best
}
module.exports.spaced=spaced
