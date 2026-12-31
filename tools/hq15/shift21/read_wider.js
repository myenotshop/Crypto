'use strict'
// Additional pairs for numbers not jointly accessible in the previous selection.
// Never replace previous evidence or assign a later answer to an earlier question.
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


const check=(v,m)=>{if(!v)throw Error(m)}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const range=(l,h)=>Array.from({length:h-l+1},(_,j)=>l+j)
const span=s=>s==='-'?[]:s.split(',').flatMap(v=>{
 const [l,h=l]=v.split('-').map(Number)
 check(l>0&&h<=2324&&h>=l,'bounds')
 return range(l,h)
})
function prepare(read,chunk,digest){
 const t=read('read_wider.tsv')
 check(digest(t)==='df97973e0562acc12fd402d61725d5b67540be62cf88df42b35e6331e1c139c2','notes')
 const parts=frozen(chunk,digest),srt=read('lesson.srt')
 check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','version')
 const old=require('./read_through.js').prepare(read,chunk,digest)
 const raw=srt.trimEnd().split('\n\n'),time=x=>x.split(/[:,]/).map(Number).reduce((n,v,i)=>n*(i===3?1000:60)+v,0)
 const stamps=raw.map(s=>s.split('\n')[1].split(' --> ').map(time))
 const audit=old.route(),initial=new Set(),byNumber=new Map()
 check(audit.stats.hash==='de4eac295a4d4007a0be9306d2660486ad0afbf59e6e705f38eae227265691c0','index')
 const fresh=[],mapping=[],choices=[],groups=[],sides=['Codex','Claude Code']
 const table=['lo\thi\tpart\twindow\town\toutside_extra\ttwin_windows\tpreviously_both\tfields_A\tstart_A\tstop_A\tfields_B\tstart_B\tstop_B']
 const all=range(1,2324)
 let pos=1
 const windows=parts.map(p=>{
   const a=p.Codex,s=pos,e=s+a.lines.length-1
   pos=e+1
   const b=a.shown[0][1]-30000,h=a.shown.at(-1)[1]+30000
   const ids=all.filter(n=>n>=s-1&&n<=e+1||stamps[n-1][1]>=b&&stamps[n-1][0]<=h)
   check(ids.length===ids.at(-1)+1-ids[0],'window')
   return [ids[0],ids.at(-1)]
 })
 for(const n of all){
   const links=old.list(n)
   for(const {key}of links)for(const s of old.byKey(key).evidence)initial.add(s.ref)
   if(links.every(z=>z.status.includes('outside')))fresh.push(n)
 }
 const close=n=>!n||/[.?!]$/u.test(raw[n-1])
 for(const line of t.trimEnd().split('\n').slice(1)){
   const [lo,hi,keys,readRange,also,p,Q,R,note]=line.split('\t')
   const l=+lo,h=+hi,part=+p,ids=range(l,h),primary=span(readRange),further=span(also)
   const batch=parts[part-1]
   let a=l,b=h
   while(!close(a-1))a--
   while(b<2324&&!close(b))b++
   check(same(primary,range(a,b))&&further.every(n=>!primary.includes(n)),'phrase')
   for(const n of ids){
     check(!byNumber.has(n)&&old.list(n).map(s=>s.key).join(',')===keys,'original')
     byNumber.set(n,groups.length)
     mapping.push(n)
   }
   const fits=windows.flatMap(([s,e],i)=>s<=a&&e>=b?[i+1]:[])
   const known=fits.filter(k=>sides.every(name=>initial.has(k+'/'+name)))
   check(fits.includes(part),'choice')
   const [s,e]=windows[part-1]
   const outside=further.filter(n=>n<s||n>e)
   const sample=[Q,R].map((str,j)=>{
     const side=sides[j],k=str.startsWith('o:')?'observations':str.startsWith('g:')?'gaps':'rules'
     const quote=str.replace(/^[og]:/u,''),field=batch[side][k]
     check(quote.length>=5&&field.split(quote).length===2,'quote '+part)
     const start=[...field.slice(0,field.indexOf(quote))].length,stop=start+[...quote].length
     check([...field].slice(start,stop).join('')===quote,'position')
     return {side,k,start,stop,quote,old:initial.has(part+'/'+side)}
   })
   const origin=ids.map(n=>[n,old.list(n).map(t=>t.status.join('/')).join(',')])
   const via=nums=>nums.map(n=>[n,raw[n-1]])
   groups.push({part,ids,keys:keys.split(','),origin,phrase:via(primary),further:via(further),outside,
      window:[s,e],own:ids.filter(n=>batch.Codex.lines.includes(n)),note,sample,answers:batch})
   choices.push({fits,known})
   table.push([l,h,part,s+'-'+e,ids.filter(n=>batch.Codex.lines.includes(n)).join(',')||'-',
     outside.join(',')||'-',fits.join(','),known.join(',')||'-',...sample.flatMap(x=>[x.k,x.start,x.stop])].join('\t'))
 }
 check(same(mapping,fresh)&&mapping.length===58&&groups.length===18,'scope')
 const {lock}=require('./paired_pass.js')
 lock(groups)
 const supplemental=n=>groups[byNumber.get(n)]||null
 const at=n=>lock({original:old.at(n),supplement:supplemental(n)})
 const stats={references:initial.size,additionalPairs:groups.length,additionalFields:groups.length*2,
   numbers:mapping.length,own:groups.reduce((n,g)=>n+g.own.length,0),
   withoutExistingPair:choices.filter(x=>!x.known.length).length,selectedNew:groups.flatMap(x=>x.sample.filter(t=>!t.old)).length,
   beyond:groups.filter(x=>x.outside.length).map(x=>[x.part,x.outside]),covered:0}
 for(const n of all){
    const supplementalView=supplemental(n)
    const before=old.list(n).some(t=>!t.status.includes('outside'))
    check(before!==!!supplementalView,'exclusive')
    if(supplementalView)check(supplementalView.phrase.some(([id,s])=>id===n&&s===raw[n-1]),'speech')
    if(before||supplementalView)stats.covered++
 }
 const report=table.join('\n')+'\n'
 stats.table=digest(report)
 return {at,report,stats,groups}
}
function test(read,chunk,hash){
 const q=prepare(read,chunk,hash)
 const raw=read('lesson.srt').trimEnd().split('\n\n')
 let rejected=0,round=0
 const reject=fn=>{try{fn()}catch{rejected++;return}throw Error('accepted')}
 for(let n=1;n<=2324;n++){
    const {original,supplement:g}=q.at(n)
    check(original.speech.n===n,'source')
    if(!g)continue
    check(original.links.every(t=>t.status.includes('outside')),'preserve')
    check(g.ids.includes(n)&&g.phrase.find(p=>p[0]===n)[1]===raw[n-1],'location')
    for(const e of g.sample){
       check([...g.answers[e.side][e.k]].slice(e.start,e.stop).join('')===e.quote,'address')
       reject(()=>{g.answers[e.side][e.k]='changed'})
    }
    reject(()=>g.phrase.shift());reject(()=>{g.origin[0][0]=0})
    round++
 }
 for(const n of [0,1.5,'58',2325,NaN,null])reject(()=>q.at(n))
 const src=read('read_wider.tsv').trimEnd().split('\n')
 for(let j=1;j<src.length;j++){
   const lines=src.slice();lines.splice(j,1)
   reject(()=>prepare(n=>n==='read_wider.tsv'?lines.join('\n')+'\n':read(n),chunk,hash))
 }
 return {round,rejected,...q.stats}
}
module.exports={prepare,test}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2),file=p=>fs.readFileSync(p,'utf8')
 const args=[f=>file(f==='lesson.srt'?srt:path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),
     s=>crypto.createHash('sha256').update(s).digest('hex')]
 if(mode==='test')process.stdout.write(JSON.stringify(test(...args),null,2)+'\n')
 else{
    const q=prepare(...args)
    process.stdout.write(mode==='table'?q.report:JSON.stringify(mode?q.at(+mode):q.stats,null,2)+'\n')
 }
}
