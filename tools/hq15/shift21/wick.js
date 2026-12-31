'use strict'
// Human-selected text witnesses at the two repetitions of one fallback.
const phrases=[
 [
  "A103",
  "747-750",
  "при отсутствии тени — верхняя граница «тіла свічки»."
 ],
 [
  "B103",
  "747-750",
  "при отсутствии тени — по тілу свічки."
 ],
 [
  "A104",
  "747-750",
  "при отсутствии верхней тени — верхняя граница «тіла свічки»."
 ],
 [
  "B104",
  "747-750",
  "Если тіні нет, берётся тіло свічки (749–750)."
 ],
 [
  "A105",
  "747-750",
  "отсутствие верхней тени, тогда ориентиром становится верхняя граница «тіла свічки»."
 ],
 [
  "B105",
  "747-750",
  "Если тени нет, берут тело свечи, но обычно тень есть (748–750)."
 ],
 [
  "A106",
  "747-750",
  "если верхняя «тінь» отсутствует, ориентиром становится верхняя граница «тіла свічки»."
 ],
 [
  "B106",
  "747-750",
  "если тени нет, уровень ставят по тілу свічки."
 ],
 [
  "A107",
  "747-750",
  "Если верхняя «тінь» отсутствует, ориентиром служит верхняя граница «тіла свічки»."
 ],
 [
  "B107",
  "747-750",
  "Якщо тіні немає, беруть тіло, але зазвичай тінь є."
 ],
 [
  "A108",
  "747-750",
  "Если верхней тени нет, используют верхнюю границу «тіла свічки»."
 ],
 [
  "B108",
  "747-750",
  "Если тени нет, берётся тело."
 ],
 [
  "A109",
  "747-750",
  "отсутствие верхней тени, тогда ориентиром служит верх «тіла свічки»."
 ],
 [
  "B109",
  "747-750",
  "Если тени нет, уровень ставится по телу (реплики 747–750)."
 ],
 [
  "A121",
  "812-815",
  "При наличии верхней «тіні» берётся её высшая точка, при отсутствии — верхняя граница тела."
 ],
 [
  "B121",
  "812-815",
  "без тени — по телу."
 ],
 [
  "A122",
  "812-815",
  "При наличии верхней «тіні» берётся её высшая точка, при отсутствии — верхняя граница «тіла свічки»."
 ],
 [
  "B122",
  "812-815",
  "если тени нет — тело свечи."
 ],
 [
  "A123",
  "812-815",
  "Если верхней тени нет, используют верхнюю границу «тіла свічки»."
 ],
 [
  "B123",
  "812-815",
  "Если тени нет, берут тіло свічки."
 ],
 [
  "A124",
  "812-815",
  "Если верхней тени нет, используют верхнюю границу «тіла свічки»."
 ],
 [
  "B124",
  "812-815",
  "если тени нет, то по тілу."
 ],
 [
  "A125",
  "812-815",
  "При наличии верхней «тіні» берётся её высшая точка, при отсутствии — верхняя граница «тіла свічки»."
 ],
 [
  "B125",
  "812-815",
  "если тени нет, то по телу свечи."
 ],
 [
  "A126",
  "812-815",
  "Если верхней тіні нет, используют верхнюю границу «тіла свічки», сформировавшей максимум."
 ],
 [
  "B126",
  "812-815",
  "если тіні нет, то по тілу свічки, сформировавшей хай."
 ]
]

function review(srt,read,skills,digest,lib){
  const {check,frozen,context}=lib
  check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','source')
  check(digest(skills)==='b3b6dc0112b0cfe690519eb6849aa44771ffec941f31a8ac1e6832eef01abb29','skills')
  const p=frozen(read,digest),{rows}=context(srt,p)
  const m=JSON.parse(read('meta.json')).summary
  const log=[],print=(...s)=>log.push(s.join(' '))
  const witnesses=new Map(phrases.map(([k,a,z])=>[k,z]))
  const names={A:'Codex',B:'Claude Code'}
  let next=1,seen=0
  const windows=p.map(({Codex:b})=>{
    const start=next
    next+=b.lines.length
    const ids=rows.slice(1).filter(({l,r,n})=>start-1<=n&&n<=next||
      n<start&&r>=b.shown[0][1]-30000||n>=next&&l<=b.shown.at(-1)[1]+30000).map(a=>a.n)
    seen+=ids.length
    return ids
  })
  check(seen===10588&&next===2325,'windows')
  const has=(s,q)=>s.split(q).length===2
  check(has(rows[749].word,'Якщо тіні немає, то тіло свічки'),'original')
  check(has([813,814].map(n=>rows[n].word).join(' '),'якщо немає тіні, то тіла свічки'),'repeat')
  const result=['id\twindow\tprimary\tlocal_support\towner\tgroup\tstart\tend\tphrase']
  let owners=0,groups=new Set(),controls=0
  for(const [n,h] of [[749,749],[813,814]]){
    const available=windows.flatMap((a,i)=>a.includes(n)&&a.includes(h)?[i+1]:[])
    print('contains whole condition',n,h,available.join())
    for(const i of available)for(const [side,name] of Object.entries(names)){
      const b=p[i-1][name],t=b.rules,q=witnesses.get(side+i)
      const v=windows[i-1]
      check(q&&has(t,q),'occurrence')
      const j=t.indexOf(q),a=[...t.slice(0,j)].length,e=a+[...q].length
      const owner=Number(b.lines.includes(n)&&b.lines.includes(h))
      owners+=owner
      const group=1+Math.floor((i-1)/10)
      groups.add(group)
      const refs=phrases.find(r=>r[0]===side+i)[1].split('-').map(Number)
      const lo=Math.max(refs[0],v[0]),hi=Math.min(refs[1],v.at(-1))
      check(lo<=n&&hi>=h&&[...t].slice(a,e).join('')===q,'anchor')
      result.push([side+i,v[0]+'-'+v.at(-1),b.lines[0]+'-'+b.lines.at(-1),lo+'-'+hi,owner,group,a,e,q].join('\t'))
      for(const x of [t.slice(0,j)+t.slice(j+q.length),t.replace(q,q.replace(/[тТ][іе]л/iu,'***')),t+q]){
        check(!has(x,q),'occurrence control')
        controls++
      }
    }
  }
  check(result.length===27&&witnesses.size===26&&owners===4&&controls===78,'total')
  print('direct',owners,'context only',result.length-1-owners,'base groups',...groups,'negative controls',controls)
  const partial=windows.flatMap((a,i)=>a.includes(813)!==a.includes(814)?[i+1]:[])
  check(partial.join()==='120'&&windows[119].at(-1)===813,'clipped')
  print('only one half',partial.join(),'through',windows[119].at(-1))
  for(const [side,name] of Object.entries(names)){
    const obj=m[name]
    const text=Object.values(obj).join('\n')
    const simultaneous=text.split('\n').filter(x=>/(?:т[еі]н|фитил)/iu.test(x)&&/(?:нет|немає|отсутств|без т[еі]н|за відсут)/iu.test(x))
    const literal=phrases.filter(([k,a,s])=>k[0]===side&&text.includes(s))
    print(side,'identical phrases in final',literal.length,'lines with both stems',simultaneous.length)
    for(const s of simultaneous)print('check manually',s)
  }
  const rule=skills.split('\n')[2].split('\t')
  check(rule[0]==='2'&&rule[2].includes('Если тени нет, использовать границу тела')&&rule[5].includes('747-750'),'skill')
  print('skill 2 includes explicit fallback. Semantic conclusion is manual, not given by the filters.')
  return [log.join('\n')+'\n',result.join('\n')+'\n']
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [srt,meta,chunks,mode]=process.argv.slice(2),read=f=>fs.readFileSync(f,'utf8')
  const out=review(read(srt),f=>read(f==='meta.json'?meta:path.join(chunks,f)),
    read(path.join(__dirname,'../../hq14/skills_l1.tsv')),s=>crypto.createHash('sha256').update(s).digest('hex'),require('./first_return.js'))
  process.stdout.write(out[mode==='table'?1:0])
}
