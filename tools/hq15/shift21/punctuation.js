'use strict'
// Necessary conditions ONLY. Scene indicators are independent binary variables, not measured.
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
function problem(parts,srt) {
  const {cues,windows}=spans(srt,parts)
  const base=parts.map(row=>row.Codex)
  const picks=base.flatMap(p=>p.shown)
  const owner=base.flatMap((p,i)=>p.shown.map(()=>i))
  const ownerCue=[null,...base.flatMap((p,i)=>p.lines.map(()=>i))]
  const terminal=[false,...cues.map(q=>/[.!?]$/.test(q[3].trimEnd()))]
  check(picks.length===16673&&picks.every(([n,t],i)=>!i||n>picks[i-1][0]&&t-picks[i-1][1]>1),'picks')
  const before=[],ties=[]
  let j=0
  for(const [n,t] of cues){
    while(j+1<picks.length&&picks[j+1][1]<=t)j++
    const eligible=[j]
    if(j>0&&picks[j][1]===t){
      eligible.unshift(j-1)
      ties.push([n,j])
    }
    before[n]=eligible.filter(k=>owner[k]===ownerCue[n])
    check(before[n].includes(j),'rounded ownership')
  }
  // Bound text length by all cues assigned to any intersecting archived part.
  // The single terminal edit costs at most one more JSON character.
  const size=q=>{
    const [number,a,b,text]=q
    const stamp='00:00:00,000 --> 00:00:00,000'
    return [...JSON.stringify({number,text,stamp,start_ms:a,end_ms:b})].length+9
  }
  const weights=base.map(p=>p.lines.reduce((t,n)=>t+size(cues[n-1]),0))
  const worst=Math.max(...picks.map((_,i)=>weights.slice(owner[i],1+owner[Math.min(i+47,picks.length-1)]).reduce((a,b)=>a+b,0)))
  check(worst+1<34000,'weight')
  const uncertain=ties.filter(([n])=>before[n].length===2)
  const windowsToScore=[]
  let start=0
  for(const [i,p] of base.entries()){
    const stop=start+p.shown.length
    let limit=start
    while(limit<picks.length&&limit<start+48){
      const span=picks[limit][1]-picks[start][1]
      check(Math.abs(span-180000)>1,'180s boundary')
      if(span>=180000)break
      limit++
    }
    if(limit===picks.length||limit-start<48){
      check(stop===limit,'forced stop')
    }else{
      check(stop-start>=36&&stop-start<=48,'split')
      const loc=uncertain.filter(([,k])=>k>=start+36&&k<=start+48)
      windowsToScore.push({i,start,stop,loc})
    }
    start=stop
  }
  const touched=windowsToScore.flatMap(x=>x.loc.map(v=>v[0]))
  check(new Set(touched).size===touched.length,'disjoint tie choices')
  return {base,picks,cues,windows,before,windowsToScore,ties,uncertain,terminal,worst,ownerCue}
}
// Compare all 4096 assignments per possible historical split, retaining exactly
// the ones that give the stored width. Larger index wins tied positive scores.
// Second enumeration. Keep only the two running winners and the number
// of histories producing them. A higher rank wins, zero means no candidate.
function paired(scores,index){
  let states=new Map([[0,1]])
  for(let j=0;j<scores.length;j++){
    const after=new Map()
    for(let [key,n] of states){
      for(let flag of [0,1]){
        const rank=x=>x?16*x+j+1:0
        const p=Math.max(key>>7,rank(scores[j]+flag))
        const q=Math.max(key&127,rank((j===index?2-scores[j]:scores[j])+flag))
        const code=p*128+q
        after.set(code,(after.get(code)||0)+n)
      }
    }
    states=after
  }
  const result=Array.from({length:13},()=>Array(13).fill(0))
  let sum=0
  const col=x=>x?((x&15)-1):12
  for(const [key,n] of states){
    result[col(key>>7)][col(key&127)]+=n
    sum+=n
  }
  check(sum===4096,'DP')
  return result
}
function solve(data){
  const {before,cues,terminal,windowsToScore}=data
  const tested=new Map(),boundaries=[]
  let compatible=0,total=0
  const choose=(scores,mask,flip=-1)=>{
    let high=0,stop=48
    for(let j=0;j<12;j++){
      const score=(j===flip?2-scores[j]:scores[j])+((mask>>j)&1)
      if(score&&score>=high){high=score;stop=36+j}
    }
    return stop
  }
  for(const {i,start,stop,loc} of windowsToScore){
    const histories=[],local=new Map()
    for(let layout=0;layout<2**loc.length;layout++){
      const first=new Array(12).fill(0)
      for(const [n] of cues){
        const k=loc.findIndex(t=>t[0]===n)
        const slot=k<0?before[n].at(-1):before[n][(layout>>k)&1]
        const pos=slot-start-36
        if(pos>=0&&pos<12&&!first[pos])first[pos]=n
      }
      const scores=first.map(n=>!n||n===1?0:cues[n-1][1]-cues[n-2][2]>=900?4:terminal[n-1]?2:0)
      const eligible=first.map((n,k)=>n>1&&scores[k]<4?n-1:0)
      const cross=first.map(()=>Array(13).fill(0))
      let compatibleHere=0
      for(let mask=0;mask<4096;mask++){
        total++
        const old=choose(scores,mask)
        if(old!==stop-start)continue
        compatible++;compatibleHere++
        for(let pos=0;pos<12;pos++){
          const n=eligible[pos]
          if(!n)continue
          if(!local.has(n))local.set(n,{count:0,alternatives:new Set(),example:null})
          const result=local.get(n)
          const other=choose(scores,mask,pos)
          cross[pos][other-36]++
          if(other!==old){
            result.count++
            result.alternatives.add(other)
            if(!result.example)result.example=[layout,mask,pos,other,scores]
          }
        }
      }
      for(let p=0;p<12;p++)if(eligible[p]){
        const counts=paired(scores,p)[stop-start-36]
        check(JSON.stringify(counts)===JSON.stringify(cross[p]),'inconsistent')
      }
      check(paired(scores,-1)[stop-start-36][stop-start-36]===compatibleHere,'eligibility')
      histories.push(compatibleHere)
    }
    const feasible=histories.reduce((x,y)=>x+y,0)
    check(feasible&&histories.at(-1)>0,'baseline')
    boundaries.push([i+1,feasible,loc.length,histories.filter(q=>!q).length])
    for(const [n,t] of local){
      check(!tested.has(n),'cue in more than one area')
      tested.set(n,{part:i+1,old:stop-start,feasible,...t})
    }
  }
  return {tested,boundaries,total,compatible}
}
function run(read,srt,seq,digest){
  check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
  check(digest(seq)==='a8e59c35d0491b53825adc7304bed5da657275f05e54a5080d2644b9b981f028','sequence')
  const parts=frozen(read,digest)
  const data=problem(parts,srt)
  const {tested,boundaries,total,compatible}=solve(data)
  const {ties,uncertain,terminal,worst,windows,ownerCue,cues}=data
  const log=[],print=(...x)=>log.push(x.join(' '))
  const tab=['cue\tterminal\tpart\twidth\tcompatible\tchanged\talternative_widths\treads']
  let fixed=0,some=0,all=0,drop=0,add=0,alwaysDrop=0,alwaysAdd=0
  const changedParts=new Set()
  for(let n=1;n<=2324;n++){
    const test=tested.get(n)
    const reads=windows.reduce((s,[l,h])=>s+Number(l<=n&&n<=h),0)
    if(!test)continue
    const {count,feasible,old,part,alternatives}=test
    check(reads>0&&feasible>0&&count>=0&&count<=feasible,'counts')
    if(count){
      changedParts.add(part)
      if(terminal[n])drop++;else add++
      if(feasible===count){
        all++
        if(terminal[n])alwaysDrop++;else alwaysAdd++
      }else some++
    }else fixed++
    const widths=[...alternatives].sort((a,b)=>a-b)
    check(!widths.includes(old),'unchanged')
    tab.push([n,Number(terminal[n]),part,old,feasible,count,widths.join(',')||'-',reads].join('\t'))
  }
  print('cues',cues.length,'ties',ties.length,'ties after ownership',uncertain.length,
    'ties at scoring positions',boundaries.reduce((s,x)=>s+x[2],0))
  print('weight upper bound before edit',worst,'eligible boundaries',boundaries.length)
  print('local patterns',total,'compatible',compatible,'DP agrees')
  print('outside scoring',2324-tested.size,'in scoring but fixed',fixed,'some',some,'every',all)
  print('potentially affected parts',changedParts.size,'add',add,'drop',drop,'always add',alwaysAdd,'always drop',alwaysDrop)
  for(const n of [754,801,1233,1645,1647,1708,1777,1823,1934,2105,2117,2127]){
    print('cue',n,'owner',ownerCue[n]+1,'row',tab.find(t=>t.startsWith(n+'\t'))||'not eligible')
  }
  const target=tested.get(2105)
  check(target.count===target.feasible&&target.old===45&&target.alternatives.size===1&&target.alternatives.has(44),'2105')
  check(cues[2105][1]-cues[2104][2]===140&&cues[2104][3].endsWith('.'),'speech')
  check(tested.get(1934).alternatives.size===12,'relaxed only')
  print('No scene evidence or subsequent rejoin implied.')
  return [log.join('\n')+'\n',tab.join('\n')+'\n']
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto')
  const [srt,meta,chunks,seq,mode]=process.argv.slice(2)
  const read=f=>fs.readFileSync(f,'utf8')
  const out=run(f=>read(f==='meta.json'?meta:path.join(chunks,f)),
    read(srt),read(seq),s=>crypto.createHash('sha256').update(s).digest('hex'))
  process.stdout.write(out[mode==='table'?1:0])
}
