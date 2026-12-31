'use strict'
// Whole-sentence context is a condition for navigation, not a semantic score.
const {inspect}=require('./edge_citations.js')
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


const files={
 "paired01.tsv": "5de37a9fe6a0f187346aa2c6c9f31f708ef078c8974158d77a62f1e7ba4ea398",
 "paired02.tsv": "15da2f05d5f7f1b52e2851148fbf8abdb31269392bd59b451bef1086dc2eda20",
 "paired03.tsv": "9a7fc0869b0474f7e377ec31c2f4718828104a9bb8651a89c54b260b87a53602",
 "paired04.tsv": "ec9cebf5cb17c6b7bfa3a6439f00f0a3a598292fbd05ab25fd4975c2fc26a0c6",
 "paired05.tsv": "4fb2271d3fefae70e25d393530b67a40eaf881bb8e26b953196af154bb3a5c97",
 "remaining_a.tsv": "420762c019818288322e6ae1b555096588f5c2bdba28b4cdec16e354c4228ee1",
 "remaining_b.tsv": "c49966bb0db2e8ec68dec21a9759dbd31d36a2bd99b36aefb506b20435cd5455"
}
const bytes=s=>{let n=s.length;for(let i=0;i<s.length;i++){let c=s.charCodeAt(i);if(c>127){n+=c<2048?1:2;if(c>=55296&&c<56320&&s.charCodeAt(i+1)>=56320&&s.charCodeAt(i+1)<57344)i++}}return n}
const check=(test,s)=>{if(!test)throw Error(s)}
function solve(intervals,weights,byBytes){
  const cmp=(a,b)=>byBytes?a.cost-b.cost||a.ids.length-b.ids.length:a.ids.length-b.ids.length||a.cost-b.cost
  const end=weights.length,ordered=intervals.slice().sort((a,b)=>a[1]-b[1]||a[0]-b[0]),memo=[]
  const add=(row,i)=>({cost:row.cost+weights[i],ids:[i,...row.ids]})
  const blank={cost:0,ids:[]}
  function best(prev){
    if(memo[prev])return memo[prev]
    const first=ordered.find(([l])=>l>prev)
    if(!first)return blank
    const [l,r]=first
    let win
    for(let j=l;j<=r;j++){
      const option=add(best(j),j)
      if(!win||cmp(option,win)<0)win=option
    }
    return memo[prev]=win
  }
  const answer=best(0)
  // Separate increasing-path solution. No skipped interval may fit strictly between successive stops.
  const d=[blank]
  for(let j=1;j<=end;j++){
    const min=intervals.reduce((n,[l,r])=>r<j?Math.max(l,n):n,0)
    let path
    for(let i=min;i<j;i++)if(d[i]&&(!path||cmp(d[i],path)<0))path=d[i]
    if(path)d[j]=j===end?path:add(path,j)
  }
  check(d[end]&&cmp(answer,d[end])===0,'independent cost check')
  for(const [l,r]of intervals)check(answer.ids.some(i=>i>=l&&i<=r),'uncovered')
  return answer
}
function controls(){
  // Every subset of the 10 intervals on 1..4. Compare both criteria with brute force.
  let tests=0
  const all=[]
  for(let i=1;i<=4;i++)for(let j=i;j<=4;j++)all.push([i,j])
  for(let mask=0;mask<1<<all.length;mask++){
    const intervals=all.filter((p,j)=>mask>>j&1)
    for(const weights of [[0,1,1,1,1],[0,0,3,0,5],[0,1,10,2,7]]){
      let minCost=Infinity,minSize=Infinity
      for(let n=0;n<16;n++){
        const ids=[1,2,3,4].filter(i=>n>>(i-1)&1)
        if(!intervals.every(([l,r])=>ids.some(i=>i>=l&&i<=r)))continue
        const cost=ids.reduce((m,i)=>m+weights[i],0)
        minCost=Math.min(minCost,cost*5+ids.length)
        minSize=Math.min(minSize,ids.length*21+cost)
      }
      const a=solve(intervals,weights,true),b=solve(intervals,weights,false)
      check(a.cost*5+a.ids.length===minCost&&b.ids.length*21+b.cost===minSize,'enumeration')
      tests+=2
    }
  }
  check(bytes('aé中𐍈')===10,'UTF-8')
  return tests
}
function analyze(srt,local,read,digest){
  const edge=inspect(srt,read,digest),parts=frozen(read,digest)
  check(edge.stats.phraseHash==='57cc1e28eb9790c32eec68028112eee141a4e3ff79fca35201c4171e41cf1c69','phrases')
  check(edge.stats.rowsHash==='0ddac32bae3acdb7132c084314a67b6fb963c73e6e60eec9ef15dc50e42f0dbc','rows')
  const names=['Codex','Claude Code']
  const lengths=[[],...parts.map(p=>names.map(k=>bytes(JSON.stringify(p[k]))))]
  const owner=[0]
  parts.forEach((p,j)=>{for(const n of p.Codex.lines){check(owner.length===n,'lines');owner.push(j+1)}})
  const earlier=[new Set(),new Set()],extra=new Set()
  for(const [f,hash]of Object.entries(files)){
    const t=local(f)
    check(t&&digest(t)===hash,f)
    for(const row of t.trimEnd().split('\n').slice(1)){
      const s=row.split('\t')
      if(f.startsWith('paired')){
        earlier[0].add(parseInt(s[3],10))
        earlier[1].add(parseInt(s[5],10))
      }else extra.add(+s[3])
    }
  }
  const both=earlier.map(x=>new Set([...x,...extra]))
  const phrases=edge.phrases.trimEnd().split('\n').slice(1).map(row=>{
    const key=row.split('\t')[0],z=edge.resolve(key),opts=z.parts
    check(opts.every((n,i)=>n===opts[0]+i),'interval')
    const nums=[...new Set(z.items.map(t=>t.q))].sort((a,b)=>a-b)
    const own=[...new Set(nums.map(n=>owner[n]))]
    check(own.every(i=>opts.includes(i)),'owner context')
    return {key,nums,opts,own}
  })
  const required=[...new Set(phrases.flatMap(p=>p.own))].sort((a,b)=>a-b)
  const info={},table=['sentence\tnumbers\town\tpossible\tminimum_count\tminimum_bytes\tafter137\tafter195']
  const intervals=phrases.map(p=>[p.opts[0],p.opts.at(-1)])
  const run=(key,have,byBytes)=>{
    const missing=i=>[0,1].filter(j=>!have[j].has(i))
    const cost=lengths.map((pair,i)=>i?missing(i).reduce((s,j)=>s+pair[j],0):0)
    const active=phrases.filter(p=>p.opts.every(i=>cost[i]>0))
    const {cost:amount,ids}=solve(intervals,cost,byBytes)
    const extra=ids.filter(i=>cost[i])
    check(amount===extra.reduce((s,i)=>s+cost[i],0),'cost')
    const own=required.filter(i=>cost[i])
    info[key]={prior:have.map(v=>v.size),missing:active.length,
      newParts:extra.length,newAnswers:extra.reduce((s,i)=>s+missing(i).length,0),bytes:amount,selected:ids.length,
      ownMissing:phrases.filter(p=>p.own.some(i=>cost[i])).length,ownParts:own.length,
      ownAnswers:own.reduce((s,i)=>s+missing(i).length,0),ownBytes:own.reduce((s,i)=>s+cost[i],0)}
    if(have[0].size)info[key].add=extra
    return phrases.map(p=>ids.find(i=>p.opts.includes(i)))
  }
  const fresh=[new Set(),new Set()]
  const routes=[run('count',fresh,false),run('bytes',fresh,true),run('after137',earlier,true),run('after195',both,true)]
  const split=phrases.filter(p=>p.own.length>1).map(p=>p.key)
  let switched=0
  phrases.forEach(({key,nums,opts,own},j)=>{
    const selected=routes.map(r=>r[j])
    check(selected.every(i=>opts.includes(i)),'route')
    if(selected[0]!==selected[1])switched++
    table.push([key,nums,own,opts,...selected].join('\t'))
  })
  const report=table.join('\n')+'\n'
  const stats={controls:controls(),count:phrases.length,split,owners:required.length,switched,info,hash:digest(report)}
  return {stats,report}
}
module.exports={solve,analyze}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2),file=f=>fs.readFileSync(f,'utf8')
 const r=analyze(file(srt),f=>file(path.join(__dirname,f)),f=>file(f==='meta.json'?meta:path.join(chunks,f)),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(mode==='table'?r.report:JSON.stringify(r.stats,null,2)+'\n')
}
