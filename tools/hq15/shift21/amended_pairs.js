'use strict'
// Explicit addenda to the historical comparisons. No change to the archived decisions or answers.
const release='568773e9ea357663386ead8d90fde025d862dfbae95d9a317c5f18d79b8ec59f'
const check=(v,msg)=>{if(!v)throw Error(msg)}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
function prepare(read,chunk,digest){
 const table=read('amended_pairs.tsv')
 check(digest(table)===release,'version')
 const srt=read('lesson.srt'),raw=srt.trimEnd().split('\n\n')
 const source=require('./amended_read.js').index(read,digest)
 const pairs=require('./paired_all.js').openAll(require('./paired_pass.js').prepare,chunk,srt,
   read('../../hq14/accept.tsv'),read,digest)
 const notes=new Map()
 const links=Array.from({length:2325},()=>[])
 const rows=['id\tfocus\taction\told_count\tcurrent_count\tadded\told_changes\tcurrent_changes\told_missing_A\told_missing_B\tcurrent_missing_A\tcurrent_missing_B']
 const at=n=>source.at(n).amendments
 const touched=ids=>[...new Set(ids.flatMap(n=>at(n).map(z=>z.row)))].sort((a,b)=>a-b)
 const end=n=>n===0||/[.?!]$/.test(raw[n-1])
 const locate=(ids,[a,b])=>ids.filter(n=>n<a||n>b)
 for(const line of table.trimEnd().split('\n').slice(1)){
   const [id,action,scope,comment]=line.split('\t')
   const p=pairs.byId(+id),old=p.selected
   const ids=[]
   for(const range of scope.split(',')){
     const [l,r]=range.split('-').map(Number)
     check(l>=1&&r<=2324&&l<=r&&end(l-1)&&end(r)&&(!ids.length||ids.at(-1)<l),'range '+range)
     for(let n=l;n<=r;n++)ids.push(n)
   }
   const appended=ids.filter(n=>!old.includes(n)),before=touched(old),after=touched(ids)
   check(!notes.has(+id)&&action&&comment&&before.length&&old.every(n=>ids.includes(n)),'scope '+id)
   const missing=p.samples.map(s=>locate(ids,s.window))
   notes.set(+id,{action,comment,ids,appended,missing})
   rows.push([id,p.n,action,old.length,ids.length,appended.length,before.join(','),after.join(','),
     ...p.samples.map(s=>s.missing.length),...missing.map(m=>m.length)].join('\t'))
 }
 for(let id=1;id<=137;id++){
   const p=pairs.byId(id)
   check(notes.has(id)===p.selected.some(n=>at(n).length>0),'coverage '+id)
   for(const n of notes.get(id)?.ids||p.selected)links[n].push(id)
 }
 function byId(id){
   const historical=pairs.byId(id),v=notes.get(id)
   if(!v)return {historical,current:null}
   const revisions=new Map()
   for(const n of v.ids)for(const change of at(n)){
     if(!revisions.has(change.row))revisions.set(change.row,{...change,cues:[]})
     revisions.get(change.row).cues.push(n)
   }
   const current={action:v.action,comment:v.comment,additions:v.appended.slice(),
     source:v.ids.map(n=>[n,raw[n-1]]),outside:v.missing.map(m=>m.slice()),amendments:[...revisions.values()]}
   return {current,historical}
 }
 function find(n){
   check(Number.isInteger(n)&&n>=1&&n<=2324,'cue')
   return links[n].map(id=>({id,added:!pairs.byId(id).selected.includes(n)}))
 }
 return {byId,find,table:rows.join('\n')+'\n'}
}
function test(read,chunk,digest){
 const q=prepare(read,chunk,digest),raw=read('lesson.srt').trimEnd().split('\n\n')
 const inverse=Array.from({length:2325},()=>[]),added=new Set()
 const ids=[],direct=[],unchanged=[],revisions=new Set()
 let count=0,loss=0,visible=0,frozen=0,reject=0
 function bad(fn){try{fn()}catch(e){reject++;return}throw Error('accepted')}
 for(let id=1;id<=137;id++){
   const out=q.byId(id),{historical:p,current:v}=out
   const stable=JSON.stringify(out)
   const list=v?v.source:p.selected.map((n,i)=>[n,p.source[i]])
   for(const [n,text]of list){
     check(text===raw[n-1],'source')
     inverse[n].push({id,added:!p.selected.includes(n)})
   }
   if(v){
     ids.push(id)
     if(v.amendments.some(x=>x.cues.includes(p.n)))direct.push(id)
     if(!v.additions.length)unchanged.push(id)
     count+=v.additions.length
     for(const n of v.additions)added.add(n)
     for(const r of v.amendments)revisions.add(r.row)
     check(same(v.source.filter(([n])=>!v.additions.includes(n)).map(x=>x[1]),p.source),'text')
     for(const [j,s]of p.samples.entries()){
       check(same(s.missing,v.outside[j].filter(n=>p.selected.includes(n))),'missing')
       for(const n of v.additions){
         const seen=s.window[0]<=n&&n<=s.window[1]
         check(seen!==v.outside[j].includes(n),'availability')
         if(seen)visible++;else loss++
       }
     }
     v.amendments[0].cues.length=0;v.additions.push(1);v.source[0][1]='changed';v.outside.pop()
   }
   bad(()=>p.source.pop());frozen++
   check(JSON.stringify(q.byId(id))===stable,'mutable')
 }
 for(let n=1;n<=2324;n++){
   const z=q.find(n)
   check(same(z,inverse[n]),'reverse')
   if(z.length)z[0].id=0
   check(same(q.find(n),inverse[n]),'repeat')
 }
 for(const n of [0,138,null,'99',1.1])bad(()=>q.byId(n))
 for(const n of [0,2325,1.1,'1'])bad(()=>q.find(n))
 for(const f of ['amended_pairs.tsv','amended_read.tsv','paired05.tsv','resume17.md','gap30_review.md'])
   bad(()=>prepare(n=>read(n)+(n===f?' ':''),chunk,digest))
 check(ids.length===19&&count*2===loss+visible&&frozen===137,'total')
 return [JSON.stringify({total:137,ids,direct,unchanged,routes:revisions.size,added:count,unique:added.size,
   visible,outside:loss,reverse:2324,rejected:reject,table:digest(q.table)},null,2)+'\n',q.table]
}
module.exports={prepare,test}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2),file=f=>fs.readFileSync(f,'utf8')
 const args=[f=>file(f==='lesson.srt'?srt:path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),
   s=>crypto.createHash('sha256').update(s).digest('hex')]
 if(mode==='test'||mode==='table')process.stdout.write(test(...args)[mode==='table'?1:0])
 else{
   const q=prepare(...args)
   process.stdout.write(JSON.stringify(mode.startsWith('cue:')?q.find(+mode.slice(4)):q.byId(+mode),null,2)+'\n')
 }
}
