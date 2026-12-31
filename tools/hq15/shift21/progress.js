'use strict'
// L1 retrospective only. Compare counts against five stored checkpoints.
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

const pins={
  "L1-50d9250a8ef049709218b1354a91fe1d.json": "d7aec7f4fb69379627d2084f581df01af592ecab76c78c063785e893c1087c3b",
  "L1-9311e18f50a9436b9529d41503f8c688.json": "fd58cbdab5e63c45e86f9cff7814a5f5db8cacf108aa9c803174f8630e94f70a",
  "L1-9aa7129039fd46f392429424e1c54780.json": "bbd1850d78bf7d462502a1e680fe4154bf6ded6ed7a53472a55e5f7ce837567c",
  "L1-e04f0b781e4a4d618d3a1b80b09fd4ef.json": "ccee3b41075c0627062793e8d7536c2c327cd79052c0feeb6efe35c4f76b996c",
  "L1-e097a161fce14ec6b3536696c9c47045.json": "4faaffacb9112baaacddc55634d070e1a010063742d716f7ef57ab420d019121",
  "L1-fd376b74211740f0ba7013690f787733.json": "86dabc33737c183468ae4157600e17d894f92013a7ef1b0d325cea83dad138ff"
}
function audit(parts, reports) {
  const out=[], log=(...v)=>out.push(v.join(' '))
  const check=(c,msg)=>{if(!c)throw Error(msg)}
  const sides=['Codex','Claude Code'], eq=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
  const attempts=reports.slice().sort((x,y)=>x.started_utc.localeCompare(y.started_utc))
  check(attempts.length===6&&attempts[5].calls===0&&attempts[5].status==='already_present'&&!attempts[5].audit,'last')
  attempts.pop()
  const inputs=parts.map((p,i)=>{
    check(eq(p.Codex.shown,p['Claude Code'].shown),'pictures')
    const shown=new Set(p.Codex.shown.map(([id])=>id))
    return sides.map(s=>{
      const marker='Связи SRT → кадр (гипотезы): '
      const text=p[s].observations.split(marker)
      check(text.length===1||text.length===2,'tail')
      const z=text.length===1?[]:text[1].split(', ').map(v=>v.split('→').map(Number))
      check(new Set(z.map(row=>row.join())).size===z.length,'distinct')
      for(const [n,f] of z)check(n>=1&&n<=2324&&shown.has(f),'bounds')
      return z
    })
  })
  function calculate(links,n) {
    const rows=[new Set(),new Set()], frames=[new Map(),new Map()]
    const deg=Array.from({length:2325},()=>[0,0,0])
    const no_links={}
    for(let j=0;j<2;j++){
      const empty=no_links[sides[j]]=[]
      for(let i=0;i<n[j];i++){
        if(links[i][j].length===0)empty.push(i+1)
        for(const [c,f] of links[i][j]){
          const key=c+'→'+f
          check(!rows[j].has(key),'duplicate')
          rows[j].add(key)
          deg[c][j]++
          if(j===1&&rows[0].has(key))deg[c][2]++
          frames[j].set(f,(frames[j].get(f)||0)+1)
        }
      }
    }
    const common=deg.reduce((s,z)=>s+z[2],0)
    const different=rows[0].size+rows[1].size-2*common
    const unlinked=deg.slice(1).filter(([a,b])=>a+b===0).length
    return {audit:{common,different,unlinked,no_links},deg,rows,frames:frames.map(m=>[...m].sort((a,b)=>a[0]-b[0]))}
  }
  const counts=attempts.map(d=>sides.map(s=>d[s][0]))
  const calc=counts.map(z=>calculate(inputs,z))
  log('attempt A B linksA linksB common different unlinked no_linksA no_linksB')
  for(let i=0;i<calc.length;i++){
    const {audit:q,rows}=calc[i],r=attempts[i].audit
    for(const k of ['common','different','unlinked'])check(q[k]===r[k],k)
    for(const s of sides)check(eq(q.no_links[s],r.no_links[s]),s)
    log(i+1,...counts[i],...rows.map(x=>x.size),q.common,q.different,q.unlinked,...sides.map(s=>q.no_links[s].length))
  }
  log('increment steps Aadded Badded newCommon newOneSide netDifferent newCues newDual newDualWithCommon')
  for(let i=1;i<calc.length;i++){
    const old=calc[i-1],cur=calc[i],a=old.audit,b=cur.audit
    const added=cur.rows.map((r,j)=>r.size-old.rows[j].size)
    const before=new Set([...old.rows[0],...old.rows[1]])
    const after=new Set([...cur.rows[0],...cur.rows[1]])
    const dual=d=>d.slice(1).filter(([x,y])=>x&&y).length
    const agree=d=>d.slice(1).filter(r=>r[2]>0).length
    const freshCommon=[...after].filter(k=>!before.has(k)&&cur.rows.every(r=>r.has(k))).length
    const freshSingle=after.size-before.size-freshCommon
    log(i+'-'+(i+1),...added,b.common-a.common,freshSingle,b.different-a.different,
      a.unlinked-b.unlinked,dual(cur.deg)-dual(old.deg),agree(cur.deg)-agree(old.deg))
    log('common entirely new',freshCommon,'previously single',b.common-a.common-freshCommon)
    check(b.different-a.different===freshSingle-(b.common-a.common-freshCommon),'delta')
  }
  const [prev,last]=calc.slice(3)
  const sideB=1
  const zeros=Array.from({length:4},()=>[])
  let pairsDiscarded=0, commonDiscarded=0
  const active=new Set([...prev.rows[0],...prev.rows[1]].map(k=>Number(k.split('→')[0])))
  for(let id=counts[3][1]+1;id<=counts[4][1];id++){
    const links=inputs[id-1][sideB]
    if(!links.length)zeros[0].push(id)
    if(!links.some(z=>!prev.rows[0].has(z.join('→'))))zeros[1].push(id)
    if(!links.some(([c])=>!active.has(c))){
      zeros[2].push(id)
      pairsDiscarded+=links.length
      commonDiscarded+=links.filter(z=>prev.rows[0].has(z.join('→'))).length
    }
    for(const [c] of links)active.add(c)
    if(links.every(([c])=>prev.deg[c][0]>0))zeros[3].push(id)
  }
  check(active.size===2324-last.audit.unlinked,'all cues')
  log('suffix no pairs',zeros[0].length,...zeros[0])
  log('suffix no B-only pairs',zeros[1].length,...zeros[1])
  log('suffix no first cue',zeros[2].length,'discarded pairs',pairsDiscarded,'including common',commonDiscarded)
  log('suffix all cues already linked by A',zeros[3].length)
  const alt=inputs.map(row=>row.map(z=>z.map(r=>r.slice())))
  const part=alt[252][1]
  let a=part.find(([c,f])=>c===1507&&f===274026), b=part.find(([c,f])=>c===1508&&f===274376)
  check(a&&b,'control candidate')
  a[1]=274376
  b[1]=274026
  part.sort(([x,f],[y,g])=>x-y||f-g)
  for(let i=0;i<counts.length;i++){
    const x=calculate(alt,counts[i]), y=calc[i]
    check(eq(x.audit,y.audit)&&eq(x.deg,y.deg)&&eq(x.frames,y.frames),'aggregate')
    const diff=[...x.rows[1]].filter(k=>!y.rows[1].has(k))
    check(diff.length===(i===4?2:0),'control delta')
    if(diff.length)log('changed relations despite identical counters',...diff)
  }
  let controls=0
  for(let j=0;j<counts.length;j++)for(let k=0;k<2;k++){
    const copy=inputs.slice()
    const i=copy.findIndex((row,i)=>i<counts[j][k]&&row[k].length)
    copy[i]=copy[i].slice()
    copy[i][k]=copy[i][k].slice(1)
    check(!eq(calculate(copy,counts[j]).audit,calc[j].audit),'lost pair')
    controls++
  }
  log('individual deletions detected',controls,'of',attempts.length*2)
  log('Compatibility only. No reconstruction of model inputs or speed gain.')
  return out.join('\n')+'\n'
}
function run(read,report,digest){
  const parts=frozen(read,digest)
  const reports=Object.entries(pins).map(([f,h])=>{
    const s=report(f)
    if(digest(s)!==h)throw Error('report')
    return JSON.parse(s)
  })
  return audit(parts,reports)
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto')
  const read=f=>fs.readFileSync(f,'utf8')
  const [meta,chunks,reports]=process.argv.slice(2)
  process.stdout.write(run(f=>read(f==='meta.json'?meta:path.join(chunks,f)),
    f=>read(path.join(reports,f)),s=>crypto.createHash('sha256').update(s).digest('hex')))
}
