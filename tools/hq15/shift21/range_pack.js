'use strict'
// In memory only. Same v2 snapshot and review as amended_read. No cross-lesson state.
const check=(v,m)=>{if(!v)throw Error(m)}
function prepare(read,chunk,hash){
 const archive=require('./archive_query.js').prepare(read,chunk,hash,require('./amended_read.js'))
 const all=Array.from({length:2324},(_,i)=>i+1)
 const revised=all.filter(n=>archive.at(n).source.amendments.length>0)
 check(revised.length===186,'revision')
 function validate(ids){
   check(Array.isArray(ids)&&ids.length>0&&ids.length<=2324,'size')
   for(const n of ids)check(Number.isInteger(n)&&n>=1&&n<=2324,'cue')
 }
 function make(ids){
   validate(ids)
   const pool=new Map(),rows=[]
   for(const n of ids){
     const {source,note,passage,records}=archive.at(n)
     const local=[]
     for(const {part,own,window,unavailable,answers}of records){
       if(pool.has(part))check(pool.get(part)===answers,'mixed')
       else pool.set(part,answers)
       local.push({part,own,window,unavailable})
     }
     rows.push({source,note,passage,records:local})
   }
   return {answers:[...pool],rows}
 }
 function pack(ids){return JSON.stringify(make(ids))}
 function writer(){
   const cached=new WeakMap()
   return ids=>{
     const {answers,rows}=make(ids)
     const texts=answers.map(([part,body])=>{
       if(!cached.has(body))cached.set(body,JSON.stringify(body))
       return '['+part+','+cached.get(body)+']'
     })
     return '{"answers":['+texts.join(',')+'],"rows":'+JSON.stringify(rows)+'}'
   }
 }
 // Internal round trip only. An outside string must match a fresh view of the trusted sources.
 function decode(text){
   const value=JSON.parse(text),answers=new Map(value.answers)
   check(answers.size===value.answers.length,'duplicate')
   return value.rows.map(({source,note,passage,records})=>({source,note,passage,
     records:records.map(x=>{
       check(answers.has(x.part),'missing')
       return {...x,answers:answers.get(x.part)}
     })}))
 }
 function unpack(ids,text){
   check(text===pack(ids),'different')
   // Only reusable as a read-only view. All fields belong to this call, not the index.
   const seen=new Set()
   function freeze(obj){
     if(obj&&typeof obj==='object'&&!seen.has(obj)){
       seen.add(obj)
       for(const val of Object.values(obj))freeze(val)
       Object.freeze(obj)
     }
     return obj
   }
   return freeze(decode(text))
 }
 const cases={one:[2120],question:[2117,2118,2119,2120,2121,2150,2151],change:revised,
    repeat:[2150,2120,2150,2120,632,1697,2120],all}
 function test(bytes){
   const stats={},cached=writer(),expandedWriter=archive.writer()
   let equal=0,rejected=0
   function bad(fn){try{fn()}catch(e){rejected++;return}throw Error('accepted')}
   for(const [name,ids]of Object.entries(cases)){
     const text=pack(ids),rows=unpack(ids,text)
     check(rows.length===ids.length&&text===cached(ids)&&text===cached(ids),'length')
     let expanded=2+ids.length-1,refs=0
     const unique=new Set()
     for(const [i,n]of ids.entries()){
       const t=JSON.stringify(rows[i])
       check(t===JSON.stringify(archive.at(n))&&t===expandedWriter.emit(n),'round trip '+n)
       equal++;expanded+=bytes(t)
       for(const r of rows[i].records){
         refs++;unique.add(r.part)
         check(Object.isFrozen(r.answers.Codex.lines)&&Object.isFrozen(r.answers['Claude Code'].shown),'frozen')
       }
     }
     stats[name]={cues:ids.length,refs,unique:unique.size,expanded,packed:bytes(text)}
     bad(()=>{rows[0].records[0].answers.Codex.rules='changed'})
     bad(()=>rows[0].source.primary.shift())
   }
   const ids=cases.question,text=pack(ids)
   for(const op of [
     v=>{v.answers.pop()},v=>{v.answers.push(v.answers[0])},v=>{v.answers.reverse()},
     v=>{v.answers[0][1].Codex.rules=v.answers[0][1]['Claude Code'].rules},
     v=>{v.rows[3].source.amendments=[]},v=>{v.rows[0].passage.pop()},
     v=>{v.rows.at(-2).records[0].unavailable=[]},
     v=>{v.rows[0].records[0].part++},v=>{v.rows.reverse()}
   ]){
     const value=JSON.parse(text)
     op(value)
     const changed=JSON.stringify(value)
     check(changed!==text,'control')
     bad(()=>unpack(ids,changed))
   }
   for(const badIds of [[],[0],[1,2325],[1,'2150'],[NaN],new Array(1),null])bad(()=>pack(badIds))
   bad(()=>unpack(ids.slice().reverse(),text))
   check(text===pack(ids),'repeat')
   return JSON.stringify({equal,rejected,stats,exampleHash:hash(text)},null,2)+'\n'
 }
 function bench(now){
   const expanded=archive.writer(),cached=writer()
   const measures={}
   for(const [name,reps]of [['one',200],['question',30],['change',2],['all',1]]){
     const ids=cases[name],counts=[null,null,null],samples=[]
     for(let step=-3;step<9;step++){
       const pair=[]
       for(let j=0;j<3;j++){
         const m=(j+step+3)%3
         let units=0
         const start=now()
         for(let r=0;r<reps;r++){
           if(m===0){
             units+=2+ids.length-1
             for(const n of ids){
               const t=expanded.emit(n)
               check(t.indexOf('\u0000')<0,'nul');units+=t.length
             }
           }else{
             const t=m===1?pack(ids):cached(ids)
             check(t.indexOf('\u0000')<0,'nul');units+=t.length
           }
         }
         pair[m]=now()-start
         check(counts[m]===null||counts[m]===units,'size');counts[m]=units
       }
       if(step>=0)samples.push(pair)
     }
     check(counts[1]===counts[2],'compact sizes')
     const median=[0,1,2].map(i=>{
       const series=samples.map(s=>s[i]).sort((a,b)=>a-b)
       return series[4]/reps
     })
     measures[name]={reps,samples,median}
   }
   return JSON.stringify({units:'ms per sample; median divided by reps',methods:['expanded warm','packed','packed warm'],measures},null,1)+'\n'
 }
 return {pack,unpack,writer,test,bench}
}
module.exports={prepare}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode,...ids]=process.argv.slice(2),file=f=>fs.readFileSync(f,'utf8')
 const x=prepare(f=>file(f==='lesson.srt'?srt:path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),
   s=>crypto.createHash('sha256').update(s).digest('hex'))
 if(mode==='test')process.stdout.write(x.test(s=>Buffer.byteLength(s)))
 else if(mode==='bench')process.stdout.write(x.bench(()=>Number(process.hrtime.bigint())/1e6))
 else if(mode==='cues')process.stdout.write(x.pack(ids.map(Number)))
 else throw Error('use test, bench or cues N ...')
}
