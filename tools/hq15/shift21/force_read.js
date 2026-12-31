'use strict'
// Locate an explicit set of words. Never infer semantics from a match.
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

const marker=/(?<![\p{L}\p{M}])(?:тільки|лише|виключно|(?:не)?достатньо|обов['’ʼ]?язково)(?![\p{L}\p{M}])/giu
function audit(srt,table,episodes,read,digest){
 check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
 check(digest(table)==='faac20d8a9c2fb3a64f8c6ea94084e22ff3c459b756a39bba9ed89231043048c','manual')
 check(digest(episodes)==='de0ecfb15b234342982c87f9472607f55841d502cd5ad34cdd008dc3ef457dc3','registry')
 const parts=frozen(read,digest),{cues,windows}=spans(srt,parts)
 const parse=s=>s.trimEnd().split('\n').slice(1).map(x=>x.split('\t'))
 const index=parse(episodes).map(([id,r])=>[+id,...r.split('–').map(Number)])
 check(parts.every(v=>equal(v.Codex.lines,v['Claude Code'].lines)&&equal(v.Codex.shown,v['Claude Code'].shown)),'sides')
 const found=cues.flatMap(([n,l,h,s])=>[...s.matchAll(marker)].map(m=>[n,m[0],[...s.slice(0,m.index)].length]))
 const checkWords=new Set(['тільки','лише','виключно','достатньо','недостатньо','обов’язково'])
 const again=cues.flatMap(([n,l,h,s])=>s.toLowerCase().replace(/['ʼ]/gu,'’').split(/[^\p{L}\p{M}’]+/u).filter(x=>checkWords.has(x)).map(x=>[n,x]))
 check(equal(found.map(([n,x])=>[n,x.toLowerCase().replace(/['ʼ]/gu,'’')]),again),'second scan')
 const rows=parse(table),targets=new Map()
 const buckets={}
 for(const [i,r] of rows.entries()){
    check(r.length===5&&r.every(Boolean),'columns')
    const [ids,spans,role]=r,scope=[]
    for(const range of spans.split(',')){
      const [l,h]=range.split('-').map(Number)
      check(l>0&&h>=l&&h<=2324&&(!scope.length||l>scope.at(-1)),'span')
      for(let n=l;n<=h;n++)scope.push(n)
    }
    for(const n of ids.split(',').map(Number)){
      check(scope.includes(n)&&!targets.has(n),'target')
      targets.set(n,{line:i+2,scope})
      buckets[role]=(buckets[role]||0)+1
    }
 }
 check(equal([...targets.keys()],[...new Set(found.map(v=>v[0]))]),'targets')
 const out=['cue\tform_offset\tnote_line\towner\tcore_missing\twindow_missing\tepisode\tepisode_missing\tall_parts\tfull_parts\tadditional_numbers']
 const join=a=>a.join(',')||'-'
 let core=0,wide=0,epi=0,total=0,complete=0,impossible=[],refs=0,rejected=0,extras=[]
 const hits=Array.from({length:2325},()=>[])
 windows.forEach(([l,h],i)=>{for(let n=l;n<=h;n++)hits[n].push(i+1)})
 for(const [n,{line,scope}] of targets){
   const forms=found.filter(r=>r[0]===n).map(([_,s,i])=>s+'@'+i)
   const owner=parts.findIndex(v=>v.Codex.lines.includes(n))
   const [l,h]=windows[owner]
   const episodes=index.filter(([id,a,b])=>a<=n&&b>=n)
   check(episodes.length===1,'episode')
   const [id,a,b]=episodes[0],all=hits[n],full=all.filter(i=>scope.every(x=>hits[x].includes(i)))
   check(equal(full,windows.flatMap(([start,end],i)=>start<=scope[0]&&end>=scope.at(-1)?[i+1]:[])),'reverse')
   const raw=scope.filter(x=>!parts[owner].Codex.lines.includes(x))
   const more=scope.filter(x=>x<l||x>h),add=scope.filter(x=>x<a||x>b)
   if(!raw.length)core++
   if(!more.length)wide++
   if(!add.length)epi++
   if(!full.length)impossible.push(n)
   total+=all.length;complete+=full.length
   refs+=scope.length;extras.push(...more)
   const source=scope.map(x=>[x,cues[x-1][3]])
   const accepts=r=>r.length===scope.length&&r.every(([q,s],i)=>scope[i]===q&&s===cues[q-1][3])
   check(accepts(source),'source')
   for(let j=0;j<source.length;j++){
     check(!accepts(source.filter((_,i)=>i!==j)),'missing')
     const copy=source.slice();copy[j]=[scope[j],source[j][1]+'!']
     check(!accepts(copy),'edit')
     rejected+=2
   }
   out.push([n,join(forms),line,owner+1,raw.length,more.length,id,add.length,join(all),join(full),join(more)].join('\t'))
 }
 return [JSON.stringify({forms:found.length,cues:targets.size,notes:rows.length,buckets,core,wide,epi,total,complete,impossible,
    refs,outside:extras.length,distinctOutside:new Set(extras).size,rejected},null,2)+'\n',out.join('\n')+'\n']
}
module.exports={audit}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2)
 const file=f=>fs.readFileSync(f,'utf8')
 process.stdout.write(audit(file(srt),file(path.join(__dirname,'force_read.tsv')),file(path.join(__dirname,'../../hq14/accept.tsv')),
 f=>file(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))[mode==='table'?1:0])
}
