'use strict'
// Read-only experiment. Retain tables in their original order, even when ranges coincide.
const tables={
  "../../hq14/accept.tsv": "de0ecfb15b234342982c87f9472607f55841d502cd5ad34cdd008dc3ef457dc3",
  "../../hq14/skills_l1.tsv": "b3b6dc0112b0cfe690519eb6849aa44771ffec941f31a8ac1e6832eef01abb29",
  "skill_context.tsv": "e7b0fd84c5103c1501add220a24ff9847ef81a2b5c1c4c8113330cce07506310",
  "remaining.tsv": "c47d9d013edeab224b6e8af17ac9a7a96f3b29d9ccede5d13c0056dd202da9ba",
  "t30.tsv": "79880402827ace63e080b7f134202f800193bd2f98b0adfabf1326e63bcd4a41",
  "../../hq14/text_first.tsv": "b569a837697ef43edc7dc273236d5f71d68b04eb0917b6b52a63eb287450ad1e",
  "../../hq14/text_peer.tsv": "35c8f40ce3bb0c6de17e2fc25d07195557e763bf89f2acacc94bad3e34edca73",
  "annotations.tsv": "5ac0e5ad8b7614c00b6c3dbb2b1c1260a76c1c7e8a012900d978af2735517d41",
  "exceptions.tsv": "9161c8301d75a7281894d1469c1471564d36b728f8cae8bf609d04f6070f1698"
}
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

function spans(srt,parts){
  const parse=z=>{const [h,m,s,ms]=z.split(/[:,]/).map(Number);return ((h*60+m)*60+s)*1000+ms}
  const cues=srt.trimEnd().split('\n\n').map((s,i)=>{
    const [id,time,...words]=s.split('\n'), [l,r]=time.split(' --> ').map(parse)
    if(+id!==i+1||!(r>l))throw Error('SRT')
    return [i+1,l,r,words.join(' ')]
  })
  if(cues.length!==2324)throw Error('size')
  let start=1
  const windows=parts.map(({Codex:p},j)=>{
    const line=p.lines,end=start+line.length-1
    if(line.some((n,i)=>n!==start+i))throw Error('line')
    const lo=p.shown[0][1]-30000,hi=p.shown.at(-1)[1]+30000
    const ids=cues.filter(([n,l,r])=>n>=start-1&&n<=end+1||l<=hi&&r>=lo).map(x=>x[0])
    if(ids.some((n,i)=>n!==ids[0]+i))throw Error('window')
    start=end+1
    return [ids[0],ids.at(-1)]
  })
  if(start!==2325||windows.reduce((n,[l,r])=>n+r-l+1,0)!==10588)throw Error('coverage')
  return {cues,windows}
}
const check=(ok,why)=>{if(!ok)throw Error(why)}
const equal=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
function getCases(read,digest){
  const data=Object.entries(tables).map(([f,h])=>{
    const t=read(f)
    check(digest(t)===h,'TSV version')
    return t.trimEnd().split('\n').slice(1).map(r=>r.split('\t'))
  })
  const [episodes,skills,supplements,residuals,notes,first,peer,early,late]=data
  const list=[], keys=['A','B']
  function add(source,row,specs,sides=keys) {
    const id=source+row[0]
    const groups=specs.map(s=>s==='-'?[]:s.split(',').map(x=>{
      const [l,r=l]=x.split(/[-–]/).map(Number)
      check(Number.isInteger(l)&&Number.isInteger(r)&&l>0&&l<=r&&r<=2324,'span')
      return [l,r]
    }))
    const ids=new Set()
    for(const [a,b] of groups.flat())for(let n=a;n<=b;n++)ids.add(n)
    const selected=[...ids].sort((a,b)=>a-b)
    const holes=[]
    for(let i=1;i<selected.length;i++)
      if(selected[i]-selected[i-1]>1)holes.push([selected[i-1]+1,selected[i]-1])
    check(selected.length>0,'empty selection')
    for(const side of sides)list.push({source,id,side,row,groups,selected,holes})
  }
  for(let r of episodes)add('episode',r,[r[1]])
  for(let r of residuals)add('residual',r,[r[3]])
  skills.forEach((r,i)=>{
    const t=supplements[i]
    check(r[0]===t[0],'skill')
    add('skill',r.concat(t),[r[5],t[3],t[4]])
    check(list.at(-1).selected.length===Number(t.at(-1)),'skill size')
  })
  notes.forEach((r,i)=>{
    check(r[0]===first[i][0]&&r[0]===peer[i][0],'T30')
    add('text',r.concat(first[i],peer[i]),[r[1],first[i][2],peer[i][2]])
  })
  for(let r of early.concat(late))add('comment',r,[r[6],r[7]],[r[1]])
  check(list.length===450&&new Set(list.map(t=>t.side+t.id)).size===450,'identity')
  return list
}
function domains(srt,parts,read,digest){
  check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
  const {windows}=spans(srt,parts)
  const raw=srt.trimEnd().split('\n\n')
  const records=new Map()
  for(let i=0;i<parts.length;i++){
    const pair=parts[i]
    const names={A:'Codex',B:'Claude Code'}
    for(const side of Object.keys(names)){
      const p=pair[names[side]]
      check(equal(pair.Codex.lines,p.lines)&&equal(pair.Codex.shown,p.shown),'asymmetry')
      const key=side+(i+1)
      records.set(key,[key,windows[i],p])
    }
  }
  const cases=getCases(read,digest)
  return {cases,records,raw,windows}
}
function build(d){
  // One dictionary per read-only snapshot. Empty groups and gaps are explicit.
  const cues=new Map(), bodies=new Map(), index=[]
  const membership=Array.from({length:2325},()=>[])
  d.windows.forEach(([l,r],i)=>{for(let n=l;n<=r;n++)membership[n].push(i+1)})
  for(const task of d.cases){
    const pages=new Set()
    for(const n of task.selected){
      cues.set(n,d.raw[n-1])
      for(const part of membership[n])pages.add(part)
    }
    const ids=[...pages].sort((a,b)=>a-b).map(i=>task.side+i)
    for(const k of ids)bodies.set(k,d.records.get(k))
    index.push([task,ids])
  }
  return {cues:[...cues],bodies:[...bodies],index}
}
// Reference traversal independent of the reverse index. Preserve per-side order.
function direct(task,d){
  const chosen=d.raw.flatMap((line,i)=>task.groups.some(g=>g.some(([l,r])=>l<=i+1&&i+1<=r))?[[i+1,line]]:[])
  const pages=[]
  for(const [key,record] of d.records){
    const [l,r]=record[1]
    if(key[0]===task.side&&task.groups.some(g=>g.some(([a,b])=>b>=l&&a<=r)))pages.push([key,record])
  }
  return [task,chosen,pages]
}
// Receive parsed, inert JSON. An independent input and the verified snapshot are required.
function lock(x){
  if(x&&typeof x==='object'&&!Object.isFrozen(x)){
    for(const child of Object.values(x))lock(child)
    Object.freeze(x)
  }
  return x
}
function accept(pack,d){
  check(equal(Object.keys(pack),['cues','bodies','index']),'header')
  function entries(rows,expected){
    check(rows.length===expected.size,'inventory')
    const z=new Map()
    for(const entry of rows){
      const [k,value]=entry
      check(entry.length===2&&expected.has(k)&&!z.has(k)&&equal(value,expected.get(k)),'dictionary')
      z.set(k,value)
    }
    return z
  }
  const c=entries(pack.cues,new Map(d.raw.map((s,i)=>[i+1,s])))
  const r=entries(pack.bodies,d.records)
  check(pack.index.length===d.cases.length,'count')
  const checks=[]
  for(let j=0;j<d.cases.length;j++){
    const task=d.cases[j],row=pack.index[j]
    check(row.length===2&&equal(row[0],task),'case')
    const [_,lines,pages]=direct(task,d)
    check(equal(lines.map(x=>x[0]),task.selected)&&equal(row[1],pages.map(x=>x[0])),'scope')
    checks.push([row[0],row[0].selected.map(n=>[n,c.get(n)]),row[1].map(k=>[k,r.get(k)])])
  }
  return lock(checks)
}
function run(read,table,srt,digest,bytes){
  const parts=frozen(read,digest)
  const d=domains(srt,parts,table,digest)
  const sent=JSON.stringify(build(d))
  const pack=JSON.parse(sent)
  const out=[],log=(...x)=>out.push(x.join(' '))
  const received=accept(pack,d)
  const groups=new Map()
  let total=2,peak=0
  for(let i=0;i<received.length;i++){
    const [task,text,views]=received[i]
    const baseline=JSON.stringify(direct(d.cases[i],d))
    check(JSON.stringify(received[i])===baseline,'restoration')
    const n=bytes(baseline)
    total+=n+Number(i>0)
    peak=Math.max(peak,n)
    if(!groups.has(task.source))groups.set(task.source,[0,0,0,0,0,0])
    const a=groups.get(task.source)
    a[0]++;a[1]+=text.length;a[2]+=views.length;a[3]+=task.holes.length;a[4]+=n
    a[5]+=views.filter(([k,v])=>!v[2].observations.includes('Связи SRT → кадр (гипотезы): ')).length
  }
  log('set tasks cues views internal_gaps individual_JSON_bytes views_without_links')
  for(const [name,stats] of groups)log(name,...stats)
  log('dictionary cues',pack.cues.length,'bodies',pack.bodies.length,'cases',received.length)
  log('expanded JSON array bytes',total,'largest single case',peak,'indexed JSON bytes',bytes(sent))
  log('indexed components',...Object.entries(pack).map(([k,v])=>k+'='+bytes(JSON.stringify(v))))
  log('index SHA256',digest(sent))
  // Shared records must never let one view modify a second one.
  log('subset cues bodies indexed_JSON_bytes')
  for(const name of groups.keys()){
    const subset=build({...d,cases:d.cases.filter(t=>t.source===name)})
    log(name,subset.cues.length,subset.bodies.length,bytes(JSON.stringify(subset)))
    for(const [key,record] of subset.bodies)check(equal(record,d.records.get(key)),'subset body')
  }
  const trials=[
    ()=>{received[0][0].id='other'},
    ()=>{received[0][1][0][1]='changed'},
    ()=>{received[0][2][0][1][2].rules+='!'},
    ()=>{received[0][2][0][1][2].shown[0][0]++},
    ()=>{received[0][2].pop()}
  ]
  for(const test of trials){
    try{test()}catch(e){if(e instanceof TypeError)continue; throw e}
    throw Error('mutable')
  }
  log('writes refused',trials.length)
  const rejects={}
  function reject(key,mutate){
    const copy={...pack}
    mutate(copy)
    try {accept(copy,d)}catch(e){
      if(e.message!==key)throw e
      rejects[key]=(rejects[key]||0)+1
      return
    }
    throw Error('accepted '+key)
  }
  reject('inventory',x=>{x.cues=x.cues.slice(1)})
  reject('inventory',x=>{x.bodies=x.bodies.slice(1)})
  reject('count',x=>{x.index=x.index.slice(1)})
  function change(x,group,k,edit){
    const a=x[group]=x[group].slice()
    a[k]=JSON.parse(JSON.stringify(a[k]))
    edit(a[k])
  }
  const line=pack.cues.findIndex(x=>x[0]===2089)
  reject('dictionary',x=>change(x,'cues',line,r=>{r[1]=r[1].replace('що не','що це')}))
  for(const key of ['B253','B290','B354','B355']){
    const pos=pack.bodies.findIndex(x=>x[0]===key)
    reject('dictionary',x=>change(x,'bodies',pos,r=>{r[1][2].rules+='!'}))
    reject('dictionary',x=>change(x,'bodies',pos,r=>{r[1][1][0]++}))
  }
  for(const [name,stats] of groups){
    const i=pack.index.findIndex(r=>r[0].source===name)
    reject('case',x=>change(x,'index',i,r=>{r[0].row[1]+='!'}))
    reject('scope',x=>change(x,'index',i,r=>{r[1].pop()}))
    reject('scope',x=>change(x,'index',i,r=>{r[1][0]=(r[0].side==='A'?'B':'A')+r[1][0].slice(1)}))
  }
  const id=(n)=>pack.index.findIndex(r=>r[0].id===n&&r[0].side==='A')
  reject('case',x=>change(x,'index',id('text04'),r=>{r[0].row=pack.index[id('text17')][0].row}))
  reject('case',x=>change(x,'index',id('text04'),r=>{r[0].holes=[]}))
  check(equal(JSON.parse(sent),pack),'control changed original')
  log('rejected',JSON.stringify(rejects))
  log('Only terminal v2 fields. No draft evidence, no model, no latency estimate.')
  return out.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto')
  const [srt,meta,chunks]=process.argv.slice(2)
  const read=f=>fs.readFileSync(f,'utf8')
  process.stdout.write(run(f=>read(f==='meta.json'?meta:path.join(chunks,f)),
    f=>read(path.join(__dirname,f)),read(srt),s=>crypto.createHash('sha256').update(s).digest('hex'),s=>Buffer.byteLength(s)))
}
