'use strict'
// Lower bounds on invalidation, not a reconstruction of unavailable frame timestamps.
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


const pins={
 "sequence.py": "a8e59c35d0491b53825adc7304bed5da657275f05e54a5080d2644b9b981f028",
 "engine.py": "fda6ac0dbcd87e006f59816069f40412c900163b3f65f7531b0b8b7953e7f7a1",
 "readers.py": "bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7",
 "../coverage37/seconds.tsv": "6aafe9d7eb5160db0af7e0389d7c6c12c2087e2b5b3ba39d5d5c2f981b8a8b77",
 "../coverage37/counts.json": "d757d10c481fb59bb27cfd1f0c8e06dacc6bbfd509a6d03c2858ec50dd334cbc",
 "../v0521/evidence45.py": "f772e85f8a3cbd5bbd2a6c6e69ace890903e9015eb872969a827c83544d8ea61",
 "../v0521/edits.py": "de1b77a4573a791ca5a070d69c6e8b19f3008a5f9b59468a2669688f5d7e50f9"
}
const check=(v,m)=>{if(!v)throw Error(m)}
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const sum=a=>a.reduce((x,y)=>x+y,0)
function scope(files,read,digest){
 const p=frozen(read,digest),get={}
 for(const [f,h]of Object.entries(pins)){
   get[f]=files(f);check(digest(get[f])===h,f)
 }
 const counts=JSON.parse(get['../coverage37/counts.json'])
 const work=p.map((raw,j)=>{
   const a=raw.Codex,b=raw['Claude Code']
   for(const key of ['shown','first','last','lines'])check(equal(a[key],b[key]),key)
   check(a.shown[0][0]===a.first&&a.last+1===(p[j+1]?.Codex.first??counts.total_frames),'bounds')
   check(a.shown.length<=48,'cap')
   return {part:j+1,first:a.first,last:a.last,shown:a.shown,lines:a.lines,zooms:[+!!a.zoom.length,+!!b.zoom.length]}
 })
 const shots=work.flatMap(z=>z.shown),filled=new Set(),uncertain=new Set()
 for(const [j,[i,t]]of shots.entries()){
   if(j)check(i>shots[j-1][0]&&t>shots[j-1][1],'order')
   check(Number.isInteger(t)&&t>=0,'ms')
   filled.add(Math.floor(t/1000))
   if(t>0&&t%1000===0)uncertain.add(t/1000-1)
 }
 check(shots.length===counts.selected&&filled.size===counts.seconds_with_picture,'counts')
 check(shots.at(-1)[0]+1===counts.total_frames,'last')
 const gaps=[]
 for(let k=0;k<counts.seconds_including_tail;k++)if(!filled.has(k))gaps.push(k)
 check(gaps.length===counts.absent_bins,'gaps')
 const stamp=s=>s.split(':').reduce((a,b)=>60*a+Number(b),0)
 const old=get['../coverage37/seconds.tsv'].trimEnd().split('\n').slice(1).flatMap(s=>{
   const [l,r,n]=s.split('\t')
   check(stamp(r)-stamp(l)===+n,'row')
   return Array.from({length:+n},(_,i)=>stamp(l)+i)
 })
 check(equal(gaps,old),'bins')
 const sure=gaps.filter(k=>!uncertain.has(k))
 // A required bin lies strictly between two recorded image times. A trailing gap before
 // the next part still lies inside the current part's frame bounds.
 const runs=[]
 for(let j=1;j<shots.length;j++){
   const [i,t]=shots[j-1],[m,v]=shots[j]
   const from=Math.floor(t/1000)+1,to=Math.floor(v/1000)
   if(from>=to)continue
   const safe=to-(v%1000===0?1:0)
   check(m-i-1>=to-from,'room')
   runs.push({i,m,t,v,from,to,safe})
 }
 check(equal(gaps,runs.flatMap(r=>Array.from({length:r.to-r.from},(_,j)=>j+r.from))),'rebuild')
 check(equal(sure,runs.flatMap(r=>Array.from({length:r.safe-r.from},(_,j)=>j+r.from))),'rebuild safe')
 return {work,shots,runs,gaps,sure,counts}
}
function analyze(files,read,digest){
 const {work,shots,runs,gaps,sure}=scope(files,read,digest)
 const cols=['part','old_size','old_start','inside','after_last','required','new_start','min_start','min_skips_board','min_skips_bounds']
 const lines=[cols.join('\t')],rows=[]
 let start=0,before=0,mandatory=0
 for(const [j,w]of work.entries()){
   const own=runs.filter(x=>x.i>=w.first&&x.i<=w.last)
   const within=sum(own.filter(x=>x.m<=w.last).map(x=>x.to-x.from))
   const after=sum(own.filter(x=>x.m>w.last).map(x=>x.to-x.from))
   const must=sum(own.map(x=>x.safe-x.from))
   const n=w.shown.length,excess=Math.max(0,start+mandatory-48*j)
   const skipBoard=excess+must,skipBounds=excess+Math.max(0,n+must-48)
   const row=[j+1,n,start,within,after,must,start+before,start+mandatory,skipBoard,skipBounds]
   lines.push(row.join('\t'))
   rows.push({w,n,within,after,must,skipBoard,skipBounds})
   start+=n;before+=within+after;mandatory+=must
 }
 check(start===shots.length&&before===gaps.length&&mandatory===sure.length,'totals')
 const results={}
 for(const [name,burden]of [['rounded',r=>r.within+r.after],['required',r=>r.must]]){
   let pos=0
   const allowed=[],bounds=[],same=[],sameBounds=[]
   for(const [j,r]of rows.entries()){
     const k=burden(r)
     if(k===0){
       allowed.push(r)
       if(pos<=48*j)same.push(j+1)
     }
     if(k+r.n<=48){
       bounds.push(r)
       if(pos<=48*j)sameBounds.push(j+1)
     }
     pos+=r.n+k
   }
   const zoom=a=>sum(a.map(row=>sum(row.w.zooms)))
   const names=a=>a.map(r=>r.w.part)
   results[name]={pictures:pos,atLeast:Math.ceil(pos/48),
     anyBoard:allowed.length,anyBounds:bounds.length,anyZoom:zoom(bounds),
     boardTail:allowed.filter(r=>r.w.part>220).length,
     zoomTail:sum(bounds.filter(r=>r.w.part>220).map(r=>r.w.zooms[1])),
     same,sameBounds,possible:names(allowed)}
 }
 const alt=(uncovered,budget)=>{
   // Independent scan of the ordered picks, dropping at most budget required additions.
   const sequence=[]
   for(const [i,t]of shots)sequence.push({i,t})
   for(const n of uncovered)sequence.push({i:null,t:n*1000+500})
   sequence.sort((a,b)=>a.t-b.t)
   const offsets=new Map(sequence.map(({i},idx)=>[i,idx]))
   const board=[],bounds=[]
   for(const [j,w]of work.entries()){
     const a=offsets.get(w.first),b=offsets.get(w.last+1)??sequence.length
     const needed=Math.max(0,a-j*48)
     if(needed+(b-a)-w.shown.length<=budget)board.push(j+1)
     if(needed+Math.max(0,b-a-48)<=budget)bounds.push(j+1)
   }
   return {board,bounds}
 }
 const tests=[0,1,5,10,13,14,15,16,20,100,200,400,600,sure.length]
 for(const b of tests){
   const {board,bounds}=alt(sure,b)
   check(equal(board,rows.filter(r=>r.skipBoard<=b).map(r=>r.w.part)),'board')
   check(equal(bounds,rows.filter(r=>r.skipBounds<=b).map(r=>r.w.part)),'bounds')
 }
 const minLoss=key=>Math.min(...rows.map(x=>x[key]))
 const table=lines.join('\n')+'\n'
 const stats={pictures:shots.length,gaps:gaps.length,required:sure.length,omitted:gaps.length-sure.length,
   runs:runs.length,after:sum(rows.map(r=>r.after)),withAfter:rows.filter(r=>r.after).length,
   calls:sum(rows.map(r=>2+sum(r.w.zooms))),minBoard:minLoss('skipBoard'),minBounds:minLoss('skipBounds'),
   results,tests:tests.length,table:digest(table)}
 return {table,stats}
}
module.exports={scope,analyze}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [work,meta,chunks,mode]=process.argv.slice(2),read=p=>fs.readFileSync(p,'utf8')
 const a=analyze(f=>read(path.join(f.startsWith('../')?__dirname:work,f)),
   f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(mode==='table'?a.table:JSON.stringify(a.stats,null,2)+'\n')
}
