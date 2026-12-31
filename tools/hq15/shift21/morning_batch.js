'use strict'
// Internal compact view of verified teacher data. No external packets or client calls.
// The source selector, object identities and dictionary are confined to this snapshot.
const {lock}=require('./paired_pass.js')
const check=(v,m)=>{if(!v)throw Error(m)}
const json=JSON.stringify
const all=Array.from({length:2324},(_,i)=>i+1)
function valid(ns){
 check(Array.isArray(ns)&&ns.length>0&&ns.length<=2324,'length')
 for(const n of ns)check(Number.isInteger(n)&&n>=1&&n<=2324,'cue')
}
function prepare(read,chunk,digest){
 const v=require('./morning_read.js').prepare(read,chunk,digest)
 const historical=v.stats.base
 const revised=all.filter(n=>v.at(n).updates.length)
 const query=all.filter(n=>v.at(n).questions.length)
 const cases={single:[2120],twice:[2119,2120,2119,1609,1639,1640,1645,1647,2036,2044,2150,2166],revised,query,all}
 check(revised.length===529&&query.length===1149,'source')
 function view(ns){
    valid(ns)
    const dictionary=[],seen=new Map()
    function ref(o){
       check(Object.isFrozen(o),'mutable object')
       if(!seen.has(o)){seen.set(o,dictionary.length);dictionary.push(o)}
       return seen.get(o)
    }
    const rows=[]
    for(const n of ns){
       const {current,historyAt,history}=v.at(n,true)
       const {original,supplement}=history
       const {speech,links,reports,answers}=original
       check(historyAt===historical&&n===current.n&&n===speech.n,'versions')
       const {amendments,primary,review,mention}=speech
       const now={...current,updates:current.updates.map(ref)}
       const source={amendments,primary,review,mention}
       rows.push({now,source,links,reports:reports.map(ref),answers:Object.entries(answers).map(([k,s])=>[k,ref(s)]),
         extra:supplement===null?null:ref(supplement)})
    }
    return {historical,dictionary,rows}
 }
 function pack(ns){return json(view(ns))}
 function compactWriter(){
    const memo=new WeakMap()
    return ns=>{
       const {historical,dictionary,rows}=view(ns)
       const saved=dictionary.map(x=>{
          if(!memo.has(x))memo.set(x,json(x))
          return memo.get(x)
       })
       return '{"historical":'+json(historical)+',"dictionary":['+saved.join(',')+'],"rows":'+json(rows)+'}'
    }
 }
 function visit(x){
    const get=i=>{check(Number.isInteger(i)&&i>=0&&i<x.dictionary.length,'ref');return x.dictionary[i]}
    return x.rows.map(r=>{
       const current={...r.now,updates:r.now.updates.map(get)}
       const {n,stamp,words}=current
       const speech={n,stamp,words,...r.source}
       const original={speech,links:r.links,reports:r.reports.map(get),answers:Object.fromEntries(r.answers.map(([k,i])=>[k,get(i)]))}
       return {current,historyAt:x.historical,history:{original,supplement:r.extra===null?null:get(r.extra)}}
    })
 }
 function unpack(ns,s){
    check(typeof s==='string'&&s===pack(ns),'not this snapshot or request')
    return lock(visit(JSON.parse(s)))
 }
 function test(bytes){
    const result={},write=compactWriter()
    let failures=0,checked=0
    const reject=f=>{try{f()}catch{failures++;return}throw Error('accepted')}
    for(const [name,ns] of Object.entries(cases)){
       const t=pack(ns)
       check(t===write(ns)&&t===write(ns),'writer')
       const back=unpack(ns,t)
       let size=ns.length+1,appearances=0
       for(const [i,n]of ns.entries()){
          const obj=v.at(n,true),a=json(obj)
          check(a===json(back[i]),'view '+n)
          const {original,supplement}=obj.history
          appearances+=obj.current.updates.length+original.reports.length+Object.keys(original.answers).length+Number(!!supplement)
          size+=bytes(a)
          checked++
       }
       const d=JSON.parse(t)
       result[name]={cues:ns.length,occurrences:appearances,unique:d.dictionary.length,bytesBefore:size,bytesAfter:bytes(t)}
       reject(()=>back[0].history.original.speech.primary.pop())
       reject(()=>{back[0].current.words='changed'})
       reject(()=>{Object.values(back[0].history.original.answers)[0].rules='changed'})
       if(name==='twice'){
          check(back[0].history.original.reports[0]===back[2].history.original.reports[0],'identity')
          reject(()=>unpack(ns.slice().reverse(),t))
          for(const mutate of [p=>p.rows.reverse(),p=>p.rows[0].reports.pop(),p=>p.rows[0].answers.reverse(),
               p=>p.rows[0].now.updates.pop(),p=>p.dictionary.reverse(),p=>p.dictionary.pop(),p=>p.historical='changed']){
             const alt=JSON.parse(t);mutate(alt);reject(()=>unpack(ns,json(alt)))
          }
       }
    }
    for(const ns of [null,[],[1.2],['1'],[2325],[0],[NaN],[false],Array(1),all.concat(1)])reject(()=>pack(ns))
    return json({result,checked,failures},null,2)+'\n'
 }
 function bench(now){
    const results={},reps={twice:13,revised:1,all:1}
    const write=compactWriter()
    for(const [k,r]of Object.entries(reps)){
       const ns=cases[k],size=[],samples=[]
       // Same full JSON sequence including brackets and commas. Count the expanded
       // strings separately, avoiding a large final join on the baseline.
       for(let j=-3;j<9;j++){
          const run=[]
          for(let b=0;b<3;b++){
             const idx=(b+j+3)%3
             const start=now()
             let units=0
             for(let u=0;u<r;u++){
                if(idx===0){
                   units+=ns.length+1
                   for(const n of ns){
                      const a=json(v.at(n,true))
                      check(a.indexOf('\u0000')<0,'nul')
                      units+=a.length
                   }
                }else{
                   const x=idx===1?pack(ns):write(ns)
                   check(x.indexOf('\u0000')<0,'nul')
                   units+=x.length
                }
             }
             run[idx]=now()-start
             if(size[idx]!==undefined)check(size[idx]===units,'length drift')
             size[idx]=units
          }
          if(j>=0)samples.push(run)
       }
       check(size[1]===size[2],'compact')
       const median=[0,1,2].map(i=>samples.map(x=>x[i]).sort((a,b)=>a-b)[4]/r)
       results[k]={r,size,samples,median}
    }
    return json({methods:['separate','compact','reuseDictionaryStrings'],units:'ms per series, median per batch',results},null,1)+'\n'
 }
 return {pack,unpack,compactWriter,test,bench}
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
