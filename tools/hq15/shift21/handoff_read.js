'use strict'
// Only route the latest comments to existing evidence. Never modify a historical answer.
const {lock}=require('./paired_pass.js')
const pins={
  "agreement51.md": "90c6be88b6f1d8e2440b8d04fab28c084f71ae47e585ece4ee2ca24ac14dbee9",
  "g51_later.md": "3108a9bec34506ac1b8c27f80b7e096243f4bac0f280f75c5306f99baadc1a00",
  "handoff_refs.tsv": "625619b7676ce923d5fce9a5453605d935bb9930dbbbbe1f7689b089508753ae"
}
const check=(v,m)=>{if(!v)throw Error(m)}
const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
const sorted=ns=>[...new Set(ns)].sort((a,b)=>a-b)
const range=(l,h)=>Array.from({length:h-l+1},(_,i)=>l+i)
const ids=s=>s.split(',').flatMap(a=>{
   const [l,h=l]=a.split('-').map(Number)
   check(Number.isInteger(l)&&Number.isInteger(h)&&l>=1&&l<=h&&h<=2324,'range')
   return range(l,h)
})
function compact(xs){
 const x=[]
 for(const n of xs){
    if(x.length&&x.at(-1)[1]+1===n)x.at(-1)[1]=n
    else x.push([n,n])
 }
 return x.map(([l,h])=>l===h?String(l):l+'-'+h).join(',')||'-'
}
function attach(read,digest){
 const rows={}
 for(const [p,want]of Object.entries(pins)){
    const s=read(p)
    check(digest(s)===want,'source '+p)
    rows[p]=s.split('\n')
 }
 const refs=[],byNumber=Array.from({length:2325},()=>[])
 for(const [j,l]of rows['handoff_refs.tsv'].slice(1,-1).entries()){
    const [doc,line,span,role,note,...rest]=l.split('\t')
    const f={A:'agreement51.md',L:'g51_later.md'}[doc]
    const excerpt=rows[f]?.[line-1],ns=ids(span)
    check(!!excerpt&&role&&note&&!rest.length&&same(sorted(ns),ns),'reference')
    const r=lock({row:j+2,source:f+'#L'+line,span,role,note,excerpt})
    for(const n of ns)byNumber[n].push(r)
    refs.push(r)
 }
 check(refs.length===21,'record count')
 return {byNumber,refs}
}
function prepare(read,chunk,digest){
 const {byNumber,refs}=attach(read,digest)
 const before=require('./morning_read.js').prepare(read,chunk,digest)
 const passages=new Map(),index=[null]
 const all=range(1,2324),core=all.filter(n=>byNumber[n].length)
 function add(key,ns,focus){
    if(passages.has(key))return
    check(same(ns,sorted(ns))&&focus.every(n=>ns.includes(n)),'order '+key)
    const touched=ns.filter(n=>byNumber[n].length),marked=focus.filter(n=>byNumber[n].length)
    const links=sorted(touched.flatMap(n=>byNumber[n].map(r=>r.row)))
    passages.set(key,lock({key,ns,focus,touched,marked,links}))
 }
 for(const n of all){
    const {original,supplement}=before.at(n,true).history
    const keys=[]
    for(const report of original.reports){
       const {key,base,passage}=report
       const selected=passage.map(([i])=>i)
       add(key,selected,key.startsWith('P')?[base.focus]:range(base.from,base.to))
       keys.push(key)
    }
    if(supplement){
       const key='S'+supplement.ids[0]
       add(key,sorted([...supplement.phrase,...supplement.further].map(([i])=>i)),supplement.ids)
       keys.push(key)
    }
    index.push(keys)
 }
 check(passages.size===217,'groups')
 const byType={},out=['comparison\tfocus\tfull_read\tfocus_overlap\tread_overlap\trows']
 for(const t of passages.values()){
    const type=t.key[0]
    const a=byType[type]??={total:0,focus:0,overlap:0,beyond:[]}
    a.total++
    if(t.touched.length)a.overlap++
    if(t.marked.length)a.focus++
    if(!t.marked.length&&t.touched.length)a.beyond.push(t.key)
    out.push([t.key,...[t.focus,t.ns,t.marked,t.touched,t.links].map(compact)].join('\t'))
 }
 function at(n,full=false){
    check(Number.isInteger(n)&&n>=1&&n<=2324&&typeof full==='boolean','cue')
    const current=before.at(n)
    const comparisons=index[n].map(k=>passages.get(k))
    const links=sorted(comparisons.flatMap(z=>z.links))
    const direct=byNumber[n]
    check(direct.every(r=>links.includes(r.row)),'coverage')
    // Never follow a second edge out of another passage.
    const adjacent=links.filter(i=>!direct.some(x=>x.row===i)).map(i=>refs[i-2])
    return lock({direct,adjacent,comparisons,current,...(full?{history:before.at(n,true).history,historyAt:before.stats.base}:{})})
 }
 const related=all.filter(n=>index[n].some(k=>passages.get(k).touched.length))
 let changed=0,earlier=0
 for(const n of core){
    const a=at(n)
    check(a.direct.length&&a.direct.every(r=>ids(r.span).includes(n)),'range')
    if(a.current.updates.length)earlier++
    changed+=a.direct.length
 }
 const report=out.join('\n')+'\n'
 const stats={byType,directNumbers:core.length,earlier,appearances:changed,
   viaSelected:related.length,onlyAdjacent:related.length-core.length,hash:digest(report)}
 return {stats,report,at}
}
function test(read,chunk,digest){
 const v=prepare(read,chunk,digest)
 const table=read('handoff_refs.tsv').trimEnd().split('\n').slice(1)
 const scope=table.map(r=>new Set(ids(r.split('\t')[2])))
 const passages=new Set()
 let rejects=0,checks=0,full=0,direct=0,adjacent=0
 const reject=f=>{try{f()}catch{rejects++;return}throw Error('accepted')}
 for(let n=1;n<=2324;n++){
   const old=v.at(n),a=v.at(n,true)
   const ns=new Set(a.comparisons.flatMap(r=>r.ns)),d=[],next=[]
   for(const [i,s]of scope.entries()){
      if(s.has(n))d.push(i+2)
      else if([...s].some(x=>ns.has(x)))next.push(i+2)
   }
   check(same(d,a.direct.map(r=>r.row))&&same(next,a.adjacent.map(r=>r.row)),'symmetric')
   check(a.current===old.current&&a.history.original.speech.n===n,'history')
   for(const p of a.comparisons){
      check(p.ns.includes(n),'unrelated')
      passages.add(p.key)
      if(p.key.startsWith('S')){
        const z=a.history.supplement
        check(z&&z.ids.includes(n)&&same(sorted([...z.phrase,...z.further].map(r=>r[0])),p.ns),'supplement')
      }else{
        const r=a.history.original.reports.find(t=>t.key===p.key)
        check(r&&same(r.passage.map(x=>x[0]),p.ns),'passage')
      }
      checks++
   }
   reject(()=>{a.comparisons[0].ns[0]=0})
   if(d.length){direct++;reject(()=>a.direct.pop())}
   else if(next.length){adjacent++;reject(()=>a.adjacent.pop())}
   full++
 }
 check(direct===v.stats.directNumbers&&adjacent===v.stats.onlyAdjacent&&passages.size===217,'sum')
 for(const n of [-1,0,1.5,'2120',2325,null])reject(()=>v.at(n))
 for(const f of Object.keys(pins))reject(()=>attach(n=>n===f?'':read(n),digest))
 for(let j=0;j<table.length;j++){
    const s=read('handoff_refs.tsv').split('\n').filter((_,i)=>i!==j+1).join('\n')
    reject(()=>attach(n=>n==='handoff_refs.tsv'?s:read(n),digest))
 }
 return {checks,full,rejects,...v.stats}
}
module.exports={prepare,attach,test}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode,extra]=process.argv.slice(2),file=p=>fs.readFileSync(p,'utf8')
 const args=[f=>file(f==='lesson.srt'?srt:path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),
     s=>crypto.createHash('sha256').update(s).digest('hex')]
 if(mode==='test')process.stdout.write(JSON.stringify(test(...args),null,2)+'\n')
 else{
    const q=prepare(...args)
    process.stdout.write(mode==='table'?q.report:JSON.stringify(mode?q.at(+mode,extra==='full'):q.stats,null,2)+'\n')
 }
}
