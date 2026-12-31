'use strict'
// Teacher diagnostics only. No order generation, targets or access to assessment answers.
const assert=require('node:assert/strict')
const {signals}=require('../round2/sim.cjs')
function inspect(oc,d){
 const c=oc.map(q=>100+d*q[1]),o=oc.map(q=>100+d*q[0])
 const sig=signals({o,c},{j:0,direction:d,ref:100})
 let count=0,closes=0,returns=[],result
 for(let i=0;i<6;i++){
   const a=d*(o[i]-100),z=d*(c[i]-100)
   if(z>0)closes++
   if(a!==z&&(z>0||a>0)){
     count++
     if(z<=0)returns.push([i+1,z===0?'on':'back'])
     if(count===3){
       result={bar:i+1,closes,side:z===0?0:Math.sign(z),returns:[...returns]}
       break
     }
   }
 }
 assert.equal(sig.body3sum,result ? result.bar-1 : undefined)
 return [result,sig]
}
function path(sequence){
 let p=-1
 return sequence.map(c=>{const b=[p,c];p=c;return b})
}
let count=0,common=0
for(const a of [1,2])for(const b of [-1,0,1,2])for(const c of [-1,0,1,2])
 for(const e of [-1,0,1,2])for(const f of [-1,0,1,2])for(const g of [-1,0,1,2]){
   const series=path([a,b,c,e,f,g])
   const up=inspect(series,1),down=inspect(series,-1)
   assert.deepEqual(up,down)
   if(up[0]&&up[0].closes===2)common++
   count++
 }
for(const d of [-1,1]){
 const [a,x]=inspect(path([1,-1,-2,2,2,2]),d)
 const [b,y]=inspect(path([1,2,-1,-2,-2,-2]),d)
 assert.deepEqual(a,{bar:4,closes:2,side:1,returns:[[2,'back']]})
 assert.deepEqual(b,{bar:3,closes:2,side:-1,returns:[[3,'back']]})
 assert.equal(x.body3min2,3);assert.equal(y.body3min2,2)
 assert.equal(x.close3sum,4) // C5 is a doji beyond the line
 assert.equal(y.close3sum,undefined)
 const [z,w]=inspect(path([1,2,2,3,3,3]),d)
 assert.equal(w.close3,2);assert.equal(z.bar,4)
 const [inside]=inspect(path([2,1,3,3,3,3]),d)
 assert.deepEqual(inside,{bar:3,closes:3,side:1,returns:[]})
 const [eq]=inspect(path([1,2,0,0,0,0]),d)
 assert.deepEqual(eq.returns,[[3,'on']])
 const [jump]=inspect([[-1,1],[-1,-2],[-2,2],[2,3],[3,3],[3,3]],d)
 assert.deepEqual(jump,{bar:4,closes:3,side:1,returns:[]})
}
console.log('mirrored sequences',count,'two closes by third body',common)
