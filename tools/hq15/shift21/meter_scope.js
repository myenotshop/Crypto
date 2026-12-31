'use strict'
// Combinatorics of observations on a SERIAL hypothetical tail. No client is started.
function audit(report,meter,engine,reader,read,digest,lib){
  const {check,frozen}=lib
  const p=frozen(read,digest)
  const pins=['d7aec7f4fb69379627d2084f581df01af592ecab76c78c063785e893c1087c3b',
    '138fd5ee9ebc0d7e12e51386976933f87ac9e8f7209a56ddfed5380e5b4134cf',
    'fda6ac0dbcd87e006f59816069f40412c900163b3f65f7531b0b8b7953e7f7a1',
    'bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7']
  for(const [i,x] of [report,meter,engine,reader].entries())check(digest(x)===pins[i],'source'+i)
  const counts=JSON.parse(report)
  for(const s of ["stage = 'text'","'sheet' if all(x.name.startswith('sheet')","images=len(images)","result=original(","'return' if returned else 'error'"])check(meter.includes(s),'meter')
  for(const s of ['(len(shots)+3)//4','range(2)','verified(request(','except RangeError as exc:','f\'sheet{i:03d}.png\''])check(reader.includes(s),'reader')
  check(engine.includes('def pic(i):return f"f{i:08d}.png"'),'individual')
  const items=[]
  function add(label,stage,images,level){
    items.push({label,stage,images,level})
  }
  for(let i=220;i<378;i++){
    const v=p[i]['Claude Code']
    add('part-'+i,'sheet',Math.ceil(v.shown.length/4),'board')
    if(v.zoom.length)add('zoom-'+i,'individual',v.zoom.length,'zoom')
  }
  for(const [d,n] of [38,5,1].entries())for(let j=0;j<n;j++)add('roll-'+d+'-'+j,'text',0,'roll-'+d)
  check(items.length===357&&counts.calls===items.length+4&&counts.claude_new_calls['claude-opus-5-5']===361,'tail')
  const log=[],print=(...xs)=>log.push(xs.join(' '))
  const choose=(n,k)=>k===0?1:k>n?0:k===1?n:k===2?n*(n-1)/2:n*(n-1)*(n-2)/6
  // An extra decoded, rejected reply repeats the identical observable symbol.
  // The lengths of maximal constant runs recover the number of extras per run.
  function histogram(f,name){
    const runs=[]
    for(const item of items){
      const id=f(item)
      if(!runs.length||runs.at(-1).id!==id)runs.push({id,labels:[]})
      runs.at(-1).labels.push(item.label)
    }
    const repeated=runs.filter(r=>r.labels.length>1)
    print(name,'repeated runs',...repeated.map(r=>r.labels[0]+'..'+r.labels.at(-1)+'/'+r.labels.length))
    let dp=[new Map([[1,1]]),new Map(),new Map(),new Map()]
    for(const run of runs){
      const next=dp.map(()=>new Map()),n=run.labels.length
      for(let i=0;i<4;i++)for(const [factor,classes] of dp[i]){
        for(let k=0;i+k<=3&&k<=n;k++){
          const group=next[i+k],z=factor*choose(n,k)
          group.set(z,(group.get(z)||0)+classes)
        }
      }
      dp=next
    }
    const bins=[...dp[3]].sort((a,b)=>a[0]-b[0])
    const total=bins.reduce((a,[n,c])=>a+n*c,0)
    check(total===choose(357,3),'partition')
    print(name,'distinct sequences',bins.reduce((a,[n,c])=>a+c,0),'uniquely placed',dp[3].get(1),'ambiguous placements',total-dp[3].get(1))
    print('class size:number of classes',...bins.map(([n,c])=>n+':'+c))
    return dp[3]
  }
  const all=histogram(r=>r.stage+':'+r.images,'begin rows')
  const stage=histogram(r=>r.stage,'stage only')
  const level=histogram(r=>r.level+':'+r.images,'with roll depth')
  const labels=histogram(r=>r.label,'with address')
  check(all.get(13244)===1&&labels.get(1)===7519610&&stage.get(1)<=all.get(1)&&level.get(1)>all.get(1),'separation')
  // Cross-check the first histogram without DP. 311 singleton positions,
  // two consecutive 12-sheet boards and 44 consecutive text requests.
  const reference=new Map()
  for(let a=0;a<=2;a++)for(let b=0;a+b<=3;b++){
    const k=choose(2,a)*choose(44,b)
    reference.set(k,(reference.get(k)||0)+choose(311,3-a-b))
  }
  check(reference.size===all.size&&[...reference].every(([n,c])=>all.get(n)===c),'closed form')
  function simulate(labels){
    check(labels.length===3&&new Set(labels).size===3&&labels.every(l=>items.some(x=>x.label===l)),'selection')
    const events=[],receipts=[]
    let id=0
    function attempt(item,n){
      const {label,stage,images}=item
      const t=id++*10
      events.push({id,side:'B',event:'begin',ns:t,concurrency:1,stage,images},
                  {id,side:'B',event:'return',ns:t+2})
      receipts.push([id,label,n])
    }
    attempt({label:'probe',stage:'individual',images:1},0)
    for(const r of items){
      attempt(r,0)
      if(labels.includes(r.label))attempt(r,1)
    }
    check(events.length===722,'trace')
    return {events,receipts}
  }
  const early=simulate(['part-373','roll-0-0','roll-0-1'])
  const late=simulate(['part-374','roll-1-4','roll-2-0'])
  const split=simulate(['part-372','roll-1-4','roll-2-0'])
  const eq=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
  check(eq(early.events,late.events)&&!eq(early.receipts,late.receipts),'witness')
  check(!eq(split.events,late.events),'image distinction')
  print('Equal synthetic logs for distinct placements, rows',early.events.length,'different address/attempt rows',
    early.receipts.filter((r,i)=>!eq(r,late.receipts[i])).length)
  print('Changing one board to part-372 separates the traces. Probe is first. Zero-based labels.')
  print('No assertion of actual slot count, retry positions, timings or probability.')
  return log.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [report,meter,work,meta,chunks]=process.argv.slice(2)
  const read=f=>fs.readFileSync(f,'utf8')
  process.stdout.write(audit(read(report),read(meter),read(path.join(work,'engine.py')),read(path.join(work,'readers.py')),
    f=>read(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'),require('./first_return.js')))
}
