'use strict'
// Additional review notes are kept separate from references in summary_index.
const check=(ok,msg)=>{if(!ok)throw Error(msg)}
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const fields=s=>s==='-'?[]:s.split(',')
function build(idx,table,digest){
 check(digest(table)==='a8476681ba36e4a01c1cab3b742743983c1fdb2630de8cabf4ef9379c0000055','version')
 const all=Array.from({length:2324},(_,i)=>idx.cue(i+1))
 const unmatched=new Map(),byLine=new Map(),byCue=new Map(),ranges=new Set(),items=[],summary={}
 let targeted=0,extra=0,negatives=0,linked=0
 for(const {n,references,notes} of all){
   if(references.length)continue
   for(const note of notes){
     if(!unmatched.has(note.ref))unmatched.set(note.ref,{targets:[],note})
     unmatched.get(note.ref).targets.push(n)
     targeted++
   }
 }
 const closes=n=>!n||/[.?!]$/u.test(all[n-1].source)
 const expand=s=>fields(s).flatMap(pair=>{
   const [l,r]=pair.split('-').map(Number)
   check(l>=1&&l<=r&&r<=all.length,'range')
   return Array.from({length:r-l+1},(_,i)=>l+i)
 })
 const add=(map,k,v)=>{if(!map.has(k))map.set(k,[]);map.get(k).push(v)}
 const rows=table.trimEnd().split('\n').slice(1).map(t=>t.split('\t'))
 check(rows.length===60&&rows.length===unmatched.size&&targeted===68,'count')
 for(const [i,row]of rows.entries()){
   const [id,address,targets,initial,decision,lines,extension,comment]=row
   check(row.length===8&&+id===i+1&&comment,'note')
   const expected=unmatched.get(address)
   check(expected&&expected.targets.join()===targets&&expected.note.read===initial,'source')
   unmatched.delete(address)
   const a=expand(initial),b=expand(extension)
   check(equal(a,expected.note.passage.map(x=>x.n)),'baseline')
   const chosen=[...a,...b].sort((x,y)=>x-y)
   check(new Set(chosen).size===chosen.length,'overlap')
   const passages=[]
   for(const n of chosen){
     if(n!==passages.at(-1)?.end+1)passages.push({start:n,end:n-1,source:[]})
     const t=passages.at(-1)
     t.end=n;t.source.push(all[n-1].source)
     ranges.add(n)
   }
   check(passages.every(p=>closes(p.start-1)&&closes(p.end)),'truncated '+id)
   const keys=fields(lines)
   check(['опора','контекст','оговорка','отдельно'].includes(decision)&&
      ((decision==='отдельно')===(keys.length===0))&&new Set(keys).size===keys.length,'state')
   const extracts=keys.map(key=>{
     const line=idx.line(key)
     check(line.items.every(t=>!t.scope.some(n=>expected.targets.includes(n))),'old')
     add(byLine,key,+id)
     return {key,text:line.original,assessments:line.items.map(t=>[t.ref,t.decision,t.note])}
   })
   for(const n of expected.targets)add(byCue,n,+id)
   linked+=keys.length
   extra+=b.length
   const entry={id:+id,address,targets:expected.targets,initial,extension,decision,comment,
     previous:expected.note.meaning,passages,extracts}
   summary[decision]??={entries:0,targets:0}
   summary[decision].entries++
   summary[decision].targets+=expected.targets.length
   const valid=x=>equal(x,entry)
   const reject=x=>{check(!valid(x),'control');negatives++}
   for(const key of ['address','targets','initial','extension','decision','comment','previous','passages','extracts']){
     reject({...entry,[key]:null})
   }
   for(const [k,p]of passages.entries()){
     for(let j=0;j<p.source.length;j++){
       const changed=passages.slice()
       changed[k]={...p,source:p.source.filter((v,i)=>i!==j)}
       reject({...entry,passages:changed})
     }
   }
   for(const [k,r]of extracts.entries()){
     const changed=extracts.slice()
     changed[k]={...r,text:r.text+'!'}
     reject({...entry,extracts:changed})
   }
   items.push(entry)
 }
 check(!unmatched.size&&byCue.size===68,'reverse')
 const lookup=key=>{
   const list=(typeof key==='number'?byCue:byLine).get(key)
   check(list?.length,'unknown key')
   return JSON.parse(JSON.stringify(list.map(id=>items[id-1])))
 }
 for(const key of [...byLine.keys(),...byCue.keys()]){
   const x=lookup(key)
   const y=items.filter(v=>typeof key==='number'?v.targets.includes(key):v.extracts.some(r=>r.key===key))
   check(equal(x,y),'lookup')
   x[0].passages[0].source.length=0
   if(x[0].extracts.length)x[0].extracts[0].text='!'
   check(equal(lookup(key),y),'mutated')
 }
 return {lookup,stats:{entries:items.length,targeted,summary,linked,lines:byLine.size,distinctSpeech:ranges.size,
   extraMemberships:extra,negatives,keys:byCue.size+byLine.size}}
}
module.exports={build}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,books,mode]=process.argv.slice(2)
 const digest=s=>crypto.createHash('sha256').update(s).digest('hex')
 const read=n=>fs.readFileSync(n==='lecture.srt'?srt:n==='meta.json'?meta:path.join(n.endsWith('.md')?books:__dirname,n),'utf8')
 const x=build(require('./summary_index.js').open(read,digest),read('summary_margin.tsv'),digest)
 const out=mode===undefined?x.stats:x.lookup(/^[1-9]\d*$/.test(mode)?+mode:mode)
 process.stdout.write(JSON.stringify(out,null,2)+'\n')
}
