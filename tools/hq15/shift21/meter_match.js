'use strict'
// Conditional serial order only. Both attempts may have returned successfully
// at the request boundary. Use a separate count for accepted records.
function match(rows,model,lib){
 const summary=lib.compare(rows,model)
 if(summary.summary.peak!==1)throw Error('overlap')
 const calls=lib.timeline(rows,model.max).intervals.slice(1)
 const n=model.plan.length,m=calls.length,extras=m-n
 const dp=Array.from({length:n+1},()=>Array(extras+1).fill(null))
 dp[0][0]={count:1,low:0,high:0,firstLow:0,firstHigh:0}
 const edges=[]
 for(let i=0;i<n;i++){
   const {key,id}=model.plan[i]
   for(let d=0;d<=extras;d++){
     const v=dp[i][d]
     if(!v)continue
     const j=i+d
     if(calls[j]?.key!==key)continue
     for(let repeat=0;repeat<=1&&d+repeat<=extras;repeat++){
       const last=calls[j+repeat]
       if(last?.key!==key||last.event!=='return')continue
       const w=dp[i+1][d+repeat]??={count:0,low:Infinity,high:0,firstLow:Infinity,firstHigh:0}
       const again=repeat?last.spent:0,discarded=repeat?calls[j].spent:0
       w.count+=v.count
       w.low=Math.min(w.low,v.low+again)
       w.high=Math.max(w.high,v.high+again)
       w.firstLow=Math.min(w.firstLow,v.firstLow+discarded)
       w.firstHigh=Math.max(w.firstHigh,v.firstHigh+discarded)
       edges.push({i,d,repeat,id,start:calls[j].id,end:last.id})
     }
   }
 }
 const out=dp[n][extras]
 if(!out||!Number.isSafeInteger(out.count))throw Error('no serial match')
 const back=dp.map(a=>a.map(()=>0))
 back[n][extras]=1
 const places=[],all={}
 for(const {i,d,repeat,id,start,end} of edges.reverse()){
   const k=back[i+1][d+repeat]
   if(!k)continue
   back[i][d]+=k
   if(repeat){
     const ways=dp[i][d].count*k
     places.push({id,start,end,ways})
     all[id]=(all[id]||0)+ways
   }
 }
 if(back[0][0]!==out.count||Object.values(all).reduce((a,b)=>a+b,0)!==extras*out.count)throw Error('path count')
 return {...summary,ways:out.count,second_ns:[out.low,out.high],first_rejected_ns:[out.firstLow,out.firstHigh],
    forced:Object.keys(all).filter(k=>all[k]===out.count).reverse(),possible:Object.keys(all).length,places:places.reverse()}
}
module.exports={match}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),lib=require('./meter_check.js')
 const [report,reader,meta,chunks,log]=process.argv.slice(2)
 const read=f=>fs.readFileSync(f,'utf8')
 const model=lib.scenario(read(report),read(path.join(__dirname,'../../../l1_speed/meter.py')),read(reader),
   f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(JSON.stringify(match(lib.decode(read(log)),model,lib),null,2)+'\n')
}
