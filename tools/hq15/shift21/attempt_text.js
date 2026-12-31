'use strict'
// Characterise what a reader receipt can say about attempted instructions.
// No imports of the tested client code, no commands or network.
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


function test(reader,srt,template,read,digest){
 const check=(ok,msg)=>{if(!ok)throw Error(msg)}
 for(const [s,h] of [[reader,'bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7'],
 [srt,'1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c'],
 [template,'cc5a648baf21ae2c06bfaa3260844262cc0372637469bb39a8b81a646c544f49']])check(digest(s)===h,'pin')
 const t=JSON.parse(template),parts=frozen(read,digest),key='03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea'
 const extra=reader.match(/extra='(Повторная проверка[^']+)'/)[1].replace('\\n','\n')
 const pos=['digest=hashlib.sha256((side+key+prompt).encode()).hexdigest()', "obj['input'] in (digest,legacy)",
 'if len(prompt)>64000','for attempt in range(2):','if attempt:',"extra='Повторная проверка.",
 'limit.take(side,retry=bool(attempt)','verified(request(side,exe,extra+prompt,pics,tmp))','except RangeError as exc:',
 'dump(path,dict(input=digest,side=side,images=ids,reply=reply,'].reduce((n,v)=>{
    const a=reader.indexOf(v,n);check(a>=n,v);return a+v.length
 },0)
 check(!reader.slice(pos,reader.indexOf('def read_part')).includes('extra'),'stored')
 check(t.guide===reader.split('GUIDE="""')[1].split('"""')[0],'guide')
 const stamp=m=>new Date(m).toISOString().slice(11,23).replace('.',',')
 const toMs=x=>x.split(/[:,]/).map(Number).reduce((a,b,i)=>a*(i===3?1000:60)+b,0)
 const rows=srt.trimEnd().split('\n\n').map((block,i)=>{
   const [n,time,...words]=block.split('\n')
   check(i+1===+n,'n')
   const [lo,hi]=time.split(' --> ').map(toMs)
   return {n:+n,lo,hi,row:[+n,time,words.join('\n')]}
 })
 const flat=x=>JSON.stringify(x,(k,v)=>!v||typeof v!=='object'||Array.isArray(v)?v:
   Object.fromEntries(Object.keys(v).sort().map(key=>[key,v[key]])))
 const marker='\nНет проверяемой связи SRT с кадром в этой части.'
 const lengths=s=>[Array.from(s).length,encodeURIComponent(s).replace(/%../g,'x').length]
 const log=['side\tlabel\tcore\tcontext_with_core\tchars\tbase_key\twith_extra_scenario\tprojected_reply']
 const verified=[],names=['Codex','Claude Code']
 for(const [k,name] of names.entries()){
   const side='AB'[k]
   let first=1
   for(const [i,pair] of parts.entries()){
     const p=pair[name],last=first+p.lines.length-1
     check(p.lines.every((n,j)=>first+j===n),'owner')
     if(!p.zoom.length){
       const ids=p.shown.map(x=>x[0]),shots=p.shown.map(([n,m])=>[n,stamp(m)])
       const scope=rows.filter(x=>x.n>=first-1&&x.n<=last+1||x.hi>=p.shown[0][1]-30000&&x.lo<=p.shown.at(-1)[1]+30000)
       const context=scope.filter(x=>!p.lines.includes(x.n)).map(x=>x.row)
       const data={lines:p.lines.map(n=>rows[n-1].row),context,shots}
       const fmt={...t.fmt,first:p.first,last:p.last,anchors:[ids[0]],links:[],detail:[]}
       const intro=t.bounds.replaceAll('{lo}',p.first).replaceAll('{hi}',p.last)
       const body=t.guide+t.board+t.links+'\n'+flat(fmt)+'\n'+flat(data)
       const prompt=intro+body
       check(p.gaps.endsWith(marker)&&p.anchors.every(n=>ids.includes(n)),'projection')
       const reply={first:p.first,last:p.last,anchors:p.anchors,detail:[],links:[],rules:p.rules,observations:p.observations,gaps:p.gaps.slice(0,-marker.length)}
       const base=digest(side+key+prompt),output=digest(flat(reply))
       const label='part-'+i
       // When the same checked response is available on either attempt.
       function transcript(retry){
         const log=[]
         for(let attempt=0;attempt<=retry;attempt++){
           const accepted=attempt===retry,input=attempt?extra+prompt:prompt
           log.push({side,label,attempt,base,text:digest(side+key+input),result:accepted?'accepted':'range'})
         }
         return {log,receipt:flat({input:base,side,images:ids,reply,output})}
       }
       const a=transcript(0),b=transcript(1)
       check(a.receipt===b.receipt&&a.log[0].text===base&&b.log[1].text!==base,'distinction')
       const compatible=r=>r.side===side&&flat(r.images)===flat(ids)&&[base,digest(side+key+body)].includes(r.input)&&digest(flat(r.reply))===r.output
       const r=JSON.parse(a.receipt)
       check(compatible(r)&&!compatible({...r,input:b.log[1].text})&&!compatible({...r,images:r.images.slice(1)}),'cache header')
       verified.push([a,b])
       log.push([side,label,first+'-'+last,scope[0].n+'-'+scope.at(-1).n,lengths(prompt)[0],base,b.log[1].text,output].join('\t'))
     }
     first=last+1
   }
   check(first===2325,'coverage')
 }
 check(verified.length===5,'subset')
 const all=verified.slice(2)
 function compare(a,b){
   const signature=v=>flat(v.map(x=>x.receipt))
   const trail=v=>v.flatMap(x=>x.log)
   check(signature(a)===signature(b)&&trail(a).length===trail(b).length&&flat(trail(a))!==flat(trail(b)),'paired')
 }
 let tests=0
 for(let i=0;i<3;i++)for(let j=i+1;j<3;j++){
   compare(all.map((x,k)=>x[+(k===i)]),all.map((x,k)=>x[+(k===j)]))
   tests++
 }
 const [n,bytes]=lengths(extra)
 // Boundary example is arithmetic only. 64000 is a local check, not a service limit.
 const fit=64000-n
 check(lengths(extra+'x'.repeat(fit))[0]===64000&&lengths(extra+'x'.repeat(fit+1))[0]===64001,'edge')
 return ['projected boards '+verified.length+' B pairs '+tests+' header controls '+(verified.length*2)+'\n'+
         'extra chars '+n+' bytes '+bytes+' largest base within 64000 including extra '+fit+'\n'+
         'No original retry address, runtime or proof of an actual send.\n',log.join('\n')+'\n']
}
module.exports={test}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [reader,srt,meta,chunks,mode]=process.argv.slice(2)
 const text=f=>fs.readFileSync(f,'utf8')
 process.stdout.write(test(text(reader),text(srt),text(path.join(__dirname,'../../hq14/template.json')),
    f=>text(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))[mode==='table'?1:0])
}
