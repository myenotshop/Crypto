'use strict'
// Editorial reading map. A question mark is a search key, not a label for the next sentence.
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



const list=s=>s.split(',').flatMap(z=>{
   const [l,h=l]=z.split('-').map(Number)
   check(l>=1&&h<=2324&&h>=l&&[l,h].every(Number.isInteger),'range')
   return Array.from({length:h-l+1},(_,i)=>l+i)
})
const pack=ns=>{
 const r=[]
 for(const n of ns){
    if(r.length&&r.at(-1)[1]===n-1)r.at(-1)[1]=n
    else r.push([n,n])
 }
 return r.map(([l,h])=>l===h?String(l):l+'-'+h).join(',')||'-'
}
const ordered=xs=>xs.every((n,i)=>!i||n>xs[i-1])
const inside=([l,h],n)=>l<=n&&n<=h
const copy=o=>JSON.parse(JSON.stringify(o))
function prepare(read,chunk,digest){
 const srt=read('lesson.srt')
 check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT version')
 const parts=frozen(chunk,digest),{windows,cues}=spans(srt,parts)
 const text=n=>cues[n-1][3]
 const stop=n=>!n||/[.?!]$/u.test(text(n))
 const owners=new Map()
 parts.forEach(({Codex:a,'Claude Code':b},j)=>{
   check(equal(a.lines,b.lines)&&equal(a.shown,b.shown),'different boundaries')
   for(const n of a.lines)owners.set(n,j+1)
 })
 const groups=[],marks=new Map(),tagged=cues.filter(c=>c[3].includes('?')).map(c=>c[0])
 const readMap=(file,sha,marked)=>{
    const src=read(file)
    check(digest(src)===sha,'editorial file '+file)
    for(const row of src.trimEnd().split('\n').slice(1)){
       const [key,span,next,kind,reading,...rest]=row.split('\t')
       const keys=list(key),ns=list(span),follow=list(next)
       check(!rest.length&&kind&&reading&&[keys,ns,follow].every(ordered),'record')
       check(follow.every(n=>ns.includes(n)),'follow outside')
       const set=new Set(ns)
       for(const n of ns){
          check(set.has(n-1)||stop(n-1),'left')
          check(set.has(n+1)||stop(n),'right')
       }
       const g={id:(marked?'Q':'E')+keys[0],marked,keys,span,next,ns,follow,kind,reading}
       groups.push(g)
       for(const n of keys){
          check(!marks.has(n)&&set.has(n)&&marked===text(n).endsWith('?'),'anchor')
          let start=n
          while(!stop(start-1))start--
          const owner=owners.get(n),w=windows[owner-1],own=parts[owner-1].Codex.lines,
             local=follow.filter(t=>own.includes(t)),
             context=follow.filter(t=>inside(w,t)&&!own.includes(t)),
             absent=follow.filter(t=>!inside(w,t)),missing=ns.filter(t=>!inside(w,t))
          check(local.length+context.length+absent.length===follow.length,'partition')
          const complete=windows.flatMap((p,i)=>ns.every(k=>inside(p,k))?[i+1]:[])
          const sentence=list(start+'-'+n)
          check(sentence.every(k=>set.has(k)),'cut question')
          marks.set(n,{n,start,owner,window:w,local,context,absent,missing,complete,g})
       }
    }
 }
 readMap('ask_read.tsv','299ff07cd19da25912d041080e3721084ca598fb1a112799cbb3d57c0f8c1a59',true)
 check(equal([...marks.keys()],tagged)&&tagged.length===138&&groups.length===90,'questions')
 readMap('ask_extra.tsv','b97060ee6eea62050ca52159974217d5d87543d8d663d1712c7ed5fde413bdd8',false)
 const keys=[...marks.keys()].sort((a,b)=>a-b)
 const at=n=>{
    check(marks.has(n),'absent key')
    const rec=marks.get(n)
    return copy({...rec,passage:rec.g.ns.map(i=>cues[i-1])})
 }
 const report=['key\tgroup\tstart\towner\tarchive\tfollow_owner\tfollow_context\tfollow_missing\tread_missing\twhole_in']
 for(const n of keys){
    const {g,start,owner,window,local,context,absent,missing,complete}=marks.get(n)
    report.push([n,g.id,start,owner,window.join('-'),...[local,context,absent,missing,complete].map(pack)].join('\t'))
 }
 const count=arr=>arr.length
 const stats={}
 for(const marked of [true,false]){
    const rows=[...marks.values()].filter(r=>r.g.marked===marked)
    const gs=groups.filter(g=>g.marked===marked)
    const how=f=>count(rows.filter(f))
    stats[marked?'marked':'extra']={keys:rows.length,groups:gs.length,
       distinctCues:new Set(gs.flatMap(g=>g.ns)).size,
       followOwn:how(r=>r.local.length===r.g.follow.length),noFollowOwn:how(r=>!r.local.length),
       followAvailable:how(r=>!r.absent.length),noFollowAvailable:how(r=>r.absent.length===r.g.follow.length),
       startMissing:rows.filter(r=>r.start<r.window[0]).map(r=>r.n),
       wholeHere:how(r=>!r.missing.length),wholeElse:how(r=>r.missing.length&&r.complete.length),
       groupsTooWide:gs.filter(g=>!marks.get(g.keys[0]).complete.length).map(g=>g.id)}
 }
 const table=report.join('\n')+'\n'
 stats.uniqueRead=new Set(groups.flatMap(g=>g.ns)).size
 stats.hash=digest(table)
 return {keys,at,report:table,stats,windows:copy(windows)}
}
function test(read,chunk,digest){
 const q=prepare(read,chunk,digest)
 let changed=0,rejected=0
 for(const n of q.keys){
   const x=q.at(n),original=JSON.stringify(x)
   const {window,owner,g}=x,other=g.keys[0],before=JSON.stringify(q.at(other))
   check(g.ns.every(i=>x.missing.includes(i)!==inside(window,i)),'missing')
   check(g.follow.every(i=>x.absent.includes(i)!==inside(window,i)),'absent')
   check(x.complete.includes(owner)===!x.missing.length,'whole')
   x.passage[0][3]='';g.reading='';g.ns.pop();x.window[0]=0;x.complete.push(-1)
   check(original===JSON.stringify(q.at(n))&&before===JSON.stringify(q.at(other)),'shared')
   changed++
 }
 const reject=f=>{try{f()}catch{rejected++;return}throw Error('accepted')}
 for(const key of [0,1,1.1,2325,'2119',2120,NaN,null,{},[117]])reject(()=>q.at(key))
 for(const f of ['ask_read.tsv','ask_extra.tsv']){
    const lines=read(f).trimEnd().split('\n')
    for(let i=1;i<lines.length;i++){
       const altered=lines.filter((_,j)=>i!==j).join('\n')+'\n'
       reject(()=>prepare(n=>n===f?altered:read(n),chunk,digest))
    }
 }
 reject(()=>prepare(n=>n==='lesson.srt'?read(n).replace('?','.'):read(n),chunk,digest))
 reject(()=>prepare(read,n=>chunk(n)+' ',digest))
 return {changed,rejected,...q.stats}
}
module.exports={prepare,test}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2),file=p=>fs.readFileSync(p,'utf8')
 const args=[f=>file(f==='lesson.srt'?srt:path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),
     s=>crypto.createHash('sha256').update(s).digest('hex')]
 if(mode==='test')process.stdout.write(JSON.stringify(test(...args),null,2)+'\n')
 else{
    const q=prepare(...args)
    process.stdout.write(mode==='table'?q.report:JSON.stringify(mode?q.at(+mode):q.stats,null,2)+'\n')
 }
}
