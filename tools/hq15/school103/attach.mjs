// Read-only crosswalk. Never imports or runs lesson files.
import {readFileSync} from 'node:fs'
import {strict as check} from 'node:assert'
const read=p=>readFileSync(new URL(p,import.meta.url),'utf8')
const tab=s=>s.trimEnd().split('\n').slice(1).map(l=>l.split('\t'))
const source=['routes.tsv','../school103g/speech.tsv','restore.md','text-cues.tsv'].map(read)
function build([a,b,notes,d]){
  const prior=tab(a),cards=tab(b),clock=tab(d)
  for(const t of [prior,cards,clock])check.equal(t.length,2324)
  const out=['SRT\tмс\tкарточка\tопора\tпояснение_от\tстатус'],index=new Map(),pages=new Map()
  const extra=[],kept=[],all=new Set(),delta=new Set()
  for(const p of notes.split('<a id="x').slice(1)){
    const first=Number(p.split('"')[0])
    check.ok(!pages.has(first))
    pages.set(first,0)
    for(const m of p.matchAll(/\[(\d+)\]\(guide\.md#r(\d+)\) → (\d+)(?:–(\d+))?/g)){
      check.equal(m[1],m[2])
      for(let n=+m[3];n<=+(m[4]||m[3]);n++){
        const key=n+'/'+m[1]
        check.ok(!index.has(key))
        index.set(key,first)
      }
    }
  }
  check.equal(index.size,307)
  check.equal(pages.size,23)
  let base=0
  for(const [i,[id,t,,refs,,,,,,group]] of prior.entries()){
    const [k,u,v,,main]=cards[i],row=clock[i]
    check.deepEqual([id,t,k,u,v,main],[String(i+1),row[1],row[0],row[1],row[2],row[8]])
    const set=new Set(main==='-'?[]:main.split(','))
    const listed=new Set()
    for(const c of set){
      base++
      all.add(id+'/'+c)
      if(!refs.split(' ').some(x=>x.startsWith(c+'=')&&x.includes('М')))delta.add(id+'/'+c)
    }
    if(refs==='-')continue
    for(const item of refs.split(' ')){
      const [c,flags]=item.split('=')
      check.ok(!listed.has(c))
      listed.add(c)
      if(flags.includes('М'))check.ok(set.has(c))
      if(flags.includes('М')||!/[ЧП]/.test(flags))continue
      const key=id+'/'+c,first=index.get(key)
      check.equal(first,Number(group))
      pages.set(first,pages.get(first)+1)
      index.delete(key)
      const done=set.has(c)
      if(done)kept.push(key)
      else extra.push(key)
      out.push([id,t,c,flags,group,done?'103Г':'дополнение'].join('\t'))
    }
  }
  check.equal(base,2669)
  check.equal(all.size,2669)
  check.equal(delta.size,20)
  check.ok([...pages.values()].every(n=>n>0))
  check.equal(index.size,0)
  check.deepEqual(kept,[1035,1036,1037,1038,1491,1492,1493,1494,1495,1496].map(n=>n+'/69'))
  check.equal(extra.length,297)
  check.equal(new Set([...all,...extra]).size,2966)
  const links=new Set(extra)
  for(const [c,start,end] of [[67,1491,1496],[67,1532,1535],[48,1475,1482],[48,1497,1500],[48,1536,1539],[62,1078,1098],[62,1526,1530],[64,1092,1104],[64,1135,1144],[69,786,798],[69,850,861]]){
    for(let n=start;n<=end;n++)check.ok(links.has(n+'/'+c))
  }
  const refs=['# Л1 · Ссылки для чтения по 89 карточкам',
    '[Основная карта](../school103g/README.md) · [Все добавления](additions.tsv) · [Исходные пояснения](restore.md) · [Ограничения](review-e.md)',
    'Основная карта содержит 2669 пар. У 307 прежних добавлений 10 уже есть в ней. Здесь ещё 297 доступны рядом с картой. Всего 2966 разных пар. Это навигация по репликам. Пояснение может содержать вопрос или исключение. Оно не становится новым правилом курса.',
    '| Карточка и пояснение | В карте 103Г | Дополнительные реплики по пояснениям |','|---|---:|---|']
  const compact=ns=>{
    const intervals=[]
    for(const n of ns){
      if(intervals.at(-1)?.[1]===n-1)intervals.at(-1)[1]=n
      else intervals.push([n,n])
    }
    return intervals.map(([a,b])=>a===b?a:a+'–'+b).join(', ')
  }
  const meta=tab(out.join('\n'))
  for(let i=1;i<=89;i++){
    const n=[...all].filter(x=>x.endsWith('/'+i)).length
    const plus=new Map()
    for(const [cue,,c,,page,status] of meta)if(+c===i&&status==='дополнение'){
      if(!plus.has(page))plus.set(page,[])
      plus.get(page).push(+cue)
    }
    const pointers=[...plus].map(([page,lines])=>'['+compact(lines)+'](restore.md#x'+page+')')
    refs.push('| ['+i+'](../school103g/guide.md#r'+i+') · [история](lookup.md#k'+i+') | '+n+' | '+(pointers.join(' · ')||'—')+' |')
  }
  return {'additions.tsv':out.join('\n')+'\n','additions.md':refs.join('\n')+'\n'}
}
const files=build(source)
for(const [i,before,after] of [[0,'67=Ч 69=Ч','67=К 69=Ч'],[1,'1035\t3272000','1035\t3272001'],[2,' → 1035–1038',' → 1036–1038'],[2,' → 1330–1343',' → 1330–1340'],[3,'1647\t4928620','1647\t4928621']]){
  const t=[...source]
  t[i]=t[i].replace(before,after)
  check.notEqual(t[i],source[i])
  check.throws(()=>build(t),{name:'AssertionError'})
}
for(const [name,data] of Object.entries(files)){
  if(process.argv[2]===name)process.stdout.write(data)
  else if(process.argv.length===2)check.equal(read(name),data)
}
if(process.argv.length===2)console.log('2669 + 297 = 2966 unique pairs, 23 passages. Five negative checks passed.')
