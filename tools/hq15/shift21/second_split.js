'use strict'
// Does a different split return to the same boundary after one more chunk?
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
function solveNext(data,part,width){
  const {starts}=data
  const a=starts[part],b=starts[part-1]+width,dest=starts[part+1]
  const possible=new Set()
  for(const {l,weights} of candidateWeights(data,a,b)){
    for(const u of [0,1]){
      const old=new Array(weights.length).fill(3)
      if(!compatible(weights,a,l,dest,u,old))continue
      for(let w=36;w<=48;w++){
        for(const v of [0,1]){
          const current=old.slice()
          if(!compatible(weights,b,l,b+w,v,current))continue
          const bits=current.map(x=>x===2?1:0)
          function widthAt(start) {
            let top=0,n=48
            for(let k=36;k<=47;k++){
              const j=start+k-l,s=weights[j]+bits[j]
              if(s&&s>=top){top=s;n=k}
            }
            return n
          }
          check(a+widthAt(a)===dest&&widthAt(b)===w,'witness')
          possible.add(b+w-dest)
        }
      }
    }
  }
  check(possible.size,'no compatible alignment')
  return [...possible].sort((a,b)=>a-b)
}
function brute(data,part,width){
  const {starts}=data
  const a=starts[part],b=starts[part-1]+width,dest=starts[part+1]
  const possible=new Set()
  for(const {l,weights} of candidateWeights(data,a,b)){
    const old=a+36-l,cur=b+36-l
    const pick=(start,bits)=>{
      let choice=48,max=0
      for(let j=0;j<12;j++){
        const score=weights[start+j]+((bits>>>(start+j))&1)
        if(score>0&&score>=max){choice=j+36;max=score}
      }
      return choice
    }
    const free=[0]
    for(let j=cur;j<cur+12;j++)if(j<old||j>=old+12)free.push(1<<j)
    for(let m=0;m<4096;m++){
      const bits=m<<old
      if(a+pick(old,bits)!==dest)continue
      // Any new winner is retained if the other free flags are cleared.
      for(const f of free)possible.add(b+pick(cur,bits|f)-dest)
    }
  }
  return [...possible].sort((a,b)=>a-b)
}
function run(srt,read,table,digest){
  check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
  check(digest(table)==='8948d6cc2620e7f9a28334bc526b3c59a1e2496974da75c0ed7cd61251b7bafd','table')
  const parts=frozen(read,digest),data=context(srt,parts)
  const log=[],print=(...args)=>log.push(args.join(' '))
  const lines=['cue\tpart\told_width\tnew_width\tafter_next_relative_to_archived_end']
  const memo=new Map(),classes={always:[],sometimes:[],never:[]}
  const forced={always:[],sometimes:[],never:[]}
  const seen=new Set()
  print('context bound and max gap ms',data.max,data.maxGap)
  for(const line of table.trimEnd().split('\n').slice(1)){
    const [id,flag,p,width,count,changed,list]=line.split('\t')
    if(changed==='0')continue
    const part=Number(p)
    check(data.starts[part]-data.starts[part-1]===+width,'width')
    const union=new Set()
    for(const w of list.split(',').map(Number)){
      const k=p+'/'+w
      if(!memo.has(k)){
        const computed=solveNext(data,part,w),other=brute(data,part,w)
        check(computed.join()===other.join(),'disagreement')
        memo.set(k,computed)
      }
      const values=memo.get(k)
      for(const v of values)union.add(v)
      lines.push([id,p,width,w,values.join(',')].join('\t'))
    }
    const c=union.has(0)?union.size===1?'always':'sometimes':'never'
    classes[c].push(+id)
    if(count===changed)forced[c].push(+id)
    seen.add(part)
    if([754,801,1233,1647,1708,1777,1823,1934,2105].includes(+id)){
      print(id,p,width,'to',list,'then',c,[...union].sort((a,b)=>a-b).join(','))
    }
  }
  check(lines.length===1504&&memo.size===1435&&seen.size===205,'scope')
  print('rows',lines.length-1,'distinct part+newWidth',memo.size,'all verified both ways')
  for(const c of Object.keys(classes))print(c,classes[c].length,'of which forced first move',forced[c].length)
  print('2105 next offsets',memo.get('354/44').join(','))
  print('Conditional on a changed first split. Not modeled beyond the next part.')
  return [log.join('\n')+'\n',lines.join('\n')+'\n']
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [srt,meta,chunks,mode]=process.argv.slice(2)
  const read=f=>fs.readFileSync(f,'utf8')
  const out=run(read(srt),f=>read(f==='meta.json'?meta:path.join(chunks,f)),
    read(path.join(__dirname,'punctuation.tsv')),s=>crypto.createHash('sha256').update(s).digest('hex'))
  process.stdout.write(out[mode==='table'?1:0])
}
