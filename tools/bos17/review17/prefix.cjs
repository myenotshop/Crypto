'use strict'
// Place under tools/bos17/review17/ in the research branch. No data export.
const assert=require('node:assert/strict'), fs=require('node:fs')
const {inspect}=require('../coins/coins.cjs')
const src=fs.readFileSync(require.resolve('../coins/pair_only.cjs'),'utf8')
const {createHash}=require('node:crypto')
assert.equal(createHash('sha256').update(src).digest('hex'),'a064724b35ad39bc2d860d246d4c5be25bf07001d674d0a57b3a08ea94e5b713')
// Import only the two previously reviewed functions. No file I/O from the driver.
const {pairs,pairsAll,cut}=Function('inspect',src.slice(src.indexOf('const cut='),src.indexOf('let windows='))+
  src.slice(src.indexOf('function pairsAll('))+';return {pairs,pairsAll,cut}')(inspect)
const seed=20261231
let state=seed
const rand=()=>((state=(Math.imul(state,1664525)+1013904223)>>>0)/2**32)
function draw(n){
 const b={t:[],o:[],h:[],l:[],c:[],v:[]}
 let x=15000
 for(let i=0;i<n;i++){
   const y=x+Math.round(100*rand()-50)
   b.t.push(1735689600+900*i);b.o.push(x);b.c.push(y);b.h.push(Math.max(x,y)+Math.round(rand()*20));b.l.push(Math.min(x,y)-Math.round(rand()*20));b.v.push(10)
   x=y
 }
 return b
}
const key=e=>JSON.stringify([e.j,e.sign,e.B])
const keys=events=>events.map(key).sort()
function verify(b,coin,block,full){
 const a=keys(full),expected=[]
 for(let stop=128;stop<=b.t.length;stop++){
   const p=cut(b,0,stop)
   const left=pairs(p,coin,block,false),right=pairs(p,coin,block,true)
   assert.deepEqual(keys(left),keys(right),'padding changed candidates')
   for(const e of left)expected.push(key(e))
 }
 assert.deepEqual(a,expected.sort(),'full series and all prefixes differ')
 return a.length
}
const population=(b,c,s)=>pairsAll(b,c,s).filter(e=>e.j+2>=128)
function run(){
 let found=0,changed=0,rejected=0
 const pooled=[0,0,0]
 for(let i=0;i<48;i++){
  const b=draw(550),coin='BTC',block='train'
  const all=population(b,coin,block)
  found+=verify(b,coin,block,all)
  const held=e=>e.j+2<b.c.length&&e.sign*b.c[e.j+2]<e.B
  for(const [j,f] of [held,e=>!held(e),e=>e.terminal==='target'].entries()){
    const bad=all.filter(f)
    if(!bad.length||bad.length===all.length)continue
    // The old one-way condition still accepts every surviving event.
    assert(bad.every(e=>pairs(cut(b,0,e.j+2),coin,block,false).some(k=>key(k)===key(e))))
    changed++
    assert.throws(()=>verify(b,coin,block,bad),/full series and all prefixes differ/)
    rejected++;pooled[j]+=all.length-bad.length
  }
 }
 assert(found>0&&changed===rejected&&pooled.every(x=>x>0))
 console.log({seed,found,changed,rejected,pooled})
}
run()
