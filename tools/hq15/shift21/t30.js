'use strict'
// Existing open notes only. No grading, no reconstruction of question text.
function audit(inputs, digest) {
  const [srt, first, peer, extra]=inputs
  const check=(b,tag)=>{if(!b) throw Error(tag)}
  function parse(t, width) {
    const rows=t.trimEnd().split('\n').slice(1).map(row=>row.split('\t'))
    check(rows.length===30,'length')
    rows.forEach((r,i)=>check(r.length===width&&r[0]===String(i+1).padStart(2,'0')&&r.every(Boolean),'row'))
    return rows
  }
  function cues(spans) {
    const set=new Set()
    for(const span of spans.split(',')){
      check(/^\d+-\d+$/.test(span),'syntax')
      const [a,b]=span.split('-').map(Number)
      check(a>=1&&a<=b&&b<=2324,'bounds')
      for(let n=a;n<=b;n++){check(!set.has(n),'duplicate'); set.add(n)}
    }
    return [...set].sort((a,b)=>a-b)
  }
  const blocks=srt.trim().split('\n\n')
  check(blocks.length===2324&&blocks.every((s,i)=>s.startsWith((i+1)+'\n')),'SRT')
  const a=parse(first,4), b=parse(peer,3), c=parse(extra,4)
  const count={А:0,Б:0,В:0},groups=[],zero=[],full=[],sub=[],extraOnly=[]
  const log=['id first peer intersection union context context_outside_union']
  for(let i=0;i<a.length;i++){
    const [id,key,span]=a[i]
    check(Object.hasOwn(count,key)&&key===b[i][1],'key')
    count[key]++
    const x=cues(span), y=cues(b[i][2]), z=cues(c[i][1])
    const both=x.filter(n=>y.includes(n)), all=[...new Set(x.concat(y))]
    const add=z.filter(n=>!all.includes(n))
    check(z.some(n=>x.includes(n))&&z.some(n=>y.includes(n)),'detached')
    if(!both.length)zero.push(id)
    if(both.length===y.length)sub.push(id)
    if(both.length===x.length&&both.length===y.length)full.push(id)
    if(add.length)extraOnly.push(id)
    groups.push([x,y,both,all,z,add])
    log.push([id,...groups[i].map(g=>g.length)].join(' '))
  }
  const columns=groups[0].map((_,j)=>groups.flatMap(row=>row[j]))
  log.push('pairs '+columns.map(g=>g.length).join(' '),
           'distinct '+columns.map(g=>new Set(g).size).join(' '),
           'intersection after pooling IDs '+[...new Set(columns[0])].filter(n=>columns[1].includes(n)).length,
           'match '+JSON.stringify(count),'disjoint '+zero.join(' '),
           'peer subset incl equal '+sub.length,'identical '+full.join(' '),
           'context with additions '+extraOnly.join(' '))
  const hashes=["1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c","b569a837697ef43edc7dc273236d5f71d68b04eb0917b6b52a63eb287450ad1e","35c8f40ce3bb0c6de17e2fc25d07195557e763bf89f2acacc94bad3e34edca73","79880402827ace63e080b7f134202f800193bd2f98b0adfabf1326e63bcd4a41"]
  check(inputs.length===hashes.length&&inputs.every((s,i)=>digest(s)===hashes[i]),'version')
  return log.join('\n')+'\n'
}
function run(input, digest) {
  let log=audit(input,digest), rejected=0
  const test=(k,v,expected)=>{
    const x=input.slice()
    x[k]=v
    try { audit(x,digest) } catch(e) {
      if(e.message!==expected)throw e
      rejected++
      return
    }
    throw Error('undetected')
  }
  for(let i=1;i<=30;i++){
    const p=input[2].split('\n'), q=input[3].split('\n')
    const f=p[i].split('\t')
    f[1]=f[1]==='А'?'Б':'А'
    p[i]=f.join('\t')
    test(2,p.join('\n'),'key')
    const data=q[i].split('\t')
    for(const [r,expected] of [['2324-2325','bounds'],['1-1','detached']]){
      data[1]=r
      q[i]=data.join('\t')
      test(3,q.join('\n'),expected)
    }
  }
  test(0,input[0].replace('не обов','це обов'),'version')
  return log+'rejected '+rejected+'\n'
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto')
  const read=f=>fs.readFileSync(f,'utf8')
  const files=['../../hq14/text_first.tsv','../../hq14/text_peer.tsv','t30.tsv']
  const input=[read(process.argv[2]),...files.map(f=>read(path.join(__dirname,f)))]
  process.stdout.write(run(input,s=>crypto.createHash('sha256').update(s).digest('hex')))
}
