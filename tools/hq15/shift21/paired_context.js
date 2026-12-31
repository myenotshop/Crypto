'use strict'
const {lock}=require('./paired_pass.js')
// Reviewer evidence, not an acceptance record. SRT and answer strings remain unchanged.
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

function expand(index,read,srt,notes,digest){
 check(digest(notes)==='57a15cefb7bb4eb26e9cd7b976ef656ab5aa00d578c48a0abb05d70df6706f24','reading')
 const primary=notes.trimEnd().split('\n').map(x=>x.split('\t'))
 const parts=frozen(read,digest)
 const {windows}=spans(srt,parts)
 const ids=Array.from({length:137},(_,i)=>index.byId(i+1))
 const sides=['Codex','Claude Code']
 const base=sides.map((_,j)=>new Set(ids.map(z=>z.samples[j].part)))
 const own=[0]
 for(const [j,p] of parts.entries())for(const n of p.Codex.lines){check(n===own.length,'ownership');own.push(j+1)}
 const seen=(part,n)=>windows[part-1][0]<=n&&n<=windows[part-1][1]
 const missing=[]
 for(const z of ids)for(const [j,x] of z.samples.entries()){
   check(equal(windows[x.part-1],x.window),'scope')
   check(equal(x.missing,z.selected.filter(n=>!seen(x.part,n))),'miss')
   check(equal(z.records[j],parts[x.part-1][sides[j]]),'body')
   for(const n of x.missing){
     const cached=[...base[j]].filter(part=>seen(part,n))
     missing.push({id:z.id,j,part:x.part,n,owner:own[n],cached})
   }
 }
 const dedup=arr=>[...new Set(arr)].sort((a,b)=>a-b)
 const needs=missing.filter(x=>!x.cached.length)
 const points=dedup(needs.map(x=>x.n))
 const extra=dedup(points.map(n=>own[n]))
 // A lower bound from pairwise disjoint sets of covering windows.
 const witnesses=[]
 for(const n of points){
   const feasible=windows.flatMap(([a,b],i)=>n>=a&&n<=b?[i+1]:[])
   if(witnesses.every(x=>!x.feasible.some(v=>feasible.includes(v))))witnesses.push({n,feasible})
 }
 check(witnesses.length===extra.length,'lower bound insufficient')
 const entries=missing.map(({id,j,part,n,owner,cached})=>{
   const choices=cached.length?cached:[owner]
   const other=choices.sort((a,b)=>Math.abs(a-owner)-Math.abs(b-owner)||a-b)[0]
   const ref=primary[n]
   check(+ref[0]===n&&ref[2]&&ref[1]===ids[id-1].source[ids[id-1].selected.indexOf(n)].split('\n')[1],'link')
   return {id,j,part,n,owner,other,extra:!cached.length,where:other===owner?'primary':'context',reference:ref[2]}
 })
 function validate(rows){
   check(rows.length===missing.length,'size')
   for(const [k,r] of rows.entries()){
     const m=missing[k]
     check(m.id===r.id&&m.j===r.j&&r.n===m.n&&r.part===m.part,'foreign key')
     check(Number.isInteger(r.other)&&r.other>=1&&r.other<=378&&seen(r.other,r.n),'access')
     check(r.owner===own[r.n]&&r.reference===primary[r.n][2],'reference')
     check((r.where==='primary')===parts[r.other-1][sides[r.j]].lines.includes(r.n),'ownership')
     check(r.extra?extra.includes(r.other)&&r.other===r.owner&&!m.cached.length:m.cached.includes(r.other),'reuse')
   }
 }
 validate(entries)
 const count=fn=>entries.filter(fn).length
 const routes=['id\tside\tselected_part\tmissing_cue\towner\tother_part\tadditional\twhere\treading']
 for(const r of entries)routes.push([r.id,r.j?'B':'A',r.part,r.n,r.owner,r.other,+r.extra,r.where,r.reference].join('\t'))
 const table=routes.join('\n')+'\n'
 const lookup=id=>{
   const z=index.byId(id)
   const links=entries.filter(x=>x.id===id)
   const supplemental={}
   for(const {other,j} of links)supplemental[(j?'B':'A')+other]=parts[other-1][sides[j]]
   return lock({review:z,links:links.map(({j,...r})=>({...r,side:j?'B':'A'})),supplemental})
 }
 let rejected=0
 const reject=f=>{try{f()}catch{rejected++;return}throw Error('accepted')}
 for(const [k,r] of entries.entries()){
   const edit=obj=>{const a=entries.slice();a[k]={...r,...obj};return a}
   reject(()=>validate(entries.filter((_,i)=>i!==k)))
   reject(()=>validate(edit({other:r.part})))
   reject(()=>validate(edit({n:r.n+1})))
   reject(()=>validate(edit({extra:!r.extra})))
   reject(()=>validate(edit({reference:''})))
 }
 for(const z of ids){
   const kit=lookup(z.id)
   for(const link of kit.links){
     const full=kit.supplemental[link.side+link.other]
     check(equal(full,parts[link.other-1][sides[+(link.side==='B')]]),'object')
   }
 }
 const additionalForOwner=sides.map((_,j)=>dedup(entries.filter(x=>x.j===j&&!base[j].has(x.owner)).map(x=>x.owner)))
 const summary={base:base.map(x=>x.size),references:entries.length,uniqueCues:dedup(entries.map(x=>x.n)).length,
   reused:count(r=>!r.extra),primary:count(r=>r.where==='primary'),context:count(r=>r.where==='context'),
   otherAddresses:dedup(entries.map(x=>x.other)),outside:needs.length,ids:dedup(needs.map(x=>x.id)),
   points,extra,witnesses,additionalForOwner,rejected,table:digest(table)}
 return lock({lookup,summary,table})
}
module.exports={expand}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,arg,...extra]=process.argv.slice(2)
 if(extra.length||arg!==undefined&&arg!=='table'&&!/^[1-9]\d*$/.test(arg))throw Error('use [ID|table]')
 const file=f=>fs.readFileSync(f,'utf8'),local=f=>file(path.join(__dirname,f))
 const digest=s=>crypto.createHash('sha256').update(s).digest('hex')
 const cache=new Map(),read=f=>{
   if(!cache.has(f))cache.set(f,file(f==='meta.json'?meta:path.join(chunks,f)))
   return cache.get(f)
 }
 const words=file(srt)
 const index=require('./paired_all.js').openAll(require('./paired_pass.js').prepare,read,words,
   local('../../hq14/accept.tsv'),local,digest)
 const v=expand(index,read,words,local('reading_index.tsv'),digest)
 process.stdout.write(arg==='table'?v.table:JSON.stringify(arg===undefined?v.summary:v.lookup(Number(arg)),null,2)+'\n')
}
