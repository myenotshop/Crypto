'use strict'
const {simulate,net,rules,three,validate,order,lock}=require('./sim.cjs')
const fs=require('node:fs'), path=require('node:path'),crypto=require('node:crypto')
const base=['BTC','ETH','SOL','XRP','LINK'], extra=['BNB','ADA','DOGE','LTC']
const dir=process.argv[2], out=process.argv[3], partial=process.argv.includes('--partial')
const all=[],manifest=[['source','n','startUTC','endUTC','sha256_raw_json']]
function utc(t){return new Date(1000*t).toISOString()}
function loadData(coin,tf,block){
 let key=(block==='older'?'older':'')+coin+tf+'.json',file=path.join(dir,key)
 if(partial&&!fs.existsSync(file))return
 let raw=fs.readFileSync(file),b=JSON.parse(raw)
 validate(b,tf)
 const step={'1m':60,'15m':900,'1h':3600}[tf]
 if(b.t.length!==8000||b.t.at(-1)!==Date.parse('2026-12-31T00:00Z')/1000-step*(block==='older'?8001:1))throw Error('range '+key)
 manifest.push([key,b.t.length,utc(b.t[0]),utc(b.t.at(-1)),crypto.createHash('sha256').update(raw).digest('hex')])
 return b
}
function processOne(b,coin,tf,block){
 let events=simulate(b,coin,tf,block)
 let delayed=lock(events.map(e=>({...e,orders:Object.fromEntries(rules.map(k=>[k,order(b,e,e.s[k],1)]))})))
 for(let i=0;i<events.length;i++)events[i].delayed=delayed[i].orders
 for(let e of events){
   let {j,ref,goal,stop,direction:d}=e
   const {o,h,l,c}=b
   let atr=0
   if(j>=15)for(let i=j-14;i<j;i++)atr+=(Math.max(h[i],c[i-1])-Math.min(l[i],c[i-1]))/14
   e.dist=atr?d*(goal-c[j+1])/atr:null
   e.risk=atr?d*(c[j+1]-stop)/atr:null
   e.vol=atr?atr/c[j-1]:null
   e.noScale=e.warm&&o.slice(j-20,j).filter((v,i)=>v===c[j-20+i]).length>=11
   e.day=Math.floor(e.t/86400)

   const ix=[]
   for(let i=e.p;i<=j+5;i++){
     if(o[i]!==c[i]&&Math.max(d*(o[i]-ref),d*(c[i]-ref))>0)ix.push(i)
   }
   e.trueGap=ix.length>=3&&ix[2]-ix[0]>2
   e.startDelay=ix.length>0&&ix[0]>e.p
   e.zero3=o[j+2]===c[j+2]
   e.at3=ref===o[j+2]
   e.gap3=d*(o[j+2]-ref)<=0
   e.reclosed=d*(c[j+2]-ref)<=0
   e.delta2=e.s.close2!==undefined&&e.when>1
   e.resample=block==='validation'?'extra':block
   e.month=utc(e.t).slice(0,7)
 }
 all.push(...events)
}
for(let coin of base.concat(extra)){
 for(let block of (base.includes(coin)?['older','recent']:['validation'])){
   for(let tf of (block==='validation'?['15m']:['1m','15m','1h'])){
    let b=loadData(coin,tf,block);if(!b)continue
    processOne(b,coin,tf,block)
    if(tf==='1m')processOne(three(b),coin,'3m',block)
   }
 }
}
const fmt=x=>Number.isFinite(x)?+x.toFixed(5):''
const sum=x=>x.reduce((a,b)=>a+b,0)
function describe(es,k){
 const n=es.length, entries=es.filter(e=>e.orders[k].why==='filled')
 const fills=entries.length,count=w=>es.filter(e=>e.orders[k].why.startsWith(w)).length
 const column=(cost,hi=false)=>entries.map(e=>net(e.orders[k],cost,hi))
 const y=column(6)
 const equity=new Map()
 for(let i=0;i<entries.length;i++){
    const e=entries[i],step={'1m':60,'3m':180,'15m':900,'1h':3600}[e.tf]
    let exit=e.t+(e.orders[k].endIndex-e.j+1)*step
    equity.set(exit,(equity.get(exit)||0)+y[i])
 }
 let dd=0,p=0,peak=0
 if(new Set(es.map(e=>e.coin)).size>1)dd=NaN
 else for(let key of [...equity.keys()].sort((a,b)=>a-b)){p+=equity.get(key);peak=Math.max(peak,p);dd=Math.max(dd,peak-p)}
 const sorted=[...y].sort((a,b)=>a-b), median=(sorted[Math.floor(fills/2)]+sorted[Math.floor((fills-1)/2)])/2
 const kind=m=>entries.filter(e=>e.orders[k].kind.startsWith(m)).length
 return [k,n,n-count('absent'),count('past'),count('gap'),count('busy'),fills,kind('goal'),kind('stop'),kind('ambiguous'),kind('time'),y.filter(v=>v>0).length,...[sum(column(0))/fills,sum(y)/fills,median,sum(y)/n,sum(column(3))/n,sum(column(10))/n,sum(column(12))/n,sum(column(6,true))/n,sum(es.map(e=>net(e.delayed[k],6)))/n,dd].map(fmt)]
}
const head=['signal','eligible','signals','tooLate','gap','overlap','filled','goal','stop','both','timeout','positive6','gross_per_fill','net6_per_fill','median6_per_fill','net6_per_event','net3_per_event','net10_per_event','net12_per_event','optimistic6_per_event','delay_one_net6','closed_drawdown_bp_units']
function save(name,rows){
 if(!rows.every(r=>r.length===rows[0].length))throw Error(name)
 fs.writeFileSync(path.join(out,name+'.csv'),rows.map(r=>r.join(',')).join('\n')+'\n')
}
fs.mkdirSync(out,{recursive:true})
save('sources',manifest)
let matrix=[['scope','interval',...head]],assets=[['coin','interval','period',...head]],stability=[['drop',...head]]
let primary=all.filter(e=>e.block!=='validation'),study=primary.filter(e=>e.tf==='15m'),control=all.filter(e=>e.block==='validation')
if(!partial&&primary.length!==2114)throw Error('sample changed')
for(let tf of ['1m','3m','15m','1h']){
 const rows=all.filter(e=>e.tf===tf)
 for(let scope of ['main','older','recent','validation']){
  const a=rows.filter(e=>scope==='main'?e.block!=='validation':e.block===scope)
  if(a.length)for(let k of rules)matrix.push([scope,tf,...describe(a,k)])
 }
 for(let coin of base.concat(extra))for(let period of ['combined','older','recent']){
   const a=rows.filter(e=>e.coin===coin&&(period==='combined'||e.block===period))
   if(a.length)for(let k of rules)assets.push([coin,tf,period,...describe(a,k)])
 }
}
for(let coin of base)for(let k of rules)stability.push([coin,...describe(study.filter(e=>e.coin!==coin),k)])
let gaps=[['tf','condition','n','target','cancel','both','timeout']]
for(let tf of ['all','1m','3m','15m','1h']){
 const es=primary.filter(e=>tf==='all'||e.tf===tf)
 let cases={old_late:e=>e.hits.late<e.when,real_pause:e=>e.hits.late<e.when&&e.trueGap,delayed_start_only:e=>e.hits.late<e.when&&!e.trueGap,
 pair:e=>e.delta2,pair_next_zero:e=>e.delta2&&e.zero3,pair_next_open_equal:e=>e.delta2&&e.at3,pair_open_wrong_or_equal:e=>e.delta2&&e.gap3,
 pair_next_body3:e=>e.delta2&&e.s.body3===2,pair_next_reverse_body:e=>e.delta2&&e.s.body3===2&&e.reclosed,
 different_three:e=>e.s.body3min2!==e.s.body3sum}
 for(let [name,test]of Object.entries(cases)){
   const xs=es.filter(test)
   gaps.push([tf,name,xs.length,...['target','cancel','both','open'].map(k=>xs.filter(e=>e.terminal===k).length)])
 }
}
save('gaps',gaps);save('results',matrix);save('by_coin',assets);save('exclude_one',stability)
console.log('episodes',primary.length,study.length,control.length,'inputs',manifest.length-1)
module.exports={all,study,primary,control,save,fmt,sum,describe,rules,net,base,extra}
