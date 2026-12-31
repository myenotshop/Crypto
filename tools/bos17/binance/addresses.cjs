'use strict'
// Compare a new provider against saved instructor metadata. This never changes
// or approves snapshots for the original locked source.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const [,,dir,bos,out]=process.argv
const {protectedTest}=require(path.resolve(bos,'round2','sim.cjs'))
const read=f=>fs.readFileSync(f,'utf8')
const csv=f=>read(path.join(bos,'coins',f+'.csv')).trim().split(/\r?\n/).slice(1).map(s=>s.split(','))
const save=(name,rows)=>fs.writeFileSync(path.join(out,name+'.csv'),rows.map(r=>r.join(',')).join('\n')+'\n')
const hash=s=>createHash('sha256').update(s).digest('hex')
const iso=t=>new Date(t*1000).toISOString()
const yes=x=>x?'yes':'no'
const chars='tohlcv'
const booking=new Map(),status=[['file','block','n','old_sha256','binance_sha256','same_values']]
const groups=new Map()
for(const [key,block,first,last,n,digest] of csv('windows')){
 const token=key+'/'+block
 const a=JSON.parse(read(path.join(dir,key+'.json')))
 const start=a.t.indexOf(+first)
 assert(start>=0)
 const b=Object.fromEntries([...chars].map(k=>[k,a[k].slice(start,start+(+n))]))
 assert.equal(b.t.at(-1),+last)
 const actual=hash(JSON.stringify(b))
 if(booking.has(token)){assert.equal(booking.get(token),digest);continue}
 booking.set(token,digest)
 status.push([key,block,n,digest,actual,yes(actual===digest)])
 if(block==='train'||block==='control')groups.set(token,b)
}
assert.equal(groups.size,10)
assert.equal(booking.size,28)
save('normalized',status)
const charts=new Map(),times=new Map()
for(const [key,b] of groups){
 const [instrument,block]=key.split('/'),coin=instrument.replace('15m','')
 const {events}=protectedTest(b,coin,'15m',block)
 for(const e of events){
  const {j,p,t,hits,when,direction:d,ref}=e
  if(iso(t).startsWith('2026-11-19'))continue
  const below=i=>d*(b.c[i]-ref)>0
  const body=i=>b.o[i]!==b.c[i]&&(below(i)||d*(b.o[i]-ref)>0)
  const list=Array.from({length:j+6-p},(_,s)=>p+s).filter(body).slice(0,3)
  const lags=[hits.three,hits.strong,hits.retry]
  if(hits.back===2&&hits.body===2)lags.push(2)
  if(list.length===3&&list[2]-list[0]>2)lags.push(hits.body)
  for(const lag of lags.filter(x=>x>0&&x<when)){
   const end=j+lag+1,close=b.t[end-1]+900
   assert(end>=128&&p>=end-128)
   const id=hash('event/M15/'+coin+'/'+t).slice(0,32)
   const chart=hash('chart/M15/'+coin+'/'+close+'/128').slice(0,32)
   assert(!charts.has(chart))
   charts.set(chart,[block,coin,id,chart,iso(close-128*900),iso(close),128].join(','))
   const [x,y,z]=list.filter(i=>i<end),two=below(j+1)
   const gap=z===undefined?'pending':yes(z-y>1)
   const exact=two&&x===j&&y===j+1?gap:'no'
   const doji=gap!=='yes'?gap:yes(b.c.slice(y+1,z).every((v,i)=>b.o[y+1+i]===v&&below(y+1+i)))
   const back=!two?'no':end<=j+2?'pending':yes(!below(j+2))
   const strict=back!=='yes'?back:yes(b.c[j+2]!==ref)
   const retry=back!=='yes'?back:b.c.slice(j+3,Math.min(end,j+6)).some((_,i)=>below(j+3+i))?'yes':end<j+6?'pending':'no'
   times.set(chart,[id,chart,iso(b.t[p]),iso(t),j-p,Math.max(0,j-p-1),j-end+128,
     yes(two),gap,exact,doji,back,retry,strict].join(','))
  }
 }
}
const proof=[['table','instrument','saved','regenerated','identical','unique_events']]
const addresses=csv('review_addresses'),timing=csv('review_timing')
for(const coin of ['BTC','ETH','LINK','SOL','XRP','all']){
 const sample=addresses.filter(r=>coin==='all'||r[1]===coin)
 const ids=new Set(sample.map(r=>r[3]))
 const fresh=[...charts].filter(([k,s])=>coin==='all'||s.split(',')[1]===coin).length
 for(const [file,rows,generated,ix] of [['addresses',sample,charts,3],['timing',timing.filter(r=>ids.has(r[1])),times,1]]){
   const exact=rows.filter(r=>generated.get(r[ix])===r.join(',')).length
   proof.push([file,coin,rows.length,fresh,exact,new Set(sample.map(r=>r[2])).size])
   assert.equal(rows.length,exact)
   assert.equal(rows.length,fresh)
 }
}
assert.equal(charts.size,176)
save('address_comparison',proof)
console.log(proof.slice(-2))
// Three specifically timed examples recorded separately in round2/audit/AUDIT.md.
for(const [coin,tf,date,level,clocks] of [
 ['BTC','15m','2026-10-11T23:00Z',83688,['23:45','00:00','00:15']],
 ['BTC','15m','2026-12-04T15:15Z',50937.2,['15:15','15:30','16:30']],
 ['SOL','1m','2026-12-28T17:30Z',59.1,['17:30','17:32']]
]){
 const b=JSON.parse(read(path.join(dir,coin+tf+'.json')))
 const found=protectedTest(b,coin,tf,'recent').events.filter(e=>b.t[e.p]===Date.parse(date)/1000&&e.ref===level)
 assert.equal(found.length,1)
 const e=found[0],z=[]
 for(let k=e.p;k<=e.j+5&&z.length<clocks.length;k++)
   if(b.o[k]!==b.c[k]&&Math.max(e.direction*(b.o[k]-level),e.direction*(b.c[k]-level))>0)
       z.push(iso(b.t[k]).slice(11,16))
 assert.deepEqual(z,clocks)
 if(coin==='SOL')assert.equal(iso(b.t[e.j]).slice(11,16),'17:32')
}
console.log('3 audit examples matched')
