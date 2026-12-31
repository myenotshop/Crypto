'use strict'
// Use only raw per-block histories meeting the existing round2 contract.
// Keep only immediate pairs before either boundary, then reapply lock for this cohort.
const {simulate,order,net,lock}=require('../round2/sim.cjs')
const assert=require('node:assert/strict')
const keys=['close2','delay','close3']
function select(b,coin,period){
 const es=simulate(b,coin,'15m',period).filter(e=>e.p===e.j&&e.when>1&&e.s.close2===1)
 for(const e of es){
   assert.equal(e.s.delay,2)
   assert.equal(e.s.close3===2,e.direction*(b.c[e.j+2]-e.ref)>0)
   // Reset busy state. Other rules are locked separately and cannot affect these keys.
   for(const k of keys)e.orders[k]=order(b,e,e.s[k])
   assert.deepEqual(e.orders.delay,order(b,e,e.s.close2,1),'invalid lag e.orders.delay')
 }
 return lock(es)
}
function split(es,name){
 const n=es.length
 if(!n)return
 const group=e=>e.when===2?'past':e.s.close3===2?'confirmed':'rejected'
 const count=f=>es.filter(f).length
 const groups=['past','confirmed','rejected']
 const counts=groups.map(g=>count(e=>group(e)===g))
 assert.equal(counts.reduce((a,b)=>a+b),n)
 const rows=[]
 for(const cost of [0,6,10]){
   const sum=(k,which)=>es.reduce((total,e)=>total+((!which||group(e)===which)?net(e.orders[k],cost):0),0)
   const [a,b,c]=keys.map(k=>sum(k))
   const time=(b-a)/n,filter=(c-b)/n
   const skip=-sum('delay','rejected')/n,rematch=(sum('close3','confirmed')-sum('delay','confirmed'))/n
   assert(Math.abs(filter-skip-rematch)<1e-7)
   assert(Math.abs(time+filter-(c-a)/n)<1e-7)
   rows.push([name,cost,n,...counts,...keys.map(k=>count(e=>e.orders[k].why==='filled')),
     ...[a/n,b/n,c/n,time,filter,skip,rematch,(c-a)/n].map(v=>v.toFixed(6))])
 }
 return rows
}
function check(){
 // Synthetic bars, never a performance estimate. Both directions, equality and a doji.
 const {signals}=require('../round2/sim.cjs')
 for(const direction of [-1,1]){
   const toPrice=x=>100+direction*x
   for(const third of [3,0,-1,2]){
     let c=[1,2,third,4,5,6].map(toPrice),o=[-1,1,2,third,4,5].map(toPrice)
     let s=signals({c,o},{j:0,direction,ref:100})
     assert.equal(s.close2,1);assert.equal(s.delay,2)
     assert.equal(s.close3===2,third>0)
     assert.equal(s.body3===2,third!==2)
   }
 }
 for(const [n,data] of [['test',[[10,5,null,2],[10,5,5,3],[10,-2,null,4]]]]){
   const fill=r=>r===null?{why:'absent'}:{why:'filled',entry:10000,price:10000+r,raw:r}
   let cases=data.map(([a,b,c,w])=>({when:w,s:{close3:c===null?undefined:2},
     orders:{close2:fill(a),delay:w===2?{why:'past_target'}:fill(b),close3:fill(c)}}))
   let row=split(cases,n)[0]
   assert.deepEqual(row.slice(2,9),[3,1,1,1,3,2,1])
   assert.equal(+row[12],-9);assert.equal(+row[13],.666667)
   cases[1].orders.delay={why:'busy'}
   assert.equal(+split(cases,n)[0][15],1.666667)
 }
}
check()
if(process.argv[2]==='--test'){
 let state=877,rand=()=>((state=(Math.imul(state,1664525)+1013904223)>>>0)/2**32)
 const b={t:[],o:[],h:[],l:[],c:[],v:[]}
 let x=10000
 for(let i=0;i<8000;i++){
   let y=x+Math.round(100*rand()-50)
   b.t.push(1735689600+900*i);b.o.push(x);b.c.push(y);b.h.push(Math.max(x,y)+Math.round(rand()*20));b.l.push(Math.min(x,y)-Math.round(rand()*20));b.v.push(10)
   x=y
 }
 let es=select(b,'BTC','recent')
 assert(es.length>0&&split(es,'test').length===3)
 console.log('synthetic checks passed',es.length)
}else{
 const fs=require('node:fs'),path=require('node:path')
 const diagnostic=process.argv.includes('--synthetic-test')
 const hash=require('node:crypto').createHash
 if(!diagnostic){
   const registry=fs.readFileSync(path.resolve(__dirname,'../round2/out18/sources.csv'),'utf8').trim().split(/\r?\n/).slice(1)
   assert.equal(registry.length,18)
   const names=registry.map(row=>row.split(',')[0])
   assert.deepEqual(fs.readdirSync(process.argv[2]).filter(n=>n.endsWith('.json')).sort(),names.sort(),'need exact 18 files')
   for(const row of registry){
     const [filename,,,,expected]=row.split(',')
     assert.equal(hash('sha256').update(fs.readFileSync(path.join(process.argv[2],filename))).digest('hex'),expected,filename)
   }
   fs.mkdirSync(process.argv[3],{recursive:true})
   assert.equal(fs.readdirSync(process.argv[3]).length,0,'use a new results folder')
 }
 const {primary}=require('../round2/report.cjs')
 const pool=[]
 for(let period of ['older','recent'])for(let coin of ['BTC','ETH','SOL','XRP','LINK']){
   let file=path.join(process.argv[2],(period==='older'?'older':'')+coin+'15m.json')
   if(!fs.existsSync(file))continue
   let es=select(JSON.parse(fs.readFileSync(file)),coin,period)
   assert.equal(es.length,primary.filter(e=>e.coin===coin&&e.tf==='15m'&&e.block===period&&e.delta2&&e.j===e.p).length)
   pool.push(...es)
 }
 assert(pool.length>0)
 const out=['block,cost_side_bp,n,past,confirmed,rejected,filled2,filledWait,filled3,bp2,bpWait,bp3,time,filter,skip,rematch,total']
 for(const p of ['older','recent','combined']){
   const es=pool.filter(e=>p==='combined'||e.block===p)
   if(!es.length){assert(diagnostic);continue}
   const rows=split(es,p)
   if(!diagnostic){
     const expected={older:[55,13,24,18],recent:[82,11,55,16],combined:[137,24,79,34]}
     assert.deepEqual(rows[1].slice(2,6),expected[p])
     if(p==='combined'){
       assert.equal(rows[1][6],136);assert.equal(rows[1][8],79)
       assert(Math.abs(+rows[1][9]+19.8037)<.0001 && Math.abs(+rows[1][11]+6.35286)<.0001)
     }
   }
   for(let row of rows)out.push(row.join(','))
 }
 fs.writeFileSync(path.join(process.argv[3],diagnostic?'synthetic_split.csv':'pierce_split.csv'),out.join('\n')+'\n')
}
