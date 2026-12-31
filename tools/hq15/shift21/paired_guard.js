'use strict'
// Run on disposable in-memory snapshots. Never change fixtures or archive files.
function exercise(libs,input){
 const {pass,all,context,links}=libs
 const {read,srt,registry,digest,local}=input
 const must=(ok,msg)=>{if(!ok)throw Error(msg)}
 const engine=pass.prepare(read,srt,registry,digest)
 const p=all.openAll(pass.prepare,read,srt,registry,local,digest)
 const q=context.expand(p,read,srt,local('reading_index.tsv'),digest)
 const h=links.index(read,local,digest,p)
 const direct=()=>engine.test(local('paired02.tsv'),31,60,'open')[9]
 const ids=Array.from({length:137},(_,i)=>i+1)
 const pairs=h.table.trimEnd().split('\n').slice(1).map(line=>line.split('\t').slice(0,2))
 const byId=()=>ids.map(i=>p.byId(i))
 const supplements=()=>ids.map(i=>q.lookup(i))
 const byCue=()=>pairs.map(([s,n])=>h.lookup(s,+n))
 const readAll=()=>[direct(),byId(),supplements(),byCue()]
 const encode=xs=>xs.map(x=>JSON.stringify(x))
 const baseline=encode(readAll())
 const address=baseline.map(s=>digest(s))
 const names=['paired_all.txt','paired_context.txt','paired_context.tsv','paired_links.txt','paired_links.tsv']
 const checks=[p.stats,q.summary,q.table,h.stats,h.table]
 must(checks.every((x,i)=>(typeof x==='string'?x:JSON.stringify(x,null,2)+'\n')===local(names[i])),'protocol')
 let shared=0
 const values=byId()
 for(let i=0;i<137;i++)for(let j=i+1;j<137;j++)for(let side=0;side<2;side++)
   if(values[i].records[side]===values[j].records[side])shared++
 const changes=[]
 // Restore after each test to avoid affecting any later observation.
 function attempt(name,field,get){
   const before=get()
   const prior=JSON.stringify(before)
   const [where,key,newValue]=field(before)
   const old=where[key]
   must(old!==undefined&&old!==newValue,'fixture')
   const applied=Reflect.set(where,key,typeof old==='string'?old+'§':newValue)
   let changed
   try{changed=JSON.stringify(get())!==prior}
   finally{if(applied)must(Reflect.set(where,key,old),'restore')}
   must(JSON.stringify(get())===prior,'recovered')
   changes.push([name,applied,changed])
 }
 attempt('open.rules',z=>[z.records[1],'rules','changed'],direct)
 attempt('id.note',z=>[z,'reading','changed'],()=>p.byId(40))
 attempt('id.window',z=>[z.samples[0].window,0,0],()=>p.byId(40))
 attempt('id.srt',z=>[z.source,0,'changed'],()=>p.byId(40))
 attempt('id.anchor',z=>[z.records[0].shown[0],0,-1],()=>p.byId(40))
 attempt('scope.body',z=>[z.supplemental.A43,'observations','changed'],()=>q.lookup(18))
 attempt('scope.base',z=>[z.review.records[1],'gaps','changed'],()=>q.lookup(18))
 attempt('link.address',z=>[z.all[0],1,-1],()=>h.lookup('A',801))
 attempt('link.episodes',z=>[z.episodes,0,-1],()=>h.lookup('B',801))
 attempt('link.archive',z=>[z.answers[120],'rules','changed'],()=>h.lookup('A',801))
 attempt('result.summary',z=>[z,'anchors',-1],()=>p.stats)
 attempt('result.Extra',z=>[z.extra,0,-1],()=>q.summary)
 attempt('result.count',z=>[z.stats[0],'total',-1],()=>h.stats)
 const seen=new WeakSet()
 let total=0,unlocked=0
 function inspect(z){
   if(!z||typeof z!=='object'||seen.has(z))return
   seen.add(z)
   total++
   if(!Object.isFrozen(z))unlocked++
   for(const v of Object.values(z))inspect(v)
 }
 const batch=readAll()
 inspect(batch[0])
 for(const v of batch.slice(1))for(const x of v)inspect(x)
 for(const x of [...checks,p.find(801),p,q,h,engine])inspect(x)
 must(encode(batch).every((s,i)=>s===baseline[i]),'after changes')
 return {hash:address,ids:ids.length,queries:pairs.length,shared,changed:changes.filter(x=>x[2]).length,
   edits:changes,seen:total,unlocked}
}
module.exports={exercise}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [input,meta,chunks]=process.argv.slice(2)
 const file=f=>fs.readFileSync(f,'utf8'),local=f=>file(path.join(__dirname,f))
 const digest=s=>crypto.createHash('sha256').update(s).digest('hex')
 const cache=new Map(),read=f=>{
   if(!cache.has(f))cache.set(f,file(f==='meta.json'?meta:path.join(chunks,f)))
   return cache.get(f)
 }
 const result=exercise({pass:require('./paired_pass.js'),all:require('./paired_all.js'),
   context:require('./paired_context.js'),links:require('./paired_links.js')},
   {read,srt:file(input),registry:local('../../hq14/accept.tsv'),digest,local})
 const expected=[
  "17ad28162079df2d95c475040ec8b6be24867362e83524a7276c455bd8ccb476",
  "5221621dd541a01b89ed8f2b78423510fa123fcdb2ab574efc04c0a07f2dbbd4",
  "5b9d3857d7cb8b7e646e390d8d26cb4043d6cadc4c0c875f8029cf5d8ea7663f",
  "6c1adaf963cb415ad8e33c26f3589c7c8e46076cf4ffbfbbe9510132aa92f658"
]
 if(result.unlocked||result.changed||result.edits.some(x=>x[1])||
   JSON.stringify(result.hash)!==JSON.stringify(expected))throw Error('snapshot')
 process.stdout.write(JSON.stringify(result,null,2)+'\n')
}
