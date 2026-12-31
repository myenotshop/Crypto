'use strict'
// Reconstruct confirmed stage labels. No images, prompts, cache writes or clients.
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


const sources={
  "L1-50d9250a8ef049709218b1354a91fe1d.json": "d7aec7f4fb69379627d2084f581df01af592ecab76c78c063785e893c1087c3b",
  "L1-9311e18f50a9436b9529d41503f8c688.json": "fd58cbdab5e63c45e86f9cff7814a5f5db8cacf108aa9c803174f8630e94f70a",
  "L1-9aa7129039fd46f392429424e1c54780.json": "bbd1850d78bf7d462502a1e680fe4154bf6ded6ed7a53472a55e5f7ce837567c",
  "L1-e04f0b781e4a4d618d3a1b80b09fd4ef.json": "ccee3b41075c0627062793e8d7536c2c327cd79052c0feeb6efe35c4f76b996c",
  "L1-e097a161fce14ec6b3536696c9c47045.json": "4faaffacb9112baaacddc55634d070e1a010063742d716f7ef57ab420d019121",
  "L1-fd376b74211740f0ba7013690f787733.json": "86dabc33737c183468ae4157600e17d894f92013a7ef1b0d325cea83dad138ff",
  "cache_result.json": "d42251a35999ae176976bcd123bfe9b6ffe562e8563b96f7df993997211f4dea",
  "opus.diff": "5f36e0d02bd28014d542b6e37594381051bc25b3900803f3737fc2fcf408b856",
  "readers.py": "bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7",
  "archive_audit.py": "222cff4eae3dbf48ad33edb44522696c21774d41d74b7fda1f5c150394ccb3a8",
  "paired_stock.json": "53c5679684ffdc6be78a7a973c6339e616223a8ad93a03cc0d60141d98c55a38",
  "review.json": "06ce765340e55dd706426e9460841a9c1d727a962d38e312505df448ab066b81"
}
const ensure=(ok,msg)=>{if(!ok)throw Error(msg)}
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const range=(a,b)=>Array.from({length:b-a+1},(_,i)=>a+i)
function analyze(read,source,digest){
 const docs={}
 for(const [name,key]of Object.entries(sources)){
   docs[name]=source(name)
   ensure(digest(docs[name])===key,name)
 }
 const reader=docs['readers.py'],audit=docs['archive_audit.py']
 const readJson=n=>JSON.parse(docs[n])
 const sequence=(s,keys)=>keys.reduce((i,t)=>{
   const j=s.indexOf(t,i);ensure(j>=i,t);return j+t.length
 },0)
 sequence(reader,['class SheetPool:','capacity=96*1024*1024',"key=(folder,tuple(x['i'] for x in shots))",
    'self.saved.pop(key,None)','first=key not in self.pending','if not first:self.reused+=1',
    'while self.saved and self.size+size>self.capacity','self.saved.popitem(last=False)','self.saved[key]=raw'])
 sequence(reader,['if path.is_file()','return checked','cost.miss(stage)','exe=limit.client(side)',
    "if stage=='board':",'limit.sheets.materialize(folder,images,tmp)','elif images:','shutil.copyfile(',
    'for attempt in range(2):','limit.take(side,retry=bool(attempt)'])
 sequence(reader,['def review(folder,meta,limit):','limit.sheets=SheetPool(limit.drawing)','limit.forecast=forecast(',
    'ThreadPoolExecutor(max_workers=2','sheets=limit.sheets','limit.sheets=SheetPool(limit.drawing)'])
 sequence(audit,['events=sorted','order=[k for t,k in events]',"('part','zoom')",'(38,5,1)','require(order==expected',
    'start+t0-1<=t<=start+rec[who][2]+1','count=len(subset)','last=subset[-1][1]'])
 const reports=Object.keys(docs).filter(n=>n.startsWith('L1-')).map(readJson).sort((a,b)=>a.started_utc.localeCompare(b.started_utc))
 ensure(reports.length===6&&reports.pop().calls===0,'reports')
 ensure(eq(reports.map(x=>x.started_utc),readJson('review.json').active_attempts.map(x=>x.utc)),'order')
 const cache=readJson('cache_result.json'),names=['Codex','Claude Code']
 const meta=JSON.parse(read('meta.json')),parts=frozen(read,digest)
 ensure(meta.mode==='study'&&meta.pictures===16673&&parts.every(p=>eq(p.Codex.shown,p[names[1]].shown)),'view')
 const labels=names.map(name=>{
   const x=parts.flatMap((row,i)=>['part-'+i,...(row[name].zoom.length?['zoom-'+i]:[])])
   for(const [d,count]of [38,5,1].entries())for(let j=0;j<count;j++)x.push('roll-'+d+'-'+j)
   return x
 })
 const timeline=labels.map((list,side)=>{
   const set=cache.readers[names[side]],mapping=new Map()
   ensure(set.serial_compatible&&list.length===set.saved,'alignment')
   let offset=0,previous=0
   for(const [i,run]of set.runs.entries()){
     const r=reports[i],a=Date.parse(r.started_utc)/1000
     const l=a+r.stages.find(t=>t[0]==='Разбор урока')[1]-1,h=a+r[names[side]][2]+1
     ensure(previous<l&&l<h,'windows')
     previous=h
     const rows=list.slice(offset,offset+run.count)
     ensure((rows.at(-1)??null)===run.last&&rows.length===run.count,'last')
     for(const label of rows)mapping.set(label,i+1)
     offset+=run.count
     const done=parts.filter((p,j)=>mapping.has((p[names[side]].zoom.length?'zoom-':'part-')+j)).length
     ensure(done===r[names[side]][0],'base')
   }
   ensure(mapping.size===list.length,'assignment')
   return mapping
 })
 const totals=reports.map((r,i)=>({run:i+1,A:0,B:0,common:0,frames:0,commonFrames:0,
    sheets:0,commonSheets:0,zooms:0,zoomImages:0,commonZoomImages:0,commonZoomSets:0}))
 const line=['part\tframes\tsheets\tA_board\tB_board\tA_zoom\tB_zoom\tA_images\tB_images\tzoom_intersection']
 const all=new Set(),common=[],sameZoom=[]
 let intersection=0,samePart=0,phase=0,separate=0
 for(const [i,v]of parts.entries()){
   const frames=v.Codex.shown.map(x=>x[0]),sheets=Math.ceil(frames.length/4)
   for(const frame of frames){ensure(!all.has(frame),'not disjoint');all.add(frame)}
   const b=timeline.map(t=>t.get('part-'+i)),z=timeline.map(t=>t.get('zoom-'+i)||0)
   const zoom=names.map(n=>frames.filter(f=>v[n].zoom.includes(f)))
   ensure(names.every((n,k)=>eq(zoom[k],v[n].zoom)),'order of shots')
   for(let j=0;j<2;j++){
     const x=totals[b[j]-1]
     x['AB'[j]]++;x.frames+=frames.length;x.sheets+=sheets
     ensure(zoom[j].every(f=>frames.includes(f))&&!!z[j]===!!zoom[j].length,'zoom')
     if(z[j]){
       ensure(z[j]>=b[j],'dependent')
       totals[z[j]-1].zooms++;totals[z[j]-1].zoomImages+=zoom[j].length
       if(z[j]!==b[j])separate++
     }
   }
   if(b[0]===b[1]){
     common.push(i+1)
     const x=totals[b[0]-1];x.common++;x.commonFrames+=frames.length;x.commonSheets+=sheets
   }
   const overlap=zoom[0].filter(n=>zoom[1].includes(n))
   intersection+=overlap.length
   if(overlap.length)samePart++
   const both=zoom[0].length&&eq(...zoom)
   if(both)sameZoom.push(i+1)
   if(z[0]&&z[0]===z[1]){
     totals[z[0]-1].commonZoomImages+=overlap.length;phase+=overlap.length
     if(both)totals[z[0]-1].commonZoomSets++
   }
   line.push([i+1,frames.length,sheets,...b,...z,...zoom.map(t=>t.length),overlap.join(',')||'-'].join('\t'))
 }
 ensure(all.size===meta.pictures&&eq(common,range(1,27)),'same review')
 ensure(timeline[1].get('part-26')===1&&timeline[1].get('zoom-26')===2&&
    timeline[1].get('part-171')===3&&timeline[1].get('zoom-171')===4&&separate===2,'boundary')
 ensure([280,281,282].every(j=>timeline[0].get('part-'+j)===1&&timeline[1].get('part-'+j)===5),'sample overlap')
 const stock=readJson('paired_stock.json'),sample=parts.slice(280,283).map(p=>p.Codex.shown.length)
 ensure(sample.reduce((a,b)=>a+b)===stock.frames&&sample.reduce((a,b)=>a+Math.ceil(b/4),0)===stock.sheets,'stock')
 const sum=k=>totals.reduce((z,t)=>z+t[k],0)
 const total=Object.fromEntries(Object.keys(totals[0]).slice(1).map(k=>[k,sum(k)]))
 ensure(!docs['opus.diff'].includes('materialize(')&&!docs['opus.diff'].includes('SheetPool'),'patch')
 const tests=[]
 // Independent count by exact (run, ordered shot IDs), ignoring which side got there first.
 const sets=new Set(),setNoScope=new Set()
 let count=0
 for(const [j,side]of names.entries())for(const [i,p]of parts.entries()){
   const key=p[side].shown.map(x=>x[0]).join(',')
   sets.add(timeline[j].get('part-'+i)+'/'+key);setNoScope.add(key);count++
 }
 ensure(count-sets.size===total.common&&setNoScope.size===378,'independent')
 // Test fixtures in bytes only. A matching key can be too old even inside one run.
 const cap=96*1024*1024
 for(const n of [4,5]){
   const stored=new Map()
   let used=0
   for(let i=0;i<n;i++){
     const bytes=22500000
     while(used+bytes>cap&&stored.size){
       const key=stored.keys().next().value
       used-=stored.get(key);stored.delete(key)
     }
     stored.set(i,bytes);used+=bytes
   }
   ensure(stored.has(0)===(n===4),'eviction')
   tests.push([n,stored.has(0)])
 }
 const table=line.join('\n')+'\n'
 return [JSON.stringify({totals,total,distinctWithinRun:sets.size,distinctIgnoringRun:setNoScope.size,separate,
    sharedZoomFramesAll:intersection,partsWithIntersection:samePart,withinRun:phase,sameZoomOrder:sameZoom,
    isolatedSizeExample:tests,table:digest(table)},null,2)+'\n',table]
}
module.exports={analyze}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [reports,reader,meta,chunks,mode]=process.argv.slice(2)
 const file=f=>fs.readFileSync(f,'utf8')
 const x=analyze(n=>file(n==='meta.json'?meta:path.join(chunks,n)),n=>file(n==='readers.py'?reader:
   path.join(n.startsWith('L1-')?reports:path.join(__dirname,'../../hq14'),n)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(x[mode==='table'?1:0])
}
