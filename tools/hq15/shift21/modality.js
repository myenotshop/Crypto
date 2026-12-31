'use strict'
// Reviewer evidence, not an acceptance record. SRT and answer strings remain unchanged.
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

const pattern=/(?<![\p{L}\p{N}_])(?:завжди|ніколи|бажано|скоріш(?:е)?|швидше|можливо|[івй]мовір[а-яіїєґ]*|точно|точністю|зазвичай|зачасту|напевно|напевне|можливий|шанси|впевнений|впевнено|в[іи]рогід[а-яіїєґ]*)(?![\p{L}\p{N}_])/giu
const vocabulary=new Set(["точно","впевнено","можливо","швидше","напевно","скоріш","завжди","зачасту","точністю","зазвичай","вирогідність","вірогідно","впевнений","вірогідністю","вірогідність","ніколи","можливий","шанси","бажано"])
function inspect(srt,table,read,digest){
 check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','srt')
 check(digest(table)==='5bb5206bb31d32a58c8ceb6e66467c8764695467132ac6470b465e6e2a349057','notes')
 const p=frozen(read,digest)
 const {cues,windows}=spans(srt,p)
 const original=srt.trimEnd().split('\n\n')
 const all=[],again=[]
 for(const [n,,,words] of cues){
    const mark=(m)=>[n,[...words.slice(0,m.index)].length,m[0]]
    for(const m of words.matchAll(pattern))all.push(mark(m))
    for(const m of words.matchAll(/[\p{L}\p{N}_]+/gu))if(vocabulary.has(m[0].toLowerCase()))again.push(mark(m))
 }
 check(equal(all,again),'tokenization')
 const rows=table.trimEnd().split('\n').slice(1)
 const keys=new Map(),used=new Set()
 const closes=n=>!n||/[?!.]$/u.test(cues[n-1][3])
 const list=s=>s.split(',').map(Number)
 for(const [i,line] of rows.entries()){
   const r=line.split('\t')
   const [target,scope,role,keep,meaning,reject]=r
   check(r.length===6&&r.every(Boolean),'row')
   const full=[],must=list(keep)
   for(const range of scope.split(',')){
     const [a,b]=range.split('-').map(Number)
     check(a>0&&a<=b&&b<=2324&&(!full.length||a>full.at(-1)),'range')
     check(closes(a-1)&&closes(b),'cut sentence')
     for(let n=a;n<=b;n++){full.push(n);used.add(n)}
   }
   check(must.every((n,k)=>full.includes(n)&&(!k||n>must[k-1])),'pivot')
   for(const n of list(target)){
     check(full.includes(n)&&!keys.has(n),'target')
     keys.set(n,{line:i+2,role,full,must,meaning,reject})
   }
 }
 check(equal([...keys.keys()],[...new Set(all.map(x=>x[0]))]),'coverage')
 const pack=x=>x.join(',')||'-'
 const routes=['cue\tline\trole\twords_at_codepoint\towner\tall_parts\tfull\tpivots\towner_missing_pivots\towner_missing_context']
 let total=0,both=0,only=0,none=0,completeOwner=0,pivotOwner=0,failed=0
 const incomplete=[],unavailable=[]
 const inside=(n,i)=>windows[i][0]<=n&&windows[i][1]>=n
 function get(n){
   check(Number.isInteger(n)&&keys.has(n),'unknown cue')
   const row=keys.get(n),{full,must}=row
   const views=windows.flatMap((w,i)=>inside(n,i)?[{part:i+1,own:p[i].Codex.lines.includes(n),
     missing:full.filter(x=>!inside(x,i)),lost:must.filter(x=>!inside(x,i))}]:[])
   return {n,...row,forms:all.filter(x=>x[0]===n),source:full.map(x=>original[x-1]),views}
 }
 for(const n of keys.keys()){
    const sample=get(n)
    const {forms,views,full,must,role,line}=sample
    const owner=views.filter(x=>x.own)
    check(owner.length===1,'owner')
    const ok=views.filter(x=>!x.missing.length),narrow=views.filter(x=>!x.lost.length)
    total+=views.length;both+=ok.length;only+=narrow.length-ok.length;none+=views.length-narrow.length
    if(!ok.length)incomplete.push(n)
    if(!narrow.length)unavailable.push(n)
    if(!owner[0].missing.length)completeOwner++
    if(!owner[0].lost.length)pivotOwner++
    const numbers=a=>pack(a.map(x=>x.part))
    routes.push([n,line,role,pack(forms.map(([,k,v])=>v+'@'+k)),owner[0].part,numbers(views),numbers(ok),numbers(narrow),
      pack(owner[0].lost),pack(owner[0].missing)].join('\t'))
    function checkCopy(c){
      return c.n===n&&c.line===line&&equal(c.must,must)&&equal(c.full,full)&&equal(c.forms,forms)&&
       c.source.length===full.length&&c.source.every((s,k)=>s===original[full[k]-1])&&equal(c.views,views)&&
       c.meaning===sample.meaning&&c.reject===sample.reject&&c.role===role
    }
    check(checkCopy(sample),'normal')
    const no=c=>{check(!checkCopy(c),'accept');failed++}
    for(const k of full.keys()){
      no({...sample,source:sample.source.filter((_,j)=>j!==k)})
      no({...sample,source:sample.source.map((s,j)=>k===j?s+'!':s)})
    }
    for(const k of must.keys())no({...sample,must:must.filter((_,j)=>j!==k)})
    for(const k of forms.keys())no({...sample,forms:forms.filter((_,j)=>j!==k)})
    for(const k of views.keys())no({...sample,views:views.filter((_,j)=>j!==k)})
    no({...sample,meaning:sample.reject,reject:sample.meaning})
 }
 const out=routes.join('\n')+'\n'
 const result={tokens:all.length,forms:vocabulary.size,cues:keys.size,notes:rows.length,read:used.size,
  memberships:total,full:both,pivotsOnly:only,missingPivots:none,completeOwner,pivotOwner,incomplete,unavailable,failed,table:digest(out)}
 // Each public lookup returns a detached JSON tree. Repeated calls cannot alter the source.
 return {lookup:n=>JSON.parse(JSON.stringify(get(n))),table:out,stats:result}
}
module.exports={inspect}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2)
 const read=f=>fs.readFileSync(f,'utf8')
 const x=inspect(read(srt),read(path.join(__dirname,'modality.tsv')),
    f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 if(mode!==undefined&&mode!=='table'&&!/^[1-9]\d*$/.test(mode))throw Error('use [table|N]')
 process.stdout.write(mode==='table'?x.table:JSON.stringify(mode===undefined?x.stats:x.lookup(+mode),null,2)+'\n')
}
