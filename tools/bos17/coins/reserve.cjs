'use strict'
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const [, ,base,mode,out,source]=process.argv
if(!['train','verify'].includes(mode)||!out)throw Error('node reserve.cjs /path/to/data train|verify /new/output [original_check.cjs]')
if(source)process.env.BOS17_SOURCE=path.resolve(source)
const {annotate,score,rank,inspect,cells,day,coins,make3,csv}=require('./coins.cjs')
const hash=x=>require('node:crypto').createHash('sha256').update(x).digest('hex')
assert.equal(hash(fs.readFileSync(path.join(__dirname,'FALLBACK.md'),'utf8').replaceAll('\r\n','\n')),'a39c92f372931542e4e9a82734ca10dff22aeb598c5f886bb1fdce9298331444')
const intervals={'1m':60,'15m':900,'1h':3600}
const stop=Date.parse('2026-12-31T00:00:00Z')/1000
const split=stop-4000*900
const save=(name,v)=>fs.writeFileSync(path.join(out,name+'.csv'),csv(v),{flag:'wx'})
const inputs=[['file','block','first_s','last_s','n','sha256_json_tohlcv']]
function read(coin,tf,block) {
 const key=(block==='earlier'?'older':'')+coin+tf
 const a=block==='control'?4000:0,z=block==='train'?4000:8000
 const data=JSON.parse(fs.readFileSync(path.join(base,key+'.json'),'utf8'))
 const b=Object.fromEntries([...('tohlcv')].map(k=>[k,data[k].slice(a,z)]))
 for(const v of Object.values(b))assert(v.length===z-a&&v.every(Number.isFinite),key)
 for(let i=0;i<z-a;i++){
   const back=(block==='earlier'?16000:8000)-a-i
   assert.equal(b.t[i],stop-back*intervals[tf],key)
   assert(b.v[i]>=0&&b.l[i]>0&&b.l[i]<=Math.min(b.o[i],b.c[i])&&b.h[i]>=Math.max(b.o[i],b.c[i]),key)
 }
 inputs.push([key,block,b.t[0],b.t.at(-1),b.t.length,hash(JSON.stringify(b))])
 return b
}
const controls=[['tf','block','coin','all','removed_split_day','eligible','labels_present','two_before_terminal','target_on_third','cancel_on_third','both_on_third','ambiguous_to_horizon','strong_before_terminal','late_before_terminal','late_without_internal_gap','pause_before_terminal']]
function classify(b,events,coin,tf,block) {
 const selected=events.filter(e=>!['train','control'].includes(block)||day(e.t)!==day(split)).map(e=>annotate(b,e))
 const live2=selected.filter(e=>e.hits.two===1&&e.when>1)
 const c3=live2.filter(e=>e.when===2)
 const late=selected.filter(e=>e.hits.late<e.when)
 const is=(e,k)=>e.labels.some(f=>f.startsWith(k+'_'))
 controls.push([tf,block,coin,events.length,events.length-selected.length,selected.length,selected.filter(e=>e.labels.length>0).length,live2.length,
   ...['target','cancel','both'].map(k=>c3.filter(e=>e.terminal===k).length),
   selected.filter(e=>e.terminal==='both').length,selected.filter(e=>is(e,'strong')).length,late.length,late.filter(e=>!is(e,'pause')).length,selected.filter(e=>is(e,'pause')).length])
 return selected
}
function splitBlock(block){
 return coins.flatMap(coin=>{
   const b=read(coin,'15m',block)
   return classify(b,inspect(b,coin,'15m',block).events,coin,'15m',block)
 })
}
const train=splitBlock('train')
const pairs=coins.flatMap((c,i)=>coins.slice(i+1).map(d=>[c,d]))
const order=pairs.map(t=>score(train,t)).sort(rank)
const chosen=order[0].name.split('+')
const locked=[['pair','cells','cells3','capped_days','weaker_cap',...cells],...order.map(({name,grade,counts})=>[name,...grade,...counts])]
if(mode==='train'){
 fs.mkdirSync(out)
 save('choice',locked)
 save('training',inputs)
 console.log('Locked (M15)',chosen,hash(csv(locked)))
 process.exit(0)
}
for(let [k,v] of [['training',inputs],['choice',locked]])assert.equal(fs.readFileSync(path.join(out,k+'.csv'),'utf8').replaceAll('\r\n','\n'),csv(v))
const control=splitBlock('control')
const baskets=[...coins.map(c=>[c]),chosen,['BTC','LINK'],coins.filter(c=>!chosen.includes(c)),coins]
const coverage=[['tf','block','basket','cells','cells3','capped_days',...cells]]
const cases=[['block','role','coin','cell','C1_open_utc','signal_closed_utc']]
function report(pool,tf,block,sets){
 for(let group of sets){
  const {name,grade,counts}=score(pool,group)
  coverage.push([tf,block,name,...grade.slice(0,3),...counts])
 }
 if(!['train','control'].includes(block))return
 for (const role of ['selected','other']){
 const focus=pool.filter(e=>chosen.includes(e.coin)===(role==='selected')).sort((a,b)=>a.t-b.t)
 for(const cell of cells){
   const days=new Set()
   for(const e of focus){
     if(!e.labels.includes(cell)||days.has(e.day))continue
     days.add(e.day)
     const rule=cell.split('_')[0],lag=e.hits[({bodyReturn:'body',pause:'body'})[rule]||rule]
     assert(lag>=1&&lag<e.when)
     cases.push([block,role,e.coin,cell,new Date(e.t*1000).toISOString(),new Date((e.t+900*(1+lag))*1000).toISOString()])
     if(days.size===3)break
   }
 }
}
}
report(train,'15m','train',baskets)
report(control,'15m','control',baskets)
function gapInfo(b,e){
 const {p,j,B,sign,hits,when}=e
 const bodies=[]
 for(let i=p;i<=j+5;i++){
  const a=sign*b.o[i],z=sign*b.c[i]
  if(a!==z && (a<B || z<B))bodies.push(i)
 }
 const [x,y,z]=bodies
 let label=null
 if(hits.body!=null){
   assert.equal(z,j+hits.body)
   assert.equal(z===p+2,'now' in hits)
   const gap12=y>x+1,gap23=z>y+1
   if(gap12||gap23)label=gap12?(gap23?'both_gaps':'gap12'):'gap23'
   else label=x===p?'at_pierce':'leading_wait'
   if(hits.body<when)assert.equal(gap12||gap23,annotate(b,e).labels.some(v=>v.startsWith('pause_')))
 }else assert(z===undefined||z<=j)
 return {...e,label,firstTwo:x===j&&y===j+1&&hits.two===1}
}
const median=xs=>{let a=xs.slice().sort((a,b)=>a-b),j=a.length>>1;return a.length%2?a[j]:(a[j]+a[j-1])/2}
const rounded=x=>Number(x.toFixed(5))
function flow(b,counts){
 const {t,o,c,h,l,v}=b,n=t.length
 let flat=0,equalHi=0,equalLo=0,zero=0,noRange=0
 let strict=0,plateau=0
 for(let i=0;i<n;i++){
   flat+=+(o[i]===c[i])
   zero+=+(v[i]===0)
   noRange+=+(h[i]===l[i])
   if(i>0){equalHi+=+(h[i]===h[i-1]);equalLo+=+(l[i]===l[i-1])}
   if(i===0||i===n-1)continue
   for(const side of [1,-1]){
     const levels=side===1?h:l
     const a=side*(levels[i]-levels[i-1]),z=side*(levels[i]-levels[i+1])
     if(a>0&&z>0)strict++
     else if(a>=0&&z>=0&&(a>0||z>0))plateau++
   }
 }
 const px=[...new Set([...o,...c,...h,...l])].sort((a,b)=>a-b)
 let step=Infinity
 for(let j=1;j<px.length;j++)step=Math.min(step,px[j]-px[j-1])
 const medRange=median(h.map((high,i)=>(high-l[i])*10000/c[i]))
 const {active,noPierce,noClose,ended,edge,eligible}=counts
 assert.equal(noPierce+noClose+ended+edge+eligible,active)
 return [n,rounded(step*10000/median(c)),rounded(medRange),flat,zero,noRange,equalHi,equalLo,strict,plateau,
   active,noPierce,noClose,ended,edge,eligible,rounded(eligible*1000/n)]
}
const all=[],minute=[['block','coin','bars','min_observed_step_bps','median_range_bps','flat_body','zero_volume','flat_range','equal_high','equal_low','strict_swings','plateau_edges','active','no_pierce','no_close','ended','edge','eligible','eligible_per_1000']]

const supplement=['BTC','LINK','XRP']
for(let tf of ['1m','3m','15m','1h','earlier']){
 const frame=tf==='earlier'?'15m':tf,block=tf==='earlier'?'earlier':'recent'
 const assets=block==='earlier'?supplement:coins
 let pool=[]
 for(let coin of assets){
   let b=read(coin,tf==='3m'?'1m':frame,block)
   if(tf==='3m')b=make3(b)
   const {events,counts}=inspect(b,coin,frame,block)
   if(frame==='1m')minute.push([block,coin,...flow(b,counts)])
   all.push(...events.map(e=>gapInfo(b,e)))
   pool.push(...classify(b,events,coin,frame,block))
 }
 report(pool,frame,block,block==='earlier'?[...assets.map(c=>[c]),assets]:baskets)
}
const slices={all}
for(let slice of ['earlier','recent',...coins,'1m','3m','15m','1h'])slices[slice]=all.filter(e=>e.block===slice||e.coin===slice||e.tf===slice)
const ledger=[['slice','episodes','category','raw','live','target','cancel','both_terminal','open']]
for(let [slice,pool] of Object.entries(slices)){
 const groups={
  all_body:e=>!!e.label,
  old_late:e=>'late' in e.hits,
  at_pierce:e=>e.label==='at_pierce',
  leading_wait:e=>e.label==='leading_wait',
  gap12:e=>e.label==='gap12',
  gap23:e=>e.label==='gap23',
  both_gaps:e=>e.label==='both_gaps',
  internal:e=>['gap12','gap23','both_gaps'].includes(e.label),
  after_two_closes_gap:e=>e.firstTwo&&e.label==='gap23',
  return_counted:e=>e.firstTwo&&e.hits.body===2&&e.hits.back===2,
  retry_after_counted:e=>e.firstTwo&&e.hits.body===2&&e.hits.back===2&&'retry' in e.hits,
  retry:e=>'retry' in e.hits
 }
 const rows={}
 for(const [k,pred] of Object.entries(groups)){
   const raw=pool.filter(pred)
   const live=raw.filter(e=>e.when>(k.startsWith('retry')?e.hits.retry:e.hits.body))
   rows[k]=[raw.length,live.length,...['target','cancel','both','open'].map(t=>live.filter(e=>e.terminal===t).length)]
   ledger.push([slice,pool.length,k,...rows[k]])
 }
 for(let i=0;i<6;i++){
   assert.equal(rows.all_body[i],rows.at_pierce[i]+rows.old_late[i])
   assert.equal(rows.old_late[i],rows.leading_wait[i]+rows.internal[i])
   assert.equal(rows.internal[i],rows.gap12[i]+rows.gap23[i]+rows.both_gaps[i])
 }
}

for(const [name,rows] of Object.entries({coverage,controls,windows:inputs,cases,gaps:ledger,minutes:minute}))save(name,rows)
console.log('Verified first 4000 and second 4000 before the full descriptive pass',all.length)
