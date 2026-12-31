'use strict'
// Teacher-side audit of address coverage. Does not save prices or learner packets.
const assert=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path')
const [,,dir,out,ref]=process.argv
if(!dir||!out)throw Error('node review17.cjs /data /new_directory [original_check.cjs]')
if(ref)process.env.BOS17_SOURCE=path.resolve(ref)
const {readAll,ids,coins,selected,cells,iso,csv,widths}=require('./read17.cjs')
const {variants,spaced,bits}=require('./cover17.cjs')
const {all,input}=readAll(dir)
const {compare}=Intl.Collator('en',{sensitivity:'variant'})
const opts=[['ETH+XRP',selected],['BTC+LINK',['BTC','LINK']],['five',coins]]
const summary=[['block','basket','source','illustrations','events','days_C1','charts','kinds','minimum_events','days_at_minimum','kinds_one_per_day_any_cuts','kinds_one_per_event','days_one_per_event','kinds_one_per_event_day','kinds_intrinsic_only','kinds_disjoint32h']]
const paths=[['block','basket','route','event_id_teacher','chart_id_teacher']]
const index=[['block','coin','event_id_teacher','chart_id_teacher','first_bar_open_utc','end_exclusive_utc','bars']]
const timing=[['event_id_teacher','chart_id_teacher','P_open_utc','C1_open_utc','P_to_C1_bars','bars_strictly_between_P_C1','bars_before_C1_in_window','two_closes','gap_between_bodies_2_and_3','two_closes_as_bodies_1_and_2_then_gap','gap_only_doji_beyond_level','two_then_third_close_on_level_or_back','two_then_back_then_reclose_C4_C6','two_then_third_close_strictly_back']]
const clocks=[],rawLookup=new Map()
for(const block of ['train','control'])for(const [basket,names] of opts)for(const src of ['cases','full']){
 const rows=all.filter(e=>e.block===block&&names.includes(e.coin)).map(e=>({
   ...e,total:e.parts.length,parts:e.parts.filter(p=>p.usable&&(src==='full'||p.listed))
 })).filter(e=>e.parts.length)
 const q=rows.flatMap(e=>e.parts),v=variants(rows),review=spaced(rows,widths)
 // In this dataset every label has its own timestamp. If that changes,
 // re-evaluate whether a distinct chart is required for each illustration.
 assert.equal(q.length,new Set(q.map(p=>p.chart)).size)
 summary.push([block,basket,src,q.length,rows.length,new Set(rows.map(e=>e.day)).size,new Set(q.map(p=>p.chart)).size,bits(v.compact.mask),v.compact.n,v.compact.days,bits(v.compact_dates.mask),bits(v.one.mask),v.one.days,v.one_dates.n,v.pure.n,review.n])
 if(src!=='full')continue
 for(const [route,s] of [['compact',v.compact],['review',review]]){
   const idsInRoute=new Set()
   for(const {e,chosen} of s.plan)for(const p of chosen){
     assert.equal(e.id,p.event)
     paths.push([block,basket,route,p.event,p.chart])
     if(route==='review')assert(!idsInRoute.has(p.event))
     idsInRoute.add(p.event)
     if(route==='review'&&basket==='five')clocks.push(p.close)
   }
   if(basket==='five')assert.equal(s.mask,(1<<cells.length)-1)
 }
}
clocks.sort((a,b)=>a-b)
assert.equal(clocks.length,20)
for(let i=1;i<clocks.length;i++)assert(clocks[i]-clocks[i-1]>=widths*900)
// The hypothetical receiving side gets exactly 128 x OHLC as fixed-width
// little-endian float64. No envelope, bar timestamps, C1, IDs or filenames.
// This is a local test boundary only; no file or model receives the payload.
function privateShape(bars,end) {
 assert(Number.isInteger(end)&&end>=widths&&end<=bars.t.length)
 const buf=Buffer.alloc(32*widths)
 let offset=0
 for(let i=end-widths;i<end;i++)for(const f of ['o','h','l','c']){
   assert(Number.isFinite(bars[f][i]))
   buf.writeDoubleLE(bars[f][i],offset)
   offset+=8
 }
 return buf
}
function validate(packet,bars,end){
 assert(Buffer.isBuffer(packet)&&packet.length===4096&&packet.byteOffset===0&&packet.buffer.byteLength===4096)
 const keys=Reflect.ownKeys(packet)
 assert(keys.length===4096&&keys.every((k,i)=>String(i)===k))
 for(let row=0;row<128;row++){
   const i=end-128+row
   const seen=[0,8,16,24].map(k=>packet.readDoubleLE(row*32+k))
   assert.deepEqual(seen,[bars.o[i],bars.h[i],bars.l[i],bars.c[i]])
 }
}
let checked=0,rejected=0
const refuse=fn=>{assert.throws(fn);rejected++}
for(const e of all)for(const p of e.parts){
 const b=input.get(e.coin+e.block)
 assert(p.usable)
 assert.deepEqual(ids(e.coin,e.t,p.close),[p.event,p.chart])
 for(let x of [p.event,p.chart])assert(/^[0-9a-f]{32}$/.test(x))
 const packet=privateShape(b,p.end)
 validate(packet,b,p.end)
 // Mutating IDs, labels, volume, timestamps, previous and next history
 // must not change the permitted bytes.
 const fake={...b,event_id:'altered',chart_id:'altered',label:'wrong',atCut:['altered'],t:b.t.map(()=>1),v:b.v.map(()=>2)}
 for(let f of ['o','h','l','c'])fake[f]=b[f].map((x,i)=>(i<p.end-128||i>=p.end)?NaN:x)
 assert.deepEqual(packet,privateShape(fake,p.end))
 for(let trial of [Buffer.alloc(127*32),Buffer.alloc(129*32),{id:p.chart,packet},Object.assign(Buffer.from(packet),{id:p.event})])refuse(()=>validate(trial,b,p.end))
 const changed=Buffer.from(packet);changed[0]^=1
 refuse(()=>validate(changed,b,p.end))
 assert.equal(p.close,b.t[p.end-1]+900)
 rawLookup.set(p.chart,p)
 index.push([e.block,e.coin,p.event,p.chart,iso(p.close-128*900),iso(p.close),128])
 timing.push([p.event,p.chart,...p.atCut])
 checked++
}
assert.equal(index.length-1,rawLookup.size)
const checks=[
 ['check','count'],
 ['slices_128x4',checked],
 ['distinct_event_addresses',new Set(all.map(e=>e.id)).size],
 ['distinct_chart_addresses',rawLookup.size],
 ['prefixes_verified_with_two_artificial_tails',checked],
 ['metadata_and_outside_price_change_invariants',checked],
 ['rejected_payload_mutations',rejected],
 ['disjoint_32h_windows_five_review',clocks.length],
 ['minimum_distance_between_review_endpoints_minutes',Math.min(...clocks.slice(1).map((z,i)=>z-clocks[i]))/60]
]
const sortData=(rows,keyFn)=>[rows[0],...rows.slice(1).sort((a,b)=>compare(keyFn(a),keyFn(b)))]
const data={'review_counts.csv':summary,'review_paths.csv':sortData(paths,r=>r.slice(0,3).join('_')+'_'+r[4]),'review_addresses.csv':sortData(index,r=>r[3]),'review_checks.csv':checks,'review_timing.csv':sortData(timing,r=>r[1])}
fs.mkdirSync(out)
for(let [file,rows] of Object.entries(data))fs.writeFileSync(path.join(out,file),csv(rows),{flag:'wx'})
console.log(csv(checks))
