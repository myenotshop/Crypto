'use strict'
// Retrospective reachability, using the same threshold model as second_split.js.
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

const check=(ok,msg)=>{if(!ok)throw Error(msg)}
function context(srt,parts){
  const stamp=t=>t.split(/[:,]/).map(Number).reduce((s,v,i)=>s*(i===3?1000:60)+v,0)
  const rows=[null,...srt.trimEnd().split('\n\n').map(s=>{
    const [n,t,...z]=s.split('\n')
    const [l,r]=t.split(' --> ').map(stamp)
    return {n:+n,l,r,word:z.join('\n')}
  })]
  const shots=[],owners=[],starts=[],ties=[],first=[]
  let next=1
  for(const [i,p] of parts.entries()){
    starts.push(shots.length)
    for(const f of p.Codex.shown){
      shots.push(f[1])
      owners.push(i)
    }
    for(const n of p.Codex.lines){
      check(n===next++,'ordered')
      rows[n].part=i
    }
  }
  let pos=0
  for(const r of rows.slice(1)){
    while(pos+1<shots.length&&shots[pos+1]<=r.l)pos++
    check(owners[pos]===r.part,'owner')
    if(shots[pos]===r.l&&owners[pos-1]===r.part)ties.push([pos,r.n])
    if(!first[pos])first[pos]=r.n
    r.slot=pos
  }
  // Core and adjacent context are bounded above by all rows meeting the
  // expanded time interval plus one on each side. Slot gaps are under 30s.
  const maxGap=Math.max(...shots.slice(1).map((x,i)=>x-shots[i]))
  check(maxGap<29999,'gap')
  const sums=[0]
  for(const r of rows.slice(1)){
    const bound=64+[...JSON.stringify(r.word)].length
    check(bound>[...JSON.stringify([r.n,'00:00:00,000 --> 00:00:00,000',r.word])].length+5,'row bound')
    sums.push(sums.at(-1)+bound)
  }
  let lower=1,upper=1,max=0
  for(let j=0;j<shots.length;j++){
    while(lower<rows.length&&rows[lower].r<shots[j]-30000)lower++
    while(upper<rows.length&&rows[upper].l<=shots[Math.min(j+47,shots.length-1)]+30000)upper++
    max=Math.max(max,2+sums[Math.min(rows.length-1,upper)]-sums[Math.max(0,lower-2)])
  }
  check(max+1<18000,'context bound')
  return {shots,rows,starts,ties,first,max,maxGap}
}
function candidateWeights(data,a,b){
  const {rows,shots,ties,first}=data
  const l=Math.min(a,b)+36,r=Math.max(a,b)+47
  const active=ties.filter(([pos])=>l<=pos&&pos<=r+1)
  check(active.length<=1,'tie count')
  for(const j of [a,b])check(j+48<shots.length&&shots[j+47]-shots[j]<179999,'hard cap')
  const options=[]
  for(let e=0;e<=active.length;e++){
    const row=first.slice(l,r+1)
    if(e){
      const [pos,n]=active[0]
      check(first[pos]===n,'tied row')
      row[pos-l]=rows[n+1]?.slot===pos?n+1:0
      if(pos>l&&!row[pos-1-l])row[pos-1-l]=n
    }
    const weights=new Array(r-l+1)
    for(let j=l;j<=r;j++){
      const n=row[j-l],prev=rows[n-1]
      weights[j-l]=!n||n===1?0:rows[n].l-prev.r>=900?4:/[?!\.]$/.test(prev.word.trimEnd())?2:0
    }
    options.push({l,weights})
  }
  return options
}
// A positive winner fixes its bit. Every other allowed bit can be checked
// separately against that winner. Fallback needs zero score throughout.
function compatible(weights,i,j,stop,bit,domains){
  const fallback=stop===i+48
  if(!fallback&&!(stop>=i+36&&stop<i+48))return false
  const bound=fallback?0:weights[stop-j]+bit
  if(!fallback&&!bound)return false
  for(let t=i+36;t<i+48;t++){
    const k=t-j
    if(t===stop){
      domains[k]&=1<<bit
    }else{
      const max=bound-Number(t>stop)
      const diff=max-weights[k]
      domains[k]&=diff<0?0:diff===0?1:3
    }
    if(!domains[k])return false
  }
  return true
}

function graph(d){
  const {starts,shots}=d,N=shots.length
  const historical=new Map(starts.map((s,i)=>[s,i]))
  historical.set(N,starts.length)
  const cap=[]
  for(let j=0;j<N;j++){
    let t=j
    while(t<N&&t-j<48){
      const delta=shots[t]-shots[j]
      check(Math.abs(delta-180000)>1,'timestamp cutoff')
      if(delta>=180000)break
      t++
    }
    cap.push(t===N||t-j<48?t:null)
    check(t===N||t-j>=36,'short interval')
  }
  const overlap=new Map()
  for(let i=0;i<starts.length;i++){
    const k=starts[i]
    if(cap[k]){
      check(cap[k]===(starts[i+1]??N),'forced boundary')
      continue
    }
    for(let j=k-12;j<=k+12;j++){
      check(!overlap.has(j),'ambiguous history')
      overlap.set(j,i)
    }
  }
  const edges=new Map(),adjacent=new Map()
  function get(b){
    if(edges.has(b))return edges.get(b)
    if(cap[b]){
      edges.set(b,[cap[b]])
      return edges.get(b)
    }
    const i=overlap.get(b),a=i===undefined?b:starts[i]
    const result=new Set()
    const oldEnd=starts[i+1]
    for(const {l,weights} of candidateWeights(d,a,b)){
      for(let oldBit=0;oldBit<=(i===undefined?0:1);oldBit++){
        const old=new Array(weights.length).fill(3)
        if(i!==undefined&&!compatible(weights,a,l,oldEnd,oldBit,old))continue
        for(let k=36;k<=48;k++)for(const bit of [0,1]){
          if(compatible(weights,b,l,b+k,bit,old.slice()))result.add(b+k)
        }
      }
    }
    check(result.size,'impossible')
    const found=[...result].sort((x,y)=>x-y)
    if(historical.has(b))check(found.length===1&&found[0]===oldEnd,'original plan')
    adjacent.set(b,i===undefined?-1:i)
    edges.set(b,found)
    return found
  }
  for(const j of starts)get(j)
  // Stop at the first matching physical boundary even if the ordinal has shifted.
  const known=new Map()
  function trace(j){
    if(known.has(j))return known.get(j)
    const answers=new Map()
    if(historical.has(j)){
      answers.set(historical.get(j),[0,0])
    }else{
      for(const t of get(j)){
        for(const [r,[lo,hi]] of trace(t)){
          const [p,q]=answers.get(r)??[Infinity,-Infinity]
          answers.set(r,[Math.min(p,lo+1),Math.max(q,hi+1)])
        }
      }
    }
    known.set(j,answers)
    return answers
  }
  return {N,get,edges,trace,known,historical,overlap,cap}
}
function material(data,table) {
  const {starts}=data
  const g=graph(data)
  const query=new Map()
  let tested=0
  for(let line of table.trimEnd().split('\n').slice(1)){
    const [n,p,width,w,offsets]=line.split('\t')
    const part=+p,start=starts[part-1],j=start+(+w)
    const next=g.get(j).map(pos=>pos-starts[part+1])
    check(next.join(',')===offsets,'second split')
    tested++
    if(!query.has(+n))query.set(+n,{part,options:[]})
    query.get(+n).options.push(+w)
  }
  check(tested===1503&&query.size===330,'scope')
  const results=[]
  for(const [n,{part,options}] of query){
    const begin=starts[part-1],old=starts[part]
    let min=Infinity,max=-1,lo=Infinity,hi=-Infinity,vmin=Infinity,vmax=-Infinity
    const reach=new Set()
    let shifted=false,constant=true,worst=[],longest=0
    for(const width of options){
      check(width!==old-begin,'unchanged')
      for(const [r,[x,y]] of g.trace(begin+width)){
        const orig=r-(part-1)
        reach.add(r)
        min=Math.min(min,orig);max=Math.max(max,orig)
        lo=Math.min(lo,1+x);hi=Math.max(hi,1+y)
        vmin=Math.min(vmin,1+x-orig);vmax=Math.max(vmax,1+y-orig)
        if(1+x!==orig||1+y!==orig){
          shifted=true
          if(r<starts.length)constant=false
        }
        if(orig>longest){longest=orig;worst=[width,r,x+1,y+1]}
      }
    }
    results.push({n,part,min,max,lo,hi,vmin,vmax,reach:reach.size,end:reach.has(starts.length),shifted,constant,worst})
  }
  return {g,results,query}
}

// Exhaustive verification of all visited candidate sets. Keep old scoring bits,
// then test zero or one freely chosen new bit outside that old scoring range.
function verifyAll(d,g){
  let tested=0,forced=0,vertices=0,edges=0
  for(const [b,ends] of g.edges){
    vertices++;edges+=ends.length
    if(g.cap[b]){
      const cut=d.shots.findIndex((v,i)=>i>b&&v-d.shots[b]>=180000)
      check(ends.length===1&&ends[0]===(cut<0?g.N:cut),'forced')
      forced++;continue
    }
    const i=g.overlap.get(b),a=i===undefined?b:d.starts[i]
    const found=new Set()
    for(const {l,weights} of candidateWeights(d,a,b)){
      const old=a+36-l,cur=b+36-l
      const pick=(start,bits)=>{
        let choice=48,top=0
        for(let j=0;j<12;j++){
          const score=weights[start+j]+((bits>>>(start+j))&1)
          if(score>0&&score>=top){choice=j+36;top=score}
        }
        return choice
      }
      const free=[0]
      for(let j=cur;j<cur+12;j++)if(j<old||j>=old+12)free.push(1<<j)
      for(let m=0;m<4096;m++){
        const bits=m<<old
        if(i!==undefined&&a+pick(old,bits)!==d.starts[i+1])continue
        for(const f of free){found.add(b+pick(cur,bits|f));tested++}
      }
    }
    check([...found].sort((x,y)=>x-y).join()===ends.join(),'edge verification')
  }
  return {vertices,edges,forced,tested}
}
function verifyStats(d,g,results,query){
  // Separate forward calculation. No use of cached minima or maxima.
  let paths=0
  for(const result of results){
    const {part,options}=query.get(result.n),origin=d.starts[part-1]
    const found=new Map(),fringe=new Set(options.map(w=>origin+w))
    let reach=fringe,count=1
    while(reach.size){
      const next=new Set()
      for(const pos of reach){
        if(g.historical.has(pos)){
          const r=g.historical.get(pos)
          if(!found.has(r))found.set(r,[count,count])
          found.get(r)[1]=count
          paths++
        }else{
          for(const p of g.edges.get(pos))next.add(p)
        }
      }
      reach=next
      count++
    }
    const expected=new Map()
    for(let w of options)for(const [r,[lo,hi]] of g.trace(origin+w)){
      const [p,q]=expected.get(r)??[Infinity,-Infinity]
      expected.set(r,[Math.min(lo+1,p),Math.max(hi+1,q)])
    }
    check(expected.size===found.size,'boundary count')
    for(const [r,pair] of found)check(expected.get(r).join()===pair.join(),'length')
  }
  return paths
}

function run(srt,read,table,digest){
  check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
  check(digest(table)==='61affee27a2690a69d51f438d0002d3dc855c47245c9dc24f70ad3c76f946837','table')
  const parts=frozen(read,digest)
  const d=context(srt,parts)
  const {results,g,query}=material(d,table)
  const checked=verifyAll(d,g),forward=verifyStats(d,g,results,query)
  const logs=[],print=(...x)=>logs.push(x.join(' '))
  print('checks',JSON.stringify(checked),'forward boundary/length pairs',forward)
  const t=['cue\tfirst_part\told_min\told_max\tnew_min\tnew_max\tdelta_min\tdelta_max\tdifferent_destinations\tend_possible\tshift_before_end_possible']
  for(const {n,part,min,max,lo,hi,vmin,vmax,reach,end,constant} of results){
    t.push([n,part,min,max,lo,hi,vmin,vmax,reach,Number(end),Number(!constant)].join('\t'))
  }
  const count=f=>results.filter(f).length
  print('cue rows',results.length,'always within two old',count(r=>r.max<=2),'may exceed ten',count(r=>r.max>10))
  print('possible shift before end',count(r=>!r.constant),'negative delta possible',count(r=>r.vmin<0),'positive delta possible',count(r=>r.vmax>0))
  print('shift mandatory after first move',...results.filter(r=>r.vmax<0||r.vmin>0).map(r=>r.n))
  print('end reachable without earlier rejoin',...results.filter(r=>r.end).map(r=>r.n))
  const largest=Math.max(...results.map(r=>r.max))
  print('largest old span',largest,'cue',...results.filter(r=>r.max===largest).map(r=>r.n))
  for(const n of [523,754,801,1233,1647,1708,1777,1823,1934,2105])
    print(t.find(v=>v.startsWith(n+'\t')))
  print('No pixel validation. Conditional on a first move. No model calls.')
  return [logs.join('\n')+'\n',t.join('\n')+'\n']
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [srt,meta,chunks,mode]=process.argv.slice(2)
  const read=f=>fs.readFileSync(f,'utf8')
  const out=run(read(srt),f=>read(f==='meta.json'?meta:path.join(chunks,f)),
    read(path.join(__dirname,'second_split.tsv')),s=>crypto.createHash('sha256').update(s).digest('hex'))
  process.stdout.write(out[mode==='table'?1:0])
}

if(typeof module==='object')module.exports={check,frozen,context,material,compatible,candidateWeights}
