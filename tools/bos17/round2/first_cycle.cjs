'use strict'
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {study,save}=require('./report.cjs')
function counter(){return {body:0,close:0,tBody:null,tClose:null,gap:false,equal:false,flat:false,previous:null,pause:0}}
function run(y,initial,reverse,end,allowMixed=false){
 const a=counter(),r=counter(),f=counter()
 let top=-Infinity,peak=-1,pull=[],turn=null,loose=false,strictPull=false,tied=false,resetOnOpposite=false
 const flags=z=>z.gap||z.equal||z.flat
 function tick(z,x,w,dir,i){
   if(z.tClose!==null)return
   const o=(x[0]-w)*dir,c=(x[1]-w)*dir
   if(c===0||o===0)z.equal=true
   if(i>0&&o>0&&(y[i-1][1]-w)*dir<=0)z.gap=true
   if(o===c&&o>0)z.flat=true
   if(o!==c&&Math.max(o,c)>0){
    if(z.body<3&&z.previous!==null)z.pause=Math.max(z.pause,i-z.previous-1)
    z.previous=i
    if(++z.body===3)z.tBody=i
    if(c>0&&++z.close===3)z.tClose=i
   }
 }
 function answer(label,i){
   return {label,i,tied,resetOnOpposite,backBodies:r.body,peak,turn,strictPull,loose,bosBody:a.tBody,bosClose:a.tClose,confBody:f.tBody,confClose:f.tClose,
     reverseBody:r.tBody,reverseClose:r.tClose,pause:Math.max(a.pause,f.pause),gap:a.gap||f.gap||r.gap,
     flat:a.flat||f.flat||r.flat,equal:a.equal||f.equal||r.equal}
 }

 for(let i=0;i<y.length;i++){
   const x=y[i]
   if(i<=end)tick(a,x,initial,1,i)
   tick(r,x,reverse,-1,i)
   if(r.tClose!==null)return answer('reverse',i)
   if(i===end&&a.tBody===null)return answer('no_three_bodies',i)
   if(turn===null){
     if(x[3]>=top){if(x[3]===top)tied=true;if(x[1]<x[0])resetOnOpposite=true;top=x[3];peak=i;pull=[]}
     else if(x[1]<x[0])pull.push(i)
     if(pull.length>=3&&pull.at(-1)===i){
       const [p,q,t]=pull.slice(-3)
       let strict=q===p+1&&t===q+1&&y[t].every((v,k)=>v<y[q][k]&&y[q][k]<y[p][k])
       if(!strict)loose=true
       if((allowMixed||strict)&&a.tBody!==null&&top>initial){turn=i;strictPull=strict}
     }
   }else{
     tick(f,x,top,1,i)
     if(f.tClose!==null){
       if(a.tClose===null||a.tClose>turn)return answer('bos_pending_at_pull',i)
       if(!strictPull)return answer('loose_pull',i)
       if(r.tBody!==null)return answer('opposite_body_first',i)
       if(a.tBody!==a.tClose||f.tBody!==f.tClose)return answer('body_before_close',i)
       if(flags(a)||flags(r)||flags(f))return answer('flagged',i)
       return answer('strict_path',i)
     }
   }
 }
 return answer(a.tBody===null?'no_three_bodies':turn===null?(loose?'only_loose':'no_pull'):f.tBody!==null?'body_without_close':'pending',null)
}

const labels=['no_three_bodies','reverse','no_pull','only_loose','pending','body_without_close','loose_pull','bos_pending_at_pull','opposite_body_first','body_before_close','flagged','strict_path']
const out=[['horizon','pull_rule','sample','n',...labels,'any_gap','any_equal','any_flat','any_pause','turn_at_or_before_C1plus5','turn_before_C1plus8','path_before_C1plus11','strict_first_both','strict_after_earlier_mixed','strict_equal_extreme','strict_reset_opposed','strict_opposite_1_or_2']]
const cache=new Map()
for(let cap of [24,48,96])for(let mixed of [false,true]){
 let eligible=[]
 for(let e of study){
  let key=(e.block==='older'?'older':'')+e.coin+'15m.json'
  if(!cache.has(key))cache.set(key,JSON.parse(fs.readFileSync(path.join(process.argv[2],key))))
  let b=cache.get(key),end=e.j-e.p+5,d=e.direction,y=[]
  if(e.j+cap>=b.t.length)continue
  for(let i=e.p;i<=e.j+cap;i++)y.push([d*b.o[i],d*b.c[i],d*(d>0?b.l[i]:b.h[i]),d*(d>0?b.h[i]:b.l[i])])
  const check=arr=>run(arr,d*e.ref,d*e.stop,end,mixed)
  let a=check(y)
  if(a.i!==null){
    assert.deepEqual(check(y.slice(0,a.i+1)),a)
    assert.equal(check(y.slice(0,a.i)).i,null)
  }
  if(a.turn!==null){
    assert.equal(check(y.slice(0,a.turn+1)).turn,a.turn)
    assert.equal(check(y.slice(0,a.turn)).turn,null)
  }
  if(a.label==='strict_path'){
   assert(a.bosClose<=a.turn&&a.turn<a.confClose&&a.bosBody===a.bosClose&&a.confBody===a.confClose&&a.strictPull)
  }
  if(a.label==='strict_path'){
    let alt=run(y,d*e.ref,d*e.stop,end,true)
    a.same=alt.turn===a.turn&&alt.label==='strict_path'
   }
   eligible.push({a,e,end})
 }

 for(let name of ['all','close2','close3','big15','big2','retry','body3min2']){
   let es=eligible.filter(({e})=>name==='all'||e.s[name]!=null)
   let count=f=>es.filter(({a,end})=>f(a,end)).length
   let buckets=labels.map(k=>count(a=>a.label===k))
   assert.equal(buckets.reduce((a,b)=>a+b,0),es.length)
   out.push([cap,mixed?'mixed':'strict',name,es.length,...buckets,...['gap','equal','flat','pause'].map(k=>count(a=>a[k])),count((a,n)=>a.turn!==null&&a.turn<=n),count((a,n)=>a.turn!==null&&a.turn<n+3),count((a,n)=>a.label==='strict_path'&&a.i<n+6),count(a=>a.same===true),count(a=>a.same===false),count(a=>a.label==='strict_path'&&a.tied),count(a=>a.label==='strict_path'&&a.resetOnOpposite),count(a=>a.label==='strict_path'&&a.backBodies>0&&a.backBodies<3)])
 }
}
const seq=[[9,11,8,12],[11,13,10,14],[13,15,12,16],[15,14,13,15.5],[14,13,12,14.5],[13,12,11,13.5],[12,17,11,18],[17,18,16,19],[18,19,17,20]]
assert.equal(run(seq,10,1,5).label,'strict_path')
assert.equal(run(seq.slice(0,-1),10,1,5).label,'pending')
const other=seq.map(a=>a.slice())
other[8]=[18,15,14,19]
assert.equal(run(other,10,1,5).label,'body_without_close')
assert.equal(run(seq.slice(3),30,1,5).label,'no_three_bodies')
save('first_cycle',out)
