'use strict'
// Keep both answers for every selected part. No information is passed to a client.
const {prepare:questions}=require('./ask_read.js')
const check=(v,m)=>{if(!v)throw Error(m)}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const unique=xs=>[...new Set(xs)].sort((a,b)=>a-b)
const contains=([l,h],p)=>l<=p&&p<=h
const range=(l,h)=>Array.from({length:h-l+1},(_,i)=>l+i)
const fmt=a=>a.join(',')||'-'
const key=([l,h])=>l+'-'+h
// Greedy with a disjoint witness and independent shortest path by allowed jumps.
function minimum(rows,have=[]){
 const need=rows.map(r=>r.ids).filter(v=>!have.some(p=>contains(v,p)))
 need.sort((a,b)=>a[1]-b[1]||b[0]-a[0])
 const take=[],proof=[]
 for(const interval of need){
    if(take.length&&contains(interval,take.at(-1)))continue
    check(!proof.length||proof.at(-1)[1]<interval[0],'not disjoint')
    proof.push(interval)
    take.push(interval[1])
 }
 const cost=[0]
 for(let next=1;next<=379;next++){
    let left=0
    for(const [l,h]of need){
       if(h>=next)break
       left=Math.max(left,l)
    }
    cost[next]=1+Math.min(...cost.slice(left))
 }
 check(cost[379]===1+take.length&&need.every(v=>take.some(p=>contains(v,p))),'wrong minimum')
 return take
}
function restrict(g,pool){
 const left=g.rows.filter(r=>!g.owners.some(v=>contains(r.ids,v)))
 const ordered=unique(pool.filter(p=>!g.owners.includes(p)))
 const rows=left.map(r=>{
   const ps=ordered.flatMap((p,i)=>contains(r.ids,p)?[i+1]:[])
   check(ps.length&&same(range(ps[0],ps.at(-1)),ps),'pool')
   return {ids:[ps[0],ps.at(-1)]}
 })
 return minimum(rows).map(i=>ordered[i-1])
}
function prepare(read,chunk,digest){
 const q=questions(read,chunk,digest),windows=q.windows
 const text=read('lesson.srt').trimEnd().split('\n\n').map(t=>t.split('\n').slice(2).join(' '))
 const sentences=[]
 let start=1
 text.forEach((v,i)=>{
   if(/[.?!]$/u.test(v)||i===text.length-1){sentences.push([start,i+1]);start=i+2}
 })
 check(sentences.length===1414&&start===2325,'punctuation')
 const choices=([a,b])=>windows.flatMap(([l,h],j)=>l<=a&&h>=b?[j+1]:[])
 const unit=(id,r,mode)=>{
    const xs=choices(r)
    check(xs.length&&same(xs,range(xs[0],xs.at(-1))),'not an interval')
    return {id,r,mode,ids:[xs[0],xs.at(-1)]}
 }
 const scan=[]
 for(let k=1;k<=5;k++){
    const runs=sentences.slice(k-1).map(([,b],j)=>[sentences[j][0],b])
    const holes=runs.filter(r=>!choices(r).length)
    const windowsNeeded=holes.length?null:minimum(runs.map(r=>unit('L1',r,'run'))).length
    scan.push({k,count:runs.length,holes,windowsNeeded})
 }
 check(scan.slice(0,4).every(x=>!x.holes.length)&&same(scan[4].holes,[[486,490]]),'run limit')
 const items=q.keys.map(n=>q.at(n)),groups=[]
 for(const t of items){
    const {g}=t
    if(g.keys[0]!==t.n)continue
    const owners=unique(items.filter(x=>x.g.id===g.id).map(x=>x.owner))
    const spans=[]
    for(const n of g.ns){
       if(spans.length&&spans.at(-1)[1]+1===n)spans.at(-1)[1]=n
       else spans.push([n,n])
    }
    const rows=[]
    // When the entire group fits together use one witness, even with a distant cross-reference.
    if(t.complete.length){
       rows.push(unit(g.id,[g.ns[0],g.ns.at(-1)],'whole'))
    }else for(const seg of spans){
       if(choices(seg).length){rows.push(unit(g.id,seg,'segment'));continue}
       const s=sentences.filter(([l,h])=>l>=seg[0]&&h<=seg[1])
       check(s.length>4&&s[0][0]===seg[0]&&s.at(-1)[1]===seg[1],'cut sentence')
       for(let j=3;j<s.length;j++)rows.push(unit(g.id,[s[j-3][0],s[j][1]],'four'))
    }
    check(g.ns.every(n=>rows.some(r=>contains(r.r,n))),'coverage')
    const local=minimum(rows,owners)
    groups.push({id:g.id,keys:g.keys,marked:g.marked,rows,owners,local,ns:g.ns})
 }
 const view=who=>{
    const rows=who.flatMap(u=>u.rows)
    const owners=unique(who.flatMap(u=>u.owners))
    const extra=minimum(rows,owners)
    const bare=minimum(rows)
    const ns=unique(who.flatMap(u=>u.ns))
    const simple=ns.map(n=>unit('words',[n,n],'one'))
    const byCue=minimum(simple,owners)
    const extraRows=rows.filter(r=>![...owners,...byCue].some(p=>contains(r.ids,p)))
    const count=ids=>rows.filter(r=>!ids.some(p=>contains(r.ids,p))).length
    const present=[...owners,...extra]
    check(count(present)===0&&count(bare)===0,'gaps')
    for(const p of extra)check(count(present.filter(v=>v!==p))>0,'redundant')
    const maxExtra=Math.max(...who.map(u=>u.local.length))
    return {groups:who.length,owners:owners.length,units:rows.length,
      whole:rows.filter(r=>r.mode==='whole').length,segment:rows.filter(r=>r.mode==='segment').length,
      four:rows.filter(r=>r.mode==='four').length,
      noReuse:who.reduce((c,u)=>c+u.owners.length+u.local.length,0),withoutOwners:bare.length,
      allWordsOnly:byCue.length,unsatisfiedByWords:extraRows.length,affectedGroups:new Set(extraRows.map(r=>r.id)).size,
      opensWithinPool:who.reduce((a,g)=>a+g.owners.length+restrict(g,present).length,0),
      maxExtra,needed:extra.length,total:present.length,extra}
 }
 const marked=view(groups.filter(u=>u.marked)),all=view(groups)
 const out=['group\tkeys\towners\tmode\trequired\tpossible_parts\tlocal_extra\tlocal_witness\tshared_witness']
 const details=new Map()
 for(const g of groups){
   const proof=[],sharedExtra=restrict(g,[...items.map(x=>x.owner),...all.extra])
   for(const {r,mode,ids}of g.rows){
      const local=[...g.owners,...g.local].find(p=>contains(ids,p))
      const shared=[...g.owners,...sharedExtra].find(p=>contains(ids,p))
      for(const p of [local,shared])check(r.every(n=>contains(windows[p-1],n)),'wrong witness')
      proof.push({r,mode,ids,local,shared})
      out.push([g.id,fmt(g.keys),fmt(g.owners),mode,key(r),key(ids),fmt(g.local),local,shared].join('\t'))
   }
   for(const n of g.keys)details.set(n,{owners:g.owners,extra:g.local,sharedExtra,proof})
 }
 const at=n=>{
    check(details.has(n),'key')
    return {reading:q.at(n),route:JSON.parse(JSON.stringify(details.get(n)))}
 }
 const report=out.join('\n')+'\n'
 return {at,keys:q.keys.slice(),report,stats:{scan,marked,all,hash:digest(report)}}
}
function test(...args){
 const v=prepare(...args)
 let changed=0
 for(const n of v.keys){
   const x=v.at(n)
   const old=JSON.stringify(x)
   x.route.proof[0].ids[0]=0;x.route.proof.pop();x.route.sharedExtra.push(999);x.route.owners.pop();x.route.extra.push(379)
   x.reading.g.ns.pop()
   check(JSON.stringify(v.at(n))===old,'alias')
   changed++
 }
 return {changed,...v.stats}
}
module.exports={prepare,test}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2),file=p=>fs.readFileSync(p,'utf8')
 const args=[f=>file(f==='lesson.srt'?srt:path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),
     s=>crypto.createHash('sha256').update(s).digest('hex')]
 if(mode==='test')process.stdout.write(JSON.stringify(test(...args),null,2)+'\n')
 else{
    const q=prepare(...args)
    process.stdout.write(mode==='table'?q.report:JSON.stringify(mode?q.at(+mode):q.stats,null,2)+'\n')
 }
}
