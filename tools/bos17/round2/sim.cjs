'use strict'
// Protected levels frozen from tools/bos17/check.cjs at e1e908c6. Only expose original indices and levels at emission.
function three(x){
let b={o:[],h:[],l:[],c:[],t:[],v:[]}
for(let i=0;i+2<x.t.length;i++)if(x.t[i]%180===0){
 b.v.push(x.v[i]+x.v[i+1]+x.v[i+2]);b.o.push(x.o[i]);b.c.push(x.c[i+2]);b.t.push(x.t[i]);b.h.push(Math.max(...x.h.slice(i,i+3)));b.l.push(Math.min(...x.l.slice(i,i+3)))
}
return b
}

function protectedTest(b,coin,tf,block){
 const {o,h,l,c,t}=b,n=t.length,events=[],counts={active:0,edge:0,noPierce:0,noClose:0,ended:0,eligible:0}
 // Mirror the up-break case to reuse a falling-break calculation.
 for(const sign of [1,-1]){
  const top=(sign===1?h:l).map(v=>sign*v), low=(sign===1?l:h).map(v=>sign*v), close=c.map(v=>sign*v), open=o.map(v=>sign*v)
  const below=i=>low[i]<low[i-1]&&low[i]<low[i+1]
  let last=-1,activated=new Map(),used=new Set()
  for(let i=1;i<n-1;i++){
   if(last>=1&&top[i]>top[i-1]&&top[i]>top[i+1]&&Math.min(...low.slice(last+1,i+1))>low[last]){
    let k=i+1
    while(k<n&&k<=i+48&&close[k]<=top[i])k++
    if(k<=i+48&&k+2<n&&k>=i+2&&close[k+1]>top[i]&&close[k+2]>top[i]){
      let B=Math.min(...low.slice(i+1,k)),m=low.indexOf(B,i+1)
      if(B>low[last]&&below(m)&&m+1<=k&&low.slice(m+1,k+3).every(v=>v>B))
       activated.set(k+2,{i,m,A:low[last],B,at:k+2})
    }
   }
   if(below(i))last=i
  }
  const ps=[...activated.values()].sort((a,b)=>a.at-b.at).filter(p=>{if(used.has(p.m))return false;used.add(p.m);return true})
  counts.active+=ps.length
  for(let idx=0;idx<ps.length;idx++){
    const {i,at,A,B}=ps[idx],end=Math.min(at+48,ps[idx+1]?.at??Infinity)
    let p=at+1
    while(p<n&&p<=end&&low[p]>=B)p++
    if(p>end){counts.noPierce++;continue}
    if(p>=n){counts.edge++;continue}
    const stop=Math.max(...top.slice(i,p))
    let j=p
    while(j<n&&j<p+6&&close[j]>=B)j++
    if(j===p+6){counts.noClose++;continue}
    if(j>=n||j+12>=n){counts.edge++;continue}
    if(Math.min(...low.slice(p,j+1))<=A||Math.max(...top.slice(p,j+1))>=stop){counts.ended++;continue}
    counts.eligible++
    let terminal='open',when=13
    for(let k=1;k<=12;k++){
      let good=low[j+k]<=A,bad=top[j+k]>=stop
      if(good||bad){terminal=good&&bad?'both':good?'target':'cancel';when=k;break}
    }
    let sizes=open.slice(j-20,j).map((x,k)=>Math.abs(x-close[j-20+k])).sort((x,y)=>x-y)
    let cut=j>=20?0.75*(sizes[9]+sizes[10]):Infinity
    let big=k=>cut>0&&open[k]>close[k]&&open[k]-close[k]>=cut
    let hits={}
    if(close[j+1]<B){
      hits.two=1
      if(big(j)&&big(j+1))hits.strong=1
      if(close[j+2]<B){hits.three=2;if('strong'in hits)hits.strong3=2}
      else {
        hits.back=2
        for(let k=3;k<=5;k++)if(close[j+k]<B){hits.retry=k;break}
      }
    }
    let count=0
    for(let k=p;k<=j+5;k++){
      if(open[k]===close[k]||Math.min(open[k],close[k])>=B)continue
      if(++count===2&&k>j)hits.twoBodies=k-j
      if(count===3){
        if(k>j){hits.body=k-j;hits[k===p+2?'now':'late']=k-j}
        break
      }
    }
    if(!(A<B&&B<stop&&at<p&&p<=j))throw Error('order')
    let atr=0
    if(j>=14)for(let k=j-14;k<j;k++)atr+=Math.max(top[k],close[k-1]??top[k])-Math.min(low[k],close[k-1]??low[k])
    const distance=atr>0?14*(close[j+1]-A)/atr:NaN
    events.push({j,p,ref:B*sign,goal:A*sign,stop:stop*sign,warm:j>=20,distance,coin,tf,block,t:t[j],direction:-sign,terminal,when,hits,held:close[j+12]<B})
  }
 }
 return {counts,events}
}

function signals(b,e){
 const {o,c}=b,{j,direction:d,ref:u}=e
 const side=x=>d*(x-u)>0
 const shut=k=>side(c[j+k])
 const size=k=>Math.abs(c[j+k]-o[j+k])
 const body=k=>size(k)>0&&(shut(k)||side(o[j+k]))
 const whole=k=>size(k)>0&&shut(k)&&side(o[j+k])
 let a=Array.from({length:6},(_,k)=>k),cl=a.filter(shut),bd=a.filter(body),wh=a.filter(whole)
 const sizes=j>=20?Array.from({length:20},(_,k)=>size(-1-k)).sort((x,y)=>x-y):null
 const med=sizes?(sizes[9]+sizes[10])/2:Infinity
 let h={}
 function set(name,k){if(k>=1&&k<=5)h[name]=k}
 for(let n of [2,3]){
   for(let [name,list]of [['close',cl],['body',bd],['whole',wh]]){
    set(name+n+'sum',list[n-1])
    if(list[n-1]===n-1)set(name+n,n-1)
   }
 }
 if(bd.length>=3&&bd.slice(0,3).filter(shut).length>=2)set('body3min2',bd[2])
 if(cl[1]<=2)set('majority',2)
 if(shut(1)){
   set('delay',2)
   for(let [name,m] of [['big1',1],['big15',1.5],['big2',2]]){
     if(med>0&&[0,1].every(k=>d*(c[j+k]-o[j+k])>0&&size(k)>=m*med)){
       set(name,1)
       if(shut(2))set(name+'third',2)
     }
   }
   if(!shut(2))set('retry',cl[2])
 }else set('close2gap',cl[1])
 if(bd.length>=3&&bd[2]-bd[0]>2)set('body3gap',bd[2])
 set('pilotBody',e.hits?.body)
 return h
}
const rules=['close2','close2sum','close2gap','close3','close3sum','body2','body2sum','body3','body3sum','body3gap','pilotBody','body3min2','whole2','whole2sum','whole3','whole3sum','big1','big15','big2','big1third','big15third','big2third','majority','delay','retry']
function order(b,e,lag,delay=0){
 if(lag===undefined)return {why:'absent'}
 if(!Number.isInteger(lag)||lag<1||lag>5||![0,1].includes(delay))throw Error('lag')
 lag+=delay
 if(e.when<=lag)return {why:'past_'+e.terminal}
 const {goal,stop,j,direction:d}=e, i=j+lag+1, horizon=j+12
 const atGoal=x=>d*(x-goal)>=0,atStop=x=>d*(x-stop)<=0
 const entry=b.o[i]
 if(atGoal(entry)||atStop(entry))return {why:'gap'}
 const result=(k,price,kind,best=price)=>({why:'filled',kind,entryIndex:i,endIndex:k,entry,price,best,raw:1e4*d*(price-entry)/entry,high:1e4*d*(best-entry)/entry})
 for(let k=i;k<=horizon;k++){
   if(atStop(b.o[k]))return result(k,b.o[k],'stopGap')
   if(atGoal(b.o[k]))return result(k,goal,'goalGap')
   let yes=atGoal(d>0?b.h[k]:b.l[k]),no=atStop(d>0?b.l[k]:b.h[k])
   if(yes&&no)return result(k,stop,'ambiguous',goal)
   if(no)return result(k,stop,'stop')
   if(yes)return result(k,goal,'goal')
 }
 return result(horizon,b.c[horizon],'time')
}
function net(x,cost,best=false){
 if(x.why!=='filled')return 0
 return (best?x.high:x.raw)-cost*(1+(best?x.best:x.price)/x.entry)
}
function validate(b,tf){
 const step={'1m':60,'3m':180,'15m':900,'1h':3600}[tf]
 if(!step||b.t.length<100||['o','h','l','c','v'].some(k=>b[k].length!==b.t.length))throw Error('shape')
 const {t,o,h,l,c,v}=b
 for(let i=0;i<t.length;i++)if(![t[i],o[i],h[i],l[i],c[i],v[i]].every(Number.isFinite)||v[i]<0||l[i]<=0||t[i]%step||(i&&t[i]-t[i-1]!==step)||l[i]>Math.min(o[i],c[i])||h[i]<Math.max(o[i],c[i]))throw Error('source '+tf+' '+i)
}
function simulate(b,coin,tf,block){
 validate(b,tf)
 const {events}=protectedTest(b,coin,tf,block)
 events.sort((x,y)=>x.j-y.j||x.direction-y.direction)
 for(let e of events){
  e.s=signals(b,e)
  if(e.s.close2!==e.hits.two||e.s.big15!==e.hits.strong||e.s.close3!==e.hits.three||e.s.retry!==e.hits.retry)throw Error('original signal mismatch')
  e.orders={}
  for(let k of rules)e.orders[k]=order(b,e,e.s[k])
 }
 return lock(events)
}
function lock(events){
 const locked={}
 for(let k of rules){
   const candidates=events.filter(e=>e.orders[k].why==='filled').sort((x,y)=>x.orders[k].entryIndex-y.orders[k].entryIndex||x.j-y.j||x.direction-y.direction)
   for(let e of candidates){
     const q=e.orders[k]
     if(q.entryIndex<=locked[k])e.orders[k]={why:'busy'}
     else locked[k]=q.endIndex
   }
 }
 return events
}
module.exports={lock,signals,order,net,rules,validate,three,simulate,protectedTest}
