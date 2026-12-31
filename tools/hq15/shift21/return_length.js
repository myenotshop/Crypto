'use strict'
// One altered bottom-level part. All constructed output stays in memory.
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
function analyze(read,reader,memory,srt,template,digest) {
 const check=(b,s)=>{if(!b)throw Error(s)}
 check(digest(reader)==='bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7','reader')
 check(digest(memory)==='8baffb66010d113c9b2fb222c2d454fa627e26cfc8f22cfe675e9d194088a1bf','clean')
 const parts=frozen(read,digest)
 const flat=x=>JSON.stringify(x,(k,v)=>!v||typeof v!=='object'||Array.isArray(v)?v:
   Object.fromEntries(Object.keys(v).sort().map(key=>[key,v[key]])))
 const length=s=>[...s].length,size=x=>length(flat(x))
 const sum=a=>a.reduce((x,y)=>x+y,0)
 const sep='\nСвязи SRT → кадр (гипотезы): ',none='\nНет проверяемой связи SRT с кадром в этой части.'
 // Half-open index pairs, including unmerged singletons.
 function runs(a){
   let i=0,total=0,out=[]
   for(let j=0;j<a.length;j++){
     if(j>i&&(j-i>=10||total+a[j]>52000)){out.push([i,j]);i=j;total=0}
     total+=a[j]
   }
   out.push([i,a.length])
   return out
 }

 check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','speech')
 check(digest(template)==='cc5a648baf21ae2c06bfaa3260844262cc0372637469bb39a8b81a646c544f49','template')
 const t=JSON.parse(template),task=reader.match(/'(Сведи свои соседние разделы[^']+)'/)[1]
 for(const text of ['len(pairs)>256','len(detail)>4','size+n>52000 or len(batch)>=10',
   "if i not in zoom}|{tuple(p) for p in result['links']}",'if len(checked[field])>4200','if len(prompt)>64000',
   "path=root/(label+'.json')","digest=hashlib.sha256((side+key+prompt).encode()).hexdigest()"])check(reader.includes(text),text)
 check(t.guide===reader.split('GUIDE="""')[1].split('"""')[0],'guide')
 const {windows}=spans(srt,parts),headers=['side','part','needed','upper','witness_links','actual_size','same_text_later','same_position_later','peak_prompt']
 const rows=[headers.join('\t')],stats=[]
 let smallest,controls=0,fullComparisons=0,returns=0
 // A necessary ceiling on length, then a constructive test, not a guess about all replies.
 for(const [side,name]of ['Codex','Claude Code'].entries()){
   const id='AB'[side]
   const notes=parts.map(p=>{const {first,last,observations,rules,gaps}=p[name];return {first,last,observations,rules,gaps}})
   const a=notes.map(size),orig=runs(a),N=notes.length
   const old=orig.map(([l,r])=>flat(notes.slice(l,r)))
   check(orig.length===38&&a.slice(9).every((_,i)=>sum(a.slice(i,i+10))<=52000),'sliding')
   let best=Infinity,maxUpper=0,minLinks=Infinity,certified=0,soft=0,all=0,candidates=0,endpoints=0
   for(let k=0;k<N;k++){
     const p=parts[k][name],[lo,hi]=windows[k],{first,last,shown,zoom}=p
     const [start,end]=orig[Math.floor(k/10)]
     const left=sum(a.slice(start,k)),right=sum(a.slice(k+1,end))
     const cap=52000-left-right
     const n=hi-lo+1,frames=shown.map(x=>x[0])
     check(flat(p.shown)===flat(parts[k].Codex.shown)&&flat(p.lines)===flat(parts[k].Codex.lines),'same window')
     const base=size({first,last,observations:'',rules:'',gaps:''})
     const pairWidth=String(hi).length+String(Math.max(...frames)).length+3
     const maxPairs=Math.min(frames.length*n,256+Math.min(256,n*4))
     const overhead=base+Math.max(size(none)-2,size(sep)-4+maxPairs*pairWidth)
     const upper=overhead+25200
     check(upper<52000&&upper>=a[k],'upper')
     maxUpper=Math.max(maxUpper,upper)
     certified+=Number(upper<=cap)
     soft+=Number(overhead+16800<=cap)
     all+=Number(overhead+12600<=cap)
     if(k===start||end===N)continue
     // Split immediately before k. Its own batch must include every item up to end-1
     // but exclude end, the first item of the next original group.
     const need=Math.max(52001-left,52001-right-a[end]),stop=52000-right
     // Independent check of complete resynchronization at the interval borders for all nonempty left prefixes.
     for(const x of new Set([cap+1,need-1,need,stop,stop+1,upper])){
       if(x<=cap||x>upper)continue
       const z=a.slice();z[k]=x
       const b=runs(z)
       const found=orig.slice(1+start/10).filter(([s,e])=>b.some(([l,r])=>s===l&&r===e)).length
       check(found===(x>=need&&x<=stop?orig.length-start/10-1:0),'full replay')
       fullComparisons++
     }
     if(need>stop)continue
     best=Math.min(best,need)
     if(need>upper)continue
     candidates++
     check(zoom.length===4&&new Set(zoom).size===4&&zoom.every(v=>frames.includes(v)),'zoom')
     const picks=flag=>{
       const pairs=[]
       for(const i of frames)if(zoom.includes(i)===flag)for(let j=lo;j<=hi;j++)pairs.push([j,i])
       return pairs.sort(([a,b],[c,d])=>String(c).length+String(d).length-String(a).length-String(b).length).slice(0,256)
     }
     const selected=[...picks(false),...picks(true)]
     const unit=([n,f])=>String(n).length+String(f).length+3
     selected.sort((a,b)=>unit(b)-unit(a))
     const stem=base+25200+size(sep)-4
     let links=0,bound=stem
     while(bound<need&&links<selected.length)bound+=unit(selected[links++])
     check(bound>=need&&bound<=stop,'constructive ceiling')
     minLinks=Math.min(links,minLinks)
     function build(count,trim){
       const pairs=selected.slice(0,count)
       const board=pairs.filter(([n,f])=>!zoom.includes(f)),larger=pairs.filter(([n,f])=>zoom.includes(f))
       check(board.length<=256&&larger.length<=256,'limit')
       check(new Set(pairs.map(v=>v.join())).size===count&&pairs.every(([n,f])=>n>=lo&&n<=hi&&frames.includes(f)),'references')
       const ordered=board.concat(larger).sort(([a,b],[c,d])=>a-c||b-d)
       const text='"'.repeat(4200)
       const patch={first,last,observations:text+sep+ordered.map(([n,f])=>n+'→'+f).join(', '),
         rules:text,gaps:'X'.repeat(trim)+text.slice(trim)}
       check([text,patch.rules,patch.gaps].every(s=>length(s)===4200&&/^[X"]+$/u.test(s)),'fields')
       check(length(patch.observations)<12000&&size(patch)===stem+sum(pairs.map(unit))-trim,'weight')
       return patch
     }
     const g=start/10,follow=orig.length-g-1
     function compare(patch,expect){
       const z=a.slice();z[k]=size(patch)
       const b=runs(z),copy=notes.slice();copy[k]=patch
       const bodies=b.map(([l,r])=>flat(copy.slice(l,r)))
       const later=old.slice(g+1)
       const byBody=later.filter(x=>bodies.includes(x)).length
       const byPlace=later.filter((x,i)=>bodies[g+i+1]===x).length
       check(byBody===(expect?follow:0)&&byPlace===0,'return')
       check(old.slice(0,g).every((x,i)=>x===bodies[i]),'prefix')
       let peak=0
       if(expect){
         check(b.length===39&&b[g][1]===k&&b[g+1][1]===end&&later.every((x,j)=>bodies[g+2+j]===x),'split')
         for(const [i,[l,r]]of b.entries()){
           if(r-l===1)continue
           const first=copy[l].first,last=copy[r-1].last
           const s=t.bounds.replaceAll('{lo}',String(first)).replaceAll('{hi}',String(last))+t.guide+
             task+'\n'+flat({...t.fmt,first,last})+'\n'+bodies[i]
           peak=Math.max(peak,length(s))
         }
         check(peak<=64000,'length')
       }
       return {byBody,byPlace,peak}
     }
     const good=compare(build(links,0),true)
     compare(build(links-1,0),false)
     compare(build(links,bound-need+1),false)
     compare(build(links,bound-need),true)
     controls+=2;endpoints+=2
     if(!smallest||links<smallest.links)smallest={id,k:k+1,links,stem,need,bound,stop,lo,hi,left,right,next:a[end],
       old:[start+1,end],split:[k,k+1],...good}
     returns+=good.byBody
     rows.push([id,k+1,need,upper,links,bound,good.byBody,good.byPlace,good.peak].join('\t'))
   }
   stats.push({id,best,maxUpper,candidates,minLinks,certified,soft,plain4200:all,endpoints})
 }
 const body=rows.join('\n')+'\n'
 return [JSON.stringify({stats,smallest,controls,fullComparisons,returns,table:digest(body)},null,2)+'\n',body]
}
module.exports={analyze}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [reader,memory,srt,meta,chunks,mode]=process.argv.slice(2),file=f=>fs.readFileSync(f,'utf8')
 const output=analyze(f=>file(f==='meta.json'?meta:path.join(chunks,f)),file(reader),file(memory),file(srt),
   file(path.join(__dirname,'../../hq14/template.json')),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(output[mode==='table'?1:0])
}
