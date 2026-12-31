'use strict'
function test(model,lib,matcher){
 const ok=(a,t)=>{if(!a)throw Error(t)}
 const {decode,timeline,compare}=lib
 const match=rows=>matcher.match(rows,model,lib)
 let failures=0
 function reject(f){try{f()}catch{failures++;return}throw Error('accepted')}
 function make(repeats,errors=false){
   const events=[],first=[],second=[]
   let id=0,ns=17
   function add(key,error){
     const [stage,k]=key.split('_')
     const spent=3+((++id)*7919%283)
     events.push({id,side:'B',event:'begin',ns,concurrency:1,stage,images:Number(k)})
     ns+=spent
     events.push({id,side:'B',event:error?'error':'return',ns})
     ns+=7
     return spent
   }
   add('individual_1',false)
   for(const r of model.plan){
     const twice=repeats.includes(r.id)
     const spent=add(r.key,twice&&errors)
     if(twice){first.push(spent);second.push(add(r.key,false))}
   }
   return {events,first,second}
 }
 const sum=xs=>xs.reduce((a,b)=>a+b,0)
 const encode=rows=>rows.map(x=>JSON.stringify(x)).join('\n')+'\n'
 const labels=['part-373','roll-0-0','roll-0-1']
 const {events}=make(labels)
 const raw=encode(events)
 const report=match(decode(raw))
 ok(encode(decode(raw.replaceAll('\n','\r\n')))===raw,'windows')
 const narrow=match(make(labels,true).events)
 ok(narrow.ways===1&&narrow.forced.slice().sort().join()===labels.slice().sort().join(),'errors')
 const rolls=model.plan.slice(-44).map(x=>x.id)
 let lo=Infinity,hi=0,best=Infinity,worst=0,checks=0
 const choices={}
 for(const board of ['part-373','part-374']){
   for(let a=0;a<44;a++)for(let b=a+1;b<44;b++){
     const picked=[board,rolls[a],rolls[b]]
     const u=make(picked)
     ok(u.events.length===events.length&&u.events.every((x,i)=>x.event===events[i].event&&x.ns===events[i].ns&&
       x.stage===events[i].stage&&x.images===events[i].images&&x.id===events[i].id),'construction')
     checks++
     lo=Math.min(lo,sum(u.second));hi=Math.max(hi,sum(u.second))
     best=Math.min(best,sum(u.first));worst=Math.max(worst,sum(u.first))
     for(const k of picked)choices[k]=(choices[k]||0)+1
   }
 }
 ok(checks===report.ways&&report.second_ns.join()===[lo,hi].join()&&report.first_rejected_ns.join()===[best,worst].join(),'duration')
 for(const [id,n] of Object.entries(choices))ok(sum(report.places.filter(x=>x.id===id).map(x=>x.ways))===n,'frequency')
 const noTail=events.slice(0,-2)
 ok(timeline(noTail,360).summary.peak===1,'locally balanced')
 for(let j=0;j<361;j++){
   const dropped=events.filter(x=>x.id!==j+1)
   reject(()=>compare(dropped,model))
   const cut=events.filter((_,i)=>i!==2*j)
   reject(()=>timeline(cut,361))
   reject(()=>timeline(events.filter((_,i)=>i!==2*j+1),361))
   reject(()=>timeline(events.map((x,i)=>i===2*j?{...x,id:x.id+1}:x),361))
 }
 for(const f of [s=>s.slice(0,-1),s=>s.replace('"id":1','"id":1,"id":1'),s=>s+'\n',s=>s.replace('"ns":17','"ns":1.7e1')])reject(()=>decode(f(raw)))
 const edit=(i,o)=>events.map((r,k)=>i===k?{...r,...o}:r)
 for(const [i,v] of [[0,{images:4}],[0,{extra:1}],[0,{stage:'sheet'}],[0,{id:true}],[1,{event:'error'}],
   [1,{side:'A'}],[1,{ns:0}],[1,{event:'end'}],[2,{concurrency:2}],[2,{ns:1.2}],[2,{ns:1e18}],
   [2,{images:-1}],[2,{images:0}],[2,{side:'Z'}],[2,{stage:'text'}],[2,{images:5}]])reject(()=>compare(edit(i,v),model))
 // Same total and same classes, impossible under the one-worker hypothesis.
 const swapped=events.map((r,i)=>i===2?{...r,stage:events[4].stage,images:events[4].images}:
   i===4?{...r,stage:events[2].stage,images:events[2].images}:r)
 compare(swapped,model)
 reject(()=>match(swapped))
 const tied=events.map(x=>({...x,ns:0}))
 ok(match(tied).summary.union_ns===0,'tie')
 const overlap=[{id:1,side:'A',event:'begin',ns:0,concurrency:1,stage:'sheet',images:2},
   {id:2,side:'B',event:'begin',ns:5,concurrency:1,stage:'text',images:0},
   {id:3,side:'A',event:'begin',ns:7,concurrency:2,stage:'individual',images:1},
   {id:3,side:'A',event:'return',ns:7},{id:1,side:'A',event:'error',ns:11},
   {id:2,side:'B',event:'return',ns:13}]
 const partial=timeline(overlap,3).summary
 ok(partial.union_ns===13&&partial.summed_ns===19&&partial.peak===3&&partial.positive_peak===2,'occupancy')
 const overlapTail=events.map(x=>({...x}))
 const e2=overlapTail[3],b3=overlapTail[4]
 overlapTail[3]={...b3,ns:e2.ns,concurrency:2}
 overlapTail[4]={...e2,ns:b3.ns}
 ok(compare(overlapTail,model).summary.positive_peak===2,'images overlap')
 reject(()=>match(overlapTail))
 const barrier=events.map(x=>({...x}))
 const cut=barrier.findIndex(x=>x.stage==='text')
 const first=barrier[cut],prior=barrier[cut-1]
 barrier[cut-1]={...first,ns:prior.ns,concurrency:2}
 barrier[cut]=prior
 ok(timeline(barrier,361).summary.peak===2,'touching')
 reject(()=>compare(barrier,model))
 // Different positions in a run of visually identical merge requests.
 for(const id of model.plan.map(x=>x.id)){
   const pick=[id,...['part-220','zoom-220','roll-2-0'].filter(l=>l!==id)].slice(0,3)
   const x=make(pick,true)
   const z=match(x.events)
   ok(z.ways===1&&z.second_ns.every(t=>t===sum(x.second))&&z.first_rejected_ns.every(t=>t===sum(x.first)),'known placement')
 }
 const strip=({places,...z})=>z
 return JSON.stringify({synthetic:true,expected:model.stock,allReturned:strip(report),threeErrors:strip(narrow),
    checkedEquivalent:checks,onePerLocation:model.plan.length,overlap:partial,rejections:failures},null,2)+'\n'
}
module.exports={test}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),lib=require('./meter_check.js')
 const [report,reader,meta,chunks]=process.argv.slice(2)
 const read=f=>fs.readFileSync(f,'utf8')
 const model=lib.scenario(read(report),read(path.join(__dirname,'../../../l1_speed/meter.py')),read(reader),
   f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(test(model,lib,require('./meter_match.js')))
}
