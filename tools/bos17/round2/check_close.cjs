'use strict'
// Reject on the original decision bar. No retrospective replacement.
const {primary,rules,net,save,sum,fmt}=require('./report.cjs')
const {order,lock,three}=require('./sim.cjs')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
function verify(b,e,k,last){
 const lag=e.s[k]
 if(lag===undefined)return 'absent'
 if(!Number.isInteger(lag)||lag<1||lag>5)throw Error('signal bar')
 let count=0,ok=false
 for(let j=e.j;j<=e.j+lag;j++){
   ok=(b.c[j]-e.ref)*e.direction>0
   count+=Number(ok)
 }
 if(e.when<=lag)return 'expired'
 if(count<2)return 'one'
 if(last&&!ok)return 'returned'
 return 'pass'
}
const table=[['tf','mode','rule','n','signals','expired','one_close','returned','pass','gap','busy','filled','goal','stop','both','timeout','positive6','gross_fill','net6_fill','net6_event']]
const periods=[['period',...table[0]]]
const groups=new Map()
for(let e of primary){
 let key=[e.block,e.coin,e.tf].join('/')
 if(!groups.has(key))groups.set(key,[])
 groups.get(key).push(e)
}
for(let last of [false,true]){
 let all=[]
 for(let events of groups.values()){
  let {coin,tf,block}=events[0]
  let file=(block==='older'?'older':'')+coin+(tf==='3m'?'1m':tf)+'.json'
  let b=JSON.parse(fs.readFileSync(path.join(process.argv[2],file)))
  if(tf==='3m')b=three(b)
  let z=events.map(e=>{
   let orders={},reason={}
   for(let k of rules){
    reason[k]=verify(b,e,k,last)
    orders[k]=reason[k]==='pass'?order(b,e,e.s[k]):{why:'absent'}
   }
   return {...e,orders,reason}
  })
  all.push(...lock(z))
 }
 for(let tf of ['15m','1m','3m','1h']){
  for(let period of (tf==='15m'?['combined','older','recent']:['combined'])){
  let xs=all.filter(e=>e.tf===tf&&(period==='combined'||e.block===period))
  for(let k of rules){
   let n=token=>xs.filter(e=>e.reason[k]===token).length
   let q=xs.map(e=>e.orders[k]),v=q.filter(t=>t.why==='filled'),cnt=v.length
   const avg=c=>sum(v.map(x=>net(x,c)))/cnt
   if(['close2','close3','big15','big2','retry'].includes(k))assert.equal(n('one')+n('returned'),0)
   assert.equal(n('pass'),q.filter(t=>t.why!=='absent').length)
   const result=[tf,last?'two_and_last':'two',k,xs.length,xs.length-n('absent'),...['expired','one','returned','pass'].map(n),...['gap','busy'].map(w=>q.filter(t=>t.why===w).length),cnt,...['goal','stop','ambiguous','time'].map(w=>v.filter(t=>t.kind.startsWith(w)).length),v.filter(t=>net(t,6)>0).length,fmt(avg(0)),fmt(avg(6)),fmt(sum(v.map(x=>net(x,6)))/xs.length)]
   if(period==='combined')table.push(result)
   else periods.push([period,...result])
  }
  }
 }
}
save('check_close',table);save('check_periods',periods)
for(let d of [1,-1]){
 let e={s:{body2:1,body3:2},direction:d,ref:100,j:0,when:13}
 assert.equal(verify({c:[100+d,100-d]},e,'body2',false),'one')
 assert.equal(verify({c:[100+d,100+2*d,100-d]},e,'body3',false),'pass')
 assert.equal(verify({c:[100+d,100+2*d,100-d]},e,'body3',true),'returned')
}
