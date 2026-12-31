'use strict'
// Run with Node.js 22+. The pinned upstream implementation stays unmodified on disk.
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto')
const assert=require('node:assert/strict')
const [, ,dir,mode,out,upstream=process.env.BOS17_SOURCE||path.resolve(__dirname,'../check.cjs')]=process.argv
if(require.main===module && (!dir || !['train','verify'].includes(mode) || !out))
 throw Error('node coins.cjs data_directory train|verify out_directory [path_to_original_check.cjs]')
const hash=x=>crypto.createHash('sha256').update(x).digest('hex')
const ref=fs.readFileSync(upstream,'utf8').replaceAll('\r\n','\n').trimEnd()+'\n'
assert.equal(hash(ref),'86d4044acf438b978f9d5a109a540af969e006f81554436804b30a6eb8002a15','Expected upstream check.cjs at e1e908c6')
assert.equal(hash(fs.readFileSync(path.join(__dirname,'PROTOCOL.md'),'utf8').replaceAll('\r\n','\n')),'c50e8359ebf1be60583df7e946f064aaf51fda2af489804dbbb937d78880401e')
const cut=(start,end)=>ref.slice(ref.indexOf(start),ref.indexOf(end))
const selectSource=cut('function protectedTest(','function protect(get)')
const orig=Function('"use strict";'+selectSource+'; return protectedTest')()
const inspect=Function('"use strict";'+selectSource.replace('events.push({warm:', 'events.push({p,j,B,sign,warm:')+'; return protectedTest')()
const make3=Function('"use strict";'+cut('function three(','function stats(')+';return three')()
const coins=['BTC','ETH','LINK','SOL','XRP']
const rules=['three','strong','bodyReturn','pause','retry']
const cells=rules.flatMap(rule=>['up','down'].map(d=>rule+'_'+d))
const sec={'1m':60,'3m':180,'15m':900,'1h':3600}
const stop=Date.parse('2026-12-31T00:00:00Z')/1000
const day=t=>new Date(t*1000).toISOString().slice(0,10)
const csv=rows=>rows.map(x=>x.join(',')).join('\n')+'\n'
const inputs=[['file','first_s','last_s','n','sha256_json_tohlcv']]
const checks=[['tf','block','coin','all','removed_split_day','eligible','labels_present','two_before_terminal','target_on_third','cancel_on_third','both_on_third','ambiguous_to_horizon','strong_before_terminal','late_before_terminal','late_without_internal_gap','pause_before_terminal']]
const data=new Map()
function fetchBars(coin,tf,block){
 const base=tf==='3m'?'1m':tf
 const key=(block==='older'?'older':'')+coin+base
 if(!data.has(key)){
  const source=JSON.parse(fs.readFileSync(path.join(dir,key+'.json'),'utf8'))
  const b=Object.fromEntries([...('tohlcv')].map(field=>[field,source[field]]))
  const end=stop-(block==='older'?8000*sec[base]:0)
  for(const x of Object.values(b))assert(x.length===8000&&x.every(Number.isFinite),key)
  for(let i=0;i<8000;i++){
   assert.equal(b.t[i],end-(8000-i)*sec[base],key+' timestamp')
   assert(b.v[i]>=0 && b.l[i]>0 && b.h[i]>=Math.max(b.c[i],b.o[i]) && b.l[i]<=Math.min(b.c[i],b.o[i]),key)
  }
  data.set(key,b)
  inputs.push([key,b.t[0],b.t[7999],8000,hash(JSON.stringify(b))])
 }
 return tf==='3m'?make3(data.get(key)):data.get(key)
}
function annotate(b,e){
 const {p,j,B,sign,when,hits}=e
 const eligible=kind=>hits[kind]!=null&&hits[kind]<when
 let labels=[]
 if(eligible('three'))labels.push('three')
 if(eligible('strong'))labels.push('strong')
 if(eligible('back')&&hits.body===2)labels.push('bodyReturn')
 let idx=[]
 for(let i=p;i<=j+5&&idx.length<3;i++){
  if(b.o[i]!==b.c[i]&&Math.min(sign*b.o[i],sign*b.c[i])<B)idx.push(i)
 }
 if(eligible('body')){
   assert.equal(idx[2],j+hits.body)
   if(idx[2]-idx[0]>2)labels.push('pause')
 }
 if(eligible('retry'))labels.push('retry')
 return {...e,day:day(e.t),labels:labels.map(v=>v+'_'+(e.direction>0?'up':'down'))}
}
function collect(tf,block){
 const base=tf==='3m'?'1m':tf, split=stop-8000*sec[base]
 return coins.flatMap(coin=>{
   const b=fetchBars(coin,tf,block)
   const {events}=inspect(b,coin,tf,block)
   const exact=orig(b,coin,tf,block).events
   assert.deepEqual(events.map(({p,j,B,sign,...old})=>old),exact)
   const kept=events.filter(e=>split%86400===0||day(e.t)!==day(split)).map(e=>annotate(b,e))
   const live2=kept.filter(e=>e.hits.two===1&&e.when>1)
   const c3=live2.filter(e=>e.when===2)
   const late=kept.filter(e=>e.hits.late<e.when)
   const has=(e,key)=>e.labels.some(x=>x.startsWith(key+'_'))
   checks.push([tf,block,coin,events.length,events.length-kept.length,kept.length,kept.filter(e=>e.labels.length>0).length,live2.length,
    ...['target','cancel','both'].map(k=>c3.filter(e=>e.terminal===k).length),
    kept.filter(e=>e.terminal==='both').length,kept.filter(e=>has(e,'strong')).length,late.length,late.filter(e=>!has(e,'pause')).length,kept.filter(e=>has(e,'pause')).length])
   return kept
 })
}
function score(pool,basket){
 const events=pool.filter(e=>basket.includes(e.coin))
 const counts=cells.map(k=>new Set(events.filter(e=>e.labels.includes(k)).map(e=>e.day)).size)
 const grade=[counts.filter(x=>x>=1).length,counts.filter(x=>x>=3).length,counts.reduce((a,n)=>a+Math.min(3,n),0)]
 if(basket.length===2)grade.push(Math.min(...basket.map(c=>score(pool,[c]).grade[2])))
 return {name:basket.join('+'),grade,counts}
}
function rank(a,b){
 for(let i=0;i<a.grade.length;i++)if(a.grade[i]!==b.grade[i])return b.grade[i]-a.grade[i]
 return a.name<b.name?-1:a.name>b.name?1:0
}
function checkedInspect(...args) {
 const extended=inspect(...args), base=orig(...args)
 assert.deepEqual(extended.events.map(({p,j,B,sign,...old})=>old),base.events)
 assert.deepEqual(extended.counts,base.counts)
 return extended
}
module.exports={annotate,score,rank,inspect:checkedInspect,cells,day,make3,coins,tfs:Object.keys(sec),csv}
if(require.main===module){
const training=collect('15m','older')
const pairs=coins.flatMap((x,j)=>coins.slice(j+1).map(y=>[x,y]))
const sorted=pairs.map(pair=>score(training,pair)).sort(rank)
const winner=sorted[0].name.split('+')
const ties=sorted.filter(s=>s.grade.join(',')===sorted[0].grade.join(',')).length
const report=[['pair','cells','cells3','capped_days','weaker_cap',...cells],...sorted.map(({name,grade,counts})=>[name,...grade,...counts])]
const save=(name,v)=>fs.writeFileSync(path.join(out,name),csv(v),{flag:'wx'})
if(mode==='train'){
 fs.mkdirSync(out)
 save('choice.csv',report)
 console.log('Locked training choice:',winner.join('+'),'tied pairs:',ties)
} else {
 const saved=fs.readFileSync(path.join(out,'choice.csv'),'utf8').replaceAll('\r\n','\n')
 assert.equal(saved,csv(report),'Selection changed before verification')
 const summary=[['tf','block','basket','cells','cells3','capped_days',...cells]]
 const cases=[['block','coin','cell','C1_open_utc','signal_closed_utc']]
 for(let tf of ['15m','1h','1m','3m'])for(let block of ['older','recent']){
  const pool=tf==='15m'&&block==='older'?training:collect(tf,block)
  for(const basket of [...coins.map(c=>[c]),winner,coins.filter(c=>!winner.includes(c)),coins]){
    const {name,grade,counts}=score(pool,basket)
    summary.push([tf,block,name,...grade.slice(0,3),...counts])
  }
  if(tf==='15m'){
    const chosen=pool.filter(e=>winner.includes(e.coin)).sort((a,b)=>a.t-b.t)
    for(let key of cells){
      const days=new Set()
      for(const e of chosen){
        if(!e.labels.includes(key)||days.has(e.day))continue
        days.add(e.day)
        const type=key.split('_')[0]
        const lag=e.hits[({bodyReturn:'body',pause:'body'})[type]||type]
        assert(lag>0&&lag<e.when)
        cases.push([block,e.coin,key,new Date(e.t*1000).toISOString(),new Date((e.t+sec[tf]*(lag+1))*1000).toISOString()])
        if(days.size===3)break
      }
    }
  }
 }
 assert.equal(inputs.length,31)
 save('coverage.csv',summary)
 save('controls.csv',checks)
 save('windows.csv',inputs)
 save('cases.csv',cases)
 console.log('Checked',inputs.length-1,'files and',checks.length-1,'coin/period blocks')
}
}
