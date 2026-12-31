'use strict'
const {lock}=require('./paired_pass.js')
// Read-only index. The editorial text is frozen separately from structural tests.
const hashes={
  "paired01.tsv": "5de37a9fe6a0f187346aa2c6c9f31f708ef078c8974158d77a62f1e7ba4ea398",
  "paired01_src.tsv": "47fa2e736717f03173eab809a0f1decb761c4bfe718353ffc578bbee44aa0861",
  "paired01.txt": "3227e7d10ad95780b183445192056c4b88ce8118215fd7fe7d6b0d8a7cbd2c00",
  "paired02.tsv": "15da2f05d5f7f1b52e2851148fbf8abdb31269392bd59b451bef1086dc2eda20",
  "paired02_src.tsv": "92088807fa23d5b50873b69911ff4fb73185683e6b972c8da9331128a3416861",
  "paired02.txt": "d818490c4d47ca31e17f1d702ea54b450f1b5261d0ae2f265e7eaac04fb1384b",
  "paired03.tsv": "9a7fc0869b0474f7e377ec31c2f4718828104a9bb8651a89c54b260b87a53602",
  "paired03_src.tsv": "52b07e854a03823801874603547a5b69a02838a8c96355927dd9cde07a7460c5",
  "paired03.txt": "76fa08fd56109641e4054a269e03f1ea6db9103c7b810260f76293c9848789e6",
  "paired04.tsv": "ec9cebf5cb17c6b7bfa3a6439f00f0a3a598292fbd05ab25fd4975c2fc26a0c6",
  "paired04_src.tsv": "2b4bcfb4f1226ed953bd858b0de03a8b2d34eb2d21c80755f330b51459047048",
  "paired04.txt": "69971b300c858b9dedf6b5150635b084b107b0bc53b7052e67e62384fa342120",
  "paired05.tsv": "4fb2271d3fefae70e25d393530b67a40eaf881bb8e26b953196af154bb3a5c97",
  "paired05_src.tsv": "6908f401fdde18bb75c6b101cbcf776b214fd3f025bbb73216eff61727579746",
  "paired05.txt": "9d30f9a89741f90055f024c43041a18fc3563ec6e30c96d38d720ac1326229a8"
}
function checked(f,body,digest){
 if(!Object.hasOwn(hashes,f)||typeof body!=='string'||digest(body)!==hashes[f])throw Error('version '+f)
 return body
}
function openAll(prepare,read,srt,registry,notes,digest){
 const input=Object.fromEntries(Object.keys(hashes).map(f=>[f,checked(f,notes(f),digest)]))
 const pass=prepare(read,srt,registry,digest)
 function merge(suffix){
   let head,joined=[]
   for(let i=1;i<=5;i++){
     const [h,...data]=input['paired0'+i+suffix].trimEnd().split('\n')
     if(i>1&&h!==head)throw Error('header')
     head=h
     joined=joined.concat(data)
   }
   return [head,...joined].join('\n')+'\n'
 }
 const table=merge('.tsv')
 if(pass.test(table,1,137,'table')!==merge('_src.tsv'))throw Error('addresses')
 const summary=JSON.parse(pass.test(table,1,137))
 const all=lock(pass.test(table,1,137,'open'))
 let start=1,negative=0
 for(let i=1;i<=5;i++){
   const f='paired0'+i,proof=input[f+'.txt'],{from,to,rejected}=JSON.parse(proof)
   if(from!==start||pass.test(input[f+'.tsv'],from,to)!==proof)throw Error('proof '+i)
   start=to+1
   negative+=rejected
 }
 if(start!==138||summary.rejected!==negative)throw Error('bounds')
 function byId(id){
   if(!Number.isInteger(id)||id<1||id>137||all[id-1].id!==id)throw Error('id')
   return all[id-1]
 }
 const hits=Array.from({length:2325},()=>[])
 const conflicts=[],far=[],both=[],one=[],neither=[]
 let absent=0,off=0,focusOutside=0,altered=0
 const count=(items)=>new Set(items).size
 const labels={}
 for(let i=1;i<=137;i++){
   const z=byId(i)
   if(z.state==='расхождение')conflicts.push(i)
   if(!z.samples.every(x=>x.own))focusOutside++
   if(z.selected.some(n=>n<z.episode[0]||n>z.episode[1]))far.push(i)
   for(const n of z.selected)hits[n].push(z.id)
   const included=z.samples.filter(x=>x.missing.length===0).length
   ;[neither,one,both][included].push(i)
   for(const [j,x] of z.samples.entries()){
     if(x.missing.length)absent+=x.missing.length
     if(!(x.key in z.records[j]))throw Error('key')
     if([...z.records[j][x.key]].slice(...x.bounds).join('')!==x.quote)throw Error('excerpt')
     if(!x.own)off++
   }
   labels[z.state]??=[0,0,0]
   labels[z.state][included]++
 }
 if(neither.length*2+one.length!==summary.incompleteWindows)throw Error('sum')
 if(off!==summary.quotes-summary.owner[0]-summary.owner[1])throw Error('owner')
 function find(n){
   if(!Number.isInteger(n)||n<1||n>2324)throw Error('cue')
   return lock(hits[n].map(id=>{
     const z=byId(id)
     return {id,focus:n===z.n,inEpisode:n>=z.episode[0]&&n<=z.episode[1],
       visible:z.samples.map(x=>!x.missing.includes(n)),state:z.state}
   }))
 }
 let distinct=0,shared=0,returns=0
 for(let n=1;n<=2324;n++){
   const refs=find(n)
   if(refs.length)distinct++
   if(refs.length>1)shared++
   returns+=refs.length
   if(refs.map(x=>x.id).join()!==all.filter(z=>z.selected.includes(n)).map(z=>z.id).join())throw Error('reverse')
 }
 if(returns!==summary.refs||count(all.map(x=>x.n))!==137)throw Error('refs')
 function reject(fn){
   try{fn()}catch{altered++;return}
   throw Error('unexpected success')
 }
 for(const f of Object.keys(hashes)){
   reject(()=>checked(f,input[f]+' ',digest))
   reject(()=>checked(f,input[f].slice(0,-1),digest))
   reject(()=>checked(f,input[f].replace(/[^\s]/u,'?'),digest))
 }
 for(const v of [0,-1,0.5,NaN,Infinity,'1',null,undefined]){reject(()=>byId(v));reject(()=>find(v))}
 reject(()=>byId(138));reject(()=>find(2325))
 const stats={...summary,uniqueCues:distinct,sharedCues:shared,outsidePrimary:off,idsOutsidePrimary:focusOutside,
   crossEpisode:far.length,missingWithRepeats:absent,bothComplete:both.length,oneComplete:one,neitherComplete:neither,
   byCompleteSides:labels,conflicts,rejectedFileOrArgument:altered}
 return lock({byId,find,stats})
}
module.exports={openAll}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,query,...extra]=process.argv.slice(2)
 if(extra.length||query!==undefined&&!/^(cue:)?[1-9]\d*$/.test(query))throw Error('use [ID|cue:N]')
 const read=f=>fs.readFileSync(f,'utf8'),local=f=>read(path.join(__dirname,f))
 const index=openAll(require('./paired_pass.js').prepare,f=>read(f==='meta.json'?meta:path.join(chunks,f)),
   read(srt),local('../../hq14/accept.tsv'),local,s=>crypto.createHash('sha256').update(s).digest('hex'))
 const value=query===undefined?index.stats:query.startsWith('cue:')?index.find(Number(query.slice(4))):index.byId(Number(query))
 process.stdout.write(JSON.stringify(value,null,2)+'\n')
}
