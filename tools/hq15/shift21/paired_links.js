'use strict'
const {lock}=require('./paired_pass.js')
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


const check=(x,k)=>{if(!x)throw Error(k)}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
function index(read,notes,digest,paired){
 const t=notes('paired_context.tsv')
 check(digest(t)==='dd4679c0dff35f06289e483c7e2a89237d86e863d337d9308446d224d69c7070','addresses')
 const parts=frozen(read,digest)
 const prefix='\nСвязи SRT → кадр (гипотезы): '
 const sides=['Codex','Claude Code']
 const stats=[]
 const table=['side\tcue\tepisodes\tother_parts\tbase\twith_four\twith_owner\tall\tpart_frame']
 const pool=new Map()
 let rejected=0
 for(const [j,side] of sides.entries()){
   const label=j?'B':'A'
   const rows=t.trimEnd().split('\n').slice(1).map(s=>s.split('\t')).filter(r=>r[1]===label)
   const base=new Set(Array.from({length:137},(_,i)=>paired.byId(i+1).samples[j].part))
   const plus=new Set([...base,...rows.filter(r=>r[6]==='1').map(r=>+r[5])])
   const owner=new Set([...base,...rows.map(r=>+r[4])])
   const pairs=new Map(),keys=new Map(),noise=[]
   for(const [i,pair] of parts.entries()){
     const p=pair[side],fields=p.observations.split(prefix)
     const extra=fields[0].match(/[0-9]+→[0-9]+/g)
     if(extra)noise.push([i+1,...extra])
     check(fields.length<=2,'footer')
     const s=fields[1]
     if(s===undefined){
       check(p.gaps.endsWith('\nНет проверяемой связи SRT с кадром в этой части.'),'unmarked')
       continue
     }
     const tokens=s.split(', '),local=[]
     const ids=new Set(p.shown.map(x=>x[0]))
     for(const token of tokens){
       check(/^[1-9][0-9]*→[0-9]+$/.test(token),'format')
       const [n,k]=token.split('→').map(Number)
       check(n<=2324&&ids.has(k)&&p.anchors.includes(k),'range')
       const z=[i+1,k]
       if(!pairs.has(n))pairs.set(n,[])
       pairs.get(n).push(z)
       local.push([n,k])
     }
     keys.set(i+1,local)
     check(same([...new Set(tokens)],tokens)&&local.map(a=>a.join('→')).join(', ')===s,'literal')
   }
   check(same(noise,j?[[237,'23→22']]:[]),'number outside footer')
   const total=[...pairs.values()].reduce((n,a)=>n+a.length,0)
   check(total===[7430,6208][j],'inventory')
   const ids=[...new Set(rows.map(r=>+r[3]))].sort((a,b)=>a-b)
   const result={label,total,noise,selectedCues:ids.length}
   const modes={base,with_four:plus,with_owner:owner,all:new Set(parts.map((_,i)=>i+1))}
   for(const [name,set] of Object.entries(modes))result[name]={records:set.size,cues:0,pairs:0,allForLinkedCue:0}
   let omitted=0,withoutOne=0,partial=0
   const additional=new Set()
   for(const n of ids){
     const selected=rows.filter(r=>+r[3]===n),all=pairs.get(n)||[]
     const independent=[]
     for(const [id,p] of keys)for(const [cue,k] of p)if(cue===n)independent.push([id,k])
     check(same(independent,all),'reverse')
     const modeCounts=[]
     for(const [name,set] of Object.entries(modes)){
       const count=all.filter(([id])=>set.has(id)).length
       result[name].pairs+=count
       if(count)result[name].cues++
       if(count&&count===all.length)result[name].allForLinkedCue++
       modeCounts.push(count)
     }
     const pack={label,n,episodes:selected.map(x=>+x[0]),addresses:[...new Set(selected.map(x=>+x[5]))],all}
     const key=label+n
     pool.set(key,pack)
     for(const r of selected){
       const count=all.filter(([i])=>i===+r[5]).length
       if(all.length&&!count)withoutOne++
       if(count&&count<all.length)partial++
       omitted+=all.length-count
     }
     for(const [i] of all)if(!plus.has(i))additional.add(i)
     const valid=z=>z.label===label&&z.n===n&&same(z.episodes,pack.episodes)&&same(z.addresses,pack.addresses)&&same(z.all,independent)
     function reject(z){check(!valid(z),'unexpected');rejected++}
     check(valid(pack),'control')
     reject({...pack,label:j?'A':'B'})
     reject({...pack,n:n+1})
     reject({...pack,all:[...all,[1,0]]})
     for(let k=0;k<all.length;k++)reject({...pack,all:all.filter((_,l)=>k!==l)})
     table.push([label,n,pack.episodes.join(','),pack.addresses.join(','),...modeCounts,all.map(p=>p.join(':')).join(',')||'-'].join('\t'))
   }
   Object.assign(result,{rows:rows.length,otherOnlyWouldMissAll:withoutOne,otherOnlyWouldMissSome:partial,
     omittedCountingRows:omitted,extraBodiesBeyondFour:additional.size})
   stats.push(result)
 }
 function lookup(s,n){
   check((s==='A'||s==='B')&&Number.isInteger(n)&&pool.has(s+n),'not in selection')
   const p=pool.get(s+n),ref=new Set([...p.addresses,...p.all.map(([id])=>id)])
   return lock({...p,answers:Object.fromEntries([...ref].map(id=>[id,parts[id-1][sides[+(s==='B')]]]))})
 }
 for(const p of pool.values()){
   const z=lookup(p.label,p.n)
   for(const [id,k] of z.all){
     const tail=z.answers[id].observations.split(prefix)[1]
     check(tail.split(', ').includes(p.n+'→'+k),'output')
   }
 }
 const out=table.join('\n')+'\n'
 return lock({lookup,table:out,stats:{stats,rejected,table:digest(out)}})
}
module.exports={index}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,arg,...extra]=process.argv.slice(2)
 if(extra.length||arg!==undefined&&arg!=='table'&&!/^[AB][1-9]\d*$/.test(arg))throw Error('use [A801|B801|table]')
 const file=f=>fs.readFileSync(f,'utf8'),local=f=>file(path.join(__dirname,f))
 const digest=s=>crypto.createHash('sha256').update(s).digest('hex')
 const cache=new Map(),read=f=>{
   if(!cache.has(f))cache.set(f,file(f==='meta.json'?meta:path.join(chunks,f)))
   return cache.get(f)
 }
 const paired=require('./paired_all.js').openAll(require('./paired_pass.js').prepare,read,file(srt),
    local('../../hq14/accept.tsv'),local,digest)
 const z=index(read,local,digest,paired)
 process.stdout.write(arg==='table'?z.table:JSON.stringify(arg===undefined?z.stats:z.lookup(arg[0],Number(arg.slice(1))),null,2)+'\n')
}
