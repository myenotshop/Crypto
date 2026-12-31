'use strict'
// Infer compatible group sizes, without attributing generation history to a heading.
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


function run(read,digest,inputs){
  const check=(b,msg)=>{if(!b)throw Error(msg)}
  const pins=["bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7","8915707ac3c23d3b1cd7c5413ff7a8a76fda96f03ca419b469c966aa829c8145","ed11faf739c9c416b698796be4aa69906eea1b38525473e8f11dc90433c7584b"]
  check(inputs.every((x,i)=>digest(x)===pins[i])&&inputs.length===3,'versions')
  const [code,roll,thresholds]=inputs
  const parts=frozen(read,digest).map(row=>row['Claude Code'])
  const summary=JSON.parse(read('meta.json')).summary['Claude Code']
  check(roll.includes('B archived summary timestamps by level 38 + 5 + 1'),'levels')
  for(const test of ['size+n>52000 or len(batch)>=10','if len(batch)==1:return batch[0]','len(checked[field])>4200','batch,[],'])check(code.includes(test),'reader')
  const printout=[],print=(...x)=>printout.push(x.join(' '))
  const note=({first,last,observations,rules,gaps})=>({first,last,observations,rules,gaps})
  const size=x=>[...JSON.stringify(x)].length
  const group=rows=>{
    const list=[]
    let batch=[],total=0
    for(const row of rows){
      const n=size(row)
      if(batch.length&&(batch.length>=10||total+n>52000)){list.push(batch);batch=[];total=0}
      batch.push(row)
      total+=n
    }
    return batch.length?list.concat([batch]):list
  }
  const lower=group(parts.map(note))
  check(lower.length===38&&lower.every((v,i)=>v.length===(i===37?8:10)),'lower groups')
  const getCuts=text=>{
    const top=[...text.matchAll(/^(\d+)\) (\d+)–(\d+) /gm)].map(m=>m.slice(1).map(Number))
    let previous=-1
    check(top.length===5,'number')
    return top.map(([id,l,r],i)=>{
      check(id===i+1&&previous+1===l,'continuity')
      previous=r
      const j=lower.findIndex(batch=>batch.at(-1).last===r)
      check(j>=0&&(i<4||r===411613),'alignment')
      return j+1
    })
  }
  const cuts=getCuts(summary.observations)
  const sizes=cuts.map((t,i)=>t-(cuts[i-1]||0))
  print('lower counts',lower.length,'end ordinals',...cuts,'lengths',...sizes)
  for(const j of cuts.slice(0,4)){
    const left=lower[j-1].at(-1),right=lower[j][0]
    check(left.last+1===right.first,'split')
    print('cut',j*10,left.last,right.first,'last/first shown',parts[10*j-1].shown.at(-1)[0],
      parts[10*j].shown[0][0],'first zoom',Math.min(...parts[10*j].zoom))
  }
  // Assume only that each of the first four displayed cuts coincides with a roll boundary.
  const candidates=[]
  let all=0
  function enumerate(prefix,sum){
    if(prefix.length<5){
      for(let n=2;n<=10;n++)if(sum+n<=38)enumerate(prefix.concat(n),sum+n)
      return
    }
    if(sum!==37&&sum!==38)return
    all++
    const sizes=sum===37?prefix.concat(1):prefix
    const ends=sizes.map((_,i)=>sizes.slice(0,i+1).reduce((a,b)=>a+b,0))
    if(cuts.every(c=>ends.includes(c)))candidates.push(sizes)
  }
  enumerate([],0)
  check(all===3675&&candidates.length===2,'variants')
  function mock(lo,hi,n){
    const row={first:lower[lo][0].first,last:lower[hi-1].at(-1).last,observations:'',rules:'',gaps:''}
    const budget=n-size(row)
    for(const [j,k] of ['observations','rules','gaps'].entries()){
      const length=Math.floor((budget+j)/3),quotes=Math.max(0,length-4200)
      row[k]='x'.repeat(length-2*quotes)+'"'.repeat(quotes)
      check(row[k].length>0&&row[k].length<=4200,'field')
    }
    check(size(row)===n,'JSON')
    return row
  }
  for(const shape of candidates){
    const rows=[],next=[]
    for(const width of shape){
      const start=rows.length
      for(let s=0;s<width;s++)rows.push(mock(start+s,start+s+1,start>=35?(shape.length===6?[17334,17334,17333][start+s-35]:6000):Math.floor(50000/width)))
      next.push(width===1?rows.at(-1):mock(start,rows.length,5000))
    }
    check(group(rows).map(x=>x.length).join()===shape.join()&&group(next).length===1,'greedy witness')
    const needs=shape.slice(0,5).map((v,i)=>Math.min(38,shape.slice(0,i+1).reduce((x,y)=>x+y,0)+Number(v<10)))
    check(needs[3]===36,'readiness')
    const escaped=(JSON.stringify(rows).match(/\\"/g)||[]).length
    check(escaped===(shape.length===6?13994:0),'expansion')
    print('shape',shape.join('+'),'need',needs.join(','),'quotes',escaped)
  }
  check(thresholds.includes('fourth ready at 35 36 count 239 first pass ns 55398841300'),'previous sensitivity')
  print('conditional f from existing trace s',55.3988413)
  const bare=lower.slice(-3).map(g=>size({first:g[0].first,last:g.at(-1).last,observations:'',rules:'',gaps:''}))
  const space=bare.reduce((a,b)=>a+b)+3*3*4200
  print('last three max without expansion',space,'at least this many extra serialized characters for carry',52001-space)
  // Counterexample to identifying the history from the visible endpoints alone.
  const uniform=Array.from({length:38},(_,j)=>mock(j,j+1,6200))
  const different=group(uniform).map(x=>x.length)
  check(different.join()==='8,8,8,8,6','control')
  print('other shape with same counts if text headings are independent',different.join('+'))
  let rejects=0
  for(const end of cuts.slice(0,-1)){
    const left=lower[end-1].at(-1).last
    for(const delta of [-1,1]){
      const edited=summary.observations.replace('–'+left+' ','–'+(left+delta)+' ').replace(') '+(left+1)+' ',') '+(left+1+delta)+' ')
      try{getCuts(edited)}catch(e){if(e.message==='alignment'){rejects++;continue}throw e}
      throw Error('moved heading')
    }
  }
  print('rejected aligned-neighbor edits',rejects)
  print('Titles are output text. There is no receipt for which upper split was used.')
  return printout.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [meta,chunks,code]=process.argv.slice(2)
  const read=f=>fs.readFileSync(f,'utf8')
  process.stdout.write(run(f=>read(f==='meta.json'?meta:path.join(chunks,f)),
    s=>crypto.createHash('sha256').update(s).digest('hex'),
    [read(code),...['roll.txt','thresholds.txt'].map(f=>read(path.join(__dirname,f)))]))
}
