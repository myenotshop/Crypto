'use strict'
// Teacher-side verification. Output consists solely of counts.
const {bounds,timeline}=require('./listen_bounds.js')
const check=(v,k)=>{if(!v)throw Error(k)}
function verify(read,hash){
 const s=read('lesson.srt'),tsv=read('listen_bounds.tsv')
 check(bounds(s,hash)===tsv,'view')
 const vv=tsv.trimEnd().split('\n').slice(1).map(r=>r.split('\t').map(Number))
 const stamps=read('reading_index.tsv').trimEnd().split('\n').slice(1)
 const t=stamp=>Date.parse('1970-01-01T'+stamp.replace(',','.')+'Z')
 const cc=stamps.map((line,i)=>{
    const [n,range]=line.split('\t')
    check(+n===1+i,'order')
    return range.split(' --> ').map(t)
 })
 check(cc.length===2324&&vv.length===4,'count')
 const map=read('handoff_refs.tsv').split('\n')[9].split('\t')
 check(map[0]==='A'&&map[1]==='29','reference')
 const want=map[2].split(',').flatMap(p=>{
    const [l,r=l]=p.split('-').map(Number)
    return Array.from({length:r-l+1},(_,i)=>l+i)
 })
 const seen=new Set()
 let length=0,edges=0
 for(const [lo,hi,l,r,a,b]of vv){
    check(Math.round(l*16000)===a&&Math.round(r*16000)===b,'unit')
    length+=b-a
    for(const [i,[start,end]]of cc.entries()){
       const inside=i+1>=lo&&i+1<=hi
       check(inside?(start*16>=a&&end*16<=b):(end*16<=a||start*16>=b),'interval')
       if(!inside)continue
       check(!seen.has(i+1),'overlap')
       seen.add(i+1)
    }
    edges+=2
 }
 check(want.every(n=>seen.has(n))&&new Set(want).size===8,'coverage')
 const blank=s.trimEnd().split('\n\n').map(b=>b.split('\n').slice(0,2).join('\n')+'\n?').join('\n\n')+'\n'
 check(JSON.stringify(timeline(blank))===JSON.stringify(timeline(s)),'payload')
 let refused=0
 for(const data of [blank,s.replaceAll('\n','\r\n'),s.slice(1),s.replace('01:44:56,740','01:44:56,741')]){
    try{bounds(data,hash)}catch(e){if(e.message==='SRT version')refused++}
 }
 check(refused===4,'version')
 return {windows:vv.length,edges,focus:want.length,enclosed:seen.size,samples:length,seconds:length/16000,refused}
}
module.exports={verify}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const get=p=>fs.readFileSync(p==='lesson.srt'?process.argv[2]:path.join(__dirname,p),'utf8')
 const result=verify(get,s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(JSON.stringify(result,null,2)+'\n')
}
