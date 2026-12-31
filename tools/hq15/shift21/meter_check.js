'use strict'
// Offline. No client, images, prompts or raw replies.
// For the conditional L1 tail with an independent call count only.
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


const check=(ok,why)=>{if(!ok)throw Error(why)}
function scenario(report,meter,reader,read,digest){
 const pins=['d7aec7f4fb69379627d2084f581df01af592ecab76c78c063785e893c1087c3b',
  '138fd5ee9ebc0d7e12e51386976933f87ac9e8f7209a56ddfed5380e5b4134cf',
  'bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7']
 for(const [i,v] of [report,meter,reader].entries())check(digest(v)===pins[i],'source '+i)
 const max=JSON.parse(report).claude_new_calls['claude-opus-5-5']
 check(max===361&&max===JSON.parse(report).calls,'count')
 for(const s of ['serial += 1',"concurrency=active[side]","images=len(images)","'return' if returned else 'error'"])check(meter.includes(s),'schema')
 for(const s of ['img=folder/"test.jpg"','request(side,exe,prompt,[img],folder)','with self.guards[side]','probe(side,exe)','range(2)','if width==1:return [func(item) for item in items]'])check(reader.includes(s),'path')
 const plan=[],stock={}
 function add(stage,images,id){
   const key=stage+'_'+images
   stock[key]=(stock[key]||0)+1
   plan.push({key,id})
 }
 for(const [j,p] of frozen(read,digest).entries()){
   if(j<220)continue
   const b=p['Claude Code']
   add('sheet',Math.ceil(b.shown.length/4),'part-'+j)
   if(b.zoom.length)add('individual',b.zoom.length,'zoom-'+j)
 }
 for(const [level,size] of [38,5,1].entries())for(let j=0;j<size;j++)add('text',0,'roll-'+level+'-'+j)
 check(plan.length===357&&stock.text_0===44,'plan')
 return {plan,stock,max}
}
const natural=n=>Number.isSafeInteger(n)&&n>=0&&!Object.is(n,-0)
function decode(raw){
 const lines=raw.replaceAll('\r\n','\n').split('\n')
 check(lines.pop()==='','truncated line')
 return lines.map(line=>{
   let row
   try{row=JSON.parse(line)}catch{throw Error('bad json')}
   check(JSON.stringify(row)===line,'noncanonical')
   return row
 })
}
function timeline(rows,expected){
 check(natural(expected)&&expected>0&&rows.length===expected*2,'size')
 let starts=0,last=0,union=0,work=0,integral=0,peak=0,busyPeak=0
 const intervals=[],live=new Map(),occupancy={},bySide={A:0,B:0}
 for(const r of rows){
   check(r&&typeof r==='object','row')
   const {id,event,side,ns,stage,images,concurrency}=r
   check(natural(ns)&&ns>=last&&natural(id)&&id>0,'clock or id')
   check(side==='A'||side==='B','side')
   const dt=ns-last
   if(live.size){
     union+=dt
     integral+=dt*live.size
     if(dt)busyPeak=Math.max(busyPeak,live.size)
     occupancy[live.size]=(occupancy[live.size]||0)+dt
   }
   last=ns
   const begin=event==='begin'
   const fields=begin?'id side event ns concurrency stage images':'id side event ns'
   check(Object.keys(r).join(' ')===fields,'schema')
   if(begin){
     check(id===++starts&&natural(concurrency)&&concurrency===++bySide[side],'sequence or concurrency')
     check(natural(images)&&(stage==='text'?images===0:(stage==='sheet'||stage==='individual')&&images>0),'images')
     const v={id,side,start:ns,key:stage+'_'+images}
     intervals.push(v)
     live.set(id,v)
     peak=Math.max(peak,live.size)
   }else{
     const v=live.get(id)
     check(v&&v.side===side&&(event==='error'||event==='return'),'end')
     live.delete(id)
     bySide[side]--
     v.end=ns
     v.spent=ns-v.start
     v.event=event
     work+=v.spent
   }
 }
 check(!live.size&&starts===expected&&natural(work)&&integral===work,'accounting')
 return {intervals,summary:{first_ns:intervals[0].start,last_ns:last,union_ns:union,summed_ns:work,
   interior_idle_ns:last-intervals[0].start-union,peak,positive_peak:busyPeak,occupancy_ns:occupancy}}
}
function compare(rows,model){
 const {max,stock}=model
 const {intervals,summary}=timeline(rows,max)
 const [probe,...rest]=intervals
 check(intervals.every(x=>x.side==='B')&&probe.key==='individual_1'&&probe.event==='return'&&
    rows[1].event==='return'&&rows[1].id===1,'probe')
 const distribution={},totals={},plus={}
 const firstRoll=rows.findIndex(r=>r.stage==='text')
 check(firstRoll>0&&rows.slice(firstRoll).every(r=>intervals[r.id-1].key==='text_0'),'barrier')
 let merge=false,lastImage=0
 for(const x of rest){
   const k=x.key
   check(Object.hasOwn(stock,k),'unknown class')
   if(k==='text_0'){
     check(x.start>=lastImage,'roll overlap')
     merge=true
   }else{
     check(!merge,'late image')
     lastImage=Math.max(lastImage,x.end)
   }
   const group=k.split('_')[0]
   totals[group]=(totals[group]||0)+x.spent
   const a=distribution[k]??={calls:0,returned:0}
   a.calls++
   if(x.event==='return')a.returned++
 }
 for(const [k,n] of Object.entries(stock)){
   const z=distribution[k]
   check(z&&z.returned>=n&&z.calls<=2*n,'coverage')
   if(z.calls>n)plus[k]=z.calls-n
 }
 return {summary,probe_ns:probe.spent,non_probe_summed_ns:totals,surplus_by_class:plus}
}
module.exports={scenario,decode,timeline,compare}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [report,reader,meta,chunks,log]=process.argv.slice(2)
 const read=f=>fs.readFileSync(f,'utf8')
 const model=scenario(read(report),read(path.join(__dirname,'../../../l1_speed/meter.py')),read(reader),
   f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 const input=decode(read(log))
 const result=compare(input,model)
 process.stdout.write(JSON.stringify(result,null,2)+'\n')
}
