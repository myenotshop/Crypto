'use strict'
// Check numeric references only. Context availability does not establish the meaning of a citation.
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


function inspect(srt,read,digest){
 check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','speech')
 const parts=frozen(read,digest),{windows,cues}=spans(srt,parts),source=srt.trimEnd().split('\n\n')
 const close=n=>n===0||/[.?!]$/u.test(cues[n-1][3])
 const groups=new Map(),seen=new Map(),rejected=[],refs=new Set(),rows=[],edges=new Set(),numbers=new Set()
 const counts={},edgeTable=['part\tside\tfield\tend\tcue\tstart\tstop\tsentence\tresult']
 const reg=/(?<![\p{L}\d:])(\d{1,4})(?![\p{L}\d:%])/gu
 for(const [j,[l,r]]of windows.entries()){
   check(equal(parts[j].Codex.lines,parts[j]['Claude Code'].lines)&&equal(parts[j].Codex.shown,parts[j]['Claude Code'].shown),'input')
   for(const [end,q]of [['L',l],['R',r]]){
     let a=q,b=q
     while(!close(a-1))a--
     while(b<2324&&!close(b))b++
     if(end==='L'?a===q:b===q)continue
     const key=a+'-'+b
     for(const [side,name]of [['A','Codex'],['B','Claude Code']])for(const field of ['rules','observations','gaps']){
       const body=parts[j][name][field].split('\nСвязи SRT')[0]
       const id=(j+1)+side+field[0]
       const times=[...body.matchAll(/\d{1,2}:\d\d:\d\d[,.]\d{3}/gu)]
       const hits=[...body.matchAll(reg)].filter(m=>m[0]===String(q))
       for(const m of hits){
         const i=m.index,z=i+m[0].length,from=[...body.slice(0,i)].length,to=from+m[0].length
         const inTime=times.some(t=>t.index<=i&&z<=t.index+t[0].length)
         check([...parts[j][name][field]].slice(from,to).join('')===String(q),'span')
         const row=[j+1,side,field,end,q,from,to,key,inTime?'time':'reference']
         edgeTable.push(row.join('\t'))
         if(inTime){rejected.push([id,q]);continue}
         refs.add(j);numbers.add(q);edges.add(end+q)
         if(!groups.has(key))groups.set(key,{a,b,items:[]})
         if(!seen.has(id+end)){
           counts[field]=(counts[field]||0)+1
           const item={id,side,field,end,part:j+1,q,positions:[]}
           groups.get(key).items.push(item)
           seen.set(id+end,item)
         }
         seen.get(id+end).positions.push([from,to])
         rows.push(row)
       }
     }
   }
 }
 check(equal(rejected,[['23Ao',300],['49Ao',400],['81Ao',650],['113Bo',783]]),'clock')
 const dual=[],hole=[],intersect=[],touch=[],same=[],allCandidates=new Set()
 const map=['phrase\tstart_side\tend_side\tmissing_between\twhole_parts']
 function range(a,b){return Array.from({length:b-a+1},(_,i)=>a+i)}
 const edge=list=>list.map(x=>x.id+'@'+x.q).join(',')||'-'
 for(const [key,g]of groups){
   const {a,b,items}=g
   const L=items.filter(t=>t.end==='L'),R=items.filter(t=>t.end==='R')
   const opts=windows.flatMap(([s,e],j)=>s<=a&&e>=b?[j+1]:[])
   for(const n of opts)allCandidates.add(n)
   check(opts.length>0,'whole '+key)
   for(const x of items){
     check(!opts.includes(x.part),'clipped')
   }
   g.parts=opts
   let gap=null
   if(L.length&&R.length){
     dual.push(key)
     const l=Math.min(...L.map(t=>t.q)),r=Math.max(...R.map(t=>t.q))
     gap=range(r+1,Math.max(r,l-1))
     const clipped=items.map(t=>windows[t.part-1])
     const missed=range(a,b).filter(n=>clipped.every(([s,e])=>n<s||n>e))
     check(equal(gap,missed),'gap')
     if(gap.length)hole.push([key,...gap])
     else if(l===r+1)touch.push(key)
     else intersect.push(key)
     if(L.some(x=>R.some(y=>x.q===y.q)))same.push(key)
   }
   map.push([key,edge(L),edge(R),gap===null?'-':gap.join(',')||'none',opts.join(',')].join('\t'))
 }
 const resolve=key=>{
   const g=groups.get(key)
   check(g,'phrase')
   return JSON.parse(JSON.stringify({...g,passage:source.slice(g.a-1,g.b)}))
 }
 let changed=0
 for(const key of groups.keys()){
   const one=resolve(key),before=JSON.stringify(one)
   one.items[0].positions.shift();one.parts.pop();one.passage[0]=''
   check(before===JSON.stringify(resolve(key)),'alias')
   changed++
 }
 // Independently count numeric fields at the two boundaries, not just rows.
 const uniqueFields=new Set(rows.map(r=>r.slice(0,3).join('/')))
 const total=rows.length
 const report=edgeTable.join('\n')+'\n',phrases=map.join('\n')+'\n'
 const stats={parts:refs.size,numbers:numbers.size,edges:edges.size,fields:uniqueFields.size,fieldEdges:seen.size,counts,total,
    discardedTimes:rejected,phrases:groups.size,dual:dual.length,hole,touch:touch.length,intersect:intersect.length,same,
    candidates:allCandidates.size,changed,rowsHash:digest(report),phraseHash:digest(phrases)}
 return {resolve,stats,report,phrases}
}
module.exports={inspect}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2),file=f=>fs.readFileSync(f,'utf8')
 const q=inspect(file(srt),f=>file(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(mode==='fields'?q.report:mode==='phrases'?q.phrases:JSON.stringify(mode?q.resolve(mode):q.stats,null,2)+'\n')
}
