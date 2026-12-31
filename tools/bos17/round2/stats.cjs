'use strict'
const {primary,study,control,save,fmt,sum,rules,net}=require('./report.cjs')
function rng(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}}
const rand=rng(230117)
const pay=(e,k)=>k==='skip'?0:net(e.orders[k],6)
const mean=xs=>sum(xs)/xs.length
function week(t){return Math.floor((t/86400+3)/7)}
function interval(xs) {
 const w=new Map()
 for(let [t,x] of xs){
   let k=week(t)
   if(!w.has(k))w.set(k,[0,0])
   const a=w.get(k);a[0]+=x;a[1]++
 }
 let a=[...w.values()],n=a.length
 if(n<5)return [n,'','']
 let z=[]
 for(let i=0;i<3000;i++){
  let r=0,b=0
  for(let j=0;j<n;j++){
    let [v,count]=a[Math.floor(rand()*n)];r+=v;b+=count
  }
  z.push(r/b)
 }
 z.sort((x,y)=>x-y)
 return [n,fmt(z[74]),fmt(z[2924])]
}
let comparisons=[['set','lhs','rhs','n','delta_bp','weeks','lower','upper']]
const sets={M15:study,early:study.filter(e=>e.block==='older'),late:study.filter(e=>e.block==='recent'),extra:control}
for(let [set,x]of Object.entries(sets))if(x.length){
 for(let [a,b] of [...rules.map(k=>[k,'skip']),['close2','close3'],['big15','close3'],['big15','close2'],['big15','big15third'],['close2','delay'],['body3sum','close3'],['close2sum','close2']]){
   let z=x.map(e=>[e.t,pay(e,a)-pay(e,b)])
   comparisons.push([set,a,b,z.length,fmt(mean(z.map(v=>v[1]))),...interval(z)])
 }
}
save('week_intervals',comparisons)
// Match two strong bars against non-strong pairs on the same side, scale and block.
// Control orders must be live at the same 2nd close. Matching never uses the subsequent outcome.
const pairs=[['tf','cohort','strong_pool','other_pool','matches','strong_dist','other_dist','strong_risk','other_risk','strong_vol_bp','other_vol_bp','strong_mean_bp','other_mean_bp','delta','weeks','lo','hi']]
const support=[['tf','cohort','unmatched_strong','pct_unmatched','median_days_between','max_days_between','weeks_either_role','cross_week_pairs','min_leave_week_delta','max_leave_week_delta','zero_median','cold','zero_atr_after_warmup']]
function matched(xs,tf,name){
 const eligible=xs.filter(e=>e.tf===tf&&e.warm&&e.vol>0&&e.dist>0&&e.risk>0&&e.orders.close2.why==='filled')
 const treated=eligible.filter(e=>e.s.big15===1),control=eligible.filter(e=>e.s.big15!==1),candidates=[]
 for(let a of treated)for(let b of control){
   if(a.direction!==b.direction||a.block!==b.block||a.coin!==b.coin||Math.abs(a.j-b.j)<=12)continue
   let x=Math.abs(a.dist-b.dist),y=Math.abs(a.risk-b.risk),z=Math.abs(Math.log(a.vol/b.vol))
   if(x>.5||y>1||z>Math.log(1.5))continue
   candidates.push({a,b,s:(x/.5)**2+y**2+(z/Math.log(1.5))**2})
 }
 const used=new Set(),left=[],right=[]
 for(let {a,b}of candidates.sort((u,v)=>u.s-v.s||u.a.t-v.a.t||u.b.t-v.b.t)){
   if(used.has(a)||used.has(b))continue
   used.add(a);used.add(b);left.push(a);right.push(b)
 }
 // A leave-out drops a pair if EITHER timestamp falls in the week. This is not a confidence interval.
 const weeks=[...new Set([...left,...right].map(e=>week(e.t)))]
 const affected=weeks.map(w=>mean(left.map((a,i)=>[a,right[i]]).filter(([a,b])=>week(a.t)!==w&&week(b.t)!==w).map(([a,b])=>pay(a,'close2')-pay(b,'close2'))))
 const gaps=left.map((a,i)=>Math.abs(a.t-right[i].t)/86400).sort((a,b)=>a-b), n=gaps.length
 const inTf=xs.filter(e=>e.tf===tf)
 support.push([tf,name,treated.length-n,fmt(100*(1-n/treated.length)),fmt((gaps[Math.floor(n/2)]+gaps[Math.floor((n-1)/2)])/2),fmt(gaps.at(-1)),weeks.length,left.filter((a,i)=>week(a.t)!==week(right[i].t)).length,fmt(Math.min(...affected)),fmt(Math.max(...affected)),inTf.filter(e=>e.noScale).length,inTf.filter(e=>!e.warm).length,inTf.filter(e=>e.warm&&e.vol===null).length])
 const summary=fn=>[left,right].map(g=>fmt(mean(g.map(fn))))
 const diff=left.map((e,i)=>[e.t,pay(e,'close2')-pay(right[i],'close2')])
 pairs.push([tf,name,treated.length,control.length,left.length,...summary(e=>e.dist),...summary(e=>e.risk),...summary(e=>1e4*e.vol),...summary(e=>pay(e,'close2')),fmt(mean(diff.map(x=>x[1]))),...interval(diff)])
}
for(let tf of ['15m','1h','3m','1m'])matched(primary,tf,'main')
if(control.length)matched(control,'15m','extra')
save('matched',pairs);save('support',support)
let phase=[['tf','range_to_target','live2','target_3','cancel_3','both_3','close3_live','ret_live','target_after_hold','target_after_return','pay2','pay3','delay_only']]
for(let tf of ['15m','1h','1m','3m'])for(let zone of ['all','near','far']){
 let a=primary.filter(e=>e.tf===tf&&e.delta2&&(zone==='all'||(zone==='near'?e.dist!==null&&e.dist<=1:e.dist>1)))
 const counted=f=>a.filter(f).length
 let alive=e=>e.when>2,hold=e=>alive(e)&&!e.reclosed,ret=e=>alive(e)&&e.reclosed
 phase.push([tf,zone,a.length,...['target','cancel','both'].map(t=>counted(e=>e.when===2&&e.terminal===t)),counted(hold),counted(ret),counted(e=>hold(e)&&e.terminal==='target'),counted(e=>ret(e)&&e.terminal==='target'),...['close2','close3','delay'].map(k=>fmt(mean(a.map(e=>pay(e,k)))))])
}
save('phase',phase)
