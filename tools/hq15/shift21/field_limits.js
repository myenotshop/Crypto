'use strict'
// V2 final text only. No reconstruction of discarded board replies or their original link order.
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


function audit(reader,read,digest){
 const entries=frozen(read,digest),meta=JSON.parse(read('meta.json'))
 const assert=(v,msg)=>{if(!v)throw Error(msg)}
 assert(digest(reader)==='bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7','reader')
 const limit=+reader.match(/до (\d+) символов каждая/)[1]
 const cap=+reader.match(/if len\(checked\[field\]\)>(\d+)/)[1]
 assert(limit===2800&&cap===4200&&reader.includes('raise IntakeError(\'Слишком длинный ответ.')&&reader.includes('except RangeError as exc:'),'limits')
 const sep='\nСвязи SRT → кадр (гипотезы): ',none='\nНет проверяемой связи SRT с кадром в этой части.'
 const len=s=>Array.from(s).length
 function split(p){
   const [body,refs,...rest]=p.observations.split(sep)
   const gaps=p.gaps,miss=gaps.endsWith(none)
   assert(!rest.length&&miss===(refs===undefined)&&!!body,'marker')
   const pairs=miss?[]:refs.split(', ')
   assert(new Set(pairs).size===pairs.length,'repeat')
   for(const x of pairs){
     assert(/^\d+→\d+$/.test(x),'link')
     const [n,f]=x.split('→').map(Number)
     assert(n>=1&&n<=2324&&p.shown.some(a=>a[0]===f),'address')
   }
   return {body,pairs,missing:miss,rawGaps:miss?gaps.slice(0,-none.length):gaps}
 }
 function pages(s,size){
   const a=Array.from(s),out=[]
   for(let i=0;i<a.length;i+=size)out.push(a.slice(i,i+size).join(''))
   return out
 }
 const names=['Codex','Claude Code'],fields=['observations','rules','gaps']
 function pack(p){
   const x=split(p)
   return {body:pages(x.body,limit),rules:pages(p.rules,limit),gaps:pages(x.rawGaps,limit),missing:x.missing,pairs:x.pairs}
 }
 function unpack(x){
   assert(x.missing===(x.pairs.length===0),'missing')
   return [x.body.join('')+(x.missing?'':sep+x.pairs.join(', ')),x.rules.join(''),x.gaps.join('')+(x.missing?none:'')]
 }
 const exact=(p,z)=>{assert(JSON.stringify(z)===JSON.stringify(pack(p)),'pack')
   assert(unpack(z).every((v,j)=>v===p[fields[j]]),'unpack')}
 const lines=['part\tlines\tzoom\traw\tassembled\ttext_cut\tpairs\tcomplete\tlost\tbroken_at_cut\tlast_kept\tnot_kept_in_full']
 const result=[],affected=new Set(),lost=new Set(),kept=new Set()
 let rejects=0
 function invalid(p,z){try{exact(p,z)}catch(e){rejects++;return}throw Error('mutation')}
 for(const [k,side] of names.entries()){
   const parts=entries.map(e=>e[side])
   const counts={side,pre:0,post:0,maxRaw:[0,0,0],maxFinal:[0,0,0],pairs:0,without:0,textLoss:0,lostPairs:0,partial:0,whole:0}
   const summary=meta.summary[side]
   assert(fields.every(f=>len(summary[f])<=limit),'top')
   for(const [i,p] of parts.entries()){
     const obj=pack(p),x=split(p)
     exact(p,obj)
     counts.pairs+=x.pairs.length
     if(x.missing)counts.without++
     for(const [j,r] of [x.body,p.rules,x.rawGaps].entries()){
       const a=len(r),b=len(p[fields[j]])
       counts.maxRaw[j]=Math.max(counts.maxRaw[j],a)
       counts.maxFinal[j]=Math.max(counts.maxFinal[j],b)
       assert(a>0&&a<=cap&&a<=b,'cap')
       if(a>limit)counts.pre++
       if(b>limit){counts.post++;assert(j===0&&side===names[1],'scope')}
     }
     if(len(p.observations)<=limit){if(k)for(const link of x.pairs)kept.add(link);continue}
     const clipped=Array.from(p.observations).slice(0,limit).join('')
     let end=len(x.body)+len(sep),complete=0,broken=''
     for(const [j,ref] of x.pairs.entries()){
       if(j)end+=2
       if(end<limit&&end+len(ref)>limit)broken=ref
       end+=len(ref)
       if(end<=limit){complete++;kept.add(ref)}else lost.add(ref)
     }
     assert(end===len(p.observations),'offset')
     const preserved=x.pairs.filter(ref=>clipped.includes(ref))
     assert(preserved.length===complete&&preserved.join()===x.pairs.slice(0,complete).join(),'second count')
     if(broken)counts.partial++
     if(!complete)counts.whole++
     const tail=x.pairs.slice(complete),cut=Math.max(0,len(x.body)-limit)
     counts.textLoss+=cut
     counts.lostPairs+=tail.length
     affected.add(i+1)
     lines.push([i+1,p.lines[0]+'-'+p.lines.at(-1),p.zoom.length,len(x.body),len(p.observations),cut,x.pairs.length,complete,tail.length,broken||'-',preserved.at(-1)||'-',tail.join(',')].join('\t'))
     invalid(p,{...obj,body:[clipped]})
     if(cut)invalid(p,{...obj,body:obj.body.slice(0,1)})
     for(const ref of x.pairs)invalid(p,{...obj,pairs:x.pairs.filter(s=>s!==ref)})
   }
   result.push(counts)
 }
 assert(lost.size===result[1].lostPairs&&[...lost].every(v=>!kept.has(v)),'other parts B')
 const aSet=new Set(entries.flatMap(x=>split(x.Codex).pairs))
 const affectedCues=new Set([...lost].map(x=>x.split('→')[0]))
 const keptCues=new Set([...kept].map(x=>x.split('→')[0]))
 const upper=[]
 for(const [k,side] of names.entries()){
   const sizes=list=>{
     const groups=[];let n=0
     for(const [i,p] of list.entries()){
       const w=len(JSON.stringify({first:p.first,last:p.last,observations:p.observations,rules:p.rules,gaps:p.gaps}))
       if(!groups.length||n+w>52000||groups.at(-1).length===10){groups.push([]);n=0}
       groups.at(-1).push(i+1);n+=w
     }
     return groups
   }
   const parts=entries.map(v=>v[side]),original=sizes(parts)
   assert(original.length===38,'groups')
   const changes=[]
   for(const mode of ['raw','assembled']){
     const cut=parts.map(p=>{
       if(mode==='assembled')return {...p,observations:[...p.observations].slice(0,limit).join('')}
       const obj=pack(p)
       obj.body=obj.body.slice(0,1)
       return {...p,observations:unpack(obj)[0]}
     })
     assert(JSON.stringify(sizes(cut))===JSON.stringify(original),'layout')
     changes.push([mode,original.flatMap((g,i)=>g.some(j=>parts[j-1].observations!==cut[j-1].observations)?[i+1]:[])])
   }
   upper.push([side,changes])
 }
 assert(pages('я'.repeat(2799)+'🟢Ї',limit).map(len).join()==='2800,1','code points')
 return [JSON.stringify({limit,cap,result,upper,affected:[...affected],alsoA:[...lost].filter(v=>aSet.has(v)).length,
    affectedCues:affectedCues.size,noOtherB:[...affectedCues].filter(v=>!keptCues.has(v)).map(Number),rejects},null,2)+'\n',lines.join('\n')+'\n']
}
module.exports={audit}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [reader,meta,chunks,mode]=process.argv.slice(2)
 const text=f=>fs.readFileSync(f,'utf8')
 process.stdout.write(audit(text(reader),f=>text(f==='meta.json'?meta:path.join(chunks,f)),
    s=>crypto.createHash('sha256').update(s).digest('hex'))[mode==='table'?1:0])
}
