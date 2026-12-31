'use strict'
// One local review batch. No persistent answer or digest store.
// Only immutable strings matching inputs actually read in this run can hit.
function scoped(hash,reuse){
 const inputs=new Set(),memo=new Map()
 const counts={reads:0,uniqueStrings:0,requests:0,evaluations:0,hits:0,inputUnits:0,computedUnits:0,keptUnits:0,entries:0}
 function input(s){
   if(typeof s!=='string')throw Error('text input')
   counts.reads++
   inputs.add(s);counts.uniqueStrings=inputs.size
   return s
 }
 function digest(s){
   if(typeof s!=='string')throw Error('text required')
   counts.requests++;counts.inputUnits+=s.length
   if(reuse&&memo.has(s)){
     counts.hits++
     return memo.get(s)
   }
   counts.computedUnits+=s.length;counts.evaluations++
   const value=hash(s)
   if(reuse&&inputs.has(s)){
     memo.set(s,value)
     counts.keptUnits+=s.length;counts.entries++
   }
   return value
 }
 return {input,digest,counts}
}
function run(read,hash,reuse=true){
 const {input,digest,counts}=scoped(hash,reuse)
 const get=f=>input(read(f))
 const srt=get('lecture.srt'),registry=get('../../hq14/accept.tsv')
 const local=f=>get(f),chunk=f=>get(f)
 const paired={pass:require('./paired_pass.js'),all:require('./paired_all.js'),
     context:require('./paired_context.js'),links:require('./paired_links.js')}
 const guard=require('./paired_guard.js')
 const checked=[]
 const match=(name,actual)=>{
   const text=typeof actual==='string'?actual:JSON.stringify(actual,null,2)+'\n'
   if(text!==get(name))throw Error('difference '+name)
   checked.push(name)
 }
 match('paired_guard.txt',guard.exercise(paired,{read:chunk,srt,registry,digest,local}))
 const obs=require('./obs_read.js').examine(local('obs_read.tsv'),srt,chunk,digest)
 ;['obs_read.txt','obs_frames.tsv','obs_speech.tsv'].forEach((name,i)=>match(name,obs[i]))
 for(const [name,lib]of [['modality',require('./modality.js')],['examples',require('./examples.js')]]){
   const x=lib.inspect(srt,local(name+'.tsv'),chunk,digest)
   match(name+'.txt',x.stats)
   match(name+'_parts.tsv',x.table)
 }
 const force=require('./force_read.js').audit(srt,local('force_read.tsv'),registry,chunk,digest)
 match('force_read.txt',force[0]);match('force_scope.tsv',force[1])
 const idx=require('./summary_index.js').open(get,digest)
 const [s,t]=idx.audit()
 match('summary_index.txt',s);match('summary_index.tsv',t)
 const margin=require('./summary_margin.js').build(idx,get('summary_margin.tsv'),digest)
 match('summary_margin.txt',margin.stats)
 const edges=require('./quote_edges.js').build(get,digest)
 match('quote_edges.txt',edges.stats);match('quote_edges_routes.tsv',edges.table)
 return {checked,counts}
}
function controls(hash){
 let rejected=0
 const check=(ok,msg)=>{if(!ok)throw Error(msg)}
 function reject(f){
   try{f()}catch{rejected++;return}
   throw Error('accepted')
 }
 const h=scoped(hash,true),a='ниже',b='выше'
 const x=h.digest(h.input(a))
 const y=h.digest(h.input(b))
 check(x!==y&&x===hash(a)&&y===hash(b),'changed content')
 check(h.digest((' '+a).slice(1))===x&&h.counts.hits===1,'equal content')
 h.digest('temporary');h.digest('temporary')
 check(h.counts.entries===2&&h.counts.hits===1,'transient')
 reject(()=>h.input([]));reject(()=>h.digest({}))
 let attempt=0
 const bad=scoped(s=>{if(!attempt++)throw Error('interrupted');return hash(s)},true)
 reject(()=>bad.digest(bad.input(a)))
 check(bad.counts.entries===0&&bad.digest(a)===x&&attempt===2,'exception')
 const again=scoped(hash,true)
 check(again.digest(again.input(a))===x&&again.counts.hits===0,'lifetime')
 return rejected
}
module.exports={run,controls}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,books,mode]=process.argv.slice(2)
 const hash=s=>crypto.createHash('sha256').update(s).digest('hex')
 const read=n=>fs.readFileSync(n==='lecture.srt'?srt:n==='meta.json'?meta:
   path.join(n.endsWith('.md')?books:n.endsWith('.json')?chunks:__dirname,n),'utf8')
 const result=run(read,hash,mode!=='plain')
 process.stdout.write(JSON.stringify({...result,rejected:controls(hash)},null,2)+'\n')
}
