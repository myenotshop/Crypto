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

const pattern=/подряд|підряд|поспіль|обнул|сброс|сбрасыв|суммир|прерванн|непрерывн\p{L}* сери|заново (?:сч|набр|отсч)|начинать (?:сч|отсч)|прерывани\p{L}* сери|разрыв\p{L}* (?:в )?сери/giu
function inspect(srt,table,read,digest){
 check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','srt')
 check(digest(table)==='20467308977fe4608817f8ac6df7cb3e5ffeaed6760c3b3555da592f4318e1e8','notes')
 const parts=frozen(read,digest),{cues,windows}=spans(srt,parts)
 const original=srt.trimEnd().split('\n\n'),{summary}=JSON.parse(read('meta.json'))
 const all=[...parts,summary]
 const classified=new Map(),entries=new Map(),coverage=new Set()
 const notes=table.trimEnd().split('\n').slice(1)
 const closes=n=>!n||/[?!.]$/u.test(cues[n-1][3])
 let refused=0
 for(const [i,line]of notes.entries()){
   const [keys,topic,role,ranges,comment]=line.split('\t')
   const scope=[]
   for(const pair of ranges==='-'?[]:ranges.split(',')){
     const [l,h]=pair.split('-').map(Number)
     check(l>0&&l<=h&&h<=2324&&closes(l-1)&&closes(h)&&(!scope.length||scope.at(-1)<l),'boundary')
     for(let n=l;n<=h;n++){scope.push(n);coverage.add(n)}
   }
   for(const key of keys.split(',')){
     check(!classified.has(key),'duplicate')
     classified.set(key,{row:i+2,topic,role,ranges,comment,scope})
   }
 }
 const routes=['id\tfield\tstage\tnote_line\tstart\tend\thit\thistorical_window\tmissing_from_window']
 const topics={},roles={},fields={},stages={}
 const inc=(m,k)=>m[k]=(m[k]||0)+1
 const reject=b=>{check(!b,'accepted');refused++}
 const reverse=[]
 for(const [i,pair] of all.entries())for(const [letter,name]of [['A','Codex'],['B','Claude Code']]){
   const v=pair[name],isSum=i===378
   if(!isSum)check(equal(v.lines,pair.Codex.lines)&&equal(v.shown,pair.Codex.shown),'alignment')
   for(const field of ['rules','gaps','observations']){
     const id=(isSum?'S':i+1)+letter+field[0]
     const body=v[field],matches=[...body.matchAll(pattern)]
     if(!matches.length)continue
     const note=classified.get(id)
     check(note&&!entries.has(id),id)
     const stage=isSum?'summary':v.zoom.length?'after_zoom':'board'
     inc(topics,note.topic);inc(roles,note.role);inc(fields,field);inc(stages,stage)
     const w=isSum?null:windows[i],missing=w?note.scope.filter(n=>n<w[0]||n>w[1]):null
     const chars=[...body],locations=[]
     for(const m of matches){
       const start=[...body.slice(0,m.index)].length,end=start+[...m[0]].length
       check(chars.slice(start,end).join('')===m[0],'literal')
       reject(chars.slice(start,end-1).join('')===m[0])
       reject(chars.slice(start+1,end+1).join('')===m[0])
       locations.push({start,end,hit:m[0]})
       routes.push([id,field,stage,note.row,start,end,m[0],w?w.join('-'):'-',w?missing.length:'-'].join('\t'))
     }
     entries.set(id,{id,field,stage,body,locations,window:w,missing,...note,
        passage:note.scope.map(n=>original[n-1])})
   }
 }
 // Reverse scan: check all classification keys and the text at every stored offset.
 for(const key of classified.keys()){
   const [,value,side,code]=key.match(/^(S|[1-9]\d*)([AB])([rgo])$/)
   const v=(value==='S'?summary:parts[+value-1])[side==='A'?'Codex':'Claude Code']
   const source=v[({r:'rules',g:'gaps',o:'observations'})[code]]
   const result=entries.get(key)
   check(result?.body===source,'field')
   for(const x of result.locations){
     check([...source].slice(x.start,x.end).join('')===x.hit,'span')
     reverse.push(key+'@'+x.start)
   }
   for(const [i,n]of result.scope.entries()){
     check(original[n-1]===result.passage[i],'word')
     reject(original[n-1]===result.passage[i]+'!')
   }
 }
 check(reverse.length===routes.length-1&&new Set(reverse).size===reverse.length,'reverse')
 const lookup=id=>{check(entries.has(id),'unknown');return JSON.parse(JSON.stringify(entries.get(id)))}
 for(const [id,sample]of entries){
   const copy=lookup(id)
   copy.locations[0].hit='?';copy.scope.length=0;copy.passage.length=0
   if(copy.window)copy.window[0]=0
   check(equal(sample,lookup(id)),'alias')
 }
 const out=routes.join('\n')+'\n'
 const stats={fieldsChecked:all.length*6,matches:reverse.length,entries:entries.size,notes:notes.length,
   distinctSpeech:coverage.size,fields,topics,roles,stages,refused,table:digest(out)}
 return {lookup,stats,table:out}
}
module.exports={inspect}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2)
 const read=f=>fs.readFileSync(f,'utf8')
 const x=inspect(read(srt),read(path.join(__dirname,'series_read.tsv')),
    f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(mode==='table'?x.table:JSON.stringify(mode===undefined?x.stats:x.lookup(mode),null,2)+'\n')
}
