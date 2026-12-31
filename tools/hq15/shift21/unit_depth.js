'use strict'
// Equal durations. Arithmetic over completed archival records, no dispatch.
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


const check=(x,m)=>{if(!x)throw Error(m)}
function analyze(read,files,digest){
 const pins=['8915707ac3c23d3b1cd7c5413ff7a8a76fda96f03ca419b469c966aa829c8145',
   '05ec90905e11f6e784f62280f0f73a9f1464874c48c44803f9314baae8bcf6a8',
   '38db1ffe7b0a486f2563632ce20c3599fd53d9f9d50a1e0a4560721195cf0fc9',
   'bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7']
 check(files.length===4&&files.every((s,i)=>digest(s)===pins[i]),'pins')
 const [roll,old,ref,reader]=files
 check(roll.split('38 + 5 + 1').length===3&&reader.includes('size+n>52000 or len(batch)>=10'),'levels')
 check(ref.includes('pack=level[j:j+10]')&&reader.includes('if len(batch)==1:return batch[0]'),'carry')
 const historical=JSON.parse(old).streams
 const parts=frozen(read,digest),families=[]
 const sum=a=>a.reduce((n,x)=>n+x,0)
 function collect(a){
   if(a.length===5){
     const left=38-sum(a)
     if(left===0||left===1)families.push(left?[...a,1]:a)
     return
   }
   for(let n=2;n<=10;n++)collect([...a,n])
 }
 collect([])
 check(families.length===3675&&families.filter(a=>a.length===6).length===2030,'families')
 const bound38=a=>a.length===5||a[4]<10
 check(families.filter(s=>!bound38(s)).length===420,'boundary')
 function split(side){
   let result=[],chars=0,k=0
   for(const v of parts){
     const {first,last,observations,rules,gaps}=v[side]
     const size=[...JSON.stringify({first,last,observations,rules,gaps})].length
     if(k&&(k===10||chars+size>52000)){result.push(k);chars=k=0}
     k++
     chars+=size
   }
   result.push(k)
   check(result.length===38&&result.every((x,i)=>x===(i===37?8:10)),'lower')
   check(result.join()===historical[side].first_groups.join(),'prior')
   return result
 }
 function base(work,w){
   const free=Array(w).fill(1),done=[],lower=[],buckets=[]
   function place(ready,cost){
     const i=free.indexOf(Math.min(...free))
     const t=Math.max(ready,free[i])
     for(let n=t;n<t+cost;n++)buckets[n]=(buckets[n]||0)+1
     return free[i]=t+cost
   }
   for(const k of work)done.push(k?place(1,k):0)
   const barrier=Math.max(...free)
   for(let i=0;i<38;i++)lower.push(place(Math.max(...done.slice(0,(i+1)*10)),1))
   check(sum(buckets)===sum(work)+38&&buckets.every(x=>x<=w),'base count')
   check(lower.every((t,i)=>done.slice(0,(i+1)*10).every(x=>x<t)),'prefix')
   return {done,lower,free,buckets,barrier,work:sum(work),prefix:sum(work.slice(0,370)),w}
 }
 function evaluate(b,g){
   const {w}=b,free=b.free.slice(),placed=[],uses={}
   let cursor=0
   for(const n of g){
     cursor+=n
     if(n===1)continue
     const required=cursor+Number(n<10&&cursor<38)
     const available=Math.min(...free)
     const t=Math.max(available,...b.lower.slice(0,required))
     free[free.indexOf(available)]=t+1
     uses[t]=(uses[t]||0)+1
     check((b.buckets[t]||0)+uses[t]<=w,'capacity')
     placed.push(t)
   }
   const end=Math.max(...free)+1
   check(placed.length===5&&cursor===38&&Math.max(...b.lower)<end,'final')
   let k=0
   for(let i=0;i<5;i++){
     k+=g[i]
     const required=g[i]===10?k:Math.min(38,k+1)
     for(let j=0;j<required;j++)check(placed[i]>=b.lower[j],'depth')
     check(placed[i]+1<end,'root')
   }
   const all=2+Math.ceil((b.work+38+5)/w)
   const trunk=3+Math.ceil((bound38(g)?b.work+38:b.prefix+37)/w)
   const floor=Math.max(all,trunk)
   check(end===floor,'unmet bound '+[end,floor,g,w])
   return end
 }
 function previous(work,w,early,shape){
   // Reproduce capacity.py under its own 38 + 4 + 1 assumption, then change one variable.
   const free=Array(w).fill(0),put=(t,d)=>{
     const i=free.indexOf(Math.min(...free))
     return free[i]=Math.max(t,free[i])+d
   }
   if(!early)for(const d of work)put(0,d)
   const barrier=Math.max(...free)
   const layer=[]
   for(let i=0;i<38;i++){
     const t=early?Math.max(...work.slice(10*i,10*i+10).map(d=>put(0,d))):barrier
     layer.push(put(t,1))
   }
   let cursor=0
   const upper=shape.map(k=>{
     const group=layer.slice(cursor,cursor+k);cursor+=k
     return put(Math.max(...(early?group:layer)),1)
   })
   return put(Math.max(...upper),1)+1
 }
 // Independent unit-step check. Work is released from the left at integer boundaries.
 // No reservation for a later stage while any part is waiting to start.
 function steps(work,w,g){
   let t=1,i=0,busy=0,lower=0,upper=0,head=0
   while(!work[i])i++
   head=i
   while(i<work.length||busy||lower<38||upper<5){
     let slots=w-busy,next=0,last=head,firstPending=null
     let end0=lower,end1=upper
     while(i<work.length&&(!work[i]||slots)){
       if(work[i]){slots--;if(work[i]===2){next++;firstPending??=i}}
       i++
     }
     while(slots&&end0<38&&Math.min(378,10*(end0+1))<=last){slots--;end0++}
     while(slots&&end1<5&&sum(g.slice(0,end1+1))+Number(g[end1]<10&&sum(g.slice(0,end1+1))<38)<=lower){
       slots--;end1++
     }
     head=firstPending??i;busy=next;lower=end0;upper=end1;t++
     check(t<900,'step loop')
   }
   return t+1
 }
 const lines=['case\twidth\tunits\tbarrier\tmin\tmax\tminCount\totherCount\tunit_ms_review_only_1800s\tmin_rate_per_h_for_1800s']
 const prior=[]
 let tests=0,stepTests=0
 for(const side of ['Codex','Claude Code']){
   split(side)
   const full=parts.map(p=>1+Number(p[side].zoom.length>0))
   for(const r of historical[side].widths){
     const w=r.width,shape=[10,10,10,8]
     check(previous(full,w,false,shape)===r.barrier&&previous(full,w,true,shape)===r.pipeline,'old')
     // Same 38 + 4 + 1 jobs in three arrangements.
     const b=base(full,w)
     const f=b.free.slice()
     for(let i=10;i<=40;i+=10){
       const v=Math.min(...f)
       f[f.indexOf(v)]=Math.max(v,...b.lower.slice(0,i))+1
     }
     prior.push([side,w,r.barrier,r.pipeline,Math.max(...f)+1])
   }
   for(const resume of side==='Codex'?[false]:[false,true]){
     const work=full.map((x,i)=>resume&&i<220?0:x)
     for(let w=1;w<=8;w++){
       const b=base(work,w)
       const vals=families.map(a=>{
         const t=evaluate(b,a)
         if(w>=7){check(steps(work,w,a)===t,'independent');stepTests++}
         return t
       })
       tests+=vals.length
       const low=Math.min(...vals),high=Math.max(...vals)
       const barrier=b.barrier+Math.ceil(38/w)+Math.ceil(5/w)+1
       const count=vals.filter(v=>v===low).length
       check(high<=barrier,'against barrier')
       const total=b.work+45
       check(total===(resume?358:side==='Codex'?799:798),'count')
       lines.push([side+(resume?' resume':' full'),w,total,barrier,low,high,count,vals.length-count,
         Math.floor(1800000/high),2*total].join('\t'))
     }
   }
 }
 const body=lines.join('\n')+'\n'
 return [JSON.stringify({units:'one request, including probe and root',historicalAssumption:['side','width','barrier','early','partsFirst'],
   previous:prior,verified:tests,stepTests,families:families.length,needs37:420,needs38:3255,table:digest(body)},null,2)+'\n',body]
}
module.exports={analyze}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [reader,meta,chunks,mode]=process.argv.slice(2)
 const read=f=>fs.readFileSync(f,'utf8'),local=f=>read(path.join(__dirname,f))
 const result=analyze(f=>read(f==='meta.json'?meta:path.join(chunks,f)),
  [local('roll.txt'),local('../../hq14/capacity.json'),local('../../hq14/capacity.py'),read(reader)],
  s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(result[mode==='table'?1:0])
}
