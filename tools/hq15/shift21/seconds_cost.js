'use strict'
// Only counts. No frame assignment, model invocation or production task.
const {scope}=require('./seconds_reuse.js')
const check=(x,s)=>{if(!x)throw Error(s)}
function options(data){
 const {shots,runs}=data,at=new Map(shots.map(([i],j)=>[i,j]))
 const prefix=[0],adj=[0]
 for(let i=0;i<runs.length;i++){
   prefix.push(prefix[i]+runs[i].to-runs[i].from)
   adj.push(adj[i]+Number(i>0&&runs[i].i===runs[i-1].m))
 }
 const out=runs.map((r,i)=>{
    const list=[]
    for(let j=i;j<runs.length;j++){
      const last=runs[j]
      if(last.v-r.t+1>=180000)break
      const added=prefix[j+1]-prefix[i],edges=2*(j+1-i)-(adj[j+1]-adj[i+1])
      if(added+edges>48)break
      const full=added+at.get(last.m)-at.get(r.i)+1
      const hole=Math.max(0,full-48)
      check(full>=added+edges,'missing')
      list.push({end:j+1,added,edges,full,hole})
    }
    check(list.length&&list[0].hole===0,'one run')
    return list
 })
 return out
}
function spot(data,edges){
 const {shots,runs}=data
 let tests=0
 for(const [i,row]of edges.entries()){
   const old=new Set()
   let more=0
   for(const v of row){
     const g=runs[v.end-1]
     old.add(g.i);old.add(g.m)
     more+=g.to-g.from
     check(old.size===v.edges&&more===v.added,'count')
     if(v.end===i+1||v===row.at(-1)){
        const span=shots.filter(([id])=>id>=runs[i].i&&id<=g.m)
        check(span.length+more===v.full&&span.length>=old.size,'span')
        tests++
     }
   }
 }
 return tests
}
function limits(edges){
 const ans=[]
 for(const max of [0,1,2,3,4,5,8,10,15,20,30,48,96,192,Infinity]){
    let at=0,parts=0
    while(at<edges.length){
      at=edges[at].filter(x=>x.hole<=max).at(-1).end
      parts++
    }
    const n=edges.length,d=Array(n+1).fill(Infinity)
    d[n]=0
    for(let i=n-1;i>=0;i--)for(const g of edges[i])if(g.hole<=max)d[i]=Math.min(d[i],1+d[g.end])
    check(parts===d[0],'greedy')
    ans.push([max===Infinity?'all':max,parts])
 }
 return ans
}
function frontier(edges,stop){
 const n=edges.length,inf=Infinity
 let prev=new Float64Array(n+1).fill(inf)
 prev[0]=0
 const out=[]
 for(let k=1;k<=stop;k++){
   const cost=new Float64Array(n+1).fill(inf)
   for(let i=k-1;i<n;i++)if(prev[i]<inf)
     for(const g of edges[i])cost[g.end]=Math.min(cost[g.end],prev[i]+g.hole)
   if(cost[n]<inf)out.push([k,cost[n]])
   prev=cost
 }
 return out
}
function cross(edges,series){
 // Independent backward traversal for selected group counts.
 const n=edges.length
 for(const [k,gaps]of series){
   const next=Array.from({length:n+1},()=>new Array(k+1).fill(Infinity))
   next[n][0]=0
   for(let j=n-1;j>=0;j--)for(const g of edges[j]){
     const t=next[g.end]
     for(let b=1;b<=k;b++)next[j][b]=Math.min(next[j][b],t[b-1]+g.hole)
   }
   check(next[0][k]===gaps,'reverse')
 }
}
function brute(edges){
 let tests=0
 for(let start=0;start+8<edges.length;start+=17){
   const n=8,sub=edges.slice(start,start+n).map(row=>row.filter(g=>g.end<=start+n).map(g=>({...g,end:g.end-start})))
   let best=Array(n+1).fill(Infinity)
   for(let mask=0;mask<128;mask++){
      let a=0,k=0,cost=0
      for(let i=0;i<n;i++)if((mask>>i&1)||i===n-1){
        cost+=sub[a][i-a]?.hole??Infinity
        a=i+1;k++
      }
      best[k]=Math.min(best[k],cost)
      tests++
   }
   check(JSON.stringify(best.flatMap((x,i)=>isFinite(x)?[[i,x]]:[]))===JSON.stringify(frontier(sub,n)),'brute')
 }
 return tests
}
function analyze(files,read,digest){
 const data=scope(files,read,digest),edges=options(data),costs=limits(edges)
 const min=costs.at(-1)[1],full=costs[0][1]
 const frontier0=frontier(edges,full)
 check(frontier0[0][0]===min&&frontier0.at(-1)[1]===0&&frontier0.at(-2)[1]>0,'ends')
 for(let i=1;i<frontier0.length;i++)check(frontier0[i][1]<=frontier0[i-1][1],'monotone')
 const selected=frontier0.filter(([i])=>[min,min+1,125,150,175,200,225,250,275,full-1,full].includes(i))
 cross(edges,[selected[0],selected[5],selected.at(-1)])
 const bruteTests=brute(edges),spans=spot(data,edges)
 const table=['sets\tminimum_omitted_old_within_sets',...frontier0.map(p=>p.join('\t'))].join('\n')+'\n'
 const stats={runs:data.runs.length,additional:data.gaps.length,
   anchors:new Set(data.runs.flatMap(r=>[r.i,r.m])).size,
   min,full,perSetLimit:costs,selected,spans,bruteTests,reverse:3,hash:digest(table)}
 return {table,stats}
}
module.exports={analyze,options,frontier}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [work,meta,chunks,mode]=process.argv.slice(2),read=p=>fs.readFileSync(p,'utf8')
 const a=analyze(f=>read(path.join(f.startsWith('../')?__dirname:work,f)),
   f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(mode==='table'?a.table:JSON.stringify(a.stats,null,2)+'\n')
}
