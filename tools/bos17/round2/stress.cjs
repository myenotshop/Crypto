'use strict'
// Sensitivity after inspecting the first runs. No tuning and no fitted forecast.
const {primary,control,study,rules,net,fmt,sum,save,describe}=require('./report.cjs')
const avg=v=>sum(v)/v.length
let state=4112026
const rand=()=>((state=Math.imul(1664525,state)+1013904223>>>0)/4294967296)
function week(t){return Math.floor((t/86400+3)/7)}
const groups=[['M15',study],['H1',primary.filter(e=>e.tf==='1h')]]
if(control.length)groups.push(['additional',control])
const shared=[...new Set(study.filter(e=>e.block==='older').map(e=>e.coin))].filter(c=>study.some(e=>e.coin===c&&e.block==='recent'))
if(shared.length)groups.push(['common',study.filter(e=>shared.includes(e.coin))])
let mult=[['scope','block_weeks','rule','events','weeks_or_blocks','occupied','entry_count','mean_bp_event','family_half_width','low','high','centered_max_tail','lowest_drop_block','highest_drop_block']]
function bound(group,es,width){
 const rows=new Map(), n=es.length
 for(let e of es){
  let t=Math.floor(week(e.t)/width)
  if(!rows.has(t))rows.set(t,{n:0,a:rules.map(()=>0),present:new Set()})
  let v=rows.get(t);v.n++
  rules.forEach((k,i)=>{v.a[i]+=net(e.orders[k],6);if(e.orders[k].why==='filled')v.present.add(i)})
 }
 let x=[...rows.values()],m=x.length;if(m<5)return
 let totals=rules.map((_,i)=>sum(x.map(v=>v.a[i]))),base=totals.map(b=>b/n)
 let maxima=[]
 for(let r=0;r<10000;r++){
   let b=rules.map(()=>0),nn=0
   for(let j=0;j<m;j++){
     let v=x[Math.floor(rand()*m)];nn+=v.n
     for(let i=0;i<b.length;i++)b[i]+=v.a[i]
   }
   maxima.push(Math.max(...b.map((s,i)=>Math.abs(s/nn-base[i]))))
 }
 maxima.sort((a,b)=>a-b)
 let q=maxima[9499]
 rules.forEach((k,i)=>{
   const d=x.map(v=>(totals[i]-v.a[i])/(n-v.n))
   let count=es.filter(e=>e.orders[k].why==='filled').length
   const tail=(1+maxima.filter(a=>a>=Math.abs(base[i])).length)/10001
   mult.push([group,width,k,n,m,x.filter(v=>v.present.has(i)).length,count,...[base[i],q,base[i]-q,base[i]+q,tail,Math.min(...d),Math.max(...d)].map(f=>count?fmt(f):'')])
 })
}
for(let [g,es]of groups)for(let w of [1,2])bound(g,es,w)
save('joint',mult)
let sensitivity=[['scope','block','side','rule','events','filled','mean_on_fill','mean_per_event','cost10','delay','delay_cost10','minus_best_fill','worst_fill','best_fill','positive_mean','negative_mean','break_even_side_bp','min_event_ex_coin','max_event_ex_coin']]
for(let [g,es]of groups){
 for(let period of ['both','older','recent']){
  for(let d of [0,-1,1]){
   const z=es.filter(e=>(!d||e.direction===d)&&(period==='both'||e.block===period));if(!z.length)continue
   const coins=[...new Set(z.map(e=>e.coin))]
   for(let k of rules){
     let xs=z.filter(e=>e.orders[k].why==='filled').map(e=>e.orders[k]),v=xs.map(x=>net(x,6))
     let leave=coins.map(c=>avg(z.filter(e=>e.coin!==c).map(e=>net(e.orders[k],6))))
     let calc=(cost,delay=false)=>avg(z.map(e=>net((delay?e.delayed:e.orders)[k],cost)))
     sensitivity.push([g,period,['down','all','up'][d+1],k,z.length,v.length,...[avg(v),calc(6),calc(10),calc(6,true),calc(10,true),(sum(v)-Math.max(...v))/z.length,Math.min(...v),Math.max(...v),avg(v.filter(a=>a>0)),avg(v.filter(a=>a<0)),sum(xs.map(x=>x.raw))/sum(xs.map(x=>1+x.price/x.entry)),Math.min(...leave),Math.max(...leave)].map(fmt)])
   }
  }
 }
}
save('stress',sensitivity)
console.log('shared',shared,'joint',mult.length-1,'stress',sensitivity.length-1)
