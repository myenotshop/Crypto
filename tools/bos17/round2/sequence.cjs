'use strict'
const {study,save}=require('./report.cjs')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
// Normalize a candidate fall by changing price sign. All continuations face up.
function read(b,e,last,strict,mirror=false){
 const d=e.direction, bars=[]
 for(let i=e.p;i<=last;i++){
    let o=b.o[i],c=b.c[i],l=b.l[i],h=b.h[i]
    if(mirror)[o,c,l,h]=[-o,-c,-h,-l]
    const s=mirror?-d:d
    bars.push([o*s,c*s,Math.min(l*s,h*s),Math.max(l*s,h*s)])
 }
 const start=e.j+6-e.p,back=-d*e.stop
 let top=-Infinity,turn=null,streak=0
 const counter=()=>({body:0,close:0,tBody:null,tClose:null,gap:false})
 let f=counter(),r=counter()
 function advance(x,sign,bound,i){
   const [op,cl]=bars[i],o=op*sign,c=cl*sign
   if(o!==c&&Math.max(o,c)>bound&&++x.body===3)x.tBody=i
   if(o!==c&&c>bound){
     if(o>bound&&i>0&&bars[i-1][1]*sign<=bound)x.gap=true
     if(++x.close===3)x.tClose=i
   }
 }
 for(let i=0;i<bars.length;i++){
   let bar=bars[i],before=bars[i-1]
   advance(r,-1,back,i)
   if(turn===null){
     top=Math.max(top,bar[3])
     if(i>=start){
       const opposed=bar[1]<bar[0]
       streak=opposed?(streak===0||!strict||bar.every((v,k)=>v<before[k])?streak+1:1):0
       if(streak===3)turn=i
     }
   }else advance(f,1,top,i)
   if(f.tClose!==null||r.tClose!==null){
     const win=f.tClose!==null?f:r,opposite=win===r?f:r
     const label=win.gap||opposite.tBody!==null?'unclear':win===f?'forward':i<start?'early_back':'back'
     return {label,turn,i,lead:win.tBody!==win.tClose}
   }
 }
 return {label:f.tBody!==null||r.tBody!==null?'body_only':turn===null?'no_pull':'unresolved',turn,i:null,lead:false}
}
const sets={all:e=>true,close2:e=>e.s.close2===1,big15:e=>e.s.big15===1,big2:e=>e.s.big2===1,close3:e=>e.s.close3===2,body3min2:e=>e.s.body3min2!==undefined,retry:e=>e.s.retry!==undefined,
 after2_no_third:e=>e.s.close2===1&&e.s.close3===undefined&&e.s.retry===undefined,no_pair:e=>e.s.close2===undefined}
const labels=['forward','back','early_back','body_only','unclear','no_pull','unresolved']
const rows=[['mode','horizon','group','events','edge','complete',...labels,'body_before_close_forward','body_before_close_reverse']]
const series=new Map()
for(let e of study){
 const key=(e.block==='older'?'older':'')+e.coin+'15m.json'
 if(!series.has(key))series.set(key,JSON.parse(fs.readFileSync(path.join(process.argv[2],key))))
 e.quote=series.get(key)
}
let checked=0
for(let strict of [true,false])for(let cap of [48,24]){
 for(let e of study){
   const b=e.quote,last=e.j+cap
   e.check=null
   if(last>=b.t.length)continue
   const a=read(b,e,last,strict)
   assert.deepEqual(read(b,e,last,strict,true),a)
   if(a.i!==null){
     assert.deepEqual(read(b,e,e.p+a.i,strict),a)
     assert.equal(read(b,e,e.p+a.i-1,strict).i,null)
   }
   if(a.turn!==null){
     assert.equal(read(b,e,e.p+a.turn,strict).turn,a.turn)
     assert.equal(read(b,e,e.p+a.turn-1,strict).turn,null)
   }
   checked++
   e.check=a
 }
 const current={}
 for(let [name,pick]of Object.entries(sets)){
    let es=study.filter(pick),z=es.map(e=>e.check).filter(Boolean)
    const counts=labels.map(k=>z.filter(x=>x.label===k).length)
    assert.equal(counts.reduce((a,b)=>a+b,0),z.length)
    current[name]=[es.length,es.length-z.length,z.length,...counts,z.filter(x=>x.lead&&x.label==='forward').length,z.filter(x=>x.lead&&['back','early_back'].includes(x.label)).length]
    rows.push([strict?'strict':'color',cap,name,...current[name]])
 }
 for(let i=0;i<current.all.length;i++){
  assert.equal(current.all[i],current.no_pair[i]+current.close2[i])
  assert.equal(current.close2[i],current.close3[i]+current.retry[i]+current.after2_no_third[i])
 }
}
save('sequence',rows)
console.log('mirror and applicable prefix checks',checked)
