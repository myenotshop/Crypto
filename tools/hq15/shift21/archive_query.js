'use strict'
// Only for post-review access to the frozen archive. No answer generation.
function frozen(read,digest) {
  const meta=read('meta.json')
  if(digest(meta)!=='48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa')throw Error('meta')
  const parts=JSON.parse(meta).chunks.flatMap(h=>{
    const body=read(h+'.json')
    if(digest(body)!==h)throw Error('chunk')
    return JSON.parse(body)
  })
  if(parts.length!==378)throw Error('size')
  return parts
}

function spans(srt,parts){
  const parse=z=>{const [h,m,s,ms]=z.split(/[:,]/).map(Number);return ((h*60+m)*60+s)*1000+ms}
  const cues=srt.trimEnd().split('\n\n').map((s,i)=>{
    const [id,time,...words]=s.split('\n'), [l,r]=time.split(' --> ').map(parse)
    if(+id!==i+1||!(r>l))throw Error('SRT')
    return [i+1,l,r,words.join(' ')]
  })
  if(cues.length!==2324)throw Error('size')
  let start=1
  const windows=parts.map(({Codex:p},j)=>{
    const line=p.lines,end=start+line.length-1
    if(line.some((n,i)=>n!==start+i))throw Error('line')
    const lo=p.shown[0][1]-30000,hi=p.shown.at(-1)[1]+30000
    const ids=cues.filter(([n,l,r])=>n>=start-1&&n<=end+1||l<=hi&&r>=lo).map(x=>x[0])
    if(ids.some((n,i)=>n!==ids[0]+i))throw Error('window')
    start=end+1
    return [ids[0],ids.at(-1)]
  })
  if(start!==2325||windows.reduce((n,[l,r])=>n+r-l+1,0)!==10588)throw Error('coverage')
  return {cues,windows}
}
const check=(ok,why)=>{if(!ok)throw Error(why)}
const equal=(x,y)=>JSON.stringify(x)===JSON.stringify(y)

function seal(x){
 if(x&&typeof x==='object'&&!Object.isFrozen(x)){
   for(const v of Object.values(x))seal(v)
   Object.freeze(x)
 }
 return x
}
function prepare(read,chunk,digest,notes){
 const srt=read('lesson.srt'),table=read('force_read.tsv')
 check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','srt')
 check(digest(table)==='faac20d8a9c2fb3a64f8c6ea94084e22ff3c459b756a39bba9ed89231043048c','markers')
 const reading=notes.index(read,digest)
 check(digest(reading.table)==='57a15cefb7bb4eb26e9cd7b976ef656ab5aa00d578c48a0abb05d70df6706f24','reading routes')
 const parts=seal(frozen(chunk,digest)),{cues,windows}=spans(srt,parts)
 check(parts.every(p=>equal(p.Codex.lines,p['Claude Code'].lines)&&equal(p.Codex.shown,p['Claude Code'].shown)),'sides')
 const raw=srt.trimEnd().split('\n\n')
 const scopes=new Map()
 for(const [i,str] of table.trimEnd().split('\n').slice(1).entries()){
   const [targets,spec,role,interpretation,rejected]=str.split('\t')
   const groups=spec.split(',').map(z=>z.split('-').map(Number))
   const ids=groups.flatMap(([a,b])=>Array.from({length:b-a+1},(_,j)=>a+j))
   const item=seal({line:i+2,targets:targets.split(',').map(Number),groups,role,interpretation,rejected,ids})
   for(const n of item.targets)scopes.set(n,item)
 }
 const full=n=>scopes.get(n)||null
 function validate(n){check(Number.isInteger(n)&&n>=1&&n<=2324,'cue')}
 function take(n,ids){
   const note=full(n)
   const compare=note?note.ids:[n]
   return {source:reading.at(n),note,
      // Only the selected review passage. No silent gap filling.
      passage:compare.map(q=>[q,raw[q-1]]),
      // Keep all responses for the target, even with partial context.
      records:ids.map(i=>{
        const [a,b]=windows[i]
        return {part:i+1,own:parts[i].Codex.lines.includes(n),window:[a,b],
           unavailable:compare.filter(q=>q<a||q>b),answers:parts[i]}
      })}
 }
 const slow=n=>{
   validate(n)
   const ids=[]
   for(let i=0;i<windows.length;i++)if(windows[i][0]<=n&&windows[i][1]>=n)ids.push(i)
   return ids
 }
 function build(){
   const refs=Array.from({length:2325},()=>[])
   for(let i=0;i<windows.length;i++){
     const [l,r]=windows[i]
     for(let n=l;n<=r;n++)refs[n].push(i)
   }
   for(const row of refs)Object.freeze(row)
   return n=>{validate(n);return refs[n]}
 }
 const fast=build(),at=n=>take(n,fast(n))
 const starts=windows.map(x=>x[0]),ends=windows.map(x=>x[1])
 check(starts.every((v,i)=>!i||v>=starts[i-1])&&ends.every((v,i)=>!i||v>=ends[i-1]),'sorting')
 const binary=n=>{
   validate(n)
   let l=0,r=ends.length
   while(l<r){const m=(l+r)>>1;if(ends[m]>=n)r=m;else l=m+1}
   const ids=[]
   while(l<starts.length&&starts[l]<=n)ids.push(l++)
   return ids
 }
 function tests(bytes){
   let records=0,extended=0,payload=0,selected=0,own=0,hole=0
   for(let n=1;n<=2324;n++){
     const x=at(n),list=slow(n)
     check(equal(list,fast(n))&&equal(list,binary(n))&&list.length>0,'lookup')
     check(x.source.words===cues[n-1][3]&&x.source.n===n,'cue text')
     check(x.records.filter(p=>p.own).length===1,'owner')
     for(const rec of x.records){
       check(rec.answers===parts[rec.part-1]&&Object.isFrozen(rec.answers.Codex.lines)&&Object.isFrozen(rec.answers['Claude Code']),'body')
       const [l,r]=rec.window
       const missing=x.passage.map(z=>z[0]).filter(q=>!fast(q).includes(rec.part-1))
       check(l<=n&&n<=r&&equal(rec.unavailable,missing),'visibility')
     }
     records+=list.length
     if(x.note){
       extended++;selected+=list.length
       check(x.note.targets.includes(n),'member')
       if(x.records.find(p=>p.own).unavailable.length)own++
       if(x.records.every(p=>p.unavailable.length))hole++
       const literal=JSON.stringify(x)
       check(literal===JSON.stringify(take(n,list)),'serialization')
       payload+=bytes(literal)
     }
   }
   check(extended===66&&records===10588&&selected===316&&own===3&&hole===2,'scope')
   for(const bad of [0,2325,5.5,'15',false,NaN]){let ok=false;try{at(bad)}catch(e){ok=true}check(ok,'bad cue')}
   const copy=at(2150),literal=JSON.stringify(copy)
   copy.records.pop()
   copy.source.primary.length=0
   copy.passage[0][1]='changed'
   let stopped=0
   for(const act of [()=>copy.note.ids.pop(),()=>copy.records[0].answers.Codex.lines.pop(),()=>copy.records[0].answers['Claude Code'].rules=''])try{act()}catch(e){stopped++}
   check(stopped===3&&JSON.stringify(at(2150))===literal,'write')
   return JSON.stringify({cues:2324,records,extended,selected,own,hole,payload,frozenWriteErrors:stopped,rejected:6},null,2)+'\n'
 }
 function bench(clock,second=false){
   // Both methods read the very same in-memory snapshot. No simulated model costs.
   const order=Array.from({length:2324},(_,i)=>1+(i*953)%2324)
   check(new Set(order).size===2324,'order')
   const seek=(f,n)=>f(n),open=(f,n)=>take(n,f(n)),serialize=(f,n)=>JSON.stringify(take(n,f(n)))
   function sample(f,iterations,op){
     let acc=0
     const start=clock()
     for(let k=0;k<iterations;k++){
       for(const n of order){
         const q=op(f,n)
         if(op===serialize)acc+=q.length
         else if(op===open)acc+=q.source.words.length+q.passage.length+q.records.length+q.records[0].answers.Codex.rules.length+q.records.at(-1).answers['Claude Code'].rules.length
         else acc+=q.length+q[0]+q.at(-1)
       }
     }
     return [clock()-start,acc]
   }
   const rows=[]
   function compare(type,op,it){
     const seq=[]
     for(let i=0;i<12;i++){
       const ref=second?binary:slow
       const tests=i%2?[fast,ref]:[ref,fast]
       const results=tests.map(f=>sample(f,it,op))
       if(i%2)results.reverse()
       check(results[0][1]===results[1][1]&&results.every(x=>x[0]>=0),'benchmark')
       if(i>=2)seq.push(results.map(x=>x[0]))
     }
     const mid=a=>{a.sort((x,y)=>x-y);return (a[4]+a[5])/2}
     rows.push({type,iterations:it,queries:2324*it,ms:seq,median_ms:[mid(seq.map(x=>x[0])),mid(seq.map(x=>x[1]))]})
   }
   compare('addresses',seek,20)
   compare('open views',open,8)
   if(second)compare('open and serialize',serialize,1)
   const start=clock()
   let keys=0
   for(let i=0;i<100;i++)keys+=build()(i+1).length
   check(keys>0,'build')
   return JSON.stringify({order:[second?'binary':'scan','index'],rows,build100ms:clock()-start},null,1)+'\n'
 }
 // Identity and all version checks stay local to this call. No external JSON fragments.
 function writer(){
   const encoded=parts.map(p=>JSON.stringify(p))
   const units=encoded.reduce((a,b)=>a+b.length,0)
   function emit(n){
     const {source,note,passage,records}=at(n)
     const header=JSON.stringify({source,note,passage})
     const rows=records.map(({part,own,window,unavailable,answers})=>{
       check(answers===parts[part-1],'local answer')
       const text=JSON.stringify({part,own,window,unavailable})
       return text.slice(0,-1)+',"answers":'+encoded[part-1]+'}'
     })
     return header.slice(0,-1)+',"records":['+rows.join(',')+']}'
   }
   return {emit,units}
 }
 function writerTest(clock){
   const plain=n=>JSON.stringify(at(n))
   let output=0,rep=0
   const {emit,units}=writer()
   for(let n=1;n<=2324;n++){
     const s=plain(n),t=emit(n)
     check(s===t&&s.indexOf('\\u0000')===-1,'text '+n)
     output+=s.length
     rep+=at(n).records.length
   }
   const sequence=Array.from({length:2324},(_,i)=>1+(i*953)%2324)
   function run(method){
     const begin=clock()
     const f=method==='plain'?plain:method==='warm'?emit:writer().emit
     let count=0
     for(const n of sequence){
       const t=f(n)
       // Force complete strings, not just the lengths of concatenated pieces.
       check(t.indexOf(String.fromCharCode(0))===-1,'NUL')
       count+=t.length
     }
     check(count===output,'length')
     return clock()-begin
   }
   const methods=['plain','warm','fresh'],values=[]
   for(let j=-3;j<12;j++){
     const row=[]
     for(let k=0;k<3;k++){
       const i=(j+3+k)%3
       row[i]=run(methods[i])
     }
     if(j>=0)values.push(row)
   }
   const median=methods.map((_,j)=>{
     const v=values.map(r=>r[j]).sort((a,b)=>a-b)
     return (v[5]+v[6])/2
   })
   return JSON.stringify({queries:2324,rep,output,units,methods,ms:values,median_ms:median},null,1)+'\n'
 }
 return {at,tests,bench,writer,writerTest}
}
module.exports={prepare}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2)
 const file=f=>fs.readFileSync(f,'utf8')
 const x=prepare(f=>file(f==='lesson.srt'?srt:path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),
   s=>crypto.createHash('sha256').update(s).digest('hex'),require('./reading_index.js'))
 process.stdout.write(mode==='writer'?x.writerTest(Date.now):mode==='test'?x.tests(s=>Buffer.byteLength(s)):mode==='bench'?x.bench(Date.now):mode==='binary'?x.bench(Date.now,true):JSON.stringify(x.at(Number(mode)),null,2)+'\n')
}
