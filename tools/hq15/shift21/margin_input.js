'use strict'
// Source inputs only. Keep the one adjacent cue on either side, as in the original reader.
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



const names=['Codex','Claude Code']
const preset='03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea'
const flat=obj=>JSON.stringify(obj,(_,v)=>!v||typeof v!=='object'||Array.isArray(v)?v:
  Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])))
const len=s=>Array.from(s).length
const stamp=m=>new Date(m).toISOString().slice(11,23).replace('.',',')
function source(read,chunk,digest){
 const sample=require('./bench_scope.js').prepare(read,chunk,digest)
 const ids=sample.report.trimEnd().split('\n').slice(1).map(s=>+s.split('\t')[0])
 const s=read('lesson.srt'),parts=frozen(chunk,digest),{windows,cues}=spans(s,parts)
 const t=read('../../hq14/template.json')
 check(digest(t)==='cc5a648baf21ae2c06bfaa3260844262cc0372637469bb39a8b81a646c544f49','template')
 const prior=read('attempt_text.tsv')
 check(digest(prior)==='e3349eb0842336b3f2e417a576cdc607324e47e5db13555578d4cdc7e8fd7cb9','old keys')
 const T=JSON.parse(t)
 const words=s.trimEnd().split('\n\n').map((b,i)=>{
   const [n,w,...body]=b.split('\n')
   check(+n===i+1,'cue')
   return [+n,w,body.join('\n')]
 })
 let start=1,oldKeys=0,counts=[0,0]
 const bank=parts.map((p,j)=>{
   const i=j+1,a=p.Codex,end=start+a.lines.length-1
   const from=a.shown[0][1],to=a.shown.at(-1)[1],ownerStart=start
   const [lo,hi]=windows[j],scope=cues.slice(lo-1,hi)
   const margin=n=>{
      const [,l,r]=cues[n-1]
      if(n>=ownerStart-1&&n<=end+1)return 0
      return Math.max(0,from-r,l-to)
   }
   const dir=n=>n<ownerStart?'left':n>end?'right':'own'
   const entries=scope.map(([n])=>({n,ms:margin(n),dir:dir(n),cost:len(JSON.stringify(words[n-1]))}))
   check(entries.every(e=>e.ms<=30000),'span')
   const links=[]
   for(const [k,name] of names.entries()){
      const v=p[name],footer=v.observations.split('\nСвязи SRT → кадр (гипотезы): ')
      if(footer.length===1){
         check(v.gaps.endsWith('\nНет проверяемой связи SRT с кадром в этой части.'),'gap')
         continue
      }
      check(footer.length===2,'footer')
      for(const tok of footer[1].split(', ')){
         const [n,f]=tok.split('→').map(Number)
         check(n>=lo&&n<=hi&&tok===n+'→'+f&&v.anchors.includes(f)&&v.shown.some(x=>x[0]===f),'link')
         counts[k]++
         links.push({side:'AB'[k],part:i,n,f,stage:v.zoom.includes(f)?'zoom':'part',dir:dir(n),ms:margin(n)})
      }
   }
   const shots=a.shown.map(([n,m])=>[n,stamp(m)])
   const fmt={...T.fmt,first:a.first,last:a.last,anchors:[shots[0][0]],links:[],detail:[]}
   const head=T.bounds.replaceAll('{lo}',a.first).replaceAll('{hi}',a.last)+T.guide+T.board+T.links+'\n'+flat(fmt)+'\n'
   const lines=a.lines.map(n=>words[n-1])
   const payload=take=>head+flat({lines,context:take.map(n=>words[n-1]),shots})
   const others=entries.filter(z=>z.dir!=='own')
   const original=payload(others.map(z=>z.n))
   const base=len(payload([])),cost=xs=>base+xs.reduce((c,e)=>c+e.cost,0)+Math.max(xs.length-1,0)
   check(cost(others)===len(original)&&len(original)<=64000,'prompt length')
   for(const [k,name] of names.entries())if(!p[name].zoom.length){
      const v=prior.trimEnd().split('\n').slice(1).map(t=>t.split('\t')).find(r=>r[0]==='AB'[k]&&r[1]==='part-'+j)
      check(v&&+v[4]===len(original)&&v[5]===digest('AB'[k]+preset+original),'key')
      oldKeys++
   }
   const available=m=>others.filter(z=>z.ms<=m)
   const idsAt=m=>entries.filter(z=>z.ms<=m).map(z=>z.n)
   const prompt=m=>payload(available(m).map(z=>z.n))
   const size=m=>cost(available(m))
   const slow=m=>cues.filter(([n,l,r])=>n>=ownerStart-1&&n<=end+1||l<=to+m&&r>=from-m).map(x=>x[0])
   start=end+1
   return {i,from,to,own:a.lines,links,entries,margin,idsAt,prompt,size,slow,sample:ids.includes(i),zooms:names.filter(x=>p[x].zoom.length).length}
 })
 check(oldKeys===5&&equal(counts,[7430,6208]),'inventory')
 return {bank,cues,oldKeys}
}
const choices=[0,5000,10000,15000,20000,25000,29000,29962,29963,29982,29983,29999,30000]
function prepare(read,chunk,digest){
 const {bank,cues,oldKeys}=source(read,chunk,digest)
 const tab=['set\tms\tmembers\tcharacters_one_board_pass\tsaved\tchanged_parts\tchanged_old_inputs\tlost_A\tlost_B\tlost_part\tlost_zoom\taffected_replies\tlost_cues']
 const cols=xs=>{
    const base=xs.reduce((s,p)=>s+p.size(30000),0)
    const refs=xs.flatMap(p=>p.links)
    const edge=ls=>{
      const high=Math.max(0,...ls.map(x=>x.ms))
      return ls.filter(x=>x.ms===high)
    }
    const extremes=Object.fromEntries(['A','B'].map(k=>[k,['left','right'].map(dir=>edge(refs.filter(x=>x.side===k&&x.dir===dir)))]))
       for(const ms of choices){
       const lost=refs.filter(r=>r.ms>ms),changed=xs.filter(p=>p.size(ms)!==p.size(30000))
       const chars=xs.reduce((n,p)=>n+p.size(ms),0)
       const missing=new Set(lost.map(r=>[r.side,r.part,r.stage].join('/')))
       const members=xs.reduce((n,p)=>n+p.idsAt(ms).length,0)
       const row=[xs.length,ms,members,chars,base-chars,changed.length,changed.reduce((n,p)=>n+2+p.zooms,0),
          ...['A','B'].map(k=>lost.filter(r=>r.side===k).length),
          ...['part','zoom'].map(k=>lost.filter(r=>r.stage===k).length),missing.size,new Set(lost.map(r=>r.n)).size]
       tab.push(row.join('\t'))
    }
    return {parts:xs.length,base,extremes,linkCount:refs.length,required:Math.max(...refs.map(r=>r.ms))}
 }
 const whole=cols(bank),sample=cols(bank.filter(p=>p.sample))
 const report=tab.join('\n')+'\n'
 const at=i=>{
    check(Number.isInteger(i)&&i>=1&&i<=378,'part')
    const {from,to,own,entries,links}=bank[i-1]
    return JSON.parse(JSON.stringify({i,from,to,own,entries,links}))
 }
 return {report,stats:{oldKeys,whole,sample,hash:digest(report)},at}
}
function test(read,chunk,digest){
 const seq=read('sequence.py')
 check(digest(seq)==='a8e59c35d0491b53825adc7304bed5da657275f05e54a5080d2644b9b981f028','sequence')
 const {bank,cues}=source(read,chunk,digest)
 const q=prepare(read,chunk,digest)
 let num=0,cut=0,replies=0,start=0,distinct=0
 const equality=[]
 for(const part of bank){
    const end=start+part.own.length,old=part.prompt(30000)
    const original=part.idsAt(30000)
    const oldKey=digest('A'+preset+old)
    for(const ms of choices){
       // The pilot bridge's adjacent-line minimum and inclusive end are independent.
       let left=start,right=end
       while(left&&cues[left-1][2]>=part.from-ms)left--
       while(right<cues.length&&cues[right][1]<=part.to+ms)right++
       if(start)left=Math.min(left,start-1)
       if(end<cues.length)right=Math.max(right,end+1)
       const expected=cues.slice(left,right).map(x=>x[0])
       const actual=part.idsAt(ms)
       check(equal(expected,actual),'bridge')
       const full=part.prompt(ms),data=JSON.parse(full.slice(full.lastIndexOf('\n')+1))
       check(part.size(ms)===len(full)&&equal(data.lines.map(c=>c[0]),part.own),'length')
       check(equal(data.context.map(c=>c[0]),expected.filter(n=>!part.own.includes(n))),'order')
       check((old===full)===equal(actual,original),'text')
       for(const r of part.links)check(actual.includes(r.n)===(ms>=r.ms),'eligibility')
       if(ms===29999&&old!==full)equality.push([part.i,...original.filter(n=>!actual.includes(n))])
       if(ms===15000){check(digest('A'+preset+full)!==oldKey,'same');distinct++}
       num++
    }
    for(const s of part.entries)if(s.ms>0){
       check(part.idsAt(s.ms).includes(s.n)&&!part.idsAt(s.ms-1).includes(s.n),'threshold')
       cut++
    }
    const row=q.at(part.i),before=JSON.stringify(row)
    row.entries[0].cost=0;row.links.pop();row.own.push(-1)
    check(JSON.stringify(q.at(part.i))===before,'alias')
    replies++
    start=end
 }
 check(start===2324&&equal(equality,[[69,517],[156,1007],[308,1787]]),'endpoints')
 return {num,cut,replies,distinct,equality,...q.stats}
}
module.exports={prepare,source,test}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,reader,mode]=process.argv.slice(2),file=p=>fs.readFileSync(p,'utf8')
 const args=[f=>file(f==='lesson.srt'?srt:f==='readers.py'?reader:f==='sequence.py'?path.join(path.dirname(reader),f):path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),
     s=>crypto.createHash('sha256').update(s).digest('hex')]
 if(mode==='test'){process.stdout.write(JSON.stringify(test(...args),null,2)+'\n');return}
 const q=prepare(...args)
 process.stdout.write(mode==='table'?q.report:JSON.stringify(mode?q.at(+mode):q.stats,null,2)+'\n')
}
