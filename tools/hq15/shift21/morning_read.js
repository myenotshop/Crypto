'use strict'
// Teacher-only, after independent comparison. Historical replies keep their original revision.
const {lock}=require('./paired_pass.js')
const src={
  "exchange41.md": "9930a4ae25cfd702a5e2c9a7bf581f2d092c81808934c5523e88be361bda82c0",
  "g44_teacher.md": "774f94a258dcc3506f8566a946396c1361715b086f13ec0b28c9ccce3c401b46",
  "g48_gap.md": "c0fe4c65465afd23693e27b3ca01cced4fdb20938981fc4b2ef0372f45ceeea8",
  "g49_show.md": "3d52508c7e7b72454124723109bdf41587e1de5b92c45703854c6a7f44c78108",
  "gap30_review.md": "b40a00399585dfcf45317bbd49d1226e473ace1375fe91c60a71e1af4a87560d",
  "morning_history.tsv": "cf4896ca70a9af1222a2953b1cfb4a0686005f8ee2560a70888b620a84ec5705",
  "morning_notes.tsv": "20c16b1889c0c2a156e4f3bbdd9f33487731f394e49500cd0487ca7386444a67",
  "teacher17.md": "383c0dc2e2fb2a9f7b554c8b28b2658867d2d42753cd8a960a4331bbf8468795"
}
const base='787326072b19226829c69604ed18757ec5c351ec'
const peer='c5a626388ee47f5ea1dfeb1a3abf20616b615c67'
const check=(v,m)=>{if(!v)throw Error(m)}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const numbers=s=>s.split(',').flatMap(part=>{
   const [l,h=l]=part.split('-').map(Number)
   check(Number.isInteger(l)&&Number.isInteger(h)&&l>0&&h>=l&&h<=2324,'bounds')
   return Array.from({length:h-l+1},(_,i)=>l+i)
})
function sources(read,digest){
 const current=new Map(),previous=new Map(),body=new Map()
 for(const [f,pin]of Object.entries(src)){
    const s=read(f),v=digest(s)
    check(v===pin,'revision '+f)
    current.set(f,s)
    body.set(f,s.split('\n'))
 }
 const changed=new Set()
 for(const line of body.get('morning_history.tsv').slice(1,-1)){
    const [f,i,mark,encoded]=line.split('\t')
    if(!previous.has(f))previous.set(f,body.get(f).slice())
    const rows=previous.get(f),original=JSON.parse(encoded)
    const row=f+'#L'+i
    check(digest(rows[i-1])===mark,'revision '+row)
    rows[i-1]=original
    changed.add(row)
 }
 check(changed.size===4,'history')
 for(const [f,rows]of previous)previous.set(f,rows.join('\n'))
 const prior=f=>previous.get(f)??current.get(f)??read(f)
 return {prior,body,changed}
}
function prepare(read,chunk,digest){
 const {prior,body,changed}=sources(read,digest)
 const historical=require('./read_wider.js').prepare(prior,chunk,digest)
 const questions=require('./ask_read.js').prepare(prior,chunk,digest)
 const byCue=Array.from({length:2325},()=>[]),byQuery=byCue.map(()=>[]),notes=new Map()
 const reps=body.get('morning_notes.tsv').slice(1,-1)
 for(const [j,row]of reps.entries()){
    const [source,num,cues,relation,comment,...tail]=row.split('\t')
    const key=source+'#L'+num,words=body.get(source)?.[num-1],ns=numbers(cues)
    check(!tail.length&&words&&comment&&relation&&!notes.has(key),'row '+key)
    check(ns.every((n,i)=>!i||n>ns[i-1]),'order')
    const record=lock({row:j+2,key,cues,relation,comment,words})
    notes.set(key,record)
    for(const n of ns)byCue[n].push(record)
 }
 check(reps.length===53&&[...changed].every(t=>notes.has(t)),'edits')
 const query=new Map()
 for(const n of questions.keys){
    const {g}=questions.at(n)
    if(n!==g.keys[0])continue
    query.set(g.id,lock(g))
    for(const m of g.ns)byQuery[m].push(g.id)
 }
 check(query.size===100,'questions')
 const oldAt=n=>historical.at(n)
 const routes=['cue\tnotes\tupdated_prior_refs\tquestions\tanchor\tshared_pair']
 let covered=0,oldTouched=0,records=0,oldRefs=0,anchors=0,visible=0,added=0,joined=0
 const rechecked=new Set(),flagged=new Set()
 const views=[null]
 for(let n=1;n<=2324;n++){
    const v=oldAt(n),{speech,links}=v.original
    const priorKeys=[...speech.primary,...speech.review,...speech.mention].map(r=>r[0]).concat(speech.amendments.map(t=>t.path))
    const affected=[...new Set(priorKeys.filter(k=>changed.has(k)))]
    for(const ref of affected){
       check(byCue[n].some(item=>item.key===ref),'lost link '+ref)
       rechecked.add(ref)
       const replacement=notes.get(ref).words
       const old=[...speech.primary,...speech.review,...speech.mention].filter(t=>t[0]===ref).map(t=>t[1])
          .concat(speech.amendments.filter(t=>t.path===ref).map(t=>t.body))
       check(old.length&&old.every(s=>s!==replacement),'old line '+ref)
       if(old[0]!==replacement)flagged.add(n)
    }
    const related=byQuery[n].map(id=>query.get(id)),isKey=related.some(g=>g.keys.includes(n))
    const updates=byCue[n],shared=links.filter(t=>!t.status.includes('outside')).map(t=>t.key)
    if(v.supplement)shared.push('extra-'+v.supplement.part)
    check(shared.length>0,'pair '+n)
    covered++
    if(affected.length)oldTouched++
    oldRefs+=affected.length
    if(updates.length)visible++
    if(related.length)joined++
    if(isKey)anchors++
    records+=updates.length
    if(updates.some(r=>!priorKeys.includes(r.key)))added++
    const view={n,stamp:speech.stamp,words:speech.words,updates,affected,shared,
       questions:related.map(g=>({id:g.id,keys:g.keys,span:g.span,next:g.next,kind:g.kind,reading:g.reading}))}
    views.push(lock(view))
    const show=a=>a.join(',')||'-'
    routes.push([n,show(updates.map(r=>r.row)),show(affected),show(byQuery[n]),+isKey,show(shared)].join('\t'))
 }
 check(rechecked.size===4&&anchors===149&&joined===1149,'coverage')
 const at=(n,detail=false)=>{
    check(Number.isInteger(n)&&n>=1&&n<=2324&&typeof detail==='boolean','number')
    const current=views[n]
    return detail?lock({current,historyAt:base,history:oldAt(n)}):current
 }
 const report=routes.join('\n')+'\n'
 const stats={base,peer,covered,sources:notes.size,visible,records,oldTouched,oldRefs,actualChanges:flagged.size,
      added,anchors,joined,hash:digest(report)}
 return {at,report,stats}
}
function test(read,chunk,digest){
 const v=prepare(read,chunk,digest)
 const gap='gap30_review.md',raw=read(gap)
 const t=raw.replace('№2036–2044. Личный','№1013–1021. Личный')
 const prior=sources(read,digest).prior
 const docs=new Map(),old=new Map()
 const get=(map,r,path)=>{
    const [f,i]=path.split('#L')
    if(!map.has(f))map.set(f,r(f).split('\n'))
    return map.get(f)[i-1]
 }
 const rawCues=read('lesson.srt').trimEnd().split('\n\n')
 const book=read('morning_notes.tsv').trimEnd().split('\n').slice(1).map(l=>l.split('\t'))
 const keys=[...new Set(book.map(([f,i])=>f+'#L'+i))]
 let clean=0,rejected=0,changed=0,original=0,addresses=0
 const reject=f=>{try{f()}catch{rejected++;return}throw Error('accepted')}
 for(let n=1;n<=2324;n++){
    const a=v.at(n)
    const expected=book.flatMap(([path,i,spec],j)=>spec.split(',').some(span=>{
       const ends=span.split('-').map(Number)
       return ends[0]<=n&&n<=ends.at(-1)
    })?[j+2]:[])
    check(same(a.updates.map(r=>r.row),expected),'reverse')
    check(rawCues[n-1]===[n,a.stamp,a.words].join('\n'),'SRT')
    const detail=v.at(n,true)
    check(detail.current===a&&detail.historyAt===base&&same(detail.history.original.speech.words,a.words),'history')
    const s=detail.history.original.speech
    for(const [ref,words] of [...s.primary,...s.review,...s.mention,...s.amendments.map(t=>[t.path,t.body])]){
       check(words===get(old,prior,ref),'origin')
       original++
    }
    for(const r of a.updates){
       check(r.words===get(docs,read,r.key)&&keys.includes(r.key),'line')
       addresses++
    }
    if(a.updates.length){
       reject(()=>{a.updates[0].words=''})
       changed++
    }
    if(a.questions.length)reject(()=>{a.questions[0].keys.pop()})
    reject(()=>a.shared.pop())
    clean++
 }
 check(!v.at(1013).updates.some(r=>r.key===gap+'#L10')&&v.at(2036).updates.some(r=>r.key===gap+'#L10'),'range')
 for(const n of [-1,0,1.1,2325,NaN,null,'2119',[2119]])reject(()=>v.at(n))
 for(const f of Object.keys(src)){
    reject(()=>sources(n=>n===f?'':read(n),digest))
    reject(()=>sources(n=>read(n)+(n===f?' ':''),digest))
 }
 for(let j=1;j<=book.length;j++){
    const alt=read('morning_notes.tsv').split('\n').filter((_,i)=>i!==j).join('\n')
    reject(()=>sources(n=>n==='morning_notes.tsv'?alt:read(n),digest))
 }
 reject(()=>sources(n=>n===gap?t:read(n),digest))
 return {clean,changed,original,addresses,rejected,...v.stats}
}
module.exports={prepare,sources,test}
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
