'use strict'
// Post-hoc sensitivity only. Never use old replies or editorial notes as a selector for blind reading.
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


const check=(ok,why)=>{if(!ok)throw Error(why)}
const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
const unique=xs=>[...new Set(xs)].sort((a,b)=>a-b)
const span=(l,r)=>Array.from({length:r-l+1},(_,i)=>l+i)
function prepare(read,chunk,digest){
 const {bank,cues}=require('./margin_input.js').source(read,chunk,digest)
 const q=require('./ask_read.js').prepare(read,chunk,digest)
 const parts=frozen(chunk,digest)
 const t=read('quotes.tsv')
 check(digest(t)==='c5ebe2c59595717c889e1aa8b9ef82fe71994a4fc7283577028766f24377aeac','quotations')
 const words=s=>s.toLowerCase().match(/[\p{L}\p{N}]+/gu)||[]
 const seq=[],ids=[],starts=new Map()
 for(const [n,,,body]of cues)for(const w of words(body)){
   if(!starts.has(w))starts.set(w,[])
   starts.get(w).push(seq.length)
   seq.push(w);ids.push(n)
 }
 const hits=bank.map(()=>[]),byPart=bank.map(()=>[])
 let total=0,assign=0
 for(const row of t.trimEnd().split('\n').slice(1)){
   const [id,win,num,,,,places,,,str]=row.split('\t')
   const [,side,p,field,pos]=id.match(/^([AB])(\d+)\.([rgo])\.(\d+)$/)
   const body=parts[p-1][side==='A'?'Codex':'Claude Code'][{r:'rules',g:'gaps',o:'observations'}[field]]
   const value=JSON.parse(str),term=words(value)
   check(!!body&&body.startsWith('«'+value+'»',+pos)&&term.length===+num&&term.length>=3,'quote field')
   const [l,h]=win.split('-').map(Number)
   check(same([l,h],q.windows[p-1]),'owner')
   const matches=(starts.get(term[0])||[]).filter(j=>ids[j]>=l&&ids[j+term.length-1]<=h&&term.every((s,k)=>seq[j+k]===s))
   const lookup=matches.map(j=>ids[j]+'-'+ids[j+term.length-1]+'@'+j)
   check(lookup.join(',')===places,'candidate list')
   if(matches.length){
      hits[p-1].push({id,value,locations:matches.map(j=>span(ids[j],ids[j+term.length-1]))})
      assign+=matches.length
   }
   total++
 }
 check(total===1863&&hits.flat().length===1041,'count')
 for(const n of q.keys){
   const {owner,g,window}=q.at(n)
   byPart[owner-1].push({n,group:g.id,marked:g.marked,visible:g.ns.filter(x=>window[0]<=x&&x<=window[1])})
 }
 const rows=['level\tpart\tms\told_window\tnew_window\texcluded\tfewer_matches\tno_match\tkey_missing_text\tcharacters_saved']
 const keys=['links','plus_quotes','plus_keys','control']
 const stats=[],lookup=new Map()
 for(const level of keys){
   const counters={level,partsChanged:0,inputsChanged:0,omitted:0,charactersSaved:0,lostPositions:0,
      reducedQuotes:0,noMatch:0,uniqueToNone:0,manyToOne:0,markedReduced:0,extraReduced:0,zeroMs:0}
   for(const [j,p]of bank.entries()){
      const local=hits[j],reads=byPart[j]
      const full=p.idsAt(30000)
      const preserve=unique([...p.links.map(r=>r.n),
         ...(level!=='links'?local.flatMap(x=>x.locations.flat()):[]),
         ...(['plus_keys','control'].includes(level)?reads.flatMap(x=>x.visible):[]),
         ...(level==='control'?full:[])])
      const ms=Math.max(0,...preserve.map(p.margin))
      const current=p.idsAt(ms)
      const missing=full.filter(n=>!current.includes(n))
      check(preserve.every(n=>current.includes(n))&&ms<=30000,'outside')
      if(ms)check(preserve.some(n=>!p.idsAt(ms-1).includes(n)),'smaller')
      const changed=[],lost=[],cut=[]
      for(const h of local){
        const keep=h.locations.filter(ns=>ns.every(n=>current.includes(n)))
        if(keep.length===h.locations.length)continue
        changed.push({...h,keep})
        counters.reducedQuotes++
        counters.lostPositions+=h.locations.length-keep.length
        if(!keep.length){lost.push(h.id);counters.noMatch++;if(h.locations.length===1)counters.uniqueToNone++}
        else if(keep.length===1)counters.manyToOne++
      }
      for(const r of reads){
         const gone=r.visible.filter(n=>!current.includes(n))
         if(gone.length){cut.push({key:r.n,missing:gone});counters[r.marked?'markedReduced':'extraReduced']++}
      }
      const savings=p.size(30000)-p.size(ms)
      check((savings===0)===(missing.length===0),'size')
      if(!ms)counters.zeroMs++
      if(missing.length){
         counters.partsChanged++
         counters.inputsChanged+=2+p.zooms
         counters.omitted+=missing.length
         counters.charactersSaved+=savings
      }
      const fmt=ns=>ns.join(',')||'-',show=ns=>ns[0]+'-'+ns.at(-1)
      rows.push([level,p.i,ms,show(full),show(current),fmt(missing),fmt(changed.map(h=>h.id)),fmt(lost),fmt(cut.map(c=>c.key)),savings].join('\t'))
      if(!lookup.has(p.i))lookup.set(p.i,[])
      lookup.get(p.i).push({level,ms,missing,changed,cut})
   }
   if(level!=='links')check(!counters.lostPositions,'lost quote')
   if(['plus_keys','control'].includes(level))check(!counters.markedReduced&&!counters.extraReduced,'lost question')
   if(level==='control')check(!counters.omitted&&!counters.partsChanged,'control')
   stats.push(counters)
 }
 function at(i){check(lookup.has(i),'part');return JSON.parse(JSON.stringify(lookup.get(i)))}
 let changed=0
 for(const [i,v]of lookup){
   for(let j=1;j<v.length;j++)check(v[j].ms>=v[j-1].ms&&v[j].missing.every(n=>v[j-1].missing.includes(n)),'nonmonotone')
   const copy=at(i);copy[0].missing.push(0);copy[0].changed.pop();copy[0].cut.pop()
   check(same(at(i),v),'alias')
   changed++
 }
 const report=rows.join('\n')+'\n'
 return {stats:{total,local:hits.flat().length,assign,stats,changed,hash:digest(report)},report,at}
}
module.exports={prepare}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,reader,mode]=process.argv.slice(2),file=p=>fs.readFileSync(p,'utf8')
 const args=[f=>file(f==='lesson.srt'?srt:f==='readers.py'?reader:path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),
     s=>crypto.createHash('sha256').update(s).digest('hex')]
 const q=prepare(...args)
 process.stdout.write(mode==='table'?q.report:JSON.stringify(mode?q.at(+mode):q.stats,null,2)+'\n')
}
