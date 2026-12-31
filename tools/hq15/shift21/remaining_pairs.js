'use strict'
// Only SRT numbers outside the previous selections. Not a new episode register.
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


function open(read,chunk,digest,table){
 const source=read('lesson.srt')
 const prev=require('./amended_pairs.js').prepare(read,chunk,digest)
 const parts=frozen(chunk,digest),{windows,cues}=spans(source,parts)
 const raw=source.trimEnd().split('\n\n')
 const groups=[]
 let last=0
 for(let n=1;n<=2324;n++){
   if(prev.find(n).length)continue
   if(last+1!==n||!groups.length)groups.push([])
   groups.at(-1).push(n);last=n
 }
 check(groups.length===61&&groups.flat().length===447,'scope')
 const close=n=>!n||/[.!?]$/.test(cues[n-1][3])
 const bounds=(a,b)=>{
   while(!close(a-1))a--
   while(b<2324&&!close(b))b++
   return [a,b]
 }
 const fits=([l,r])=>windows.map(([s,e],i)=>s<=l&&e>=r?i+1:0).filter(Boolean)
 const whole=groups.map(g=>fits(bounds(g[0],g.at(-1))))
 check(whole.filter(x=>!x.length).length===1&&!whole[2].length,'exception')
 const material=table.trimEnd().split('\n').slice(1)
 const lines=['group\tfrom\tto\tread\tpart\twindow\town\tA_field\tA_start\tA_stop\tB_field\tB_start\tB_stop']
 const applied=new Map(),taken=new Set(),used=new Set(),words=new Set(),topics={}
 const [a,b]=[new Set(),new Set()]
 for(let id=1;id<=137;id++){
   const {historical:p}=prev.byId(id)
   for(const [j,s]of p.samples.entries())[a,b][j].add(s.part)
 }
 let tests=0,own=0
 function reject(fn){try{fn()}catch(e){tests++;return}throw Error('mutation')}
 function decode(line){
   const cols=line.split('\t')
   check(cols.length===8&&cols.every(s=>s.trim()),'fields')
   const [g,l,h,k]=cols.slice(0,4).map(Number)
   const ids=groups[g-1]
   check(ids&&ids.includes(l)&&ids.includes(h)&&l<=h,'domain')
   check(g===3?(l===59&&h===70||l===71&&h===88):(l===ids[0]&&h===ids.at(-1)),'extent')
   const range=bounds(l,h),choices=fits(range)
   check(choices.includes(k),'window')
   const samples=['Codex','Claude Code'].map((side,j)=>{
     const m=cols[j+4].match(/^([og]):/),key=m?(m[1]==='o'?'observations':'gaps'):'rules'
     const text=parts[k-1][side][key],quote=cols[j+4].slice(m?2:0)
     check(quote.length>=5&&text.split(quote).length===2,'unique '+quote)
     const start=[...text.slice(0,text.indexOf(quote))].length,stop=start+[...quote].length
     check([...text].slice(start,stop).join('')===quote,'span')
     return {side,key,start,stop,quote}
   })
   const owned=parts[k-1].Codex.lines.filter(n=>n>=l&&n<=h)
   return {group:g,l,h,part:k,range,choices,owned,samples,kind:cols[6],reading:cols[7]}
 }
 for(const line of material){
   const result=decode(line)
   const {group,l,h,part,range,owned,samples,kind}=result
   if(!applied.has(group))applied.set(group,[])
   applied.get(group).push(result)
   used.add(part);own+=owned.length
   topics[kind]=(topics[kind]||0)+1
   for(let n=l;n<=h;n++){check(!taken.has(n)&&!prev.find(n).length,'overlap');taken.add(n)}
   for(let n=range[0];n<=range[1];n++)words.add(n)
   lines.push([group,l,h,range.join('-'),part,windows[part-1].join('-'),owned.join(',')||'-',
     ...samples.flatMap(s=>[s.key,s.start,s.stop])].join('\t'))
   for(const i of [1,2,3,4,5]){
     const copy=line.split('\t')
     copy[i]=i>3?copy[i]+'§':'0'
     reject(()=>decode(copy.join('\t')))
   }
 }
 for(const [id,items]of applied){
   const all=items.flatMap(x=>Array.from({length:x.h-x.l+1},(_,i)=>x.l+i))
   check(equal(all,groups[id-1]),'coverage')
 }
 const copy=x=>JSON.parse(JSON.stringify(x))
 function get(id){
   check(applied.has(id),'id')
   return applied.get(id).map(x=>({...copy(x),source:raw.slice(x.range[0]-1,x.range[1]),
     answers:copy(parts[x.part-1])}))
 }
 for(const id of applied.keys()){
   const test=get(id),before=JSON.stringify(test)
   for(const x of test){
     for(const q of x.samples){
       const s=x.answers[q.side][q.key]
       check([...s].slice(q.start,q.stop).join('')===q.quote,'address')
     }
     x.answers.Codex.rules='';x.source.length=0;x.samples[1].quote=''
   }
   check(JSON.stringify(get(id))===before,'fresh')
 }
 for(const id of [0,62,2.5,'1'])reject(()=>get(id))
 const out=lines.join('\n')+'\n'
 const stats={baseline:2324-447,totalGroups:groups.length,chosen:[...applied.keys()],rows:material.length,
   added:taken.size,read:words.size,own,used:used.size,existingBoth:[...used].filter(k=>a.has(k)&&b.has(k)).length,
   moreA:[...used].filter(k=>!a.has(k)),moreB:[...used].filter(k=>!b.has(k)),topics,tests,
   input:digest(table),result:digest(out)}
 return {stats,table:out,get}
}
module.exports={open}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,table,mode]=process.argv.slice(2),file=f=>fs.readFileSync(f,'utf8')
 const q=open(f=>file(f==='lesson.srt'?srt:path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),
   s=>crypto.createHash('sha256').update(s).digest('hex'),file(table))
 process.stdout.write(mode==='table'?q.table:JSON.stringify(mode?q.get(Number(mode)):q.stats,null,2)+'\n')
}
