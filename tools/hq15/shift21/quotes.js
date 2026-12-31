'use strict'
function collect(srt,read,digest,lib){
  const {frozen,context,check}=lib
  check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
  const parts=frozen(read,digest)
  const {rows}=context(srt,parts)
  const tokenize=s=>s.toLowerCase().match(/[\p{L}\p{N}]+/gu)??[]
  const at=new Map(),seq=[],cue=[]
  for(const r of rows.slice(1))for(const w of tokenize(r.word)){
    if(!at.has(w))at.set(w,[])
    at.get(w).push(seq.length)
    seq.push(w);cue.push(r.n)
  }
  let from=1,volume=0
  const quotes=[]
  for(const [i,p] of parts.entries()){
    const shots=p.Codex.shown,to=from+p.Codex.lines.length
    const ids=rows.slice(1).filter(({n,l,r})=>from-1<=n&&n<=to||
       n<from&&r>=shots[0][1]-30000||n>=to&&l<=shots.at(-1)[1]+30000).map(z=>z.n)
    const lo=ids[0],hi=ids.at(-1)
    check(hi-lo+1===ids.length,'holes')
    volume+=ids.length
    for(const [side,name] of [['A','Codex'],['B','Claude Code']]){
      for(const field of ['rules','gaps','observations']){
        const body=p[name][field]
        for(const m of body.matchAll(/«([^«»\n]+)»/gu)){
          const q=m[1],letters=tokenize(q),n=letters.length
          if(n<3)continue
          const start=m.index
          const hits=(at.get(letters[0])??[]).filter(j=>letters.every((w,k)=>seq[j+k]===w))
          const local=hits.filter(j=>lo<=cue[j]&&cue[j+n-1]<=hi)
          const band=j=>cue[j]+'-'+cue[j+n-1]
          quotes.push({id:side+(i+1)+'.'+field[0]+'.'+start,lo,hi,q,n,local,hits,
            uk:/[ієґї]/iu.test(q),ell:/\.{2}|…/u.test(q),preceding:body.slice(Math.max(0,start-50),start)})
        }
      }
    }
    from=to
  }
  check(volume===10588&&from===2325,'windows')
  return {quotes,seq,cue,rows}
}
function audit(srt,read,digest,lib){
  const {quotes,seq,cue,rows}=collect(srt,read,digest,lib)
  const {check}=lib
  const log=[],print=(...x)=>log.push(x.join(' '))
  const cols=['id','window','words','tag','uk','ellipsis','local_starts','outside_starts','best_span','value']
  const table=[cols.join('\t')]
  const tape=' '+seq.join(' ')+' ',starts=new Map()
  let offset=0
  seq.forEach((w,j)=>{starts.set(offset,j);offset+=w.length+1})
  function independent(q){
    const needle=' '+q.toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim()+' '
    const hits=[]
    for(let j=tape.indexOf(needle);j!==-1;j=tape.indexOf(needle,j+1))hits.push(starts.get(j))
    return hits
  }
  const tag=r=>r.local.length?(r.local.length>1?'many':'one'):r.hits.length?'outside':'absent'
  const bands=(r,v)=>v.map(j=>cue[j]+'-'+cue[j+r.n-1]+'@'+j).join(',')
  // Find the shortest spans of ordered subsequences with at most five skipped words.
  // For each start, greedy matching gives the smallest possible end.
  function best(r){
    const words=r.q.toLowerCase().match(/[\p{L}\p{N}]+/gu)
    let span=Infinity,valid=[]
    for(let j=first[r.lo];j<first[r.hi+1];j++){
      if(seq[j]!==words[0])continue
      let k=j,m=0
      while(k<Math.min(j+words.length+5,first[r.hi+1])&&m<words.length){
        if(seq[k++]===words[m])m++
      }
      if(m===words.length&&k-j<=span){
        if(k-j<span){valid=[];span=k-j}
        valid.push([j,k])
      }
    }
    return valid
  }
  const first=rows.map((_,i)=>cue.indexOf(i))
  first.push(cue.length)
  check(first.slice(1).every(i=>i>=0),'first')
  let bridges=0
  for(const r of quotes){
    check(JSON.stringify(independent(r.q))===JSON.stringify(r.hits),'alternative search')
    const local=new Set(r.local)
    const b=best(r)
    check(b.filter(([j,k])=>k-j===r.n).map(([j])=>j).join()===r.local.join(),'local')
    const fuzzy=b.filter(([j,k])=>k-j>r.n)
    if(fuzzy.length)bridges++
    r.tag=tag(r)
    r.span=fuzzy
    const data=[r.id,r.lo+'-'+r.hi,r.n,r.tag,+r.uk,+r.ell,bands(r,r.local),
      bands(r,r.hits.filter(j=>!local.has(j))),fuzzy.map(([j,k])=>cue[j]+'-'+cue[k-1]+'@'+j+'+'+(k-j)).join(','),JSON.stringify(r.q)]
    check(data.length===cols.length&&data.every(x=>!/[\t\n\r]/.test(x)),'table')
    table.push(data.join('\t'))
  }
  check(new Set(quotes.map(r=>r.id)).size===quotes.length,'id')
  print('tokens',seq.length,'quotes',quotes.length,'noncontiguous short spans',bridges)
  print('set total one many outside absent short_span')
  const report=(name,q)=>print(name,q.length,...['one','many','outside','absent'].map(t=>q.filter(r=>r.tag===t).length),q.filter(r=>r.span.length).length)
  report('all',quotes)
  report('uk-marker',quotes.filter(r=>r.uk))
  for(const side of 'AB')for(const f of 'rgo')report(side+'.'+f,quotes.filter(r=>r.id.startsWith(side)&&r.id.split('.')[1]===f))
  for(const id of ['B43.o.1688','B46.o.770','B75.o.764','B116.o.498','B246.o.1520','B279.o.1065','B315.o.1015','B371.o.1364']){
    const r=quotes.find(x=>x.id===id)
    check(r.tag===(id==='B116.o.498'?'outside':'absent')&&r.span.length>0,id)
    for(const [j,k] of r.span)print(id,r.q,'::',cue[j],cue[k-1],seq.slice(j,k).join(' '))
  }
  check(independent('закріплення тілом двох свічок').map(j=>cue[j]).join()==='1638','later')
  check(independent('закріплення тільки тілом двох свічок').map(j=>cue[j]).join()==='780','earlier')
  check(independent('закріплення тільки тілом трьох свічок').length===0,'change number')
  check(independent('тілом закріплення двох свічок').length===0,'permutation')
  print('Independent search matched every exact start. Two positive and two negative controls passed.')
  print('Earlier uses of exact later wording')
  for(const r of quotes.filter(z=>z.q==='закріплення тілом трьох свічок'&&z.tag==='outside'))print(r.id,r.lo,r.hi,bands(r,r.hits))
  print('No entailment, speaker or visual verdict follows from a string hit.')
  return [log.join('\n')+'\n',table.join('\n')+'\n']
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [srt,meta,chunks,mode]=process.argv.slice(2)
  const read=f=>fs.readFileSync(f,'utf8')
  const out=audit(read(srt),f=>read(f==='meta.json'?meta:path.join(chunks,f)),
    s=>crypto.createHash('sha256').update(s).digest('hex'),require('./first_return.js'))
  process.stdout.write(out[mode==='table'?1:0])
}
