'use strict'
// Navigation, after independent reading. No generation, scoring or answer repair.
// Keys contain the author, the original field, and the original one-based line.
const pins={
  "lecture.srt": "1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c",
  "meta.json": "48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa",
  "02.1.md": "d004f9991205f2484b1c43ff87cc943174ef00e00f965cd8f106f7cbe52ed9e6",
  "02.2.md": "b397cc9b99cd5c7c04121b0f6c1313c48920241a354d588b4194066cddc5215d",
  "02.3.md": "995102cafed0cf61e71eb86b5f57bc8f34eb43c80d6dcddb054611a8b3c37863",
  "02.4.md": "facf32c57ea5f15336c614ece98058b10b42fbef0f9ca107876356f638891d04",
  "02.5.md": "0cafe6deedfaddcf1dcad04beb450ace7ea1b5adf89d162e479151f3b2eaee0d",
  "02.6.md": "b1556aef1bb075da8ddb94a2a324dafadb2e40b36c64311d53ec5908fe2991da",
  "02.7.md": "e06f934f3bdfcdd9b1fc042a9ea88873c3b0927bc77e2d29f2c7bfe2dfe8bdf5",
  "rules_read.tsv": "31292c9ad488edb0a440ebe35e1a9f5796873f3b197aa90da4acadb0f5e2bf77",
  "gaps_read.tsv": "7abb935903f916edaaddfc4c239d9da2977c5326591b613bc0fa856c1375b37e",
  "obs_read.tsv": "9f52a700e46affd09d7e06cbe0ee4462efcbeec782ee086a4f389b5f8c4b302c",
  "obs_speech.tsv": "dd2daf574dcf022a02f24c340450912c2f1bd7f1702d0d924a4decab446b7748",
  "reading_index.tsv": "57a15cefb7bb4eb26e9cd7b976ef656ab5aa00d578c48a0abb05d70df6706f24",
  "force_read.tsv": "faac20d8a9c2fb3a64f8c6ea94084e22ff3c459b756a39bba9ed89231043048c",
  "modality.tsv": "5bb5206bb31d32a58c8ceb6e66467c8764695467132ac6470b465e6e2a349057",
  "examples.tsv": "215a07e68be2a6ed477448ae485977559c7be7b036ae6f263f3a7f4c8761dc59"
}
const check=(v,m)=>{if(!v)throw Error(m)}
const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
const copy=x=>JSON.parse(JSON.stringify(x))
const cells=(s,sep=',')=>s==='-'?[]:s.split(sep)
function open(read,digest){
 const files={}
 for(const [key,hash]of Object.entries(pins)){
   const text=read(key)
   check(typeof text==='string'&&digest(text)===hash,key)
   files[key]=text
 }
 const rows=n=>files[n+'.tsv'].trimEnd().split('\n').slice(1).map(t=>t.split('\t'))
 const {summary}=JSON.parse(files['meta.json'])
 const loc=rows('reading_index')
 const cues=files['lecture.srt'].trimEnd().split('\n\n').map((source,i)=>{
   const [id,stamp]=source.split('\n')
   const [n,t,primary,review,mention]=loc[i]
   check(id===String(i+1)&&n===id&&t===stamp&&primary,'speech')
   return {n:+n,source,primary,review,mention}
 })
 check(loc.length===2324&&cues.length===2324,'count')
 const books=new Map()
 for(let i=1;i<=7;i++){
   const name='02.'+i+'.md'
   const lines=files[name].split(/<br>|\n|<\/?p>/).filter(x=>x&&!['#','[','!'].includes(x[0]))
   for(const [k,words]of lines.entries())books.set(i+'.'+(k+1),{file:name,unit:k+1,words})
 }
 function expand(s,written=false){
   const out=[]
   for(const t of cells(s)){
     const m=(written?/^([1-7]\.)(\d+)-(\d+)$/:/^()(\d+)-(\d+)$/).exec(t)
     check(m&&+m[2]<=+m[3],'range')
     for(let n=+m[2];n<=+m[3];n++){
       const id=written?m[1]+n:n
       check(written?books.has(id):cues[id-1]?.n===n,'outside')
       check(!out.includes(id),'duplicate')
       out.push(id)
     }
   }
   return out
 }
 const lines=new Map(),refs=[],addresses=cues.map(()=>[]),aside=cues.map(()=>[])
 for(const [side,who]of [['A','Codex'],['B','Claude Code']]){
   for(const field of ['rules','gaps','observations']){
     let pos=0
     for(const [i,t] of summary[who][field].split('\n').entries()){
       const id=side+'.'+field+'.'+(i+1),end=pos+[...t].length
       if(t)lines.set(id,{id,side,field,line:i+1,start:pos,end,original:t,items:[]})
       pos=end+1
     }
   }
 }
 const speech=rows('obs_speech')
 for(const [name,field]of [['rules_read','rules'],['gaps_read','gaps'],['obs_read','observations']]){
   for(const [i,data]of rows(name).entries()){
     const row=data.slice(),isObs=field==='observations',number=isObs?+row.shift():null
     const [tag,from,until,raw,decision]=row
     const written=field==='rules'?row[5]:'-',srt=row[field==='rules'?6:5]
     const key=tag[0]+'.'+field+'.'+tag.slice(1),line=lines.get(key)
     check(line&&line.start<=+from&&line.end>=+until,'bounds')
     check([...line.original].slice(+from-line.start,+until-line.start).join('')===raw,'quote')
     const scope=expand(srt),units=expand(written,true)
     const pivots=isObs?cells(row[6]).map(Number):[]
     const evidence=[]
     if(isObs){
       check(number===i+1,'observation')
       for(const [num,owner,cue,stamp,words,listed,linked,available,other] of speech){
         if(+num!==number)continue
         const [,time,...body]=cues[+cue-1].source.split('\n')
         check(owner===tag&&time===stamp&&body.join(' ')===words&&listed===row[7],'address')
         evidence.push({cue:+cue,listed,linked,available,other})
       }
       check(same(pivots,evidence.map(v=>v.cue))&&pivots.every(n=>scope.includes(n)),'selection')
     }
     const item={ref:name+'.tsv#L'+(i+2),key,number,start:+from,end:+until,raw,
        decision,note:row.at(-1),srt,scope,pivots,frames:isObs?row[7]:null,evidence,written,units}
     line.items.push(item)
     refs.push(item)
     for(const n of scope)addresses[n-1].push(item)
   }
 }
 for(const line of lines.values()){
   check(line.items.map(x=>x.raw).join(' ')===line.original,'reassemble')
   let pos=line.start
   for(const a of line.items){
     check(a.start===pos,'sequence')
     pos=a.end+1
   }
   check(pos-1===line.end,'end')
 }
 check(lines.size===82&&refs.length===145&&refs.reduce((z,x)=>z+x.evidence.length,0)===speech.length,'complete')
 for(const name of ['force_read','modality','examples']){
   for(const [i,r]of rows(name).entries()){
     const [targets,read,role]=r,meaning=r.at(-2)
     const selected=expand(read),pivots=name==='force_read'?[]:cells(r[3]).map(Number)
     check(pivots.every(n=>selected.includes(n)),'pivot outside')
     for(const n of targets.split(',').map(Number)){
       check(selected.includes(n),'aside')
       // No fabricated negative example is included in the output.
       aside[n-1].push({ref:name+'.tsv#L'+(i+2),read,role,meaning,pivots,passage:selected.map(v=>cues[v-1])})
     }
   }
 }
 function line(id){
   check(typeof id==='string'&&lines.has(id),'unknown line')
   const record=lines.get(id)
   return copy({...record,items:record.items.map(x=>({...x,passage:x.scope.map(n=>cues[n-1]),book:x.units.map(n=>books.get(n))}))})
 }
 function cue(n){
   check(Number.isInteger(n)&&n>=1&&n<=cues.length,'unknown cue')
   return copy({...cues[n-1],notes:aside[n-1],references:addresses[n-1]})
 }
 function audit(){
   const routes=['cue\trules\tgaps\tobservations\tpivots\tnotes'],mask={},sides={},seen=new Set()
   let memberships=0,count=0,onlyNotes=0,notes=0,most=0,peak=[],missing=0
   const list=x=>x.join(',')||'-'
   const bookSet=new Set()
   let guards=0
   function no(f){
     let caught=false
     try{f()}catch{caught=true}
     check(caught,'control')
     guards++
   }
   for(const id of lines.keys()){
     const a=line(id),v=JSON.stringify(a)
     for(const r of a.items){
       for(const [i,u]of r.units.entries()){
         check(same(r.book[i],books.get(u)),'discipline');bookSet.add(u)
       }
       check(r.passage.every((s,i)=>s.source===cues[r.scope[i]-1].source),'speech')
       check(r.passage.length===r.scope.length,'length')
       r.passage.length=r.book.length=0
       r.note='?'
     }
     a.items.length=0
     check(JSON.stringify(line(id))===v,'mutable line')
   }
   for(let n=1;n<=cues.length;n++){
     const a=cue(n),xs=a.references
     // Compare all reverse links against a full independent interval scan.
     const inSpan=s=>cells(s).some(t=>{const [l,r]=t.split('-').map(Number);return l<=n&&n<=r})
     check(same(xs,refs.filter(x=>inSpan(x.srt))),'reverse')
     const labels=['rules','gaps','observations'].map(field=>xs.filter(x=>x.key.split('.')[1]===field)
       .map(x=>x.number?x.key+'#'+x.number:x.key))
     const kind=labels.map((l,i)=>l.length?'RGO'[i]:'').join('')||'-'
     const side=['A','B'].filter(letter=>xs.some(x=>x.key[0]===letter)).join('')||'-'
     mask[kind]=(mask[kind]||0)+1;sides[side]=(sides[side]||0)+1
     for(const x of xs)seen.add(x.key)
     const pivots=xs.filter(x=>x.pivots.includes(n)).map(x=>x.number)
     routes.push([n,...labels.map(list),list(pivots),list(a.notes.map(t=>t.ref))].join('\t'))
     memberships+=xs.length
     if(xs.length)count++
     if(xs.length>most){most=xs.length;peak=[]}
     if(xs.length===most)peak.push(n)
     notes+=a.notes.length
     if(a.notes.length&&!xs.length)onlyNotes++
     if(!xs.length&&!a.notes.length)missing++
     const v=JSON.stringify(a)
     if(xs.length){xs[0].scope.length=0;xs[0].note='?'}
     if(a.notes.length){
       for(const x of a.notes){
         const expected=cues.filter(c=>cells(x.read).some(pair=>{
           const [lo,hi]=pair.split('-').map(Number);return lo<=c.n&&hi>=c.n
         }))
         check(same(expected,x.passage)&&expected.some(c=>c.n===n),'note source')
         x.meaning='?'
         x.passage[0].source='?'
       }
     }
     a.references.length=0
     check(JSON.stringify(cue(n))===v,'mutable cue')
   }
   for(const k of ['A1','rules.1','A.rules.0','B.rules.2','B.gaps.2','B.unknown.1','__proto__',null,1])no(()=>line(k))
   for(const n of [0,2325,-1,1.5,true,'1',null])no(()=>cue(n))
   const table=routes.join('\n')+'\n'
   const stats={lines:lines.size,fragments:refs.length,withSpeech:seen.size,withoutSpeech:[...lines.keys()].filter(k=>!seen.has(k)),
      books:bookSet.size,memberships,distinct:count,mask,sides,most,peak,notes,onlyNotes,missing,guards,table:digest(table)}
   return [JSON.stringify(stats,null,2)+'\n',table]
 }
 return {line,cue,audit}
}
module.exports={open}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,books,mode]=process.argv.slice(2)
 const x=open(n=>fs.readFileSync(n==='lecture.srt'?srt:n==='meta.json'?meta:
   path.join(n.endsWith('.md')?books:__dirname,n),'utf8'),s=>crypto.createHash('sha256').update(s).digest('hex'))
 if(mode===undefined||mode==='table')process.stdout.write(x.audit()[mode==='table'?1:0])
 else process.stdout.write(JSON.stringify(/^[1-9]\d*$/.test(mode)?x.cue(+mode):x.line(mode),null,2)+'\n')
}
