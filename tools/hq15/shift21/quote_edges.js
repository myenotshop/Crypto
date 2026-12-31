'use strict'
// Reversible presentation only. Never extend or mutate the speaker's stored evidence.
const pins={
  "force_read.tsv": "faac20d8a9c2fb3a64f8c6ea94084e22ff3c459b756a39bba9ed89231043048c",
  "examples.tsv": "215a07e68be2a6ed477448ae485977559c7be7b036ae6f263f3a7f4c8761dc59",
  "modality.tsv": "5bb5206bb31d32a58c8ceb6e66467c8764695467132ac6470b465e6e2a349057",
  "rules_read.tsv": "31292c9ad488edb0a440ebe35e1a9f5796873f3b197aa90da4acadb0f5e2bf77",
  "gaps_read.tsv": "7abb935903f916edaaddfc4c239d9da2977c5326591b613bc0fa856c1375b37e",
  "obs_read.tsv": "9f52a700e46affd09d7e06cbe0ee4462efcbeec782ee086a4f389b5f8c4b302c",
  "paired01.tsv": "5de37a9fe6a0f187346aa2c6c9f31f708ef078c8974158d77a62f1e7ba4ea398",
  "paired02.tsv": "15da2f05d5f7f1b52e2851148fbf8abdb31269392bd59b451bef1086dc2eda20",
  "paired03.tsv": "9a7fc0869b0474f7e377ec31c2f4718828104a9bb8651a89c54b260b87a53602",
  "paired04.tsv": "ec9cebf5cb17c6b7bfa3a6439f00f0a3a598292fbd05ab25fd4975c2fc26a0c6",
  "paired05.tsv": "4fb2271d3fefae70e25d393530b67a40eaf881bb8e26b953196af154bb3a5c97",
  "quote_edges.tsv": "6e6ac7b56bfd7c6b49a055a52fa0b06c0de2e1689bf530d3122e29367338498a",
  "lecture.srt": "1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c"
}
const check=(v,msg)=>{if(!v)throw Error(msg)}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const copy=x=>JSON.parse(JSON.stringify(x))
const pack=a=>a.join(',')||'-'
function build(read,digest){
 const input={}
 for(const [name,hash]of Object.entries(pins)){
   const s=read(name)
   check(digest(s)===hash,name)
   input[name]=s
 }
 const rows=f=>input[f].trimEnd().split('\n').slice(1).map(x=>x.split('\t'))
 const note=new Map(rows('quote_edges.tsv').map(([add,role,comment])=>[add,{add,role,comment}]))
 const srt=input['lecture.srt'].trimEnd().split('\n\n')
 check(srt.length===2324&&srt.every((s,i)=>s.startsWith(i+1+'\n')),'srt')
 const ends=n=>n===0||/[.?!]$/u.test(srt[n-1])
 const ids=(l,h)=>Array.from({length:h-l+1},(_,k)=>l+k)
 // Independent lookup of containing sentences by a forward partition.
 let start=1
 const sentences=[]
 for(let n=1;n<=srt.length;n++){
   if(ends(n)){
     for(let j=start;j<=n;j++)sentences[j]=[start,n]
     start=n+1
   }
 }
 check(start===2325,'end')
 const entries=new Map(),seen=new Set(),added=new Set(),byFile={}
 const table=['ref\tid\tinitial\tdisplay\tadded\tnotes']
 let touched=0,runs=0,before=0,after=0,edits=0,negative=0,empty=0,already=0
 for(const f of Object.keys(input).filter(f=>f.endsWith('.tsv')&&f!=='quote_edges.tsv')){
   const header=input[f].split('\n')[0].split('\t')
   const k=header.findIndex(s=>['srt','context','read'].includes(s))
   check(k>=0,'field')
   const stats=byFile[f]={rows:0,empty:0,changed:0,cuts:0}
   for(const [i,row]of rows(f).entries()){
     const ref=f+'#L'+(i+2),id=row[0],initial=row[k],orig=new Set(),display=new Set(),changes=[]
     const detail=[]
     stats.rows++
     if(initial==='-'){empty++;stats.empty++}
     for(const span of initial==='-'?[]:initial.split(',')){
       runs++
       const [a,b]=span.split('-').map(Number)
       check(1<=a&&a<=b&&b<=srt.length,'range')
       const numbers=ids(a,b)
       for(const n of numbers){
         check(!orig.has(n),'overlap')
         orig.add(n)
         const [x,y]=sentences[n]
         for(let k=x;k<=y;k++)display.add(k)
       }
       let l=a,h=b
       while(!ends(l-1))l--
       while(!ends(h))h++
       check(l===sentences[a][0]&&h===sentences[b][1],'sentence')
       const delta=[]
       if(l<a)delta.push('L'+l+'-'+(a-1))
       if(h>b)delta.push('R'+(b+1)+'-'+h)
       if(delta.length){stats.cuts++;touched++}
       for(const key of delta){
         check(note.has(key),'unclassified '+key)
         seen.add(key)
         changes.push(key)
       }
       detail.push({span,expanded:l+'-'+h,edits:delta.map(key=>note.get(key))})
     }
     if(changes.length)stats.changed++
     edits+=changes.length
     const nums=[...display].sort((a,b)=>a-b)
     const bonus=nums.filter(n=>!orig.has(n))
     if(changes.length&&!bonus.length)already++
     for(const n of bonus)added.add(n)
     before+=orig.size;after+=nums.length
     const blocks=[]
     for(const n of nums){
       if(n!==blocks.at(-1)?.last+1)blocks.push({first:n,last:n-1,records:[]})
       const g=blocks.at(-1)
       g.last=n
       g.records.push({n,added:!orig.has(n),source:srt[n-1]})
     }
     const displayText=pack(blocks.map(x=>x.first+'-'+x.last))
     const entry={ref,id,initial,detail,display:displayText,bonus,blocks}
     const verify=x=>{
       const records=x.blocks.flatMap(g=>g.records)
       return same(records.map(v=>v.n),nums)&&same(records.filter(v=>!v.added).map(v=>v.n),[...orig].sort((a,b)=>a-b))&&
         records.every(v=>v.source===srt[v.n-1])&&same(x.bonus,bonus)&&same(x.detail,detail)&&
         x.blocks.every(g=>ends(g.first-1)&&ends(g.last)&&same(g.records.map(v=>v.n),ids(g.first,g.last)))
     }
     check(verify(entry),'reversible')
     for(const [block,g]of blocks.entries()){
       for(const [j,r]of g.records.entries()){
         if(!r.added)continue
         const test=x=>{check(!verify(x),'mutation');negative++}
         for(const change of [null,{...r,added:false},{...r,source:r.source+'!'}]){
           const v=g.records.slice()
           if(change)v[j]=change
           else v.splice(j,1)
           const gs=blocks.slice()
           gs[block]={...g,records:v}
           test({...entry,blocks:gs})
         }
       }
     }
     entries.set(ref,entry)
     if(changes.length)table.push([ref,id,initial,displayText,pack(bonus),pack(changes)].join('\t'))
   }
 }
 check(seen.size===note.size&&note.size===56,'orphan')
 function lookup(key){
   check(entries.has(key),'unknown record')
   return copy(entries.get(key))
 }
 for(const [ref,sample]of entries){
   const result=lookup(ref)
   result.blocks.length=0
   result.bonus.push(0)
   if(result.detail.length&&result.detail[0].edits.length)result.detail[0].edits[0].comment='?'
   check(same(lookup(ref),sample),'alias')
 }
 const t=table.join('\n')+'\n'
 return {lookup,table:t,stats:{rows:entries.size,empty,runs,cuts:touched,editedRows:table.length-1,already,
    edges:edits,distinctEdges:seen.size,before,after,extra:after-before,distinctExtra:added.size,
    rejected:negative,byFile,table:digest(t)}}
}
module.exports={build}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,mode]=process.argv.slice(2)
 const x=build(f=>fs.readFileSync(f==='lecture.srt'?srt:path.join(__dirname,f),'utf8'),
   s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(mode==='table'?x.table:JSON.stringify(mode===undefined?x.stats:x.lookup(mode),null,2)+'\n')
}
