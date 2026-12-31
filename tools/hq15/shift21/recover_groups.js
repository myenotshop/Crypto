'use strict'
// Two demonstrations of group stability and ordinal drift.
// Changes are in memory only. Neither scenario supplies or grades an answer.
function audit(srt,read,table,reader,digest,lib,tracer){
  const {check,context,frozen,material}=lib
  check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
  check(digest(table)==='61affee27a2690a69d51f438d0002d3dc855c47245c9dc24f70ad3c76f946837','cases')
  check(digest(reader)==='bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7','reader')
  const src=frozen(read,digest),d=context(srt,src)
  const {g,results,query}=material(d,table)
  const shots=src.flatMap(p=>p.Codex.shown)
  const printout=[],print=(...x)=>printout.push(x.join(' '))
  const keys=['Codex','Claude Code']
  const serial=x=>JSON.stringify(x)
  const size=x=>[...serial(x)].length
  const note=({first,last,gaps,observations,rules})=>({first,gaps,last,observations,rules})
  const old=keys.map(key=>src.map(p=>note(p[key])))
  const lengths=old.map(v=>v.map(size))
  const base=d.starts.map((p,i)=>{
    const end=d.starts[i+1]??shots.length,ids=src[i].Codex.lines
    const windows=d.rows.slice(1).filter(({l,r})=>l<=shots[end-1][1]+30000&&r>=shots[p][1]-30000).map(z=>z.n)
    const from=src.slice(0,i).reduce((a,b)=>a+b.Codex.lines.length,1)
    const l=Math.max(1,Math.min(windows[0]??2324,from-1))
    const h=Math.min(2324,Math.max(windows.at(-1)??1,from+ids.length))
    return {p,end,ids,l,h}
  })
  check(base.reduce((a,b)=>a+b.h-b.l+1,0)===10588,'scope')
  const index=new Map(base.map((b,i)=>[b.p,i]))
  // Same shot list, SRT timestamps and numbering. Any different bounds,
  // member list or occurrence of the edited cue disqualifies a former input.
  function project(plan,n){
    return plan.bounds.map((start,i)=>{
      const j=index.get(start),b=base[j]
      if(!b||b.end!==(plan.bounds[i+1]??shots.length))return -1
      if(serial(plan.members[i])!==serial(b.ids)||b.l<=n&&n<=b.h)return -1
      return j
    })
  }
  function sum(v){return v.reduce((x,y)=>x+y,0)}
  function maxWindow(lens){
    let max=0
    for(let i=0;i<lens.length;i++)max=Math.max(max,sum(lens.slice(i,i+10)))
    return max
  }
  function groups(lens){
    const parts=[]
    let current=[],s=0
    for(const [i,n] of lens.entries()){
      if(current.length&&(s+n>52000||current.length>=10)){
        parts.push(current)
        current=[];s=0
      }
      current.push(i);s+=n
    }
    if(current.length)parts.push(current)
    return parts
  }
  const original=groups(lengths[0])
  const byId=new Map(original.map((v,i)=>[v.join(),i]))
  check(serial(original)===serial(groups(lengths[1]))&&byId.size===38,'base')
  print('max length of any ten consecutive positions A B',...lengths.map(maxWindow))
  function report(map,lens){
    const batch=groups(lens)
    const back=batch.map(v=>byId.get(v.map(j=>map[j]).join())??-1)
    return {batch,back,exact:back.filter(j=>j>=0).length,stable:back.filter((j,i)=>j===i).length}
  }
  const tableOut=['cue\told_from\told_through\tdelta\tmatching_parts\tmatching_same_ordinal\tmatching_groups\tgroups_same_ordinal']
  const stats={}
  let example,peak=[0,0]
  for(const {n,part,worst} of results){
    const [w,last]=worst
    const {now}=tracer.realize(d,g,query,n,w,last,true,lib)
    const map=project(now,n),delta=map.length-src.length
    const matches=map.filter(j=>j>=0).length
    const aligned=map.filter((j,i)=>i===j).length
    let expected
    for(const [k,v] of lengths.entries()){
      const lens=map.map(j=>j<0?3000:v[j])
      peak[k]=Math.max(peak[k],maxWindow(lens))
      const cur=report(map,lens)
      check(cur.batch.length===38&&cur.batch.every((b,i)=>b.length===(i===37?8+delta:10)),'group count')
      if(k)check(serial(expected)===serial(cur),'both sides')
      expected=cur
    }
    const {exact,stable}=expected
    check(exact===stable,'constant width')
    const prefix=Math.floor(map.findIndex(j=>j<0)/10)
    if(delta)check(exact===prefix,'suffix')
    tableOut.push([n,part,last,delta,matches,aligned,exact,stable].join('\t'))
    const counts=stats[delta]??={examples:0,aligned:0,parts:0,sameGroups:0}
    counts.examples++;counts.aligned+=aligned;counts.parts+=matches;counts.sameGroups+=exact
    if(n===1233)example={now,map,short:expected}
  }
  check(peak.every(v=>v<=52000),'size')
  print('peak after 3000-character mock replacements',...peak)
  print('projections by delta',JSON.stringify(stats))
  const {now,map,short}=example
  const changed=map.flatMap((v,i)=>v<0?[i+1]:[])
  print('1233 replaced positions',changed.join(','))
  check(changed.join()==='194,195,196,197,198,199,200,201,202,203','1233')
  function dummy(j,target){
    const first=shots[now.bounds[j]][0],last=shots[now.bounds[j+1]][0]-1
    const row=note({first,last,rules:'',observations:'',gaps:'\nНет проверяемой связи SRT с кадром в этой части.'})
    const available=target-size(row)
    for(const [i,f] of ['rules','observations','gaps'].entries()){
      row[f]='т'.repeat(Math.floor((available+i)/3))+row[f]
      check(row[f].length<=4200,'field')
    }
    check(size(row)===target,'body')
    return row
  }
  for(const [k,items] of old.entries()){
    const oldGroups=original.map(z=>serial(z.map(j=>items[j])))
    for(const option of [0,1]){
      const rows=map.map((j,i)=>j>=0?items[j]:dummy(i,!option?3000:i<197?9000:i<201?12200:4000))
      const result=report(map,rows.map(size))
      const exact=result.batch.map(z=>oldGroups.indexOf(serial(z.map(j=>rows[j]))))
      check(exact.join()===result.back.join(),'byte match')
      check(result.exact===(option?36:19)&&result.stable===19,'recovered')
      check(!option||result.batch.slice(19,22).map(v=>v.length).join()==='7,4,10','alignment')
      print(keys[k],option?'varied':'short','groups',result.batch.length,'same',result.exact,'same ordinal',result.stable,
            'original group numbers from 20',exact.slice(19).map(x=>x<0?'-':x+1).join(','))
      if(option){
        const formerlyEqual=result.batch[22].map(j=>rows[j])
        const altered=formerlyEqual.map(r=>({...r}))
        altered[0].rules='!'+altered[0].rules.slice(1)
        check(size(altered)===size(formerlyEqual)&&!oldGroups.includes(serial(altered)),'same length control')
        check(!oldGroups.includes(serial(formerlyEqual.slice().reverse())),'order control')
      }
    }
  }
  print('Only complete groups of projected text. Exact content is necessary, not proof of identity, safety, or cache availability.')
  return [printout.join('\n')+'\n',tableOut.join('\n')+'\n']
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [srt,meta,chunks,reader,mode]=process.argv.slice(2)
  const read=f=>fs.readFileSync(f,'utf8')
  const out=audit(read(srt),f=>read(f==='meta.json'?meta:path.join(chunks,f)),read(path.join(__dirname,'second_split.tsv')),
    read(reader),s=>crypto.createHash('sha256').update(s).digest('hex'),require('./first_return.js'),require('./trace_cases.js'))
  process.stdout.write(out[mode==='table'?1:0])
}
