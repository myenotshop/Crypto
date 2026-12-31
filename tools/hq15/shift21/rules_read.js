'use strict'
// One entry per nonblank line in both unmodified archive summaries.
const pins=[
  "1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c",
  "48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa",
  "d004f9991205f2484b1c43ff87cc943174ef00e00f965cd8f106f7cbe52ed9e6",
  "b397cc9b99cd5c7c04121b0f6c1313c48920241a354d588b4194066cddc5215d",
  "995102cafed0cf61e71eb86b5f57bc8f34eb43c80d6dcddb054611a8b3c37863",
  "facf32c57ea5f15336c614ece98058b10b42fbef0f9ca107876356f638891d04",
  "0cafe6deedfaddcf1dcad04beb450ace7ea1b5adf89d162e479151f3b2eaee0d",
  "b1556aef1bb075da8ddb94a2a324dafadb2e40b36c64311d53ec5908fe2991da",
  "e06f934f3bdfcdd9b1fc042a9ea88873c3b0927bc77e2d29f2c7bfe2dfe8bdf5",
  "31292c9ad488edb0a440ebe35e1a9f5796873f3b197aa90da4acadb0f5e2bf77"
]
function readback(input,digest){
  const [srt,meta,...books]=input
  const data=books.pop()
  const check=(b,m)=>{if(!b)throw Error(m)}
  const tri=srt.trimEnd().split('\n\n')
  check(tri.length===2324&&tri.every((b,i)=>b.startsWith((i+1)+'\n')),'cue')
  const files=books.map(s=>s.split(/<br>|\n|<\/?p>/).filter(l=>l&&!['#','[','!'].includes(l[0])))
  check(files.map(x=>x.length).join()==='40,14,21,30,25,24,3','book')
  const archive=JSON.parse(meta).summary,baseline=[]
  const raw=data.trimEnd().split('\n').slice(1)
  const log=[],print=(...x)=>log.push(x.join(' '))
  for(const [side,name] of [['A','Codex'],['B','Claude Code']]){
    const txt=archive[name].rules
    let offset=0,total=0,lines=txt.split('\n')
    for(const [i,line] of lines.entries()){
      const end=offset+[...line].length
      if(line){
        baseline.push([side+(i+1),String(offset),String(end),line])
        total++
      }
      offset=end+1
    }
    print(side,'length',[...txt].length,'lines',lines.length,'nonempty',total)
  }
  function evaluate(rows){
    check(rows.length===baseline.length,'count')
    const reads=[new Set(),new Set()],stats={}
    for(const [j,line] of rows.entries()){
      const row=line.split('\t')
      check(row.length===8&&baseline[j].every((v,i)=>v===row[i]),'row')
      const [id,,,quote,kind,writing,speech,note]=row
      check(note&&quote&&kind,'note')
      stats[kind]=(stats[kind]||0)+1
      for(const [i,spans] of [writing,speech].entries()){
        if(spans==='-')continue
        const local=new Set()
        for(const s of spans.split(',')){
          const m=i?/^(\d+)-(\d+)$/.exec(s):/^([1-7])\.(\d+)-(\d+)$/.exec(s)
          check(m,'syntax')
          const key=i?'s':m[1],a=+m.at(-2),b=+m.at(-1)
          check(a>0&&a<=b&&b<=(i?tri.length:files[+key-1].length),'range')
          for(let n=a;n<=b;n++){
            const x=key+'.'+n
            check(!local.has(x),'duplicate')
            local.add(x);reads[i].add(x)
          }
        }
      }
    }
    return [stats,...reads.map(t=>t.size)]
  }
  const [stats,book,spoken]=evaluate(raw)
  check(input.length===pins.length&&input.every((s,i)=>digest(s)===pins[i]),'version')
  let rejected=0
  function reject(rows,where){
    try{evaluate(rows)}catch(e){if(e.message===where){rejected++;return}throw e}
    throw Error('not caught')
  }
  for(const [j,r] of raw.entries()){
    reject(raw.filter((_,k)=>j!==k),'count')
    for(const [idx,value,tag] of [[0,'B0','row'],[1,'-1','row'],[3,'?','row'],[5,'1.1-41','range'],[6,'2325-2325','range']]){
      const row=r.split('\t')
      row[idx]=value
      const copy=raw.slice()
      copy[j]=row.join('\t')
      reject(copy,tag)
    }
  }
  print('distinct written units',book,'distinct cues',spoken)
  print('reading labels',JSON.stringify(stats))
  print('negative controls',rejected)
  print('Checks references and archived line identity, not semantic correctness.')
  return log.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
  const path=require('node:path'),fs=require('node:fs'),crypto=require('node:crypto')
  const [srt,meta,dir]=process.argv.slice(2)
  const names=Array.from({length:7},(_,i)=>path.join(dir,'02.'+(i+1)+'.md'))
  const input=[srt,meta,...names,path.join(__dirname,'rules_read.tsv')].map(f=>fs.readFileSync(f,'utf8'))
  process.stdout.write(readback(input,s=>crypto.createHash('sha256').update(s).digest('hex')))
}
