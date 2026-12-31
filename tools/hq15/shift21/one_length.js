'use strict'
// One unknown part, fixed links. Compare bottom-level groups; never accept replies.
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


function analyze(read,reader,memory,digest) {
 const check=(b,s)=>{if(!b)throw Error(s)}
 check(digest(reader)==='bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7','reader')
 check(digest(memory)==='8baffb66010d113c9b2fb222c2d454fa627e26cfc8f22cfe675e9d194088a1bf','clean')
 const parts=frozen(read,digest)
 const flat=x=>JSON.stringify(x,(k,v)=>!v||typeof v!=='object'||Array.isArray(v)?v:
   Object.fromEntries(Object.keys(v).sort().map(key=>[key,v[key]])))
 const length=s=>[...s].length,size=x=>length(flat(x))
 const sum=a=>a.reduce((x,y)=>x+y,0)
 const sep='\nСвязи SRT → кадр (гипотезы): ',none='\nНет проверяемой связи SRT с кадром в этой части.'
 function extract(p){
   const [body,refs,...rest]=p.observations.split(sep)
   check(!rest.length&&!!refs!==p.gaps.endsWith(none),'marker')
   const s=[body,p.rules,refs?p.gaps:p.gaps.slice(0,-none.length)]
   check(s.every(t=>t.trim()&&length(t)<=4200&&!/[\x00-\x08\x0b-\x1f\ud800-\udfff]/u.test(t)),'raw')
   return s
 }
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
 const rows=['side\tpart\tsize\tfixed\tsame_through\tupper_2800\tupper_4200\tintervals\toverflow_others\tlost_min\tlost_max\tstable_after_all\tstable_after_2800']
 const sides=[],events=[]
 let witness
 for(const [ix,side]of ['Codex','Claude Code'].entries()){
   const letter='AB'[ix]
   const notes=parts.map(p=>{const {first,last,observations,rules,gaps}=p[side];return {first,last,observations,rules,gaps}})
   const a=notes.map(size),N=a.length,orig=runs(a)
   check(orig.length===38&&orig.every(([l,r],n)=>l===10*n&&r===Math.min(l+10,N)),'original')
   const ten=a.slice(9).map((_,k)=>sum(a.slice(k,k+10)))
   check(Math.max(...ten)<=52000,'sliding')
   const ceilings=[],tops=[],raw=notes.map(extract)
   let scenarios=0,tested=0,trials=0,noOverflow=0,noOverflow2800=0,maxLost=0,survive=0,survive2800=0,after=0,regain=0
   for(let k=0;k<N;k++){
     const g=Math.floor(k/10),[start,end]=orig[g]
     const cap=52000-sum(a.slice(start,end))+a[k]
     const fixed=a[k]-sum(raw[k].map(t=>size(t)-2))
     const lo=fixed+3,soft=fixed+16800,hi=fixed+25200
     ceilings.push(cap);tops.push(hi)
     check(lo<=a[k]&&a[k]<=cap&&hi<52000&&a[k]<=hi,'bounds')
     const cut=new Set([lo,soft+1,hi+1])
     // Before k, the open group must start at start; after a split at k, at k.
     for(const l of new Set([start,k])){
       let total=0
       for(let j=l;j<Math.min(l+10,N);j++){
         if(j!==k)total+=a[j]
         const x=52001-total
         if(j>=k&&x>lo&&x<=hi)cut.add(x)
       }
     }
     const points=[...cut].sort((a,b)=>a-b)
     const stable=new Set(orig.map((_,i)=>i).filter(i=>i>g)),stable2800=new Set(stable)
     let lost=[],overflow=0
     let intervals=0
     for(let u=0;u<points.length-1;u++){
       const left=points[u],right=points[u+1]-1
       let prior
       for(const x of new Set([left,right])){
         const z=a.slice();z[k]=x
         const groups=runs(z),repr=flat(groups)
         check(!prior||prior===repr,'interval')
         prior=repr
         check((repr===flat(orig))===(x<=cap),'ceiling')
         const have=new Set(groups.map(pair=>pair.join()))
         check(orig.slice(0,g).every(pair=>have.has(pair.join())),'prefix')
         let loss=1
         for(let i=g+1;i<orig.length;i++){
           if(!have.has(orig[i].join())){
             loss++;stable.delete(i)
             if(x<=soft)stable2800.delete(i)
           }else if(x>cap)regain++
         }
         check((x<=cap&&loss===1)||(x>cap&&loss===orig.length-g),'tail')
         tested++
         if(x>cap)lost.push(loss)
       }
       intervals++
       scenarios++
     }
     for(let j=0;j<N;j++)if(j!==k){
       // Direct replay for every observed size, same side only.
       const z=a.slice();z[k]=a[j]
       const b=runs(z),equal=b.length===orig.length&&b.every(([l,r],i)=>l===orig[i][0]&&r===orig[i][1])
       check(equal===(a[j]<=cap),'observed')
       if(!equal){
         const excess=raw[j].map(t=>Math.max(0,length(t)-2800))
         const short=raw[j].map(t=>[...t].slice(0,2800).join(''))
         const clipped=a[j]-sum(raw[j].map((t,i)=>size(t)-size(short[i])))
         events.push({side:letter,target:k+1,sourceLengthAt:j+1,size:a[j],excess,clipped,cap})
         overflow++
       }
       trials++
     }
     noOverflow+=Number(hi<=cap)
     noOverflow2800+=Number(soft<=cap)
     maxLost=Math.max(maxLost,...lost)
     survive+=stable.size;survive2800+=stable2800.size;after+=orig.length-g-1
     rows.push([letter,k+1,a[k],fixed,cap,soft,hi,intervals,overflow,
       lost.length?Math.min(...lost):'-',lost.length?Math.max(...lost):'-',stable.size,stable2800.size].join('\t'))
   }
   sides.push({side:letter,maxSize:Math.max(...a),maxTen:Math.max(...ten),startTen:ten.indexOf(Math.max(...ten))+1,
     lowCeiling:Math.min(...ceilings),where:ceilings.indexOf(Math.min(...ceilings))+1,maxUpper:Math.max(...tops),
     trials,scenarios,tested,noOverflow,noOverflow2800,maxLost,regain,after,survive,survive2800})
   if(!ix)continue
   const k=153,extra=ceilings[k]-a[k]
   const old=orig.map(([l,r])=>flat(notes.slice(l,r)))
   witness=[]
   for(const last of ['X','"']){
     const copy=notes.slice()
     copy[k]={...notes[k],gaps:notes[k].gaps+'X'.repeat(extra-1)+last}
     const lengths=extract(copy[k]).map(length)
     check(lengths.every(n=>n<=2800),'guidance')
     const c=runs(copy.map(size)),b=c.map(([l,r])=>flat(copy.slice(l,r)))
     const held=old.filter((s,j)=>s===b[j]).length
     check(held===old.filter(s=>b.includes(s)).length&&held===(last==='X'?37:15),'equality')
     witness.push({last,lengths,size:size(copy[k]),firstChanged:c[15],totalGroups:c.length,
       mergeGroups:c.filter(([l,r])=>r-l>1).length,held,lost:old.length-held,lastGroup:c.at(-1)})
   }
 }
 const table=rows.join('\n')+'\n'
 return [JSON.stringify({sides,events,witness,intervals:'zero-based half-open',hash:digest(table)},null,2)+'\n',table]
}
module.exports={analyze}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [reader,memory,meta,chunks,mode]=process.argv.slice(2),file=f=>fs.readFileSync(f,'utf8')
 const result=analyze(f=>file(f==='meta.json'?meta:path.join(chunks,f)),file(reader),file(memory),
   s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(result[mode==='table'?1:0])
}
