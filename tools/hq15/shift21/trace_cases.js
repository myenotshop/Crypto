'use strict'
// Construct entire compatible flag arrays for a subset of the projected paths.
// No image input, no calls. Only archived IDs and hypothetical split indicators.
function realize(d, g, query, n, width, last, longer, lib) {
  const {compatible,check,candidateWeights}=lib
  const {part,options}=query.get(n)
  check(options.includes(width),'first')
  const {starts,ties,shots,rows}=d
  const flags=new Array(shots.length).fill(0)
  const edited=new Set(),occupied=new Set()
  const initial=starts[part-1]
  const step=[initial,initial+width]
  const target=g.trace(step[1]).get(last)
  const count=target[Number(longer)]
  for(let k=count;k>0;k--){
    const next=g.edges.get(step.at(-1)).find(j=>g.trace(j).get(last)?.[Number(longer)]===k-1)
    check(next!==undefined,'backtrack')
    step.push(next)
  }
  check(step.at(-1)===(starts[last]??shots.length),'join')
  for(const s of starts.slice(1))flags[s]=1
  function set(b,end,flip){
    if(g.cap[b]){
      check(g.cap[b]===end,'fixed')
      return
    }
    const i=g.overlap.get(b),a=i===undefined?b:starts[i]
    const data=candidateWeights(d,a,b)
    for(const [e,{weights,l}] of data.entries()){
      const active=ties.find(([p])=>p>=l&&p<=l+weights.length)
      const moving=e?active[1]:-1
      const slot=r=>rows[r].slot-Number(r===moving)
      const after=weights.slice()
      if(flip){
        const z=slot(n+1)-l
        if(z<0||z>=12||slot(n)===slot(n+1)||weights[z]>=4)continue
        after[z]=2-weights[z]
      }
      for(const u of [0,1])for(const v of [0,1]){
        const domains=new Array(weights.length).fill(3)
        if(i!==undefined&&!compatible(weights,a,l,starts[i+1],u,domains))continue
        if(!compatible(after,b,l,end,v,domains))continue
        if(e)edited.add(moving)
        domains.forEach((x,k)=>{
          check(!occupied.has(l+k),'overlap')
          occupied.add(l+k)
          flags[l+k]=Number(x===2)
        })
        return
      }
    }
    throw Error('no witness '+n+' '+b)
  }
  for(let i=0;i<step.length-1;i++)set(step[i],step[i+1],i===0)
  // Rebuild old and new boundaries from scratch with the same flag array.
  const placement=rows.slice(1).map(r=>r.slot-Number(edited.has(r.n)))
  const slots=new Map()
  for(let j=0;j<placement.length;j++){
    const position=placement[j]
    if(!slots.has(position))slots.set(position,[])
    slots.get(position).push(j+1)
  }
  function plan(change){
    const bounds=[],members=[]
    for(let a=0;a<shots.length;){
      let j=a,best=-1,score=0
      while(j<shots.length&&j-a<48&&shots[j]-shots[a]<180000){
        if(j-a>=36){
          let rank=flags[j]
          const k=slots.get(j)?.[0]
          if(k>1){
            const prev=rows[k-1]
            const was=/[.!?]$/.test(prev.word.trimEnd())
            const is=(k-1===n&&change)?!was:was
            rank+=rows[k].l-prev.r>=900?4:is?2:0
          }
          if(rank&&rank>=score){score=rank;best=j}
        }
        j++
      }
      if(score&&j<shots.length&&j===a+48)j=best
      const group=[]
      for(let k=a;k<j;k++)for(const id of slots.get(k)||[])group.push(id)
      members.push(group)
      bounds.push(a);a=j
    }
    check(members.flat().every((v,k)=>v===k+1)&&members.flat().length===2324,'coverage')
    return {bounds,members}
  }
  const old=plan(false),now=plan(true)
  check(old.bounds.join()===starts.join(),'old plan')
  check(old.members.every((ids,i)=>ids.every(id=>rows[id].part===i)),'membership')
  const expected=starts.slice(0,part-1).concat(step.slice(0,-1),starts.slice(last))
  check(now.bounds.join()===expected.join(),'new plan')
  return {flags,edited:[...edited],step,old,now}
}
function verify(srt,read,table,digest,lib){
  const {check,frozen,context,material}=lib
  check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
  check(digest(table)==='61affee27a2690a69d51f438d0002d3dc855c47245c9dc24f70ad3c76f946837','table')
  const parts=frozen(read,digest)
  const d=context(srt,parts)
  const {results,g,query}=material(d,table)
  const log=[],print=(...args)=>log.push(args.join(' '))
  const examples=new Set([523,754,801,1233,1647,1708,1777,1823,1934,2105])
  const trace=[]
  let total=0,sharp=0
  const hist={}
  for(const {n,part,worst} of results){
    const [w,last,lo,hi]=worst
    const sample=realize(d,g,query,n,w,last,true,lib)
    const delta=sample.now.bounds.length-sample.old.bounds.length
    check(delta===hi-(last-part+1),'delta')
    hist[delta]=(hist[delta]||0)+1
    total++
    const fixed=sample.edited.length===0
    if(fixed)sharp++
    const sig=digest(JSON.stringify([n,sample.flags.join(''),sample.edited,sample.now.bounds]))
    trace.push(sig)
    if(examples.has(n))print(n,'first part',part,'width',w,'last old',last,'old',last-part+1,'new',hi,'shift',delta,'ties',sample.edited.join(',')||'-')
    if(n===523||n===1233)print('widths',sample.step.slice(1).map((v,k)=>v-sample.step[k]).join(' '))
  }
  print('verified',total,'using stored ms without tie moves',sharp,'length differences',JSON.stringify(hist))
  print('ordered traces',digest(JSON.stringify(trace)))
  print('Compatible indicator assignments only. Neither historical pixels nor actual time savings.')
  return log.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [srt,meta,chunks]=process.argv.slice(2)
  const read=f=>fs.readFileSync(f,'utf8')
  const out=verify(read(srt),f=>read(f==='meta.json'?meta:path.join(chunks,f)),
    read(path.join(__dirname,'second_split.tsv')),s=>crypto.createHash('sha256').update(s).digest('hex'),require('./first_return.js'))
  process.stdout.write(out)
}

if(typeof module==='object')module.exports={realize}
