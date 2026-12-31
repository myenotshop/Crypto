'use strict'
// Reconcile the archived run, speech coverage and current navigation.
// No code from the editor, no audio decoding and no model calls.
const pins={
  "seams.txt": "ce86cca7b1f8df72316ebb8fe4d040cf31cbd84bd12ac79e5134eb63d601f2ed",
  "intact.txt": "f49b3169379c0f5d1baf13d4b223806c6c3be95930677213ffe9041082182f98",
  "early.txt": "5ef40ca7d5397a1ead3906053e1f6a0a7a744a5bed79697de366e8a0a8f1ae3d",
  "join.txt": "1cb46399a63bd221b94e4e43bd487f5e3bc8da5b6953d0b541ecb8e569a7890b",
  "bottleneck.txt": "741adf135bb5a88887e4cd61c08a6fc19748f1d4272ae9adb9e97db184d423b5",
  "morning_verify.tsv": "da7a4865bf5c1f785db076674e755b5e02eb174f72ce70222bd1957b4ba98218",
  "handoff_routes.tsv": "2b4696d2f8be1db81aa737aedc232a75faec301901228dda8155f9cec79c6250",
  "g48_gap.md": "c0fe4c65465afd23693e27b3ca01cced4fdb20938981fc4b2ef0372f45ceeea8",
  "lesson.srt": "1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c",
  "report.json": "d7aec7f4fb69379627d2084f581df01af592ecab76c78c063785e893c1087c3b"
}
const check=(v,k)=>{if(!v)throw Error(k)}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const rows=s=>s.trimEnd().split('\n')
const sum=v=>v.reduce((a,b)=>a+b,0)
const round=s=>+s.toFixed(6)
function review(file,hash,bytes){
 const data=new Map()
 const read=p=>{
   if(!data.has(p))data.set(p,file(p))
   return data.get(p)
 }
 for(const [p,h]of Object.entries(pins))check(hash(read(p))===h,'source '+p)
 let checked=0,total=0
 const seen=new Set()
 for(const line of rows(read('morning_verify.tsv')).slice(1)){
    const [p,n,key]=line.split('\t')
    check(/^[a-z_]+\.(txt|tsv)$/.test(p)&&!seen.has(p),'path')
    const txt=read(p)
    check(hash(txt)===key&&bytes(txt)===+n,'verification '+p)
    checked++;total+=+n;seen.add(p)
 }
 check(checked===19&&total===213408,'results')
 const ms=x=>x.split(/[:,]/).map(Number).reduce((a,b,j)=>a*(j===3?1000:60)+b,0)
 const cues=[null,...read('lesson.srt').trimEnd().split('\n\n').map((block,i)=>{
    const [id,time,...text]=block.split('\n')
    const [l,r]=time.split(' --> ').map(ms)
    check(+id===i+1&&r>l,'SRT')
    return {l,r,words:text.join(' ')}
 })]
 const count=cues.length-1
 check(count===2324&&cues[801].l===2618460&&cues[2088].l===6215590,'endpoints')
 const seams=new Set(),split=new Set()
 let repeated=0,between=0,within=0
 for(const row of rows(read('seams.txt'))){
    if(row.startsWith('tail '))continue
    const [,a,b,length,across,inside,ids]=row.match(/^(\d+) (\d+) seams (\d+) between notes (\d+) within (\d+) missing window tests \d+ split cues (.*)$/)
    check(+a>=810&&+b<=count&&b-a===+length&&+across+ +inside===+length,'seams')
    for(const n of JSON.parse(ids))split.add(n)
    if(+a===1219&&+b===1224){repeated+=+length;continue}
    between+=+across;within+=+inside
    for(let n=+a;n<+b;n++){check(!seams.has(n),'duplicate');seams.add(n)}
 }
 for(let n=810;n<count;n++)check(seams.has(n),'gap')
 check(repeated===5&&between+within===seams.size,'total')
 const intact=rows(read('intact.txt')),done=new Set()
 let extra=0
 for(const line of intact){
    const [a,b,list,source]=line.split(' ')
    check(['prior','extra'].includes(source),'audio')
    extra+=Number(source==='extra')
    for(const n of list.split(',').map(Number)){
       check(split.has(n)&&!done.has(n)&&+a*1000<=cues[n].l&&+b*1000>=cues[n].r,'cut')
       done.add(n)
    }
 }
 check(split.size===done.size&&split.size===111&&extra===102,'intact')
 const early=rows(read('early.txt')).slice(1).map(l=>l.split(' ').map(Number))
 check(early.every(([a,b],i)=>b>a&&(!i||early[i-1][1]<=a)),'early windows')
 const earlySamples=sum(early.map(([a,b])=>b-a))
 check(early.length===51&&earlySamples===48832*160,'early')
 const join=read('join.txt')
 const [,lo,hi]=join.match(/silence only (\d+)\.\.(\d+)/)
 const [,end]=join.match(/union \[\(0, (\d+)\)\]/)
 const [,inside,edges]=join.match(/(\d+) internal seams, (\d+) edges/)
 check(+inside===count-1&&+edges===2&&end-16*cues[count].r===50923,'full')
 const [,l,r]=read('g48_gap.md').match(/assert \(u,v\) == \((\d+),(\d+)\)/)
 check(cues[487].r*16<+l&&+l<+lo&&+lo<+hi&&+hi<+r&&+r<cues[488].l*16,'silence')
 const speech={cues:count,seams:seams.size,between,within,excludedDuplicate:repeated,windows:intact.length,
    split:done.size,extra,prior:intact.length-extra,early:early.length,earlySeconds:earlySamples/16000,
    allInternal:+inside,edges:+edges,secondHearingComplete:false,tailSamples:end-16*cues[count].r,
    gapSeconds:(cues[488].l-cues[487].r)/1000,zeroSeconds:(r-l)/16000,innerSeconds:(hi-lo)/16000}
 const report=JSON.parse(read('report.json')),timing=read('bottleneck.txt')
 const gaps=[...timing.matchAll(/^([\w-]+) (\d+) gaps s ([\d.]+)/gm)]
 const review=report.review_time,wall=report.seconds
 check(report.cues===count&&report.calls===361&&report.semantic_quality==='unverified'&&
    report.cached===true&&report.fresh===false&&report.cache_hits===1238,'status')
 const gapCount=sum(gaps.map(r=>+r[2])),images=sum(gaps.slice(0,2).map(r=>+r[3]))
 const other=review-sum(gaps.map(r=>+r[3]))
 check(gapCount===356&&Math.abs(other-70.213)<0.001&&gaps[1][1]==='zoom','times')
 const speed={wall,review:round(review),percent:round(100*review/wall),calls:report.calls,
   hits:report.cache_hits,gapCount,boardAndZoomGaps:round(images),share:round(100*images/review),
   remainder:round(other),neededWithOtherStagesUnchanged:round(review/(1800-(wall-review))),
   wholeBoardOnly8B:JSON.parse(read('full_bound.txt')).thirty['Claude Code'].boardOnly8,
   provenModelSpeedup:false}
 const route=rows(read('morning_routes.tsv')).slice(1)
 const handoff=rows(read('handoff_routes.tsv')).slice(1).map(l=>l.split('\t'))
 const reps=JSON.parse(read('morning_batch.txt')).result.all
 check(route.length===count&&route.every((l,i)=>+l.split('\t')[0]===i+1&&l.split('\t')[5]!=='-'),'joint visibility')
 const navigation={all:route.length,comparisons:handoff.length,overlap:handoff.filter(r=>r[4]!=='-').length,
   direct:handoff.filter(r=>r[3]!=='-').length,bytesBefore:reps.bytesBefore,bytesAfter:reps.bytesAfter}
 check(navigation.comparisons===217&&navigation.overlap===35&&navigation.direct===23,'navigation')
 return {speech,speed,navigation,outputsChecked:checked,outputBytes:total}
}
module.exports={review}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,report]=process.argv.slice(2)
 const get=f=>fs.readFileSync(f==='lesson.srt'?srt:f==='report.json'?report:path.join(__dirname,f),'utf8')
 const q=review(get,t=>crypto.createHash('sha256').update(t).digest('hex'),t=>Buffer.byteLength(t))
 process.stdout.write(JSON.stringify(q,null,2)+'\n')
}
