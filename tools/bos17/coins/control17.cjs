'use strict'
// Local dry run. Never emit an address, random handle, packet, key or chart.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
const [,,dir,source]=process.argv
const ok=x=>{if(!x)throw Error('control validation failed')}
function shuffle(a){
 for(let i=a.length-1;i>=1;i--){
  const j=crypto.randomInt(i+1)
  ;[a[j],a[i]]=[a[i],a[j]]
 }
 return a
}
function run(){
 const mod=path.resolve(process.env.BOS17_REVIEW||__dirname)
 const root=path.resolve(process.env.BOS17_COINS||__dirname)
 const ref=path.resolve(source||path.join(root,'../check.cjs'))
 process.env.BOS17_SOURCE=ref
 const {readAll,cutBars,coins,hash}=require(path.join(mod,'read17.cjs'))
 const {inspect,annotate}=require(path.join(root,'coins.cjs'))
 const raw=fs.readFileSync(ref,'utf8').replaceAll('\r\n','\n').trimEnd()+'\n'
 ok(hash(raw)==='86d4044acf438b978f9d5a109a540af969e006f81554436804b30a6eb8002a15')
 // Use only the activation part of the pinned scanner on the visible bars.
 const prefix=raw.slice(raw.indexOf('function protectedTest('),raw.indexOf('counts.active+=ps.length'))
 const levels=Function('"use strict";'+prefix+'events.push({ps,low})}return events}return protectedTest')()
 const {all,input}=readAll(dir)
 const csv=name=>{
   const text=fs.readFileSync(path.join(mod,name),'utf8').replaceAll('\r\n','\n')
   ok(hash(text)==='b5d09b12dec4758359d85866a6ec37de0bb982ecaf20da59b0da6ac41b8c4a98')
   return text.trim().split('\n').slice(1).map(s=>s.split(','))
 }
 const chosen=new Set(csv('review_paths.csv').filter(r=>r[1]==='five'&&r[2]==='review').map(r=>r[4]))
 const list=all.flatMap(e=>e.parts.map(q=>({e,q})))
 const rep=list.filter(x=>x.q.atCut[10]==='yes')
 const tally=xs=>coins.map(coin=>xs.filter(x=>x.e.coin===coin).length).join('/')
 ok(rep.length===16&&new Set(rep.map(x=>x.e.day)).size===13&&tally(rep)==='3/10/2/1/0')
 ok(new Set(rep.map(x=>x.e.id)).size===16&&rep.filter(x=>x.q.atCut[11]==='yes').length===15)
 const gaps=list.filter(x=>x.q.atCut[7]==='yes')
 ok(gaps.length===3&&gaps.every(x=>x.e.coin==='SOL'&&x.q.atCut[8]==='yes'))
 const base=list.filter(x=>chosen.has(x.q.chart))
 ok(base.length===20&&tally(base)==='4/2/5/3/6')
 ok(rep.filter(x=>chosen.has(x.q.chart)).length===4&&!gaps.some(x=>chosen.has(x.q.chart)))
 ok(tally(base.filter(x=>x.e.block==='train'))==='2/1/2/1/4')
 const batch=[], W=128
 function item(block,coin,end,kind){
   const b=input.get(coin+block)
   return {block,coin,end,kind,b,close:b.t[end-1]+900}
 }
 const free=(x,a=batch)=>x.end>=W&&x.end<=4000&&a.every(y=>Math.abs(x.close-y.close)>=W*900)
 for(let {e,q} of base){
   const x=item(e.block,e.coin,q.end,'original')
   ok(free(x));batch.push(x)
 }
 const view=x=>cutBars(x.b,x.end)
 // Check the two latest active levels independently. At least one must
 // have survived six closed candles. Reject any piercing in the recent six.
 function intact(b){
   const n=b.t.length,found=[]
   for(let [side,{ps,low}] of levels(b).entries()){
     for(let i=0;i<ps.length;i++){
       const {at,B}=ps[i],until=Math.min(n-1,at+48,ps[i+1]?.at??Infinity)
       if(until<n-6)continue
       let k=at+1
       while(k<=until&&low[k]>=B)k++
       if(k>=n-6&&k<=until)return []
       if(i===ps.length-1&&at+48>=n&&at<=n-7&&k>until)found.push([side,b.t[at],B].join('/'))
     }
   }
   return found
 }
 function untouched(x){
   const a=intact(view(x))
   if(!a.length)return false
   const prefix=Object.fromEntries(Object.entries(x.b).map(([k,v])=>[k,v.slice(0,x.end)]))
   return intact(prefix).some(k=>a.includes(k))
 }
 function quiet(x){
   // No presently visible eligible signal in the last six bars, evaluated
   // twice with artificial guard tails to bypass the source's outcome guard.
   for(let alt of [false,true]){
    const b=view(x),last=b.c.at(-1)
    for(let i=0;i<12;i++){
      const v=alt?last*(i%2?1.5:0.5):last,u=b.c.at(-1)
      b.t.push(b.t.at(-1)+900);b.v.push(0)
      b.o.push(u);b.c.push(v);b.h.push(Math.max(u,v));b.l.push(Math.min(u,v))
    }
    for(let e of inspect(b,x.coin,'15m',x.block).events){
      const names=annotate(b,e).labels.map(s=>s.split('_')[0])
      for(let key of [...names,'two','twoBodies','body']){
        const lag=e.hits[({bodyReturn:'body',pause:'body'})[key]||key]
        if(lag!=null&&lag<e.when&&e.j+lag>=W-6&&e.j+lag<W)return false
      }
    }
   }
   return true
 }
 for(let block of ['train','control']){
   const src=list.filter(({e,q})=>e.block===block&&!chosen.has(q.chart))
   // Distinct from all existing demonstrations. Never include both a
   // truncated example and its completed counterpart in the same run.
   const allowed=x=>![x.close-W*900,x.close-900].some(t=>new Date(t*1000).toISOString().slice(0,10)==='2026-11-19')
   function earlier(skip){
     if(skip===4)return true
     for(let {e,q} of shuffle([...src])){
       const x=item(block,e.coin,q.end-skip,'early'+skip)
       if(!free(x)||!allowed(x)||!quiet(x))continue
       batch.push(x)
       if(earlier(skip+1))return true
       batch.pop()
     }
     return false
   }
   ok(earlier(1))
   const pool=coins.flatMap(coin=>Array.from({length:4001-W},(_,i)=>item(block,coin,i+W,'active')))
   for(let kind of ['active','time']){
     let count=0
     for(const x of shuffle(pool.filter(x=>free(x)&&allowed(x)))){
       if(!free(x))continue
       if(kind==='active'&&(!untouched(x)||!quiet(x)))continue
       batch.push({...x,kind})
       if(++count===3)break
     }
     ok(count===3)
   }
 }
 ok(batch.length===38)
 for(let i=0;i<batch.length;i++)ok(free(batch[i],batch.slice(i+1)))
 // Handles exist only in volatile orchestration memory. They are never
 // present in serialized price packets. No classroom channel is called.
 const used=new Set()
 function packet(b){
   const out=Buffer.alloc(4096)
   let n=0
   for(let i=0;i<W;i++)for(let f of ['o','h','l','c']){
     ok(Number.isFinite(b[f][i]));out.writeDoubleLE(b[f][i],n);n+=8
   }
   return out
 }
 function check(buf,x){
   if(!Buffer.isBuffer(buf)||buf.length!==4096||buf.byteOffset!==0||buf.buffer.byteLength!==4096)return false
   if(Reflect.ownKeys(buf).length!==4096)return false
   let n=0
   for(let i=x.end-W;i<x.end;i++)for(let f of ['o','h','l','c']){
     if(buf.readDoubleLE(n)!==x.b[f][i])return false
     n+=8
   }
   return true
 }
 for(let round=0;round<2;round++){
   const pending=new Map()
   for(let x of shuffle([...batch])){
     let token
     do token=crypto.randomBytes(16).toString('hex');while(used.has(token))
     used.add(token);pending.set(token,x)
   }
   for(let [id,x] of pending){
     const b=view(x),buf=packet(b)
     const extra={token:id,teacher:base[0].q.chart,t:null,v:null,kind:'changed'}
     ok(check(buf,x)&&packet({...b,...extra}).equals(buf))
     ok(!check(buf.subarray(32),x)&&!check(Buffer.alloc(4128),x))
     ok(!check(Object.assign(Buffer.from(buf),{id}),x)&&!check({id,buf},x))
     ok(!check(Object.assign(Buffer.from(buf),{teacher:extra.teacher}),x))
     ok(!check(Object.assign(Buffer.from(buf),{time:x.close}),x))
     const flip=Buffer.from(buf);flip[0]^=1;ok(!check(flip,x))
   }
   pending.clear()
 }
 ok(used.size===76)
 console.log('OK | 20 demonstrations | 6 earlier | 6 unpierced | 6 random | 38 disjoint | 76 checks | 532 rejected | 0 exported')
}
try{run()}catch{console.error('FAILED | no packet exported');process.exitCode=1}
