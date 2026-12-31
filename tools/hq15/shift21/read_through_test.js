'use strict'
const check=(x,m)=>{if(!x)throw Error(m)}
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
function test(read,chunk,hash){
 const api=require('./read_through.js').prepare(read,chunk,hash)
 const raw=read('lesson.srt').trimEnd().split('\n\n')
 const parts=JSON.parse(chunk('meta.json')).chunks.flatMap(h=>JSON.parse(chunk(h+'.json')))
 const seen=new Set(),used=new Set(),refs=new Set(),outside=new Set()
 let rejected=0,total=0,count=0,changed=0
 const reject=fn=>{try{fn()}catch{rejected++;return}throw Error('mutation')}
 function inspect(x){
    if(!x||typeof x!=='object'||seen.has(x))return
    check(Object.isFrozen(x),'unprotected field')
    seen.add(x)
    for(const val of Object.values(x))inspect(val)
 }
 for(let n=1;n<=2324;n++){
   const item=api.at(n),short=api.at(n,false)
   const {answers,...smaller}=item
   check(equal(smaller,short),'brief')
   inspect(item);inspect(short)
   check(item.speech.n===n&&raw[n-1]===[n,item.speech.stamp,item.speech.words].join('\n'),'source')
   const ref=new Set()
   item.reports.forEach((p,i)=>{
      const key=p.key,link=item.links[i],row=p.passage.find(t=>t[0]===n)
      check(link.key===key&&row[1]===raw[n-1]&&api.byKey(key)===p,'back')
      for(const [j,s]of p.evidence.entries()){
         const side=j===0?'Codex':'Claude Code',record=parts[s.part-1][side]
         const state=record.lines.includes(n)?'own':n>=s.window[0]&&n<=s.window[1]?'context':'outside'
         check(s.side===side&&s.ref===s.part+'/'+side&&state===link.status[j],'tag')
         check(s.unavailable.includes(n)===(state==='outside')&&s.own.includes(n)===(state==='own'),'address')
         ref.add(s.ref);refs.add(s.ref)
         if(!used.has(key)){
           check(equal(answers[s.ref],record),'fields')
           check([...record[s.field]].slice(s.start,s.end).join('')===s.quote,'quote')
           count++
         }
      }
      total++
      if(!used.has(key)){
         if(p.old&&p.editor)changed++
         for(const [cue,str]of p.passage){
            check(str===raw[cue-1]&&api.list(cue).filter(t=>t.key===key).length===1,'reciprocal')
         }
         reject(()=>{p.evidence[0].quote=''})
         reject(()=>{p.passage[0][1]=''})
         reject(()=>{answers[p.evidence[1].ref].lines.pop()})
      }
      used.add(key)
   })
   if(item.links.every(z=>z.status.includes('outside')))outside.add(n)
   check(equal([...ref].sort(),Object.keys(answers).sort()),'closure')
 }
 check(used.size===199&&refs.size===366&&count===398&&total===2776&&changed===19,'size')
 for(const n of [0,2325,2.5,true,'3',null])reject(()=>api.at(n))
 for(const k of ['P138','G3','G3.0','G62','constructor','P2 ',[],null])reject(()=>api.byKey(k))
 reject(()=>api.section([]));reject(()=>api.at(2120,1))
 const t=api.at(2120)
 reject(()=>t.speech.amendments.pop())
 reject(()=>t.links[0].status.reverse())
 check(api.byKey('P127').editor.comment.includes('№2120')&&api.list(2117).some(x=>x.key==='P127'&&x.status.join()==='own,outside'),'question')
 const {table,stats}=api.route()
 check(stats.coverage.noJoint===outside.size&&hash(table)===stats.hash,'result')
 return {entries:raw.length,comparisons:used.size,edits:changed,checkedQuotes:count,fields:refs.size,
    addresses:total,protected:seen.size,refused:rejected,noJoint:[...outside],table:stats.hash}
}
module.exports={test}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks]=process.argv.slice(2),file=p=>fs.readFileSync(p,'utf8')
 const q=test(f=>file(f==='lesson.srt'?srt:path.join(__dirname,f)),
   f=>file(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(JSON.stringify(q,null,2)+'\n')
}
