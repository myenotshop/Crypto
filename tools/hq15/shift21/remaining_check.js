'use strict'
// Check the time limits of four additional pairs of gap fields, not the pictures or lesson claims.
const check=(v,m)=>{if(!v)throw Error(m)}
const pins={
 "remaining_a.tsv": "420762c019818288322e6ae1b555096588f5c2bdba28b4cdec16e354c4228ee1",
 "remaining_b.tsv": "c49966bb0db2e8ec68dec21a9759dbd31d36a2bd99b36aefb506b20435cd5455",
 "remaining_c.tsv": "7d6e3df2d6acd980dee1a5adc3175bc9108f93ae22fddc93c2344f4fc458faae"
}
function prepare(read,chunk,digest){
 const tables=Object.entries(pins).map(([f,h])=>{
   const t=read(f)
   check(digest(t)===h,f)
   return t.trimEnd().split('\n')
 })
 const head=tables[0][0]
 check(tables.every(a=>a[0]===head),'columns')
 const data=tables.flatMap(a=>a.slice(1)).sort((a,b)=>parseInt(a,10)-parseInt(b,10))
 const table=[head,...data].join('\n')+'\n'
 const merged=require('./remaining_pairs.js').open(read,chunk,digest,table)
 const {stats:s}=merged
 check(s.baseline+s.added===2324&&s.rows===62&&s.chosen.length===61,'coverage')
 const time=t=>t.split(/[:,]/).map(Number).reduce((a,b,i)=>a*(i===3?1000:60)+b,0)
 const count=['group\tpart\tcue\tstart_ms\tend_ms\tmain\tshown_in_cue\tA_detail\tB_detail']
 const records=new Map()
 for(let g=54;g<=57;g++){
   const [x]=merged.get(g),A=x.answers.Codex,B=x.answers['Claude Code']
   check(x.samples.every(t=>t.key==='gaps')&&JSON.stringify(A.shown)===JSON.stringify(B.shown),'origin')
   for(const raw of x.source){
     const [id,stamp]=raw.split('\n'),n=+id,[l,h]=stamp.split(' --> ').map(time)
     const ids=A.shown.filter(([i,t])=>l<=t&&t<h).map(x=>x[0])
     const a=A.zoom.filter(i=>ids.includes(i)),b=B.zoom.filter(i=>ids.includes(i))
     check(!records.has(n)&&l<h,'cue')
     records.set(n,{l,h,ids,a,b,part:x.part})
     count.push([g,x.part,n,l,h,Number(A.lines.includes(n)),ids.join(',')||'-',a.join(',')||'-',b.join(',')||'-'].join('\t'))
   }
   for(const t of [A,B])for(const i of t.zoom){
      const [id,ms]=t.shown.find(y=>y[0]===i)
      const listed=Array.from(records).filter(([n,y])=>y.part===x.part&&y.ids.includes(i)).map(([n])=>n)
      check(JSON.stringify(listed)===JSON.stringify(x.source.filter(z=>{
        const [l,h]=z.split('\n')[1].split(' --> ').map(time)
        return ms>=l&&ms<h
      }).map(z=>parseInt(z,10)))&&id===i,'detail')
   }
 }
 const a=records.get(1569),b=records.get(1570)
 check(a.ids.length===2&&!a.a.length&&!a.b.length&&b.a.length===2&&b.b.length===2&&b.a.every(i=>!b.b.includes(i)),'question')
 const v=records.get(1618),w=records.get(1658)
 const last=g=>{
    const [x]=merged.get(g)
    return [x.answers.Codex,x.answers['Claude Code']].map(y=>Math.max(...y.shown.filter(([i])=>y.zoom.includes(i)).map(x=>x[1])))
 }
 const end=last(55).map(ms=>v.h-ms),delta=last(56).map(ms=>ms-w.l)
 check(end.join()==='1357,1357'&&delta.join()==='-570,13'&&w.a.length===0&&w.b.join()==='297524','edge')
 const seven=[...records.entries()].filter(([n])=>n>=1684&&n<=1690).map(([n,y])=>y)
 const shown=new Set(seven.flatMap(x=>x.ids))
 check(seven.length===7&&shown.size===26&&seven.every(x=>x.ids.length&&!x.a.length&&!x.b.length),'last')
 const windows=count.join('\n')+'\n'
 return {merged,windows,summary:{rows:s.rows,selected:s.baseline,more:s.added,read:s.read,own:s.own,tests:s.tests,
   hash:s.input,positions:s.result,cues:records.size,end1618:end,start1658:delta,shown1684to1690:shown.size,
   catalogue:digest(windows)}}
}
module.exports={prepare}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2),file=p=>fs.readFileSync(p,'utf8')
 const a=prepare(f=>file(f==='lesson.srt'?srt:path.join(__dirname,f)),
   f=>file(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(mode==='table'?a.windows:JSON.stringify(a.summary,null,2)+'\n')
}
