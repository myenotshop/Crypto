'use strict'
const assert=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
const root=process.env.BOS17_COINS||__dirname
const hash=x=>crypto.createHash('sha256').update(x).digest('hex')
const get=(name,sha)=>{
 const txt=fs.readFileSync(path.join(root,name),'utf8').replaceAll('\r\n','\n')
 assert.equal(hash(txt),sha,'Changed '+name)
 return txt.trim().split('\n').slice(1).map(s=>s.split(','))
}
get('coins.cjs','fb475dbc8d7b08c21f1fb4b44f15d9bbe20722c90ca4ee41f85cdb37a480d2e5')
const cases=get('cases.csv','432691b9d8448189e1a2a0efc65b307ae0deed3ff23656d227d51e89bd2d9d91')
const windows=get('windows.csv','26a731622fbba325bbd0e5d03aba65b787d321307ccfc14a0cebf5737ae4ebf9')
const [choice]=get('choice.csv','6850e4fb282cb38fce371be5b4d25f5a7b1440816ccc378fd7e4c32bc57f6d85')
const {annotate,inspect,cells,day,coins,csv}=require(path.join(path.resolve(root),'coins.cjs'))
const iso=t=>new Date(t*1000).toISOString()
const selected=choice[0].split('+')
const widths=128
function lag(e,label){
 const type=label.split('_')[0]
 return e.hits[({bodyReturn:'body',pause:'body'})[type]||type]
}
function ids(coin,t,close){
 // Only teacher addresses, no category or outcome.
 return [hash(['event','M15',coin,t].join('/')).slice(0,32),hash(['chart','M15',coin,close,widths].join('/')).slice(0,32)]
}
function cutBars(bars,end){
 assert(end>=widths&&end<=bars.t.length)
 return Object.fromEntries(Object.entries(bars).map(([k,v])=>[k,v.slice(end-widths,end)]))
}
function auditAt(b,e,end){
 // Teacher-only chronology with the same strict inequalities as protectedTest.
 // The count starts at P, and only bars closed in this slice may be used.
 const {p,j,sign,B}=e
 assert(p>=end-widths&&p<=j&&j+1<end)
 assert(sign*(sign>0?b.l:b.h)[p]<B)
 for(let i=p;i<j;i++)assert(sign*b.c[i]>=B)
 assert(sign*b.c[j]<B)
 const two=sign*b.c[j+1]<B
 assert.equal(two,e.hits.two===1)
 const slots=[]
 for(let i=p;i<end&&slots.length<3;i++)
   if(b.o[i]!==b.c[i]&&Math.min(sign*b.o[i],sign*b.c[i])<B)slots.push(i)
 const [x,y,z]=slots
 const gap=z===undefined?'pending':z-y>1?'yes':'no'
 const exact=two&&x===j&&y===j+1?gap:'no'
 const onlyDoji=gap!=='yes'?gap:b.c.slice(y+1,z).every((c,i)=>b.o[y+1+i]===c&&sign*c<B)?'yes':'no'
 const back=!two?'no':end<=j+2?'pending':sign*b.c[j+2]>=B?'yes':'no'
 const strictBack=back!=='yes'?back:sign*b.c[j+2]>B?'yes':'no'
 const retry=back!=='yes'?back:b.c.slice(j+3,Math.min(end,j+6)).some(c=>sign*c<B)?'yes':end<j+6?'pending':'no'
 assert.equal(retry==='yes',e.hits.retry!=null&&e.hits.retry<end-j)
 if(retry==='yes')assert(x===j&&y===j+1&&z===j+2&&sign*b.o[j+2]<B,'Recheck the retry examples')
 if(exact==='yes')assert(onlyDoji==='yes'&&z===j+3,'Recheck the gap examples')
 return [iso(b.t[p]),iso(b.t[j]),j-p,Math.max(0,j-p-1),j-(end-widths),two?'yes':'no',gap,exact,onlyDoji,back,retry,strictBack]
}
function asOf(b,e,where,variant){
 // protectedTest drops unfinished 12-bar outcomes. Append 12 synthetic bars
 // to exercise its guard only, never for prompts or counts. Keep a prefix label
 // only if it is available exactly at the real endpoint in both perturbations.
 const cut=cutBars(b,where)
 const last=cut.c.at(-1)
 for(let x=0;x<12;x++){
  const prev=cut.c.at(-1),next=variant?last*(x%2?0.6:1.4):last
  cut.o.push(prev);cut.c.push(next);cut.h.push(Math.max(prev,next));cut.l.push(Math.min(prev,next))
  cut.t.push(cut.t.at(-1)+900);cut.v.push(0)
 }
 const found=inspect(cut,e.coin,'15m',e.block).events.filter(z=>z.t===e.t&&z.sign===e.sign&&z.B===e.B)
 if(!found.length)return []
 assert.equal(found.length,1)
 const evt=annotate(cut,found[0])
 return evt.labels.filter(k=>evt.j+lag(evt,k)+1===widths).sort()
}
function readAll(dir){
 const all=[],input=new Map(),eventKeys=new Map(),chartKeys=new Map()
 for(let block of ['train','control'])for(let coin of coins){
  const a=block==='train'?0:4000
  const raw=JSON.parse(fs.readFileSync(path.join(dir,coin+'15m.json'),'utf8'))
  const b=Object.fromEntries([...('tohlcv')].map(k=>[k,raw[k].slice(a,a+4000)]))
  const w=windows.filter(row=>row[0]===coin+'15m'&&row[1]===block)
  assert.equal(w.length,1)
  assert.equal(hash(JSON.stringify(b)),w[0][5])
  input.set(coin+block,b)
  for(let e of inspect(b,coin,'15m',block).events){
    if(day(e.t)==='2026-11-19')continue
    const known=annotate(b,e)
    if(!known.labels.length)continue
    const parts=[]
    for(let label of known.labels){
     const delay=lag(e,label)
     assert(delay>0&&delay<e.when)
     const end=e.j+delay+1,close=e.t+900*(delay+1)
     const [event,chart]=ids(coin,e.t,close)
     assert.equal((b.t[end-1]+900),close)
     const k1=coin+':'+e.t, k2=coin+':'+close
     assert(!eventKeys.has(event)||eventKeys.get(event)===k1)
     assert(!chartKeys.has(chart)||chartKeys.get(chart)===k2)
     eventKeys.set(event,k1);chartKeys.set(chart,k2)
     const listed=cases.some(([p,r,c,k,t,v])=>p===block&&r===(selected.includes(coin)?'selected':'other')&&c===coin&&k===label&&t===iso(e.t)&&v===iso(close))
     let usable=false
     if(end>=widths){
       const x=asOf(b,e,end,0),y=asOf(b,e,end,1)
       assert.deepEqual(x,y)
       usable=x.includes(label)
     }
     parts.push({event,chart,listed,usable,close,end,bit:1<<cells.indexOf(label),label,atCut:usable?auditAt(b,e,end):null})
    }
    all.push({coin,block,t:e.t,day:known.day,parts,id:parts[0].event})
  }
 }
 assert.equal(eventKeys.size,all.length,'Multiple protected events for the same coin and C1')
 assert.equal(cases.length,all.flatMap(e=>e.parts).filter(x=>x.listed).length)
 return {all,input}
}
module.exports={readAll,ids,cutBars,coins,selected,cells,hash,iso,csv,widths}
