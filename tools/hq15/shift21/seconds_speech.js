'use strict'
// The nearest archived pictures on either side of a run were reviewed in different parts.
const {scope}=require('./seconds_reuse.js')
const check=(x,s)=>{if(!x)throw Error(s)}
function analyze(srt,notes,files,read,digest){
 check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','srt')
 check(digest(notes)==='4edf7ee16d286aa08d5785890413ea6122a18d13b55aa7f123edd8da27d2f368','notes')
 const {work,runs}=scope(files,read,digest)
 const all=JSON.parse(read('meta.json')).chunks.flatMap(h=>JSON.parse(read(h+'.json')))
 const rows=notes.trimEnd().split('\n').slice(1).map(s=>s.split('\t'))
 const stamp=s=>s.split(/[:,]/).map(Number).reduce((t,x,i)=>t*(i===3?1000:60)+x,0)
 const cues=[null,...srt.trimEnd().split('\n\n').map((s,j)=>{
   const [n,b,...w]=s.split('\n'),[l,r]=b.split(' --> ').map(stamp)
   check(+n===j+1&&l<r,'cue')
   return {n:j+1,l,r,body:w.join(' ')}
 })]
 const owner=new Map(work.flatMap(x=>x.shown.map(([id])=>[id,x.part])))
 const cuts=runs.filter(r=>owner.get(r.i)!==owner.get(r.m))
 check(cuts.length===rows.length&&rows.length===24,'open')
 const table=['left_part\tfirst_second\tuntil_second\tlast_shot_left\tfirst_shot_right\tinside_srt\tlast_cue_left\tfirst_cue_right\tread\twindow_left\twindow_right\tmissing_left\tmissing_right\tmissing_union\tleft_start\tleft_stop\tright_start\tright_stop']
 const fields={g:'gaps',o:'observations',r:'rules'},words=new Set(),seen=new Set()
 let total=0,spoken=0,empty=0,side=0,united=0,textless=0,caseL=0
 const ranges=work.map(t=>{
    const lo=t.shown[0][1]-30000,hi=t.shown.at(-1)[1]+30000
    const inside=cues.slice(1).filter(c=>(c.n>=t.lines[0]-1&&c.n<=t.lines.at(-1)+1)||(c.l<=hi&&c.r>=lo))
    const a=inside[0].n,b=inside.at(-1).n
    check(b-a+1===inside.length,'range')
    return [a,b]
 })
 const count=(l,h,a,b)=>Math.max(0,a-l)+Math.max(0,h-b)
 const off=(k,tag,quote)=>{
   check(/^[AB][rog]$/u.test(tag),'tag')
   const full=all[k-1][tag[0]==='A'?'Codex':'Claude Code'][fields[tag[1]]]
   const b=full.split('\nСвязи SRT')[0]
   check(quote.length>=5&&b.split(quote).length===2,'quote '+k)
   const start=[...b.slice(0,b.indexOf(quote))].length,end=start+[...quote].length
   check([...full].slice(start,end).join('')===quote,'position')
   return [start,end]
 }
 for(const [j,r]of cuts.entries()){
   const [n,key,L,Q,R,S,role,why]=rows[j],p=owner.get(r.i)
   check(p===+n&&p+1===owner.get(r.m)&&L[0]!==R[0]&&role&&why,'row')
   const [a,b]=key.split('-').map(Number)
   const last=work[p-1].lines.at(-1),first=work[p].lines[0]
   check(last+1===first&&a<=last&&b>=first,'cut')
   check((a===1||/[.!?]$/u.test(cues[a-1].body))&&/[.!?]$/u.test(cues[b].body),'sentence')
   const list=cues.slice(1).filter(c=>c.l<r.to*1000&&c.r>r.from*1000).map(c=>c.n)
   check(list.every(n=>n>=a&&n<=b),'inside')
   let any=false
   for(let k=r.from;k<r.to;k++){
     total++
     if(list.some(i=>cues[i].l<(k+1)*1000&&cues[i].r>k*1000)){any=true;spoken++}
   }
   if(!any)empty++
   if(list.includes(last))caseL++
   for(const i of list)seen.add(i)
   for(let i=a;i<=b;i++)words.add(i)
   const x=ranges[p-1],y=ranges[p]
   check(x[1]>=y[0]-1&&y[1]>=x[0]-1,'window')
   const misses=[x,y,[Math.min(x[0],y[0]),Math.max(x[1],y[1])]].map(([l,h])=>count(a,b,l,h))
   side+=+!!misses[0]+(+!!misses[1])
   united+=+!!misses[2];textless+=misses[2]
   table.push([p,r.from,r.to,r.i,r.m,list.join(',')||'-',last,first,key,x.join('-'),y.join('-'),...misses,...off(p,L,Q),...off(p+1,R,S)].join('\t'))
 }
 const report=table.join('\n')+'\n'
 const stats={cuts:cuts.length,total,spoken,empty,noText:total-spoken,overlapping:seen.size,lastInGaps:caseL,
   allRead:words.size,missingWindows:side,missingUnion:united,missingRowsWithRepeats:textless,hash:digest(report)}
 return {stats,report}
}
module.exports={analyze}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [work,meta,chunks,srt,mode]=process.argv.slice(2),read=p=>fs.readFileSync(p,'utf8')
 const a=analyze(read(srt),read(path.join(__dirname,'seconds_speech.tsv')),f=>read(path.join(f.startsWith('../')?__dirname:work,f)),
    f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(mode==='table'?a.report:JSON.stringify(a.stats,null,2)+'\n')
}
