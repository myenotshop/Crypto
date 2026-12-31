'use strict'
// Post-review: expected independent gaps are visible, not silently filled from another answer.
const {lock}=require('./paired_pass.js')
const check=(test,label)=>{if(!test)throw Error(label)}
const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
const range=(l,r)=>Array.from({length:r-l+1},(_,j)=>l+j)
function prepare(read,chunk,digest){
 const get=f=>{if(!sources.has(f))sources.set(f,read(f));return sources.get(f)}
 const body=f=>{if(!blobs.has(f))blobs.set(f,chunk(f));return blobs.get(f)}
 const sources=new Map(),blobs=new Map()
 const quoted=require('./amended_pairs.js').prepare(get,body,digest)
 const extra=require('./remaining_check.js').prepare(get,body,digest).merged
 const speech=require('./amended_read.js').index(get,digest)
 const srt=get('lesson.srt').trimEnd().split('\n\n')
 const archive=JSON.parse(body('meta.json')).chunks.flatMap(h=>JSON.parse(body(h+'.json')))
 const order=range(1,2324)
 const reverse=Array.from({length:2325},()=>[]),groups=new Map(),full=new Map()
 const windows=new Map(),tokens=new Map()
 const sides=['Codex','Claude Code']
 let begin=1
 for(const [k,x]of archive.entries()){
   const a=x.Codex,b=x['Claude Code'],end=begin+a.lines.length-1
   check(same(a.lines,range(begin,end))&&same(a.lines,b.lines)&&same(a.shown,b.shown),'geometry')
   const l=a.shown[0][1]-30000,h=a.shown.at(-1)[1]+30000
   const time=t=>t.split(/[:,]/).map(Number).reduce((s,x,i)=>s*(i===3?1000:60)+x,0)
   if(!tokens.size)for(const [j,row]of srt.entries())tokens.set(j+1,row.split('\n')[1].split(' --> ').map(time))
   const ids=order.filter(n=>n>=begin-1&&n<=end+1||tokens.get(n)[0]<=h&&tokens.get(n)[1]>=l)
   check(ids.length&&ids.length===ids.at(-1)-ids[0]+1,'window')
   windows.set(k+1,[ids[0],ids.at(-1)])
   begin=end+1
 }
 check(begin===2325,'end')
 function register(key,ids,samples,records,old,editor,base){
   check(!groups.has(key)&&ids.length&&new Set(ids).size===ids.length,'id')
   const evidence=samples.map((s,i)=>{
     const name=sides[i],part=s.part,window=windows.get(part),data=archive[part-1][name]
     check(s.name===name&&same(records[i],data),'reader')
     if(s.window)check(same(window,s.window),'context')
     const [start,end]=s.bounds
     check([...data[s.key]].slice(start,end).join('')===s.quote,'reference')
     const unavailable=ids.filter(n=>n<window[0]||n>window[1])
     if(s.missing)check(same(unavailable,s.missing),'unavailable')
     const own=ids.filter(n=>data.lines.includes(n)),ref=part+'/'+name
     full.set(ref,data)
     return {ref,part,side:name,field:s.key,start,end,quote:s.quote,window,own,unavailable}
   })
   const statement={key,base,old,editor,evidence,passage:ids.map(n=>[n,srt[n-1]])}
   groups.set(key,lock(statement))
   for(const n of ids){
     const status=evidence.map(x=>x.own.includes(n)?'own':x.unavailable.includes(n)?'outside':'context')
     const origin=key[0]==='P'?(base.previous.includes(n)?'initial':'amended'):(n>=base.from&&n<=base.to?'additional':'sentence')
     reverse[n].push({key,status,origin})
   }
 }
 for(let id=1;id<=137;id++){
   const {historical:h,current:v}=quoted.byId(id)
   const ids=v?v.source.map(z=>z[0]):h.selected
   check(same(h.source,h.selected.map(n=>srt[n-1])),'historical')
   if(v)check(same(v.source,ids.map(n=>[n,srt[n-1]])),'amended')
   const samples=h.samples.map((s,i)=>({...s,missing:v?v.outside[i]:s.missing}))
   const old={state:h.state,reading:h.reading}
   const editor=v?{action:v.action,comment:v.comment,added:v.additions,notes:v.amendments}:null
   register('P'+id,ids,samples,h.records,old,editor,{episode:h.episode,focus:h.n,previous:h.selected})
 }
 for(let g=1;g<=61;g++)for(const [j,x]of extra.get(g).entries()){
   const ids=range(...x.range)
   check(same(x.source,ids.map(n=>srt[n-1])),'extension')
   register('G'+g+(g===3?(j?'.2':'.1'):''),ids,
      x.samples.map(t=>({name:t.side,part:x.part,key:t.key,bounds:[t.start,t.stop],quote:t.quote})),
      sides.map(k=>x.answers[k]),null,{action:x.kind,comment:x.reading},{from:x.l,to:x.h})
 }
 check(groups.size===199,'count')
 const words=[null,...order.map(n=>lock(speech.at(n)))]
 for(const n of order){
   const refs=reverse[n],old=refs.filter(t=>t.key[0]==='P')
   check(same(old.map(t=>+t.key.slice(1)),quoted.find(n).map(x=>x.id)),'back')
   const core=refs.filter(t=>t.origin==='additional')
   check(old.length?core.length===0:core.length===1,'exclusive')
   check([n,words[n].stamp,words[n].words].join('\n')===srt[n-1],'text')
 }
 lock(reverse)
 function list(n){
   check(Number.isInteger(n)&&n>0&&n<=2324,'cue')
   return reverse[n]
 }
 function byKey(key){
   check(groups.has(key),'key')
   return groups.get(key)
 }
 function section(keys,detail=true){
   check(Array.isArray(keys)&&keys.length>0&&typeof detail==='boolean','selection')
   const reports=keys.map(byKey)
   if(!detail)return lock({reports})
   const answers={}
   for(const report of reports)for(const {ref}of report.evidence)answers[ref]=full.get(ref)
   return lock({reports,answers})
 }
 function at(n,detail=true){
   const links=list(n)
   return lock({speech:words[n],links,...section(links.map(t=>t.key),detail)})
 }
 function route(){
   const table=['cue\tcomparisons\tA\tB\torigin\tchanges']
   const coverage={bothOwn:0,bothSee:0,separateBothSee:0,missingA:0,missingB:0,noJoint:0,
       multiple:0,oneBothWhole:0,noBothWhole:0,byStatus:{},allOutside:[]}
   const origin={}
   let links=0
   for(const n of order){
     const refs=list(n)
     links+=refs.length
     const visible=refs.some(r=>!r.status.includes('outside'))
     const owns=refs.some(r=>r.status.every(t=>t==='own'))
     const unseen=[0,1].map(i=>refs.every(r=>r.status[i]==='outside'))
     const all=refs.some(r=>byKey(r.key).evidence.every(t=>!t.unavailable.length))
     coverage.multiple+=+(refs.length>1)
     coverage.bothOwn+=+owns;coverage.bothSee+=+visible
     coverage.separateBothSee+=+(!visible&&!unseen[0]&&!unseen[1])
     coverage.missingA+=+unseen[0];coverage.missingB+=+unseen[1]
     coverage.noJoint+=+!visible
     coverage.oneBothWhole+=+all;coverage.noBothWhole+=+!all
     if(unseen[0]&&unseen[1])coverage.allOutside.push(n)
     for(const {status,origin:how}of refs){
       const k=status.join('/')
       coverage.byStatus[k]=(coverage.byStatus[k]||0)+1;origin[how]=(origin[how]||0)+1
     }
     table.push([n,refs.map(r=>r.key),refs.map(r=>r.status[0]),refs.map(r=>r.status[1]),refs.map(r=>r.origin),
        words[n].amendments.map(t=>t.row).join(',')||'-'].join('\t'))
   }
   const out=table.join('\n')+'\n'
   return {table:out,stats:{groups:groups.size,answers:full.size,links,origin,coverage,hash:digest(out)}}
 }
 return {at,list,byKey,section,route}
}
module.exports={prepare}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode,arg]=process.argv.slice(2),file=p=>fs.readFileSync(p,'utf8')
 const q=prepare(f=>file(f==='lesson.srt'?srt:path.join(__dirname,f)),
   f=>file(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 if(mode==='table')process.stdout.write(q.route().table)
 else{
   let out
   if(mode==='section')out=q.section([arg])
   else if(mode==='cue'||mode==='brief')out=q.at(+arg,mode==='cue')
   else if(mode===undefined)out=q.route().stats
   else throw Error('use table, section KEY, cue N or brief N')
   process.stdout.write(JSON.stringify(out,null,2)+'\n')
 }
}
