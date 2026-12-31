'use strict'
// Roles assigned after reading the fields. Requiring exact addresses guards this particular archive only.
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



const groups={
  "line": "103Ar 103Ag 103Br 104Ar 104Ag 104Br 104Bg 105Ar 105Ao 105Ag 105Br 105Bg 106Ar 106Ag 106Br 106Bg 107Ar 107Ag 107Br 107Bg 108Ar 108Ag 108Br 108Bo 109Ar 109Ag 110Bg",
  "local": "157Ar 157Ag 157Br 157Bg 158Ar 158Ao 158Br 158Bo 158Bg 159Ao 159Bo 159Bg",
  "label": "241Bg 272Bg 274Bg 275Bg 276Bg 302Bg",
  "caution": "272Br",
  "withdrawn": "277Bg 348Bg",
  "distinct": "316Br 317Ar 317Ag 317Br 318Ar 318Ao 318Ag 318Br 318Bo 318Bg 319Ar 319Ag 319Br",
  "align": "326Ar 326Ag 326Br 327Ar 327Ag 327Br 327Bg 328Ar 328Ao 328Ag 328Br 328Bo 328Bg 329Ar 329Ag 329Br 329Bo 329Bg",
  "tip": "345Bo"
}
const phrases={line:[742,752],local:[1005,1021],distinct:[1833,1846],align:[1902,1910]}
const related={label:[1833,1846],caution:[1833,1846],withdrawn:[1833,1846],tip:[2036,2039]}
const matches=body=>[...body.matchAll(/(?:ш[иі]фт\p{L}*|[cс][hн][oо][cс][hн]|ч[oо]ч|[sс]h[iі]ft|(?:локальн|ранн)\p{L}{0,5}(?:\s+|[-–—«»"'()\u00a0])+[бb][oо][cс][cс]?)/giu)]
const roles=new Map()
for(const [k,ids]of Object.entries(groups))for(const id of ids.split(' ')){
   check(!roles.has(id),'duplicate')
   roles.set(id,k)
}
function prepare(read,chunk,digest){
 const srt=read('lesson.srt')
 check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
 const parts=frozen(chunk,digest),{windows,cues}=spans(srt,parts)
 const {summary}=JSON.parse(chunk('meta.json'))
 const hits=new Map(),inventory={},speech=[],t=['id\trole\tfield\twindow\tread\toutside\tfrom\tto\tterm']
 const byType=x=>/shift|шифт|шіфт/iu.test(x)?'shift':/^[cсч]/iu.test(x)?'choch':'alias'
 const counts=[]
 for(const [n,,,text] of cues)for(const m of matches(text))speech.push([n,m[0]])
 check(equal([...new Set(speech.map(x=>x[0]))],[751,1009,1833,1835,1837,1841,1842,1844,1845,1904,1905]),'speech list')
 function locate(id,code,f,body,window,arr){
    const span=phrases[code]||related[code]||null
    const distant=!window||!phrases[code]
    const outside=distant?null:cues.slice(span[0]-1,span[1]).map(z=>z[0]).filter(n=>n<window[0]||n>window[1])
    const group=inventory[code]??={fields:0,terms:0,shift:0,choch:0,alias:0}
    group.fields++
    if(!distant){
       group.whole=(group.whole||0)+Number(!outside.length)
       const available=speech.filter(([n])=>span[0]<=n&&n<=span[1]&&window[0]<=n&&n<=window[1])
       if(!available.length)counts.push(id)
    }
    const slots=[]
    for(const m of arr){
       const term=m[0],from=Array.from(body.slice(0,m.index)).length,to=from+Array.from(term).length
       check(Array.from(body).slice(from,to).join('')===term,'position')
       group.terms++;group[byType(term)]++
       slots.push([from,to,term])
       t.push([id,code,f,window?.join('-')||'-',span?.join('-')||'-',
          outside===null?'n/a':outside.join(',')||'-',from,to,term].join('\t'))
    }
    const address={id,code,f,body,window,slots,outside,
       compare:span?cues.slice(span[0]-1,span[1]):[],referenceOnly:distant}
    check(!hits.has(id),'repeated')
    hits.set(id,address)
 }
 for(const [i,p]of [...parts,summary].entries())for(const [k,side]of ['Codex','Claude Code'].entries()){
    for(const f of ['rules','gaps','observations']){
       const body=p[side][f],arr=matches(body)
       if(!arr.length)continue
       const label='AB'[k]+f[0]
       if(i===378){
          const code={Ar:'summaryDistinction',Br:'summaryKey',Bo:'summaryKey'}[label]
          check(code,'summary')
          locate('S'+label,code,f,body,null,arr)
       }else{
          const id=(i+1)+label
          check(roles.has(id),'uncategorised')
          locate(id,roles.get(id),f,body,windows[i],arr)
       }
    }
 }
 check(roles.size===80&&[...roles.keys()].every(id=>hits.has(id))&&hits.size===83,'labels')
 const at=id=>{
   check(hits.has(id),'address')
   return JSON.parse(JSON.stringify(hits.get(id)))
 }
 let changed=0
 for(const id of hits.keys()){
   const view=at(id),s=JSON.stringify(view)
   view.slots[0].pop();view.compare.pop();if(view.window)view.window[0]=0
   check(JSON.stringify(at(id))===s,'alias');changed++
 }
 const report=t.join('\n')+'\n'
 return {at,report,stats:{speech,inventory,fields:hits.size,terms:t.length-1,withoutTermInPassage:counts,
      changed,hash:digest(report)}}
}
module.exports={prepare}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2),file=p=>fs.readFileSync(p,'utf8')
 const args=[f=>file(f==='lesson.srt'?srt:path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),
     s=>crypto.createHash('sha256').update(s).digest('hex')]
 {
    const q=prepare(...args)
    process.stdout.write(mode==='table'?q.report:JSON.stringify(mode?q.at(mode):q.stats,null,2)+'\n')
 }
}
