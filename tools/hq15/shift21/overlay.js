'use strict'
// Original case selection from review_index.js, then an independent traversal of dependencies.
const tables={
  "../../hq14/accept.tsv": "de0ecfb15b234342982c87f9472607f55841d502cd5ad34cdd008dc3ef457dc3",
  "../../hq14/skills_l1.tsv": "b3b6dc0112b0cfe690519eb6849aa44771ffec941f31a8ac1e6832eef01abb29",
  "skill_context.tsv": "e7b0fd84c5103c1501add220a24ff9847ef81a2b5c1c4c8113330cce07506310",
  "remaining.tsv": "c47d9d013edeab224b6e8af17ac9a7a96f3b29d9ccede5d13c0056dd202da9ba",
  "t30.tsv": "79880402827ace63e080b7f134202f800193bd2f98b0adfabf1326e63bcd4a41",
  "../../hq14/text_first.tsv": "b569a837697ef43edc7dc273236d5f71d68b04eb0917b6b52a63eb287450ad1e",
  "../../hq14/text_peer.tsv": "35c8f40ce3bb0c6de17e2fc25d07195557e763bf89f2acacc94bad3e34edca73",
  "annotations.tsv": "5ac0e5ad8b7614c00b6c3dbb2b1c1260a76c1c7e8a012900d978af2735517d41",
  "exceptions.tsv": "9161c8301d75a7281894d1469c1471564d36b728f8cae8bf609d04f6070f1698"
}
const check=(ok,why)=>{if(!ok)throw Error(why)}
const equal=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
function getCases(read,digest){
  const data=Object.entries(tables).map(([f,h])=>{
    const t=read(f)
    check(digest(t)===h,'TSV version')
    return t.trimEnd().split('\n').slice(1).map(r=>r.split('\t'))
  })
  const [episodes,skills,supplements,residuals,notes,first,peer,early,late]=data
  const list=[], keys=['A','B']
  function add(source,row,specs,sides=keys) {
    const id=source+row[0]
    const groups=specs.map(s=>s==='-'?[]:s.split(',').map(x=>{
      const [l,r=l]=x.split(/[-–]/).map(Number)
      check(Number.isInteger(l)&&Number.isInteger(r)&&l>0&&l<=r&&r<=2324,'span')
      return [l,r]
    }))
    const ids=new Set()
    for(const [a,b] of groups.flat())for(let n=a;n<=b;n++)ids.add(n)
    const selected=[...ids].sort((a,b)=>a-b)
    const holes=[]
    for(let i=1;i<selected.length;i++)
      if(selected[i]-selected[i-1]>1)holes.push([selected[i-1]+1,selected[i]-1])
    check(selected.length>0,'empty selection')
    for(const side of sides)list.push({source,id,side,row,groups,selected,holes})
  }
  for(let r of episodes)add('episode',r,[r[1]])
  for(let r of residuals)add('residual',r,[r[3]])
  skills.forEach((r,i)=>{
    const t=supplements[i]
    check(r[0]===t[0],'skill')
    add('skill',r.concat(t),[r[5],t[3],t[4]])
    check(list.at(-1).selected.length===Number(t.at(-1)),'skill size')
  })
  notes.forEach((r,i)=>{
    check(r[0]===first[i][0]&&r[0]===peer[i][0],'T30')
    add('text',r.concat(first[i],peer[i]),[r[1],first[i][2],peer[i][2]])
  })
  for(let r of early.concat(late))add('comment',r,[r[6],r[7]],[r[1]])
  check(list.length===450&&new Set(list.map(t=>t.side+t.id)).size===450,'identity')
  return list
}

function study(srt,read,tab,edits,digest,lib){
  const parts=lib.frozen(read,digest)
  check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
  check(digest(edits)==='1520289adc124ef667649956ba704431ba7ec52972816cf5975a52d792d423fe','errata')
  const rows=lib.context(srt,parts).rows.slice(1)
  const amendments=edits.trimEnd().split('\n').slice(1).map(line=>{
    const [id,old,proposed,frames,basis]=line.split('\t')
    check(rows[id-1].word.split(old).length===2&&basis.length>0,'locator')
    return {n:+id,old,proposed,frames,basis}
  })
  const cases=getCases(tab,digest),log=[],print=(...x)=>log.push(x.join(' '))
  const table=['side\tcase\tselected\tdirect_corrections\tcontext_only_corrections\tparts_involved']
  let pos=1
  const ranges=parts.map(({Codex:a},i)=>{
    const lo=pos,hi=lo+a.lines.length
    const shots=a.shown
    const ids=rows.filter(({n,l,r})=>n>=lo-1&&n<=hi||n<lo&&r>=shots[0][1]-30000||n>=hi&&l<=shots.at(-1)[1]+30000).map(z=>z.n)
    pos=hi
    check(ids.at(-1)-ids[0]===ids.length-1,'window')
    return ids
  })
  check(pos===2325&&ranges.flat().length===10588,'volume')
  const used=cases.map(({groups})=>{
    const out=[]
    for(const [i,v] of ranges.entries())if(groups.some(g=>g.some(([l,h])=>v[0]<=h&&l<=v.at(-1))))out.push(i+1)
    return out
  })
  const actual=cases.map((t,i)=>new Set(used[i].flatMap(k=>ranges[k-1])))
  const depends=Array.from({length:2325},()=>new Set())
  for(const [i,t] of cases.entries())for(const k of used[i])for(const n of ranges[k-1])depends[n].add(i)
  const lists=cases.map(t=>t.selected)
  // Validate exact case order and contents against the old dictionary checksum.
  const cues=new Map(),bodies=new Map(),index=[]
  const raw=srt.trimEnd().split('\n\n')
  for(const [i,t] of cases.entries()){
    for(const n of t.selected)cues.set(n,raw[n-1])
    const ids=used[i].map(k=>t.side+k)
    for(const k of used[i]){
      const id=t.side+k,w=ranges[k-1]
      bodies.set(id,[id,[w[0],w.at(-1)],parts[k-1][t.side==='A'?'Codex':'Claude Code']])
    }
    index.push([t,ids])
  }
  const body=JSON.stringify({cues:[...cues],bodies:[...bodies],index})
  check(digest(body)==='f6279a7d9c4e5dff4685daf8c8427e12a3cd53090646ab38758559a961559d72','index')
  const paths=cases.map(t=>t.side+'/'+t.id)
  const ptr=(i,n)=>used[i].filter(k=>ranges[k-1].includes(n))
  function make(items){
    const rev=new Map()
    for(const a of items)for(const i of depends[a.n]){
      if(!rev.has(i))rev.set(i,[])
      rev.get(i).push({item:a,role:lists[i].includes(a.n)?'selected':'context',parts:ptr(i,a.n)})
    }
    return [...rev].sort(([a],[b])=>a-b).map(([i,notes])=>[paths[i],notes])
  }
  // Independent expansion via address ranges for every case and each edit.
  function expected(items){
    return cases.flatMap((task,i)=>{
      const marks=[]
      for(const item of items){
        const n=item.n,via=[]
        for(const k of used[i]){
          const [,bounds]=bodies.get(task.side+k)
          if(bounds[0]<=n&&n<=bounds[1])via.push(k)
        }
        const direct=task.groups.flat().some(([l,h])=>l<=n&&n<=h)
        check(!direct||via.length,'orphan')
        if(via.length)marks.push({item,role:direct?'selected':'context',parts:via})
      }
      return marks.length?[[paths[i],marks]]:[]
    })
  }
  print('cues / direct cases / indirect only / combined / unaffected')
  for(let mask=0;mask<8;mask++){
    const items=amendments.filter((a,j)=>mask&(1<<j))
    const notes=make(items),direct=notes.filter(([,v])=>v.some(a=>a.role==='selected')).length
    check(equal(notes,expected(items)),'overlay')
    print(items.map(a=>a.n).join(',')||'-',direct,notes.length-direct,notes.length,450-notes.length)
  }
  const targets=make(amendments),ref=expected(amendments)
  const byPath=new Map(targets)
  const stats=new Map()
  for(const [i,t] of cases.entries()){
    if(!stats.has(t.source))stats.set(t.source,[0,0,0,0])
    const counts=stats.get(t.source)
    counts[0]++
    const marks=byPath.get(paths[i])||[]
    const direct=marks.filter(a=>a.role==='selected'),via=marks.filter(a=>a.role==='context')
    counts[direct.length?1:via.length?2:3]++
    table.push([t.side,t.id,t.selected.length,direct.map(a=>a.item.n).join(',')||'-',via.map(a=>a.item.n).join(',')||'-',
      marks.map(a=>a.item.n+'='+a.parts.join(',')).join('|')||'-'].join('\t'))
  }
  print('set / all / direct / indirect only / unaffected')
  for(const [source,n] of stats)print(source,...n)
  print('indirect only',...targets.filter(([,v])=>v.every(a=>a.role==='context')).map(([id])=>id))
  const byCount=[]
  for(let n=1;n<=2324;n++){
    const reference=actual.flatMap((s,i)=>s.has(n)?[i]:[])
    check(equal(reference,[...depends[n]]),'reverse')
    const direct=lists.filter(z=>z.includes(n)).length
    byCount.push([n,direct,reference.length-direct,reference.length])
  }
  for(const [label,j] of [['direct',1],['indirect',2],['combined',3]]){
    const order=byCount.map(x=>x[j]).sort((a,b)=>a-b)
    print(label,'min lower_median max',order[0],order[1161],order.at(-1),'max at',...byCount.filter(x=>x[j]===order.at(-1)).map(x=>x[0]))
  }
  let rejected=0
  const fail=fn=>{
    const changed=JSON.parse(JSON.stringify(targets))
    fn(changed)
    check(!equal(changed,ref),'mutant')
    rejected++
  }
  for(let i=0;i<targets.length;i++){
    fail(x=>x.splice(i,1))
    fail(x=>x[i][0]=(x[i][0][0]==='A'?'B':'A')+x[i][0].slice(1))
    for(let k=0;k<targets[i][1].length;k++){
      fail(x=>x[i][1][k].parts.pop())
      fail(x=>x[i][1][k].item.proposed+='!')
      fail(x=>x[i][1][k].role=x[i][1][k].role==='context'?'selected':'context')
    }
  }
  fail(x=>x.push(x[0]))
  fail(x=>x.reverse())
  print('direction checks',byCount.length,'overlay cases',targets.length,'references',targets.flatMap(x=>x[1]).length,'rejected',rejected)
  print('Only address dependencies, no rewrite or content approval.')
  return [log.join('\n')+'\n',table.join('\n')+'\n']
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [srt,meta,chunks,mode]=process.argv.slice(2)
  const read=f=>fs.readFileSync(f,'utf8'),tab=f=>read(path.join(__dirname,f))
  const out=study(read(srt),f=>read(f==='meta.json'?meta:path.join(chunks,f)),tab,tab('../../hq14/l1_corrections.tsv'),
    s=>crypto.createHash('sha256').update(s).digest('hex'),require('./first_return.js'))
  process.stdout.write(out[mode==='table'?1:0])
}
