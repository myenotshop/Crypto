'use strict'
// Post-hoc sensitivity. One sign for all assets and rules in a UTC block.
// This tests a symmetry assumption. It is not exact for skewed or serially dependent market data.
const {primary,study,control,rules,net,save,sum,fmt}=require('./report.cjs')
const comparisons=[['big15','close3'],['close2','delay'],['close2','close3'],['big15','big15third'],['body3sum','close3']]
const contrasts=[...rules.map(k=>[k,'skip']),...comparisons]
let out=[['sample','width_weeks','blocks','nonzero_blocks','events','left','right','gross_delta_bp','cost_drag_bp','net_delta_bp','net10_delta_bp','q95_max_abs','low','high','sign_tail_single','sign_tail_max']]
const pay=(e,k,cost)=>k==='skip'?0:net(e.orders[k],cost)
const trials=20000
function run(sample,es,width,basis=6){
 const block=new Map()
 for(let e of es){
   let w=Math.floor((e.t/86400+3)/(7*width))
   if(!block.has(w))block.set(w,new Float64Array(contrasts.length))
   contrasts.forEach(([a,b],i)=>{block.get(w)[i]+=pay(e,a,basis)-pay(e,b,basis)})
 }
 let weights=[...block.values()],n=es.length,m=weights.length
 let seed=73311
 const rand=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return seed>>>0}
 const delta=cost=>contrasts.map(([a,b])=>sum(es.map(e=>pay(e,a,cost)-pay(e,b,cost)))/n)
 const gross=delta(0),target=delta(basis),stress=delta(10)
 const maxima=[],single=target.map(()=>0)
 let times=m<=15?2**m:trials
 for(let q=0;q<times;q++){
   const y=new Float64Array(contrasts.length)
   weights.forEach((r,j)=>{
     const sign=(m<=15?((q>>>j)&1):(rand()>>>31))?1:-1
     for(let k=0;k<y.length;k++)y[k]+=sign*r[k]
   })
   let max=0
   for(let k=0;k<y.length;k++){
      let u=Math.abs(y[k])/n
      max=Math.max(max,u)
      if(u>=Math.abs(target[k])-1e-9)single[k]++
   }
   maxima.push(max)
 }
 maxima.sort((a,b)=>a-b)
 const adj=x=>(m<=15?x/times:(x+1)/(times+1)),q=maxima[Math.ceil(times*.95)-1]
 contrasts.forEach(([a,b],i)=>{
   const v=target[i],nz=weights.filter(r=>Math.abs(r[i])>1e-9).length
   out.push([sample,width,m,nz,n,a,b,...[gross[i],gross[i]-v,v,stress[i],q,v-q,v+q,adj(single[i]),adj(maxima.filter(x=>x>=Math.abs(v)-1e-9).length)].map(fmt)])
 })
}
for(let w of [1,2]){
 run('M15',study,w)
 if(control.length)run('extra',control,w)
}
save('contrasts',out)

// Supplemental price-only and hourly checks. Keep the 18-block original output separate.
out=[out[0].map(v=>v==='net_delta_bp'?'tested_delta_bp':v==='cost_drag_bp'?'cost_drag_at_test_rate':v)]
for(let w of [1,2]){
 run('M15_gross',study,w,0)
 let hourly=primary.filter(e=>e.tf==='1h')
 run('H1_net6',hourly,w)
 run('H1_gross',hourly,w,0)
}
save('contrasts_extra',out)
