function pilot(bars,coin,tf,r=2,window=6,factor=1.5) {
const {o,h,l,c,t}=bars,n=t.length, step={'1m':60,'3m':180,'15m':900,'1h':3600}[tf]
for(let i=0;i<n;i++) if(![o[i],h[i],l[i],c[i],t[i]].every(Number.isFinite)||h[i]<Math.max(o[i],c[i])||l[i]>Math.min(o[i],c[i])||l[i]<=0||(i>0&&t[i]-t[i-1]!==step))throw Error(coin+tf+i);
let highs=[],lows=[],seen=new Set(),events=[]
for(let i=2*r+1;i<n-12;i++){
 const j=i-r-1
 if(h.slice(j-r,i).every((x,k)=>k===r||h[j]>x))highs.push(j)
 if(l.slice(j-r,i).every((x,k)=>k===r||l[j]<x))lows.push(j)
 if(i<25||highs.length<2||lows.length<2)continue
 let a=highs.at(-1),b=lows.at(-1)
 let trend=Math.sign(h[a]-h[highs.at(-2)])
 if(!trend||trend!==Math.sign(l[b]-l[lows.at(-2)]))continue
 // Both the high and low must still be unbroken as of i-1.
 if(c.slice(a+1,i).some(x=>x>h[a])||c.slice(b+1,i).some(x=>x<l[b]))continue
 let d=c[i]>h[a]?1:c[i]<l[b]?-1:0
 if(!d)continue
 let id=d+':'+(d>0?a:b)
 if(seen.has(id))continue
 seen.add(id)
 let level=d>0?h[a]:l[b],side=x=>d*(x-level)>0,close=k=>side(c[i+k]),body=k=>o[i+k]!==c[i+k]&&(close(k)||side(o[i+k]))
 let sizes=o.slice(i-20,i).map((v,k)=>Math.abs(v-c[i-20+k])).sort((a,b)=>a-b)
 let median=(sizes[9]+sizes[10])/2
 let big=k=>d*(c[i+k]-o[i+k])>0&&d*(c[i+k]-o[i+k])>=factor*median
 let hits={},count=0
 if(close(1)){hits.two=1;if(big(0)&&big(1))hits.strong=1;if(close(2))hits.three=2;else hits.back=2}
 for(let k=0;k<window;k++){
   if(!body(k))continue
   count++
   if(count===3){hits.body= k;if(k===2)hits.now=2;else hits.late=k;break}
 }
 if('strong'in hits)hits[close(2)?'strong3':'strongBack']=2
 if('two'in hits&&!(big(0)&&big(1)))hits.rest=1
 if('back'in hits){
   for(let k=3;k<window;k++)if(close(k)){hits.retry=k;break}
 }
 if('two'in hits&&body(2)&&!close(2))hits.bodyBack=2
 if(body(0)&&body(1))hits.twoBodies=1
 if(body(0)&&body(1)&&!body(2)&&'late'in hits)hits.pause=hits.late
 let y=close(12)
 const progress=Object.fromEntries(Object.entries(hits).map(([k,v])=>[k,d*(c[i+v+6]-c[i+v])>0]))
 const vol=bars.v
 const volume=vol&&vol.slice(i-20,i).reduce((a,b)=>a+b,0)/20
 if(volume&&'strong'in hits) {
   const key=vol[i]+vol[i+1]>=3*volume?'loud':'quiet'
   hits[key]=1;progress[key]=progress.strong
 }
 events.push({coin,tf,t:t[i],part:i+12<n*.7?'early':i>=n*.7?'late':'edge',type:d===trend?'CONF':'BOS',d,level,hits,y,progress,forward:Object.fromEntries(Object.entries(hits).map(([k,v])=>[k,d*(c[i+12]-c[i+v])>0])),after:Object.fromEntries(Object.entries(hits).map(([k,v])=>[k,close(v+6)]))})
}
return events
}
function three(x){
let b={o:[],h:[],l:[],c:[],t:[],v:[]}
for(let i=0;i+2<x.t.length;i++)if(x.t[i]%180===0){
 b.v.push(x.v[i]+x.v[i+1]+x.v[i+2]);b.o.push(x.o[i]);b.c.push(x.c[i+2]);b.t.push(x.t[i]);b.h.push(Math.max(...x.h.slice(i,i+3)));b.l.push(Math.min(...x.l.slice(i,i+3)))
}
return b
}
function stats(xs){return ['two','rest','strong','strong3','strongBack','three','body','now','late','back','bodyBack','retry','twoBodies','pause','loud','quiet'].map(k=>{let z=xs.filter(e=>k in e.hits);return [k,z.length,z.filter(e=>e.y).length,z.filter(e=>e.forward[k]).length,z.filter(e=>e.progress[k]).length]})}

const coins=['BTC','ETH','SOL','XRP','LINK']
const tfs=['1m','3m','15m','1h']
function run(get,r=2,w=6,f=1.5) {
 let input=[], all=[]
 for(let coin of coins)for(let tf of tfs){
   let prev=null
   for(let block of ['older','recent']){
     let key=(block==='older'?'older':'')+coin+(tf==='3m'?'1m':tf), raw=get(key)
     if(!raw||raw.t.length!==8000||raw.v.length!==8000||raw.v.some(v=>!Number.isFinite(v)||v<0)) throw Error('Raw '+key)
     let b=tf==='3m'?three(raw):raw
     if(tf!=='3m'&&prev!==null&&prev+({'1m':60,'15m':900,'1h':3600})[tf]!==b.t[0]) throw Error('gap '+key)
     prev=b.t.at(-1)
     let a=pilot(b,coin,tf,r,w,f)
     input.push([key,tf,b.t.length,b.t[0],prev,a.length])
     for(let e of a){
       if('two' in e.hits!==('three' in e.hits||'back' in e.hits))throw Error('count')
       if('strong'in e.hits&&!(('two'in e.hits)&&('strong3'in e.hits||'strongBack'in e.hits)))throw Error('strength')
       if(Object.values(e.hits).some(k=>k<1||k>5))throw Error('one or timeout')
       e.block=block;all.push(e)
     }
   }
 }
 return {input,all}
}
function table(all) {
 let lines=[['event','slice','candidates','rule','signals','beyond_level_t12','further_t12','further_6_after_signal']]
 for(let kind of ['BOS','CONF']){
   let a=all.filter(e=>e.type===kind), end=new Map()
   let filtered=a.filter(e=>{let id=e.coin+e.tf; if(e.t<=end.get(id))return false;end.set(id,e.t+12*({'1m':60,'3m':180,'15m':900,'1h':3600})[e.tf]);return true})
   let slices={all:a,older:a.filter(e=>e.block==='older'),recent:a.filter(e=>e.block==='recent'),up:a.filter(e=>e.d===1),down:a.filter(e=>e.d===-1),nonoverlap:filtered}
   for(let tf of tfs)slices[tf]=a.filter(e=>e.tf===tf)
   for(let coin of coins)slices[coin]=a.filter(e=>e.coin===coin)
   for(let [name,events] of Object.entries(slices))for(let row of stats(events))lines.push([kind,name,events.length,...row])
 }
 return lines
}
function scan(get){
 let {input,all}=run(get),data=table(all)
 let sensitivity=[['r','window','factor',...data[0]]]
 for(let [r,w,f] of [[1,6,1.5],[2,6,1.5],[3,6,1.5],[5,6,1.5],[2,4,1.5],[2,5,1.5],[2,6,1],[2,6,2]]){
   let zz=table(run(get,r,w,f).all)
   for(let row of zz)if(row[1]==='all')sensitivity.push([r,w,f,...row])
 }
 const csv=rows=>rows.map(row=>row.join(',')).join('\n')+'\n'
 return {'windows.csv':csv([['key','tf','bars','first_utc_s','last_utc_s','candidates'],...input]),'scores.csv':csv(data),'sensitivity.csv':csv(sensitivity)}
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
    let big=k=>open[k]>close[k]&&open[k]-close[k]>=cut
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
    events.push({warm:j>=20,distance,coin,tf,block,t:t[j],direction:-sign,terminal,when,hits,held:close[j+12]<B})
  }
 }
 return {counts,events}
}
function protect(get) {
 let all=[],ledger=[['coin','tf','block','active','edge','noPierce','noClose','ended','eligible']]
 for(let coin of coins)for(let tf of tfs)for(let block of ['older','recent']){
   let raw=get((block==='older'?'older':'')+coin+(tf==='3m'?'1m':tf))
   let {counts,events}=protectedTest(tf==='3m'?three(raw):raw,coin,tf,block)
   if(Object.values(counts).slice(1).reduce((a,b)=>a+b)!==counts.active)throw Error('ledger')
   ledger.push([coin,tf,block,...Object.values(counts)])
   all.push(...events)
 }
 let slices={all,older:all.filter(x=>x.block==='older'),recent:all.filter(x=>x.block==='recent')}
 for(let k of [...coins,...tfs])slices[k]=all.filter(e=>e.coin===k||e.tf===k)
 slices.short=all.filter(e=>!e.warm)
 slices.near=all.filter(e=>e.distance>0&&e.distance<=1)
 slices.far=all.filter(e=>e.distance>1)
 let pairs=[['slice','rule_on_second','live_at_second','target_on_third','cancel_on_third','both_on_third','third_close_live','returned_or_equal_live','target_after_return','target_after_hold']]
 for(let [slice,xs] of Object.entries(slices)) for(let key of ['two','strong']){
    let a=xs.filter(e=>e.hits[key]===1&&e.when>1), b=a.filter(e=>e.when===2)
    let holds=a.filter(e=>e.when>2&&'three'in e.hits),ret=a.filter(e=>e.when>2&&'back'in e.hits)
    if(a.length!==b.length+holds.length+ret.length)throw Error('pair')
    let goals=arr=>arr.filter(e=>e.terminal==='target').length
    pairs.push([slice,key,a.length,goals(b),b.filter(e=>e.terminal==='cancel').length,b.filter(e=>e.terminal==='both').length,holds.length,ret.length,goals(ret),goals(holds)])
 }
 let rows=[['slice','eligible','rule','raw','already_target','already_cancel','already_both','live','target','cancel','both','open','held_live_t12','target_without_live_signal']]
 for(let [name,es]of Object.entries(slices))for(let key of ['two','strong','strong3','three','body','twoBodies','now','late','back','retry']) {
  let raw=es.filter(e=>key in e.hits),live=raw.filter(e=>e.when>e.hits[key]),ended=raw.filter(e=>e.when<=e.hits[key])
  let cnt=(a,k)=>a.filter(e=>e.terminal===k).length
  const ends=['target','cancel','both']
  rows.push([name,es.length,key,raw.length,...ends.map(k=>cnt(ended,k)),live.length,...[...ends,'open'].map(k=>cnt(live,k)),live.filter(e=>e.held).length,cnt(es,'target')-cnt(live,'target')])
 }
 const csv=rs=>rs.map(row=>row.join(',')).join('\n')+'\n'
 return {'paired.csv':csv(pairs),'protected.csv':csv(rows),'balance.csv':csv(ledger)}
}

function validate(get) {
 let tested=0, mirrored=0
 const cut=(b,n)=>Object.fromEntries(Object.entries(b).map(([k,v])=>[k,v.slice(0,n)]))
 for(let coin of coins)for(let tf of tfs)for(let block of ['older','recent']){
  let b=get((block==='older'?'older':'')+coin+(tf==='3m'?'1m':tf))
  if(tf==='3m')b=three(b)
  const run=z=>protectedTest(z,coin,tf,block).events
  const order=(a,b)=>a.t-b.t||a.direction-b.direction
  const a=run(b).sort(order)
  const mirror=run({...b,o:b.o.map(x=>-x),h:b.l.map(x=>-x),l:b.h.map(x=>-x),c:b.c.map(x=>-x)}).map(e=>({...e,direction:-e.direction})).sort(order)
  if(JSON.stringify(a)!==JSON.stringify(mirror))throw Error('symmetry')
  mirrored+=a.length
  for(const split of [0.2,0.4,0.6,0.8]){
    const n=Math.floor(b.t.length*split)
    const before=run(cut(b,n)).sort(order)
    const expected=a.filter(e=>e.t<=b.t[n-13])
    if(JSON.stringify(before)!==JSON.stringify(expected))throw Error('prefix '+coin+tf)
    tested++
  }
 }
 return {tested,mirrored}
}

function check(get) {
 const {all}=run(get)
 let z=0
 for(let coin of coins) for(let block of ['older','recent']) for(let tf of tfs) {
   const key=(block==='older'?'older':'')+coin+(tf==='3m'?'1m':tf)
   let raw=get(key), b=tf==='3m'?three(raw):raw
   const {t,o,c,h,l}=b,rows=all.filter(x=>x.coin===coin&&x.tf===tf&&x.block===block)
   const piv=(xs,dir)=>xs.map((v,i)=>[i,v]).filter(([i,v])=>i>=2&&[1,2,-1,-2].every(k=>dir*(v-xs[i+k])>0)).reverse()
   const tops=piv(h,1),bottoms=piv(l,-1)
   let cursor=0
   for(let i=25;i+12<c.length;i++){
     const latest=xs=>xs.slice(xs.findIndex(([k])=>k+2<i),xs.findIndex(([k])=>k+2<i)+2)
     const [h1,h0]=latest(tops),[l1,l0]=latest(bottoms)
     if(!h0||!l0)continue
     const d=h1[1]>h0[1]&&l1[1]>l0[1]?1:h1[1]<h0[1]&&l1[1]<l0[1]?-1:0
     if(!d||c[i]<=h1[1]&&c[i]>=l1[1])continue
     if(Math.max(...c.slice(h1[0],i))>h1[1]||Math.min(...c.slice(l1[0],i))<l1[1])continue
     const e=rows[cursor++], dir=c[i]>h1[1]?1:-1,u=dir>0?h1[1]:l1[1]
     if(!e||e.t!==t[i]||e.d!==dir||e.level!==u||e.type!==(d===dir?'CONF':'BOS'))throw Error('anchor '+key+i)
     const beyond=j=>dir>0?c[j]>u:c[j]<u
     const sizes=Array.from({length:20},(_,k)=>Math.abs(c[i-k-1]-o[i-k-1])).sort((x,y)=>y-x)
     const cut=(sizes[9]+sizes[10])*0.75
     const big=[i,i+1].every(j=>Math.abs(c[j]-o[j])>=cut&&Math.sign(c[j]-o[j])===dir)
     const cells=[i,i+1,i+2,i+3,i+4,i+5].filter(j=>o[j]!==c[j]&&(dir>0?Math.max(o[j],c[j])>u:Math.min(o[j],c[j])<u))
     const test={two:beyond(i+1)?1:null,strong:beyond(i+1)&&big?1:null,three:beyond(i+1)&&beyond(i+2)?2:null,body:cells.length>=3?cells[2]-i:null}
     for(let [k,a] of Object.entries(test)){
       if((e.hits[k]??null)!==a)throw Error('signal '+k)
       if(a!==null&&e.progress[k]!==((c[i+6+a]-c[i+a])*dir>0))throw Error('progress')
     }
     if(e.y!==beyond(i+12))throw Error('endpoint')
     z++
   }
   if(cursor!==rows.length)throw Error('count '+key)
 }
 return z
}
const fs=require('node:fs'),path=require('node:path')
const cache=new Map()
function get(key){
 if(!cache.has(key))cache.set(key,JSON.parse(fs.readFileSync(path.join(process.argv[2],key+'.json'),'utf8')))
 return cache.get(key)
}
const result={...scan(get),...protect(get)}
console.log(validate(get),check(get))
for(let [name,txt]of Object.entries(result)){
 const saved=fs.readFileSync(path.join(__dirname,name),'utf8').replaceAll('\r\n','\n')
 if(saved!==txt)throw Error('Changed data or result: '+name)
 console.log('OK',name)
}
