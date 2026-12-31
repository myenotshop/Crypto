'use strict'
// A forecast model, never a call authorization. No imports from the programs under review.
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


function analyze(read,source,digest){
 const check=(ok,why)=>{if(!ok)throw Error(why)}
 const pins={
  'budget.py':'14cb0c0050218308f73697ffd73d7f4edbdaed7334f8b7de6f3f3e89fbc1c262',
  'video_memory.py':'8baffb66010d113c9b2fb222c2d454fa627e26cfc8f22cfe675e9d194088a1bf',
  'readers.py':'bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7',
  'template.json':'cc5a648baf21ae2c06bfaa3260844262cc0372637469bb39a8b81a646c544f49'
 }
 for(const [name,hash] of Object.entries(pins))check(digest(source(name))===hash,name)
 const parts=frozen(read,digest)
 const reader=source('readers.py'),budget=source('budget.py'),t=JSON.parse(source('template.json'))
 for(const word of ['if len(checked[field])>4200','if cost is not None and any(note is None','cost.to_merge=len(notes)',
  'if len(batch)==1:return batch[0]','size+n>52000 or len(batch)>=10','if len(prompt)>64000'])check(reader.includes(word),word)
 check(budget.includes('x.summary+rolls(x.to_merge,10)')&&budget.includes('x.summary+rolls(x.to_merge,4)'),'forecast')
 check(t.guide===reader.split('GUIDE="""')[1].split('"""')[0],'guide')
 const task=reader.match(/'(Сведи свои соседние разделы[^']+)'/)[1]
 const flat=x=>JSON.stringify(x,(k,v)=>!v||typeof v!=='object'||Array.isArray(v)?v:
   Object.fromEntries(Object.keys(v).sort().map(key=>[key,v[key]])))
 const size=s=>[...s].length
 const weight=x=>size(flat(x))
 const expected=(n,w)=>{
   let asks=0
   while(n>1){
     const full=Math.floor(n/w),tail=n%w
     asks+=full+Number(tail>1)
     n=full+Number(tail>0)
   }
   return asks
 }
 const sum=a=>a.reduce((x,y)=>x+y,0)
 const partition=a=>{
   const out=[]
   let row=[],total=0
   for(const x of a){
     const n=weight(x)
     if(row.length&&(row.length===10||total+n>52000)){out.push(row);row=[];total=0}
     row.push(x);total+=n
   }
   if(row.length)out.push(row)
   check(out.length<a.length,'progress')
   check(out.every(g=>g.length>=1&&g.length<=10&&sum(g.map(weight))<=52000),'size')
   return out
 }
 // Structural samples only. Fields contain the Cyrillic letter Я and line feeds.
 function reply(first,last,target,perField){
   const empty=weight({first,last,observations:'',rules:'',gaps:''})
   const extra=target-empty-3*perField
   check(extra>=0&&extra<=3*(perField-2),'construction')
   const field=i=>{
     const count=Math.floor((extra+i)/3)
     let s='Я'
     for(let j=1;j<=perField-2;j++)s+=Math.floor(j*count/(perField-2))>Math.floor((j-1)*count/(perField-2))?'\n':'Я'
     return s+'Я'
   }
   const note={first,last,observations:field(0),rules:field(1),gaps:field(2)}
   for(const k of ['observations','rules','gaps']){
     const s=note[k]
     check(s.trim()&&s.length===perField&&s.length<=4200&&/^[Я\n]+$/.test(s),'shape')
   }
   check(weight(note)===target&&JSON.parse(flat(note)).rules===note.rules,'length')
   return note
 }
 let replayed=0,shadow=0
 const rows=['side\tchars\tfirst_reply_size\tupper_size\tmin_lf\tmax_lf\trequests_per_level\tcarry_per_level\twith_probe\tmax_prompt']
 for(const [k,side]of ['Codex','Claude Code'].entries()){
   const archived=parts.map(p=>{const {first,last,observations,rules,gaps}=p[side];return {first,last,observations,rules,gaps}})
   const groups=partition(archived)
   check(groups.length===38&&groups.every((g,i)=>g.length===(i===37?8:10)),'archive')
   const n=groups.length,probe=1
   const low=probe+n+expected(n,10),high=probe+n+expected(n,4)
   check(low===44&&high===53,'plan')
   for(const [chars,start,rest] of [[2000,6400,6400],[1000,3200,3200],[4200,13000,13000],[4200,13001,13001],
     [4200,13001,3200],[4200,17334,17334],[2800,13001,13001]]){
     const prior=new Map()
     let originalTotal
     for(let pass=0;pass<2;pass++){
       let a=archived,peak=0,calls=[],carry=[],escapes=[]
       while(a.length>1){
         const next=partition(a),count=next.filter(g=>g.length>1).length
         const target=calls.length?rest:start
         const width=target===3200?1000:chars
         a=next.map((group,pos)=>{
           if(group.length===1)return group[0]
           const first=group[0].first,last=group.at(-1).last
           const prompt=t.bounds.replaceAll('{lo}',String(first)).replaceAll('{hi}',String(last))+t.guide+
             task+'\n'+flat({...t.fmt,first,last})+'\n'+flat(group)
           peak=Math.max(peak,size(prompt))
           check(size(prompt)<=64000,'merge prompt')
           const id='AB'[k]+'/'+calls.length+'/'+pos
           if(pass&&calls.length){
             const cached=prior.get(id)
             check(cached&&cached.prompt===prompt,'input changed')
             check(flat(cached.x)===flat(reply(first,last,target,width)),'response changed')
             replayed++
             if(flat(group).replace('Я','А')!==flat(group)) {
               check(!prompt.endsWith(flat(group).replace('Я','А')),'edited input')
               shadow++
             }
             return cached.x
           }
           const x=reply(first,last,target,width)
           if(!pass&&calls.length)prior.set(id,{prompt,x})
           if(!calls.length)escapes.push(...[x.observations,x.rules,x.gaps].map(s=>s.split('\n').length-1))
           return x
         })
         calls.push(count);carry.push(next.length-count)
       }
       check(a[0].first===archived[0].first&&a[0].last===archived.at(-1).last,'coverage')
       const total=probe+sum(calls)
       if(pass){
         check(total===originalTotal&&total-prior.size===39,'with hits')
         continue
       }
       originalTotal=total
       if(start===rest)check(total===probe+n+expected(n,Math.min(10,Math.floor(52000/start))),'count')
       check(total<=probe+n+n-1,'tree')
       if(start===13000)check(total===high,'edge')
       if(start>13000)check(total>high,'outside')
       rows.push(['AB'[k],chars,start,rest,Math.min(...escapes),Math.max(...escapes),
         calls.join(','),carry.join(','),total,peak].join('\t'))
     }
   }
 }
 check(replayed===shadow&&shadow>0,'hits')
 let negative=0
 for(const [size,chars]of [[13001,4201],[25300,4200],[10,1000]]){
   try{reply(0,411613,size,chars)}catch(e){negative++;continue}
   throw Error('control')
 }
 const report=rows.join('\n')+'\n'
 return [JSON.stringify({conditions:'one side, all 378 complete, 38 lower merges missing, no retries, cold probe',
   estimate:[44,53],unchangedWithHits:39,maxByTree:76,tests:rows.length-1,negative,replayed,shadow,hash:digest(report)},null,2)+'\n',report]
}
module.exports={analyze}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [reader,base,meta,chunks,mode]=process.argv.slice(2),file=f=>fs.readFileSync(f,'utf8')
 const result=analyze(f=>file(f==='meta.json'?meta:path.join(chunks,f)),name=>file(name==='readers.py'?reader:
   name==='template.json'?path.join(__dirname,'../../hq14',name):path.join(base,name)),
   s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(result[mode==='table'?1:0])
}
