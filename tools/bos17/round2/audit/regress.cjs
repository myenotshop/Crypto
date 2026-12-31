'use strict'
// Deterministic counterexamples for round 2. No private market data needed.
const assert=require('node:assert/strict')
const path=require('node:path')
const {deepStrictEqual:equal}=assert
const approx=(v,w,id='value')=>assert(Number.isFinite(v)&&Math.abs(v-w)<1e-8,id+' '+v+' != '+w)
const bar=(o,h,l,c)=>({o,h,l,c})
const mirror=({o,h,l,c})=>bar(200-o,200-l,200-h,200-c)
const barsArray=rows=>Object.fromEntries(['o','h','l','c'].map(key=>[key,rows.map(row=>row[key])]).concat([['t',rows.map((_,i)=>i*60)],['v',rows.map(()=>1)]]))
const initial=bar(100,102,97,101)
const mid=bar(100,102,98,100)
const examples=[
  // Starting from open 100, A=110, cancellation=90. Exit prices fixed by hand.
  ['gap_under',[bar(88,110,85,95)],null,null],
  ['at_stop',[bar(90,116,88,99)],null,null],
  ['at_target',[bar(110,111,109,111)],null,null],
  ['gap_over',[bar(111,111,109,110)],null,null],
  ['first_target',[bar(100,110,97,102)],110,110],
  ['first_stop',[bar(100,109,90,101)],90,90],
  ['first_both',[bar(100,120,85,95)],90,110],
  ['stop_after_entry_gap',[initial,bar(87,115,83,115)],87,87],
  ['target_after_entry_gap',[initial,bar(114,120,83,88)],110,110],
  ['stop_open_eq',[initial,bar(90,115,89,111)],90,90],
  ['target_open_eq',[initial,bar(110,115,89,103)],110,110],
  ['later_both',[initial,bar(102,111,85,102)],90,110],
  ['horizon_target',[...Array(10).fill(mid),bar(100,110,92,105)],110,110],
  ['horizon_close',[...Array(10).fill(mid),bar(100,109,91,103),bar(103,110,90,99)],103,103],
  ['flat_close',Array(11).fill(mid),100,100],
]
const archetypes=[
  [93,97],  // C1 beyond level 95
  [94,95],  // touch exactly
  [99,100], // small continuation
  [98,104], // large continuation
  [101,96], // large counter, still beyond
  [94,93],  // no crossing
  [97,94],  // returns through level
  [98,98],  // doji beyond
  [95,105], // one endpoint on level
  [97,95],  // returns to level
]
function oracle(seq,cut){
 const i=seq.map((_,n)=>n)
 const accepted=i.filter(n=>seq[n][1]>95)
 const body=i.filter(n=>seq[n][0]!==seq[n][1]&&Math.max(...seq[n])>95)
 const whole=i.filter(n=>seq[n][0]!==seq[n][1]&&Math.min(...seq[n])>95)
 const enough=i.filter(n=>seq[n][1]>95&&seq[n][1]>seq[n][0]&&seq[n][1]-seq[n][0]>=cut)
 const hits={}
 for(const [name,x] of [['close',accepted],['body',body],['whole',whole]]){
   for(const k of [2,3])if(x.length>=k){
     hits[name+'Cum'+k]=x[k-1]
     if(x[k-1]===k-1)hits[name+'Run'+k]=k-1
   }
 }
 if(accepted[1]===1){
   hits.wait=2
   if(accepted[2]>2)hits.retry=accepted[2]
 }else if(accepted.length>=2)hits.gap=accepted[1]
 if(enough[1]===1){
   hits.strong=1
   if(accepted[2]===2)hits.strong3=2
 }
 if(accepted[1]<=2)hits.twoOfThree=2
 if(body.length>=3&&body.slice(0,3).filter(x=>accepted.includes(x)).length>=2)hits.hybrid=body[2]
 return hits
}

const sim=require(process.argv[2]?path.resolve(process.argv[2]):path.resolve(__dirname,'../sim.cjs'))
let orderTests=0, signalTests=0, checks=0, safetyTests=0
for(const [label,suffix,pess,opt] of examples)for(const d of [1,-1]){
 const rows=[initial,initial,...suffix,...Array(12).fill(mid)]
 const b=barsArray(d>0?rows:rows.map(mirror))
 const e={direction:d,j:0,goal:100+d*10,stop:100-d*10,when:13}
 const result=sim.order(b,e,1)
 if(pess===null)equal(result.why,'gap',label)
 else{
   equal(result.why,'filled',label)
   equal(result.entryIndex,2,label)
   equal(result.entry,100,label)
   equal(result.endIndex,label.startsWith('horizon')||label==='flat_close'?12:suffix.length===2?3:2,label)
   equal(result.price,100+d*(pess-100),label)
   equal(result.best,100+d*(opt-100),label)
   for(const cost of [0,3,6,10])for(const best of [false,true]){
     const baseline=best?opt:pess
     const exit=100+d*(baseline-100)
     const pnl=(baseline-100)*100-cost-cost*exit/100
     approx(sim.net(result,cost,best),pnl,label+' fee')
     checks++
   }
 }
 orderTests++
}
{
 const e={direction:1,j:0,goal:110,stop:90,when:13}
 for(const bad of [0,6,-1,1.1,NaN,null,'1'])assert.throws(()=>sim.order({},e,bad))
 equal(sim.order({},e,undefined).why,'absent')
 for(const terminal of ['target','cancel','both'])for(const lag of [1,2,5]){
   const past=sim.order({}, {...e,terminal,when:lag},lag)
   equal(past.why,'past_'+terminal);equal(sim.net(past,6),0)
 }
 const moved=bar(102,104,101,103)
 const b=barsArray([initial,mid,moved,...Array(14).fill(mid)])
 equal(sim.order(b,e,1).entry,102)
 equal(sim.order(b,e,2).entry,100)
}
function mapped(seq,pilot=undefined){
 const names={closeRun2:'close2',closeRun3:'close3',closeCum2:'close2sum',closeCum3:'close3sum',
  bodyRun2:'body2',bodyRun3:'body3',bodyCum2:'body2sum',bodyCum3:'body3sum',
  wholeRun2:'whole2',wholeRun3:'whole3',wholeCum2:'whole2sum',wholeCum3:'whole3sum',
  wait:'delay',gap:'close2gap',twoOfThree:'majority',hybrid:'body3min2',retry:'retry'}
 const result={}
 for(const [k,lag] of Object.entries(oracle(seq,3)))if(k in names)result[names[k]]=lag
 for(const [cut,key] of [[2,'big1'],[3,'big15'],[4,'big2']]){
   const s=oracle(seq,cut)
   if(s.strong)result[key]=1
   if(s.strong3)result[key+'third']=2
 }
 const ids=seq.map(([o,c],i)=>o!==c&&(o>95||c>95)?i:-1).filter(i=>i>=0)
 if(ids.length>=3&&ids[2]>ids[0]+2)result.body3gap=ids[2]
 if(pilot!==undefined)result.pilotBody=pilot
 return result
}
const seen=new Set()
function compareSignals(seq,d,pilot){
 const prior=Array(20).fill(bar(88,92,86,90))
 const rows=prior.concat(seq.map(([o,c])=>bar(o,111,88,c)))
 const b=barsArray(d===1?rows:rows.map(mirror))
 const e={j:20,direction:d,ref:d===1?95:105,hits:{body:pilot}}
 const got=sim.signals(b,e),want=mapped(seq,pilot)
 equal(got,want,'lag mismatch '+JSON.stringify(seq))
 // The actual prefix available at lag k contains up through k. No later candle must affect this signal.
 if(signalTests%151===0){
  for(let k=1;k<=5;k++){
   const altered={...b,o:[...b.o],c:[...b.c]}
   for(let j=21+k;j<26;j++){altered.o[j]=92;altered.c[j]=91}
   const prefix=out=>Object.fromEntries(Object.entries(out).filter(([_,t])=>t<=k))
   equal(prefix(sim.signals(altered,e)),prefix(got))
   checks++
  }
 }
 for(const x of Object.keys(got))seen.add(x)
 signalTests++
}
let rng=20261231
function draw(){rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng%archetypes.length}
for(let i=0;i<2500;i++){
 const seq=[archetypes[[0,2,3,4,7,8][i%6]],...Array.from({length:5},()=>archetypes[draw()])]
 for(const d of [1,-1])compareSignals(seq,d,i%10===0?2:undefined)
}
for(let k of [0,2,3,4,7,8])for(let u=0;u<10;u++)for(let v=0;v<10;v++){
 const seq=[archetypes[k],archetypes[u],archetypes[v],archetypes[0],archetypes[3],archetypes[7]]
 for(const d of [1,-1])compareSignals(seq,d)
}
equal([...seen].sort(),[...sim.rules].sort())
for(const [k,v] of [['o',null],['c',Infinity],['v',-1],['h',90],['l',111],['t',120],['l',0],['t',1801]]){
 const b=barsArray(Array(120).fill(mid));sim.validate(b,'1m')
 b[k][30]=v
 assert.throws(()=>sim.validate(b,'1m'))
 safetyTests++
}
console.log({orderTests,signalTests,checks,safetyTests,distinctRules:seen.size})

function item(j,d,orders){
 const book=Object.fromEntries(sim.rules.map(key=>[key,{why:'absent'}]))
 for(const [k,z] of Object.entries(orders)){
  book[k]=typeof z==='string'?{why:z}:{why:'filled',entryIndex:z[0],endIndex:z[1]}
 }
 return {j,direction:d,orders:book}
}
function online(book){
 // Bar by bar allocation. A candidate may not enter at the opening of
 // a bar on which the existing position will close only later.
 const held=new Map()
 for(let i=0;i<=140;i++){
  for(const rule of sim.rules){
   const next=book.filter(e=>e.orders[rule].why==='filled'&&e.orders[rule].entryIndex===i)
   if(!next.length)continue
   let first=null
   if(!held.has(rule)||held.get(rule)<i){
    first=next.reduce((x,y)=>x.j<y.j||x.j===y.j&&x.direction<y.direction?x:y)
    held.set(rule,first.orders[rule].endIndex)
   }
   for(const e of next)if(e!==first)e.orders[rule]={why:'busy'}
  }
 }
 return book
}
let collisionCases=0
function collision(group,expected){
 for(const seq of [group,[...group].reverse()]){
  const js=sim.lock(structuredClone(seq)), byBar=online(structuredClone(seq))
  equal(js,byBar)
  if(expected)equal((seq===group?js:js.reverse()).map(e=>e.orders.body3sum.why),expected)
  collisionCases++
 }
}
const op=(j,entry,end,d=1)=>item(j,d,{body3sum:[entry,end]})
// C1 of the earlier setup comes first but it fills later than its competitor.
collision([op(20,26,30),op(21,24,27,-1)],['busy','filled'])
// Equal entry bar: first setup takes priority irrespective of simulated exit.
collision([op(20,26,32),op(22,26,27,-1)],['filled','busy'])
// A rejected setup with a late exit cannot delay a later one. Same-bar exit blocks entry.
collision([op(20,23,26),op(22,26,33),op(23,27,28)],['filled','busy','filled'])
// Opposite directions compete. Missing and preempted trades cannot occupy a slot.
collision([item(18,-1,{body3sum:'gap'}),item(19,-1,{body3sum:'past_both'}),op(20,24,29),op(21,25,27,-1)],['gap','past_both','filled','busy'])
// Check that a later entry in a different rule remains eligible.
collision([op(20,24,29),item(21,1,{body3sum:[25,26],body2sum:[23,25]})],['filled','busy'])
// Fully coincident synthetic cases use the documented explicit directional tie break.
collision([op(19,23,23,1),op(19,23,24,-1)],['busy','filled'])
for(let r=0;r<10;r++){
 const group=[]
 for(let j=0;j<100;j++){
  const q={}
  for(const name of sim.rules){
   const start=j+2+draw()%5
   q[name]=draw()<3?'gap':[start,start+draw()%6]
  }
  group.push(item(j,draw()<5?1:-1,q))
 }
 collision(group)
}
console.log({collisionCases})
let delayTests=0
for(let lag=1;lag<=5;lag++)for(const d of [1,-1]){
 const e={j:0,direction:d,goal:100+d*10,stop:100-d*10,when:13}
 for(const terminal of ['target','cancel','both']){
   const elapsed={...e,when:lag+1,terminal}
   const q=sim.order({},elapsed,lag,1)
   equal(q.why,'past_'+terminal)
   delayTests++
 }
 const rows=Array(16).fill(mid)
 rows[lag+1]=initial
 rows[lag+2]=bar(102,105,101,103)
 const b=barsArray(d===1?rows:rows.map(mirror))
 const orig=sim.order(b,e,lag)
 equal(orig,sim.order(b,e,lag,0))
 equal(orig.entryIndex,lag+1)
 const delayed=sim.order(b,e,lag,1)
 equal(delayed.entryIndex,lag+2)
 equal(delayed.entry,100+2*d)
 equal(delayed.endIndex,12)
 const lateGap={...b,o:[...b.o]}
 lateGap.o[lag+2]=100+12*d
 equal(sim.order(lateGap,e,lag,1).why,'gap')
 for(const bad of [2,-1,0.2])assert.throws(()=>sim.order(b,e,lag,bad))
 delayTests++
}
console.log({delayTests})
// Ten small, ten large previous bodies. Median=3, independent of C1.
// A one-bar shift includes C1 instead of the oldest small and raises the cutoff.
for(const d of [1,-1]){
 const base=[...Array(10).fill(bar(80,82,79,81)),...Array(10).fill(bar(80,86,79,85))]
 const seq=[bar(92,99,90,97),bar(97,103,96,102),...Array(4).fill(mid)]
 const b=barsArray(base.concat(seq).map(x=>d===1?x:mirror(x)))
 const e={j:20,ref:d===1?95:105,direction:d}
 const got=sim.signals(b,e)
 equal(got.big15,1)
 equal(got.big2,undefined)
 const short=sim.signals(barsArray(base.slice(1).concat(seq).map(x=>d===1?x:mirror(x))),{...e,j:19})
 equal(short.big1,undefined)
 equal(short.big15,undefined)
}
// D48. If the reference median vanishes, the size multiple is undefined.
for(const d of [1,-1])for(let zeros of [10,11,20]){
 const seq=[bar(92,99,90,97),bar(97,103,96,102),...Array(4).fill(mid)]
 const base=[...Array(zeros).fill(mid),...Array(20-zeros).fill(initial)]
 const b=barsArray(base.concat(seq).map(x=>d===1?x:mirror(x)))
 const got=sim.signals(b,{j:20,ref:d===1?95:105,direction:d})
 for(let k of ['big1','big15','big2']){
   equal(got[k],zeros===10?1:undefined)
   equal(got[k+'third'],zeros===10?2:undefined)
 }
}
