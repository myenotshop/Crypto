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

function examine(data,srt,read,digest){
 check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','srt')
 check(digest(data)==='9f52a700e46affd09d7e06cbe0ee4462efcbeec782ee086a4f389b5f8c4b302c','reading')
 const parts=frozen(read,digest),{summary}=JSON.parse(read('meta.json'))
 const {windows,cues}=spans(srt,parts)
 const names={A:'Codex',B:'Claude Code'},owners=new Map(),lines=[],spansByKey={}
 const footer='\nСвязи SRT → кадр (гипотезы): '
 for(const [letter,name] of Object.entries(names)){
   let pos=0
   for(const [i,v] of summary[name].observations.split('\n').entries()){
     if(v){
       let rest=v
       for(const t of v.split(/(?<=\.) (?=[А-ЯІA-Z0-9«])/u)){
         const end=pos+[...t].length
         check([...summary[name].observations].slice(pos,end).join('')===t,'position')
         lines.push([String(lines.length+1),letter+(i+1),String(pos),String(end),t])
         check(rest.startsWith(t),'sequence')
         rest=rest.slice(t.length).trimStart()
         pos=end+1
       }
       check(rest==='','line')
       spansByKey[letter+(i+1)]=v
     }else pos++
   }
   check(pos-1===[...summary[name].observations].length,'length')
 }
 for(const [i,v] of parts.entries()){
   check(equal(v.Codex.shown,v['Claude Code'].shown),'sides')
   for(const [frame,ms] of v.Codex.shown){
     check(!owners.has(frame),'duplicate')
     owners.set(frame,{i,ms})
   }
 }
 const rows=data.trimEnd().split('\n').slice(1).map(s=>s.split('\t'))
 const roles=new Set(['граница','служебное','экран','речь','сжато','разделить','уточнить','спорно'])
 const split=s=>s==='-'?[]:s.split(',').map(Number)
 const available=(n,i)=>windows[i][0]<=n&&windows[i][1]>=n
 function row(r,k){
   check(r.length===10&&lines[k].every((v,i)=>r[i]===v),'row')
   const [num,key,,,word,role,ranges,foci,ref,note]=r
   check(roles.has(role)&&note.length>0,'note')
   const scope=[]
   for(const seq of ranges==='-'?[]:ranges.split(',')){
     const m=seq.match(/^([1-9]\d*)-([1-9]\d*)$/)
     check(m,'range')
     const [,a,b]=m.map(Number)
     check(a>0&&a<=b&&b<=2324&&(!scope.length||scope.at(-1)<a),'range order')
     for(let n=a;n<=b;n++)scope.push(n)
   }
   const pivots=split(foci)
   check((!pivots.length===!scope.length)&&pivots.every((n,i)=>scope.includes(n)&&(!i||pivots[i-1]<n)),'focus')
   // This exact text contains four-digit calendar years. All other integers
   // of at least four digits refer to frame numbers, plus explicit frame zero.
   const nums=(word.match(/\d{4,}/gu)||[]).map(Number).filter(i=>i<2020||i>2025)
   if(/Кадр 0 |кадры 0,|Сводка 0–|1\) 0–/u.test(word))nums.unshift(0)
   check(equal(nums,split(ref)),'frame tokens '+num)
   return {num:+num,key,word,role,scope,pivots,nums,letter:key[0],name:names[key[0]],note}
 }
 check(rows.length===lines.length&&lines.length===79,'count')
 const selected=rows.map(row)
 for(const [key,line] of Object.entries(spansByKey))check(selected.filter(z=>z.key===key).map(z=>z.word).join(' ')===line,'restore')
 const frames=['id\tline\tclass\tframe\tpart\tms\tanchor\tzoom\tlinked_cues\tpivots_linked\tpivots_in_window']
 const focuses=['id\tline\tcue\tstamp\twords\tlisted_frames\tlinked_listed\tparts_with_access\tother_links']
 const stamp=srt.trimEnd().split('\n\n').map(v=>v.split('\n')[1])
 const unique=new Set(),stats={},whole=[],sections=[],orphans=[],noLink=[]
 const marker=(p)=>p.observations.split(footer)[1]?.split(', ').map(t=>t.split('→').map(Number))||[]
 const pack=a=>a.join(',')||'-'
 const reverse={}
 for(const name of Object.values(names)){
   reverse[name]=new Map()
   for(const [i,p] of parts.entries())for(const [n,frame] of marker(p[name])){
     const dict=reverse[name]
     if(!dict.has(n))dict.set(n,[])
     dict.get(n).push([i+1,frame])
   }
 }
 let absent=0,unavailable=0,outside=0
 for(const {num,key,role,scope,pivots,nums,name} of selected){
   stats[role]=(stats[role]||0)+1
   for(const n of scope)unique.add(n)
   const boundary=role==='граница'||num===46
   for(const frame of nums){
     const loc=owners.get(frame)
     check(loc||boundary,'missing nonboundary frame')
     if(!loc)orphans.push([num,frame])
     const {i,ms}=loc||{},p=loc?parts[i][name]:null
     if(boundary)sections.push(frame)
     else{
       check(p.anchors.includes(frame),'not an anchor')
       whole.push(frame)
     }
     const linked=loc?marker(p).filter(([,f])=>f===frame).map(([n])=>n):[]
     if(!boundary&&!linked.length)noLink.push([num,frame])
     frames.push([num,key,boundary?'range':'content',frame,loc?i+1:'-',ms??'-',p?+p.anchors.includes(frame):'-',
       p?+p.zoom.includes(frame):'-',pack(linked),pack(pivots.filter(n=>linked.includes(n))),pack(pivots.filter(n=>loc&&available(n,i)))].join('\t'))
   }
   for(const n of pivots){
     const list=reverse[name].get(n)||[]
     const direct=list.filter(([,k])=>nums.includes(k)).map(([,k])=>k)
     const extra=list.filter(([,k])=>!nums.includes(k)).map(pair=>pair.join(':'))
     const seen=[...new Set(nums.filter(k=>owners.has(k)&&available(n,owners.get(k).i)).map(k=>owners.get(k).i+1))]
     if(!nums.length)outside++
     else if(!direct.length){absent++;if(!seen.length)unavailable++}
     focuses.push([num,key,n,stamp[n-1],cues[n-1][3],pack(nums),pack(direct),pack(seen),pack(extra)].join('\t'))
   }
 }
 let rejected=0
 for(const [i,r] of rows.entries()){
   for(const [k,str] of [[0,'0'],[2,'-1'],[4,r[4]+'!'],[5,'???'],[6,'1-2325'],[7,'2325'],[8,'999999'],[9,'']]){
     const copy=r.slice();copy[k]=str
     try{row(copy,i)}catch{rejected++;continue}
     throw Error('accepted '+k)
   }
 }
 const addresses=frames.join('\n')+'\n',context=focuses.join('\n')+'\n'
 const result={originalLines:Object.keys(spansByKey).length,items:rows.length,stats,cues:unique.size,points:focuses.length-1,
   pointsWithoutFrameList:outside,pointsWithoutDirectLink:absent,ofTheseOutsideAllListedWindows:unavailable,
   rangeEnds:sections.length,rangeEndsNotShown:orphans,contentAddresses:whole.length,uniqueContentFrames:new Set(whole).size,
   contentWithoutExplicitLink:noLink,negative:rejected,frames:digest(addresses),speech:digest(context)}
 return [JSON.stringify(result,null,2)+'\n',addresses,context]
}
module.exports={examine}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2)
 const read=f=>fs.readFileSync(f,'utf8')
 const x=examine(read(path.join(__dirname,'obs_read.tsv')),read(srt),
    f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(x[mode==='frames'?1:mode==='speech'?2:0])
}
