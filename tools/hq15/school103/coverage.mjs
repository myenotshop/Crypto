// Teacher-side checks. Read-only, run from a checkout with UTF-8 LF.
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
const get=name=>readFileSync(new URL(name,import.meta.url),'utf8')
const base='c02ac256fa4c3db07406e8779fa35dab78a80902'
const paths=[
  "tools/hq14/skills_l1.tsv",
  "tools/hq15/shift21/skill_context.tsv",
  "tools/hq15/school103/routes.tsv",
  "tools/hq15/school103/speech.tsv",
  "курс-транскрипции/1. Лекція Структура ринку.srt",
  "tools/hq15/school102/index.tsv",
  "tools/hq15/school81/map.tsv",
  "tools/hq15/school81/frames.tsv",
  "учебная-база/видео-разборы/v2/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/37b3c3777e8009af4cb5dcbcbfe860940cb9b3569cdf6395645f556f3ebe4dab.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/e80971425aa41e2f0d107632fd44d4e02e62f5697e05bcf5f5dd6a452f640a15.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/58251733f6836c5f1dabfeefff9359f7183ef181b362fdcd695c588593c0a98f.json",
  "tools/hq15/school103/period.md",
  "tools/hq15/school103/scope-notes.txt",
  "tools/hq15/school103/inside-notes.txt"
]
const blobs=[
  "091affd17baf9d7b0f06946b89ffe624d69ffd52",
  "e57039191f7dc56b4d62553664146a3a831a07c0",
  "2628d777b83d84edd475db1f15f74b6e14b2830c",
  "345b5b8fa9a97c6a449987ccc7966c5d57f5bdf5",
  "45d0ac0def60d0c09432429e7ca7e7dc8a0949a3",
  "7ac0ca10f819f2a2c9912175b7086a5163d2e9e7",
  "3a27550568b55641263aaf28ceff395bf66abfef",
  "52b603f55c4a4e095bc4f4e9427d8e00e293bdfe",
  "33d699537caaff865180c1fe6924e2ad6ffc3545",
  "764c8ffd1fbfaf9b9492d65f2aed535b986432a5",
  "76740f232c0a1d9b97889261ae83db43ef7b34a8",
  "234e7d2ebead7e6f3ec2ee613871c0a774b49b6c",
  "68c0d6d39cf1379d3162ccc2ebeffe93fdc04d76",
  "5e1b9dfc6742ef9fd1d9ec41d0cc984ef946de1b",
  "0bbe2f7aa7be754f401a73c960adb0a162dae7ad"
]
function inspect(f,notes){
 const [sk,ex,rt,sp,srt,index,scene,frames,head,,,,period,oldA,oldB]=f
 const check=(v,k)=>{if(!v)throw Error(k)}
 const seq=(a,b)=>Array.from({length:b-a+1},(_,i)=>a+i)
 const unpack=s=>s==='-'?[]:s.split(',').flatMap(x=>{const [a,b=a]=x.split('-').map(Number);check(a>=1&&b>=a&&b<=2324,'range');return seq(a,b)})
 const lines=t=>t.trimEnd().split('\n'),rows=t=>lines(t).slice(1).map(s=>s.split('\t'))
 const range=a=>{let g=[];for(let i of a){if(g.at(-1)?.[1]===i-1)g.at(-1)[1]=i;else g.push([i,i])}return g}
 const clock=s=>{let [h,m,v,u]=s.split(/[:,]/).map(Number);return ((h*60+m)*60+v)*1000+u}
 const c=srt.trimEnd().split('\n\n').map((v,i)=>{
  let [id,t,words,...rem]=v.split('\n'),[a,b]=t.split(' --> ').map(clock)
  check(+id===i+1&&words&&a<b&&!rem.length,'SRT '+id)
  return {n:+id,a,b,words}
 })
 const r=rows(rt),m=rows(sp),ix=rows(index),map=rows(scene)
 check([r,m,ix,c].every(z=>z.length===2324)&&map.length===112,'source sizes')
 const data=rows(sk),extra=rows(ex)
 check(data.length===12&&extra.length===13,'skills')
 const old=new Set(data.flatMap((v,i)=>{
  const e=extra[i],n=[...unpack(v[5]),...unpack(e[3]),...unpack(e[4])]
  check(+v[0]===i+1&&+e[0]===i+1&&n.length===+e[6]&&new Set(n).size===+e[6],'old '+i)
  return n
 }))
 const prior=new Set([...[...lines(oldA)].flatMap(x=>unpack(x.split('|')[2])),...lines(oldB).flatMap(x=>unpack(x.split('|')[1]))])
 const residual=[],bins=[0,0,0,0],roles={'О':0,'Т':0,'К':0,'99':0}
 const table=['SRT\tначало_мс\tконец_мс\tнавыки\tМ\tконтекст_83\tпервичный_адрес\tучасток_102\tроль_102\tсцена_81\tтип_81\tостаток_от']
 const planned=lines(notes).map(s=>s.split('|'))
 let start=0
 check(map.flatMap(([a,b])=>seq(+a,+b)).join()===seq(1,2324).join(),'scene order')
 for(const [i,{n,a,b}] of c.entries()){
   const v=ix[i],m0=m[i],t=r[i]
   check((i===0||a>=c[i-1].b)&&[v,m0,t].every(x=>+x[0]===n&&+x[1]===a)&&[v,m0].every(x=>+x[2]===b&&x[3]===t[2]),'time '+n)
   const keys=t[3].split(' ').filter(z=>z.endsWith('М')).map(z=>z.split('=')[0]).join(',')||'-'
   check(keys===m0[4],'index '+n)
   const x=+old.has(n),y=+(keys!=='-')
   bins[x+2*y]++
   if(!x&&!y){
    if(residual.at(-1)!==n-1)start=n
    residual.push(n)
    const k=v[4]==='99+101'?'99':v[6][0]
    check(k in roles&&(k==='99'?t[3]!=='-':v[4]==='102'&&t[6]===v[5]&&t[7]===v[6]),'role '+n)
    roles[k]++
   }
   const scene=map.find(([u,v])=>+u<=n&&n<=+v)
   table.push([n,a,b,x,y,+prior.has(n),v[4],v[5],v[6],scene[0],scene[2],x||y?'-':start].join('\t'))
 }
 check(bins.join()==='902,188,507,727'&&old.size===915,'partition')
 check([roles.О,roles.Т,roles.К,roles['99']].join()==='371,214,34,283','primary')
 check(prior.size===1314&&residual.filter(n=>prior.has(n)).length===103,'prior context')
 const g=range(residual),intact=map.filter(([a,b])=>g.some(([u,v])=>+a>=u&&+b<=v))
 check(intact.length===29&&intact.filter(x=>x[2]==='Э').map(x=>x[0]).join()==='34,876,1195,1330,1855,1881,2004','screen priority')
 check(g.length===52&&planned.length===52,'block count')
 const url='https://github.com/myenotshop/Crypto/blob/'+base+'/'
 const src=(a,b)=>'['+a+(b>a?'–'+b:'')+']('+url+encodeURI(paths[4])+'?plain=1#L'+(4*a-3)+'-L'+(4*b-1)+')'
 const page=['# Л1 · Остаток после двух подборок','','[Итог и ограничения](coverage.md) · [Распределение 2324 строк](coverage.tsv) · [Периоды в прежних разборах](interval.md)','','Остаток определяется адресами, а не важностью. Границы 52 строк механические. Вторая колонка возвращает соседние реплики, где это нужно для смысла. «Уже рядом» показывает число реплик, на которые прежние 83 пояснения ссылались через контекст. Номер сцены открывает запись с её назначением. В последней колонке первое чтение Люды для этой сверки. Роли отдельных строк смотреть в 102.','','| Реплики | Читать вместе | Уже рядом | Сцены 81 | Вид | Пояснение |','|---|---|---|---|---|---|']
 for(const [i,[u,v]] of g.entries()){
   const [id,span,kind,note]=planned[i],cover=unpack(span)
   check(+id===u&&planned[i].length===4&&kind&&new Set(cover).size===cover.length&&note.length>=35&&seq(u,v).every(k=>cover.includes(k)),'scope '+u)
   const sections=map.flatMap(([a,b],j)=>+b<u||+a>v?[]:['['+a+'](../school81/map.tsv#L'+(j+2)+')'])
   page.push('| '+src(u,v)+' | '+range(cover).map(([a,b])=>src(a,b)).join(', ')+' | '+seq(u,v).filter(k=>prior.has(k)).length+' | '+sections.join(', ')+' | '+kind+' | '+note+' |')
 }
 const windows=[[184,193],[895,905],[982,1014],[1544,1554]],manifest=JSON.parse(head),byPart=new Map(),events=new Map(),win=(t,a,b)=>c[a-1].a<=t&&t<c[b-1].b
 const pts=new Map(rows(frames).map(([id,t])=>[+id,+t]))
 check(pts.size===579&&windows.every(([a,b])=>![...pts.values()].some(t=>win(t,a,b))),'stored PNG')
 check(manifest.chunks.length===14&&manifest.cues===2324,'archive')
 const sourceLinks=[]
 for(const [j,ch,first] of [[9,0,0],[10,5,138],[11,9,245]]){
   const raw=f[j],entries=JSON.parse(raw)
   check(paths[j].endsWith('/'+manifest.chunks[ch]+'.json'),'part identity')
   let p=0
   for(const [h,v] of entries.entries()){
    const i=h+first,A=v.Codex,B=v['Claude Code'],offset=raw.indexOf('"Claude Code": {',p)
    check(offset>=p,'link '+i);p=offset+10
    if(!windows.some(([a,b])=>A.lines.some(x=>a<=x&&x<=b)))continue
    const url0=url+encodeURI(paths[j])+'#L'+raw.slice(0,offset).split('\n').length
    sourceLinks.push('['+i+']('+url0+')')
    byPart.set(i,{A,B})
    check(A.first===B.first&&A.last===B.last&&A.lines.join()===B.lines.join()&&JSON.stringify(A.shown)===JSON.stringify(B.shown),'paired '+i)
    for(const [id,t] of A.shown){
     check(id>=A.first&&id<=A.last&&Math.round(id*1000/60)===t&&!events.has(id),'stamp '+id)
     const n=c.find(v=>t>=v.a&&t<v.b)?.n||0
     events.set(id,{id,t,n,i,sel:(A.zoom.includes(id)?'A':'')+(B.zoom.includes(id)?'B':'')||'-'})
    }
    for(const z of [A,B])check(new Set(z.zoom).size===z.zoom.length&&z.zoom.every(id=>events.get(id)?.i===i),'zoom '+i)
   }
 }
 const all=[...events.values()],zoom=all.filter(x=>x.sel!=='-')
 check(byPart.size===14&&all.length===595&&zoom.length===83&&zoom.filter(x=>x.sel==='AB').length===25,'archive counts')
 const tab=['часть\tкадр\tмс\tSRT_по_времени\tувеличение\tучасток_с_паузами\tPNG_81']
 for(const v of all)tab.push([v.i,v.id,v.t,v.n||'-',v.sel,windows.find(([a,b])=>win(v.t,a,b))?.[0]||'-',+pts.has(v.id)].join('\t'))
 const counts=windows.map(([a,b])=>{
  const inW=all.filter(e=>win(e.t,a,b)),inCue=inW.filter(e=>e.n),picked=inCue.filter(e=>e.sel!=='-')
  return [a,b,inW.length,inCue.length,picked.length,new Set(picked.map(e=>e.n)).size].join('/')
 })
 check(counts.join()==='184/193/35/34/4/4,895/905/91/84/8/6,982/1014/216/198/34/22,1544/1554/109/93/17/8','window counts')
 for(const [id,n,sel] of [[31989,0,'AB'],[32475,192,'A'],[173388,0,'AB'],[174000,900,'AB'],[174151,902,'AB'],[189386,993,'AB'],[189949,999,'B'],[190133,1000,'-'],[190759,1003,'AB'],[191220,1006,'B'],[191315,1006,'A'],[279829,1547,'B'],[279842,1547,'A'],[279949,1548,'AB'],[280088,1550,'-'],[280138,1550,'-']]){
  const x=events.get(id);check(x?.n===n&&x.sel===sel,'frame '+id)
 }
 check(c[188].a-events.get(31989).t===110&&events.get(190759).t-c[1002].a===1837,'boundary')
 for(const [id,word] of [[900,'4 години'],[902,'денний'],[993,'15 М'],[1000,'15 хвилинах'],[1486,'не таргети'],[1547,'можна було'],[1550,'денний'],[1680,'опорні'],[2100,'Можливо'],[2287,'1 година']])check(c[id-1].words.includes(word),'words '+id)
 for(const [id,w,k,q] of [
 [14,'A','rules','часовых и четырёхчасовых'],[14,'B','rules','На четырёх часах'],[14,'B','observations','240M'],
 [140,'A','observations','выделено «4ч»'],[140,'B','observations','Подсвечена кнопка «4ч»'],[140,'A','observations','снова выделено «Д»'],[140,'B','observations','Снова подсвечена «Д»'],
 [155,'A','gaps','Фактического переключения'],[155,'B','gaps','везде выделен денний'],[156,'B','rules','а переходит на 15 хвилин'],[156,'A','gaps','Фактическое переключение на 15 М не показано'],[156,'B','gaps','Переключения на 15 хвилин в кадрах нет'],
 [260,'A','gaps','во всех PNG выбран дневной'],[260,'B','gaps','только назван'],[261,'B','gaps','Какие именно «опорні»'],[262,'B','gaps','Младшие ТФ (15 м, 1 ч) из 1547–1548 не показаны']
 ])check(byPart.get(id)[w][k].includes(q),'evidence '+id+w+' '+q)
 check(period.includes('В №189–192 нужен независимый слух')&&period.includes('не приписывать автору фактический переход'),'pending')
 return {'coverage.tsv':table.join('\n')+'\n','remainder.md':page.join('\n')+'\n','screen.tsv':tab.join('\n')+'\n','archive':sourceLinks.join(' · ')}
}
function audit(f,notes,interval){
 const data=inspect(f,notes),log=['V8 · чтение записей GitHub без вызовов моделей',
 '2324 = 727 общих + 507 М + 188 навыки + 902 вне обеих выборок',
 '902 = 371 О + 214 Т + 34 К + 283 с маршрутом 99+101',
 '52 участка, 103 номера уже в контексте, 799 вне прежних 83 пояснений',
 '14 частей A/B, 595 отметок, 83 увеличения, 25 общих']
 const compare=(state,page)=>{
  const tab=state['screen.tsv'].trimEnd().split('\n')
  let count=0
  for(const m of page.matchAll(/\[(\d+)(?: и (\d+))?\]\(screen\.tsv#L(\d+)(?:-L(\d+))?\)/g)){
   if(tab[+m[3]-1].split('\t')[1]!==m[1]||m[2]&&tab[+m[4]-1].split('\t')[1]!==m[2])throw Error('frame link')
   count+=m[2]?2:1
  }
  if(count!==16||!page.includes(state.archive)||!page.includes('Нужен второй слух')||!page.includes('смена периода на выбранных кадрах не подтверждена'))throw Error('scope')
 }
 compare(data,interval)
 for(const [i,a,b,name] of [
 [0,'448-459','449-459','навык 1'],[1,'1702-1704','1702-1705','дополнение'],
 [2,'33=АМ 40=А','33=А 40=А','искажена М'],[3,'232\t658820','232\t658821','время'],
 [4,'не таргети','таргети','самопоправка'],[4,'на 15 хвилинах, щоб','на денному, щоб','период поиска'],
 [4,'Можливо.\n\n2101','Так.\n\n2101','гипотеза'],
 [5,'78/31\t102\t120\tТ','78/31\t102\t120\tО','пояснение'],
 [6,'876\t937\tЭ','876\t937\tО','сцена'],[7,'1839\t30650','1839\t2900000','PNG в интервале'],
 [9,'На четырёх часах («годинки чотири»','На часе и четырёх часах («годинки чотири»','спор о частоте'],
 [10,'Подсвечена кнопка «4ч»','Подсвечена кнопка «Д»','смена H4'],
 [10,'Переключения на 15 хвилин в кадрах нет','Уже M15','ограничение B'],
 [11,'Какие именно «опорні»','Все опоры видны','опоры'],
 [12,'В №189–192 нужен независимый слух','Вопрос закрыт','допуск'],
 [13,'328-349','330-349','контекст'],
 [-1,'1122-1144|Два','1122-1133|Два','конец вопроса'],
 [-1,'1738|1726','1739|1726','сдвиг'],[-1,'2309|2287-2324','2309|2287-2323','конец'],
 [-2,'31989](screen.tsv#L43','31989](screen.tsv#L44','кадр'],
 [-2,'Нужен второй слух','Слух проверен','сверка']
 ]){
  const cp=[...f],orig=i===-1?notes:i===-2?interval:cp[i],v=orig.replace(a,b)
  if(v===orig)throw Error('fixture '+name)
  if(i>=0)cp[i]=v
  try{
   const changed=inspect(cp,i===-1?v:notes)
   compare(changed,i===-2?v:interval)
  }catch(e){log.push('отклонено · '+name+' · '+e.message);continue}
  throw Error('accepted '+name)
 }
 delete data.archive
 return {...data,'coverage-check.txt':log.join('\n')+'\n'}
}
const data=paths.map(p=>get('../../../'+p))
const out=audit(data,get('remainder-notes.txt'),get('interval.md'))
for(const [i,v] of data.entries()){
 const sha=createHash('sha1').update('blob '+Buffer.byteLength(v)+'\0').update(v).digest('hex')
 if(sha!==blobs[i])throw Error('Source changed: '+paths[i])
}
for(const [p,v] of Object.entries(out))if(get(p)!==v)throw Error('Recheck '+p)
console.log(out['coverage-check.txt'])
