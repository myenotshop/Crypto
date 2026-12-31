// Read-only. Run from the checkout with UTF-8 LF. No network or model calls.
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
const get=p=>readFileSync(new URL(p,import.meta.url),'utf8')
const paths=[
  "курс-транскрипции/1. Лекція Структура ринку.srt",
  "tools/hq15/school103/coverage.tsv",
  "tools/hq15/school81/map.tsv",
  "tools/hq15/school81/frames.tsv",
  "учебная-база/видео-разборы/v2/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/37b3c3777e8009af4cb5dcbcbfe860940cb9b3569cdf6395645f556f3ebe4dab.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/80be669b77c9f86bd75f668a9fc401081bd6560bee6b3fa7809cd53552226583.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/dff894e4f113e2f0db294ac4f231a87ad188756a506fc5ce6959c30d1dcb1915.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/c3e5c9e9d3b68ca5c8be111be194f5eaa746a2be9592e5c26d1f6b67ab39a5bc.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/77e71ad32ff530dce975cf8387290df43fbeede987edc759f2c0930970fcd52b.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/e80971425aa41e2f0d107632fd44d4e02e62f5697e05bcf5f5dd6a452f640a15.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/2520967411a28de513c274b8d95e3380f68fe1909bb027f97777f76b28dcdb42.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/0fc5111c5c4625212cb625bdacda0cee184420ae3d73f9ec804ee8f47da55187.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/45d8fefbfe194ec7dfc08c10654b8e122fb9ac59098e6808e543ad02fd98075c.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/58251733f6836c5f1dabfeefff9359f7183ef181b362fdcd695c588593c0a98f.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/d7633738dad923aee2cecbb999b8a712421dd4f641f5267cd592762060b9d7bd.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/8f2f7c3b30ec323cda3a4b40dcfecdf10608f0cfe06d0c0706be0a7a184d959f.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/5af671f2207f198e2af82dd79a5af11bcd0b437bc732c4e34856ca404c53fa11.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/9e7f0252fc981a922898cf816b216a10283f038ab0d246d828bf21923c09723d.json"
]
const blobs=[
  "45d0ac0def60d0c09432429e7ca7e7dc8a0949a3",
  "b53e7c5da8a69bb8f90c276e46917e402a86d5ea",
  "3a27550568b55641263aaf28ceff395bf66abfef",
  "52b603f55c4a4e095bc4f4e9427d8e00e293bdfe",
  "33d699537caaff865180c1fe6924e2ad6ffc3545",
  "764c8ffd1fbfaf9b9492d65f2aed535b986432a5",
  "4e7929a4f2ecc2296a79af911a16fab7acb5b80c",
  "f2c1ebed9ad583871478d7266e4c8030f2b3ba37",
  "4f88c16093af716136e45890178e2c54db9338c1",
  "58f8d83d79c58be9a4caee9a05622bf9be1ebd7c",
  "76740f232c0a1d9b97889261ae83db43ef7b34a8",
  "b71ffac553da9a4e17fddf9184855e722c4b2dd6",
  "a7e11aebbd8a2600b0147d097b1e3e078a63e2d9",
  "850bec8ef276f7aa94027099a798a8d1d823d462",
  "234e7d2ebead7e6f3ec2ee613871c0a774b49b6c",
  "dbd1f1d0b942c865648602584df1dfe873f395b1",
  "f82b500474072bde4829064ea3e8e9257fa01dc0",
  "a5890da5d3bc5cd347e385ec05691d57f28830ff",
  "b03c348b4b86ac4f17216f5d8a69551af0287483"
]
function audit(data){
  const [srt,coverage,map,png,manifest,...raw]=data
  const check=(ok,reason)=>{if(!ok) throw Error(reason)}
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
  const table=s=>s.trimEnd().split(/\r?\n/).slice(1).map(x=>x.split('\t'))
  const ms=t=>t.split(/[:,]/).reduce((v,x,i)=>v*(i===3?1000:60)+Number(x),0)
  const cues=srt.trim().split(/\r?\n\s*\r?\n/).map((s,i)=>{
    const [id,range,...words]=s.split(/\r?\n/),[start,end]=range.split(' --> ').map(ms)
    check(+id===i+1&&end>start&&words.length,'SRT '+id)
    return {id:+id,start,end,words:words.join(' '),shown:[],png:[]}
  })
  const cov=table(coverage)
  check(cues.length===2324&&cov.length===2324,'count')
  for(const [i,c] of cues.entries()){
    check(eq(cov[i].slice(0,3).map(Number),[c.id,c.start,c.end]),'clock '+c.id)
    check(!i||c.start>=cues[i-1].end,'overlap '+c.id)
  }
  const scenes=table(map).filter(([lo,hi,kind])=>kind==='Э'&&cov.slice(lo-1,+hi).every(x=>x[3]==='0'&&x[4]==='0'))
  check(eq(scenes.map(x=>x.slice(0,2).map(Number)),[[34,34],[876,937],[1195,1212],[1330,1351],[1855,1865],[1881,1910],[2004,2016]]),'windows')
  const ar=raw.flatMap(s=>JSON.parse(s)),ids=new Set(),frames=[]
  check(ar.length===378&&JSON.parse(manifest).chunks.length===14,'archive')
  for(const [part,{Codex:a,'Claude Code':b}] of ar.entries()){
    check(eq(a.lines,b.lines)&&eq(a.shown,b.shown),'pair '+part)
    for(const n of a.lines){
      check(cues[n-1]&&cues[n-1].part===undefined,'line '+n)
      cues[n-1].part=part
    }
    for(const z of [a.zoom,b.zoom])check(z.every(id=>a.shown.some(f=>f[0]===id)),'zoom '+part)
    for(const [id,t] of a.shown){
      check(!ids.has(id)&&Number.isInteger(t)&&t>=0&&(!frames.length||t>frames.at(-1).t),'frame '+id)
      ids.add(id)
      frames.push({id,t,part,a:a.zoom.includes(id),b:b.zoom.includes(id)})
    }
  }
  check(ids.size===16673&&cues.every(c=>c.part!==undefined),'inventory')
  function assign(list,key){
    let j=0
    for(const f of list){
      while(j<cues.length&&f.t>=cues[j].end)j++
      const c=cues[j]
      const hit=c&&f.t>=c.start
      if(hit)c[key].push(f)
      if(key==='png')check((hit?String(c.id):'-')===f.n,'PNG '+f.id)
    }
  }
  assign(frames,'shown')
  const pics=table(png).map(([id,t,kind,n])=>({id:+id,t:+t,kind,n})).sort((x,y)=>x.t-y.t)
  check(pics.length===579&&new Set(pics.map(x=>x.id)).size===579,'pics')
  assign(pics,'png')
  const rows=[],stats=[]
  const loc=f=>f.id+'@'+f.t+'#'+f.part
  const fmt=(xs,fn=loc)=>xs.map(fn).join(',')||'-'
  for(const [lo,hi,,,num,withPNG] of scenes){
    const section=cues.slice(lo-1,+hi)
    check(+num===section.length&&+withPNG===section.filter(c=>c.png.length).length,'section '+lo)
    for(const c of section){
      const s=c.shown
      check(cov[c.id-1][9]===lo&&cov[c.id-1][10]==='Э','window '+c.id)
      rows.push([lo,c.id,c.start,c.end,c.part,fmt(s),fmt(s.filter(f=>f.part!==c.part)),fmt(s.filter(f=>f.a||f.b)),fmt(s.filter(f=>f.a&&f.b)),fmt(c.png,f=>f.id+'@'+f.t+'#'+f.kind)])
    }
    const summary=list=>{
      const groups=list.map(c=>[c.shown,c.shown.filter(f=>f.part===c.part),c.shown.filter(f=>f.part!==c.part),c.shown.filter(f=>f.a||f.b),c.shown.filter(f=>f.a&&f.b),c.png])
      return [list.length,...groups[0].map((_,k)=>[groups.filter(g=>g[k].length).length,groups.reduce((n,g)=>n+g[k].length,0)])]
    }
    stats.push(summary(section))
  }
  const header='сцена\tSRT\tот_мс\tдо_мс\tчасть_lines_от_0\tshown\tиз_другой_части\tzoom_A_или_B\tzoom_A_и_B\tPNG'
  const breaks=[],loose=[],pool=new Set()
  for(const [lo,hi] of scenes){
    for(let n=+lo;n<+hi;n++){
      const before=cues[n-1],after=cues[n]
      if(before.end===after.start)continue
      const ff=frames.filter(f=>before.end<=f.t&&f.t<after.start)
      const extra=pics.filter(f=>before.end<=f.t&&f.t<after.start)
      loose.push(...ff)
      breaks.push([lo,n,n+1,before.end,after.start,fmt(ff),fmt(ff.filter(f=>f.a||f.b)),fmt(ff.filter(f=>f.a&&f.b)),fmt(extra,f=>f.id+'@'+f.t+'#'+f.kind)])
    }
    const inside=frames.filter(f=>cues[lo-1].start<=f.t&&f.t<cues[hi-1].end)
    for(const f of inside)pool.add(f.id)
  }
  const all=rows.flatMap(r=>cues[r[1]-1].shown).concat(loose)
  check(all.length===pool.size&&all.every(f=>pool.delete(f.id))&&!pool.size,'partition')
  const pause='сцена\tпосле\tперед\tот_мс\tдо_мс\tshown\tzoom_A_или_B\tzoom_A_и_B\tPNG\n'+breaks.map(r=>r.join('\t')).join('\n')+'\n'
  return {breaks,loose,pause,tsv:header+'\n'+rows.map(r=>r.join('\t')).join('\n')+'\n',stats,rows,cues,frames}
}

function review(data){
  const base=audit(data)
  const {rows,breaks,cues,frames,stats,loose}=base
  const check=(ok,why)=>{if(!ok)throw Error(why)}
  const sum=stats.reduce((a,s)=>s.map((v,k)=>k?v.map((t,j)=>t+a[k][j]):v+a[k]))
  check(JSON.stringify(sum)==='[157,[157,1195],[153,1131],[20,64],[97,168],[39,48],[11,18]]','totals')
  const gaps=breaks.filter(r=>r[5]!=='-').length
  check(breaks.length===90&&gaps===44&&loose.length===226&&loose.filter(f=>f.a||f.b).length===36,'between')
  check(loose.filter(f=>f.a&&f.b).map(f=>f.id).join()==='173387,173388,225824,341677','shared in breaks')
  check(breaks.filter(r=>r[8]!=='-').map(r=>r[8]).join()==='247851@4130850#E','extra')
  const lost=rows.map(r=>cues[r[1]-1]).filter(c=>c.shown.every(f=>f.part!==c.part))
  check(lost.map(c=>c.id).join()==='1198,1205,1351,1898','lost')
  for(const c of lost)check(c.shown.every(f=>f.part===c.part+1)&&c.png.length===1,'part boundary')
  // Independent check of ownership, with no reliance on collection order or cursor.
  for(const [s,n,start,end,p,all,other,any,both,png] of rows){
    const within=frames.filter(f=>f.t>=start&&f.t<end)
    const encoded=list=>list.map(f=>[f.id,'@',f.t,'#',f.part].join('')).join(',')||'-'
    check(all===encoded(within)&&other===encoded(within.filter(f=>f.part!==p)),'list '+n)
    check(any===encoded(within.filter(f=>f.a||f.b))&&both===encoded(within.filter(f=>f.a&&f.b)),'selections '+n)
    for(const pic of cues[n-1].png)check(within.some(f=>f.id===pic.id&&f.t===pic.t),'pic '+n)
  }
  const log=['Штаб 1.5 / Л1 / 103-Э. Архивные метки. Часть от нуля.',
    'Порядок полей: всего, shown, та же часть, другая часть, zoom любой, zoom общий, PNG. Пара чисел = реплик и отметок.',
    ...stats.map((v,i)=>[...new Set(rows.map(r=>r[0]))][i]+' '+JSON.stringify(v)),
    'Все '+JSON.stringify(sum),'90 промежутков внутри 7 сцен, 44 со shown, 226 отметок, 36 zoom хотя бы у одной, 4 общих. Одна PNG в промежутке.',
    'Потеря при ограничении одной частью '+lost.map(c=>c.id).join(', '),
    'Проверка содержимого сохранённых таблиц и пробные изменения в памяти']
  const reject=(name,fn)=>{
    try{fn()}catch(e){log.push('Отклонено · '+name+' · '+e.message);return}
    throw Error('accepted '+name)
  }
  const compare=(obj,a,b)=>{
    if(obj.tsv!==a)throw Error('seven.tsv')
    if(obj.pause!==b)throw Error('seven-between.tsv')
  }
  const compareBase=arr=>compare(audit(arr),base.tsv,base.pause)
  for(const [name,i,a,b] of [
    ['Часы SRT',0,'01:02:41,360','01:02:41,361'],
    ['Часы указателя',1,'1205\t3761360','1205\t3761361'],
    ['Смена роли',2,'1195\t1212\tЭ','1195\t1212\tР'],
    ['Исключить PNG',3,'341091\t5684850','341090\t5684850'],
    ['Приписать PNG реплике',3,'247851\t4130850\tE\t-','247851\t4130850\tE\t1340']
  ]){
    const copy=data.slice()
    copy[i]=copy[i].replace(a,b)
    check(copy[i]!==data[i],'fixture '+name)
    reject(name,()=>compareBase(copy))
  }
  const json=data.slice(5).map(s=>JSON.parse(s))
  const change=(name,index,mutate)=>{
    let n=index,j=0
    while(n>=json[j].length)n-=json[j++].length
    const copy=data.slice(),chunk=JSON.parse(copy[5+j])
    mutate(chunk[n].Codex,chunk[n]['Claude Code'])
    copy[5+j]=JSON.stringify(chunk)
    check(JSON.stringify(chunk)!==JSON.stringify(json[j]),'fixture '+name)
    reject(name,()=>compareBase(copy))
  }
  change('Несовпадение сторон',191,(a,b)=>{b.shown[0][1]++})
  change('Дубликат реплики',191,(a,b)=>{for(const x of [a,b])x.lines.unshift(1205)})
  change('Чужое увеличение',190,a=>a.zoom.push(225716))
  change('Скрыть смену инструмента',191,(a,b)=>{for(const x of [a,b])x.zoom=x.zoom.filter(id=>id!==225824)})
  change('Стереть первый горизонтальный отрезок A',327,a=>{a.zoom=a.zoom.filter(id=>id!==341732)})
  change('Сохранить число и перенести увеличение B',340,(a,b)=>{b.zoom[b.zoom.indexOf(359576)]=359573})
  change('Удалить 225750 у обеих',191,(a,b)=>{for(const x of [a,b])x.shown=x.shown.filter(f=>f[0]!==225750)})
  change('Потерять кадр в промежутке',320,a=>{a.zoom=a.zoom.filter(id=>id!==336379)})
  reject('Сдвиг строки ответа',()=>compare(base,base.tsv.replace('341091@5684850','341091@5684851'),base.pause))
  reject('Потеря промежутка',()=>compare(base,base.tsv,base.pause.replace('225824@3763733','-')))
  return {'seven.tsv':base.tsv,'seven-between.tsv':base.pause,'seven-check.txt':log.join('\n')+'\n'}
}

const data=paths.map(p=>get('../../../'+p))
for(const [i,s] of data.entries()){
  const sha=createHash('sha1').update('blob '+Buffer.byteLength(s)+'\0').update(s).digest('hex')
  if(sha!==blobs[i])throw Error('Changed input '+paths[i])
}
const out=review(data)
for(const [name,content] of Object.entries(out))if(get(name)!==content)throw Error('Recheck '+name)
console.log(out['seven-check.txt'])
