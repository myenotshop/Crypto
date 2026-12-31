'use strict'
// Reconstruct the existing sample by its public 1-based numbers. No processing of pictures.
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


const pins={
  "readers.py": "bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7",
  "../../../l1_speed/README.md": "17ed9e934cfdba522dbee1e07e33c2a3d0baeaad2415877a3f86bd93afc4e98b",
  "../../../l1_speed/review.py": "8eb92fa31d0802c62cd3299af09a43c3a5ffe9dacb37d76f4bc9f063e885766d",
  "../../../l1_speed/verified/results.json": "48d7dcef1cb38eda66f97278fe9af25476fd7b6322ddae4b87d9702294b72372",
  "bottleneck.txt": "741adf135bb5a88887e4cd61c08a6fc19748f1d4272ae9adb9e97db184d423b5"
}
const range=(l,h)=>Array.from({length:h-l+1},(_,i)=>l+i)
const intersect=(xs,ys)=>xs.filter(n=>ys.includes(n))
const uniq=xs=>[...new Set(xs)].sort((a,b)=>a-b)
const span=xs=>xs.length?xs[0]+'-'+xs.at(-1):'-'
function prepare(read,chunk,digest){
 for(const [f,x]of Object.entries(pins))check(digest(read(f))===x,'version '+f)
 const reader=read('readers.py'),tail=read('bottleneck.txt')
 check(reader.includes('list(enumerate(blocks))')&&reader.includes("ask(f'part-{n}'")&&reader.includes("ask(f'zoom-{n}'"),'file names')
 const doc=read('../../../l1_speed/README.md')
 const selected=doc.match(/на частях ([0-9, ]+)\. Критерий для четырёх/)[1].split(', ').map(Number)
 const reference=JSON.parse(read('../../../l1_speed/verified/results.json'))
 const look=read('../../../l1_speed/review.py').split('CASES = [')[1].split(']')[0]
 const cases=[...look.matchAll(/\('(\w+)',(\d+),(\d+)\)/g)].map(([,id,a,b])=>({id,nums:range(+a,+b)}))
 check(cases.length===7&&selected.length===12&&reference.parts.length===57,'controls')
 const q=require('./ask_read.js').prepare(read,chunk,digest),parts=frozen(chunk,digest)
 const all=range(1,378)
 const {windows}=spans(read('lesson.srt'),parts)
 check(equal(q.windows,windows),'windows')
 const addresses=all.map(i=>{
    const {Codex:a,'Claude Code':b}=parts[i-1],window=windows[i-1],pics=a.shown.map(e=>e[0])
    check(equal(a.shown,b.shown)&&equal(a.lines,b.lines)&&a.first===b.first&&a.last===b.last,'boundaries')
    for(const x of [a.zoom,b.zoom])check(x.length<=4&&equal(x,uniq(x))&&equal(intersect(x,pics),x),'zoom')
    return {part:i,file:'part-'+(i-1),first:a.first,last:a.last,own:a.lines,window:range(...window),
       pics,sheets:Math.ceil(pics.length/4),zoomA:a.zoom,zoomB:b.zoom,common:intersect(a.zoom,b.zoom)}
 })
 const get=i=>addresses[i-1]
 const focus=uniq([...addresses.filter(x=>!x.own.length).map(x=>x.part),
   ...addresses.filter(x=>cases.some(y=>intersect(x.own,y.nums).length)).flatMap(x=>[x.part-1,x.part,x.part+1])]).filter(i=>i>=1&&i<=378)
 check(equal(focus,reference.parts),'focus')
 const pick=ids=>{
    const rows=ids.map(get),members=rows.flatMap(x=>x.own),access=uniq(rows.flatMap(x=>x.window))
    const zoomSizes={},overlap={}
    for(const x of rows){
       const key=x.zoomA.length+'/'+x.zoomB.length
       zoomSizes[key]=(zoomSizes[key]||0)+1
       const k=x.common.length
       overlap[k]=(overlap[k]||0)+1
    }
    const requests=2*ids.length+rows.filter(x=>x.zoomA.length).length+rows.filter(x=>x.zoomB.length).length
    const marks=q.keys.filter(n=>members.includes(n))
    const full=marks.filter(n=>q.at(n).g.ns.every(m=>access.includes(m)))
    return {parts:ids.length,own:members.length,available:access.length,noOwn:rows.filter(x=>!x.own.length).map(x=>x.part),
       pictures:rows.flatMap(x=>x.pics).length,sheets:rows.reduce((n,x)=>n+x.sheets,0),
       zoomA:rows.flatMap(x=>x.zoomA).length,zoomB:rows.flatMap(x=>x.zoomB).length,
       common:rows.flatMap(x=>x.common).length,zoomSizes,overlap,requests,marks:marks.length,full:full.length}
 }
 const survey=[all,focus,selected,selected.map(i=>i+1)].map(pick)
 check(survey[0].requests===reference.board_zoom_all&&survey[1].requests===reference.board_zoom_focus,'volume')
 const own=selected.flatMap(i=>get(i).own),access=uniq(selected.flatMap(i=>get(i).window))
 const checks=cases.map(({id,nums})=>({id,cues:nums.length,own:intersect(nums,own).length,seen:intersect(nums,access).length,
   whole:selected.filter(i=>nums.every(n=>get(i).window.includes(n)))}))
 const chosen=q.keys.filter(n=>own.includes(n))
 const missed=chosen.map(n=>[n,q.at(n).g.ns.filter(k=>!access.includes(k))]).filter(x=>x[1].length)
 const sideB=addresses.filter(x=>x.part>220)
 check(sideB.length===158&&sideB.filter(x=>x.zoomB.length).length===155&&tail.startsWith('B only; 357 writes'),'resumption')
 const sampleTail=intersect(selected,sideB.map(x=>x.part))
 const prior=sampleTail.reduce((n,i)=>n+1+Number(get(i).zoomB.length>0),0)
 const rows=['part\tboard_file\tfirst\tlast\town\twindow\tpictures\tsheets\tzoom_A\tzoom_B\tcommon\tfocus\tlater_B\tkeys']
 for(const i of selected){
    const x=get(i)
    rows.push([i,x.file,x.first,x.last,span(x.own),span(x.window),x.pics.length,x.sheets,
       x.zoomA,x.zoomB,x.common.join(',')||'-',+focus.includes(i),+sampleTail.includes(i),
       intersect(q.keys,x.own).join(',')||'-'].join('\t'))
 }
 const report=rows.join('\n')+'\n'
 const stats={all:survey[0],focus:survey[1],sample:survey[2],usingFileIndex:survey[3],
   overlapsFocus:intersect(selected,focus),retainedIfShifted:intersect(selected,selected.map(i=>i+1)),checks,chosen,missed,
   sampleTail,tailRequests:prior,hash:digest(report)}
 const at=i=>{check(selected.includes(i),'sample');return JSON.parse(JSON.stringify(get(i)))}
 return {report,stats,at}
}
function test(read,chunk,digest){
 const q=prepare(read,chunk,digest)
 let rejected=0,changed=0
 const reject=f=>{try{f()}catch{rejected++;return}throw Error('accepted')}
 const ns=q.report.trimEnd().split('\n').slice(1).map(l=>Number(l.split('\t')[0]))
 const rows=ns.map(i=>q.at(i))
 for(const {part:i}of rows){
    const view=q.at(i),before=JSON.stringify(view)
    for(const col of ['window','own','pics','common','zoomA','zoomB'])view[col].push(-1)
    check(JSON.stringify(q.at(i))===before,'alias')
    changed++
 }
 for(const n of [...range(0,379).filter(i=>!ns.includes(i)),'40',40.1,false,[117]])reject(()=>q.at(n))
 for(const f of Object.keys(pins))reject(()=>prepare(n=>read(n)+(f===n?' ':''),chunk,digest))
 const c=q.stats.sample
 check(c.own===new Set(rows.flatMap(x=>x.own)).size&&c.pictures===new Set(rows.flatMap(x=>x.pics)).size,'inventory')
 const a=new Set(rows.flatMap(x=>x.zoomA)),b=new Set(rows.flatMap(x=>x.zoomB))
 check(a.size+b.size-new Set([...a,...b]).size===c.common,'sets')
 check(c.requests===rows.length*4&&q.stats.tailRequests===16,'shape')
 return {changed,rejected,...q.stats}
}
module.exports={prepare,test}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,reader,mode]=process.argv.slice(2),file=p=>fs.readFileSync(p,'utf8')
 const args=[f=>file(f==='lesson.srt'?srt:f==='readers.py'?reader:path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),
     s=>crypto.createHash('sha256').update(s).digest('hex')]
 if(mode==='test'){process.stdout.write(JSON.stringify(test(...args),null,2)+'\n');return}
 const q=prepare(...args)
 process.stdout.write(mode==='table'?q.report:JSON.stringify(mode?q.at(+mode):q.stats,null,2)+'\n')
}
