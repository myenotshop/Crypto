// Teacher index only. No network, media, learner, model client or assessment keys.
import {readFileSync,writeFileSync} from 'node:fs'
const get=p=>readFileSync(new URL(p,import.meta.url),'utf8')
const names=["99/reverse.tsv","99/supplement.tsv","99/context.txt","101/addresses.tsv","102/index.tsv","103/speech.tsv","103/links.tsv","101/review.md","102/reading.md","103/guide.md","102/comparison.tsv","99/context.md"]

function checkSource(files) {
  const blocks=files.srt.trimEnd().split(/\n\n+/)
  const table=files['102/index.tsv'].trimEnd().split('\n').slice(1)
  function time(s){
    let [h,m,z,ms]=s.split(/[:,]/).map(Number)
    return ((60*h+m)*60+z)*1000+ms
  }
  if(blocks.length!==2324)throw Error('SRT count')
  blocks.forEach((block,i)=>{
    const [id,t,v,...extra]=block.split('\n')
    const [n,start,end]=table[i].split('\t')
    const [a,b]=t.split(' --> ')
    if(id!==n||+id!==i+1||extra.length||!v||time(a)!==+start||time(b)!==+end)throw Error('SRT address '+id)
  })
  if(!blocks[2088].endsWith('що не')||!blocks[2089].includes("обов'язково, щоб були три свічки підряд."))throw Error('negation 2089–2090')
}


function collect(files) {
  const check=(v,s)=>{if (!v) throw Error(s)}
  const rows=f=>files[f].trimEnd().split('\n').slice(1).map(l=>l.split('\t'))
  function expand(s,max=89) {
    if (s==='-'||s==='—')return []
    let result=[]
    for(let p of s.split(/, */)){
      check(/^\d+(?:[–-]\d+)?$/.test(p),'range '+p)
      const [lo,hi=lo]=p.split(/[–-]/).map(Number)
      check(1<=lo&&lo<=hi&&hi<=max,'bounds '+p)
      for(let i=lo;i<=hi;i++){check(!result.includes(i),'duplicate');result.push(i)}
    }
    return result
  }
  const ids=Array.from({length:2324},(_,i)=>i+1)
  const r=rows('99/reverse.tsv'),a=rows('101/addresses.tsv'),b=rows('102/index.tsv'),g=rows('103/speech.tsv')
  check([r,a,b,g].every(t=>t.length===ids.length),'size')
  const plus=new Map(),ct=new Map()
  for(let [n,s] of rows('99/supplement.tsv')){
    check(ids.includes(+n)&&!plus.has(+n),'supplement')
    plus.set(+n,s)
  }
  for(let [i,line] of files['99/context.txt'].trimEnd().split('\n').entries()){
    const [range,topics]=line.split('|')
    check(files['99/context.md'].includes('| '+(i+1)+' | '+range.replace('-','–')+' |'),'context reference')
    for(let n of expand(range,2324)){check(!ct.has(n),'overlap');ct.set(n,[topics,i+1])}
  }
  const cards=rows('103/links.tsv'), comps=rows('102/comparison.tsv')
  check(cards.length===89&&comps.length===158,'card or fragment count')
  const byCard=cards.map(([k,,,,,s],ix)=>{
    check(+k===ix+1&&files['103/guide.md'].includes('<a id="r'+k+'"></a>'),'card')
    return new Set(expand(s,2324))
  })
  const table=[]
  for(let n of ids){
    let i=n-1
    check(+r[i][0]===n&&+r[i][1]<+r[i][2]&&[a,b,g].every(t=>t[i].slice(0,4).join()===r[i].slice(0,4).join()),'cue '+n)
    let tags={},old=false
    function mark(role,s){for(let k of expand(s)){(tags[k]??=[]).push(role)}}
    mark('А',r[i][5]);mark('В',r[i][9]);mark('Д',plus.get(n)||'-')
    if(ct.has(n))mark('Ф',ct.get(n)[0])
    mark('Ч',a[i][4]);mark('К',a[i][5])
    old=!!Object.keys(tags).length
    const [origin,u,role,l,h]=b[i].slice(4)
    check(origin===(old?'99+101':'102'),'source split '+n)
    for(let v of expand(a[i][6],2324))check(files['101/review.md'].includes('<a id="s'+v+'"></a>'),'anchor 101')
    if(!old){
      const comp=comps[+u-1]
      check(comp&&comp[0]===u&&comp[7]===role&&expand(comp[3],2324).includes(n)&&comp[4]===b[i][3]&&
            expand(comp[8],2324).includes(n)&&expand(comp[8],2324)[0]===+l&&expand(comp[8],2324).at(-1)===+h,'role '+n)
      check(files['102/reading.md'].includes('<a id="r'+u+'"></a>'),'anchor 102')
      check(/^([ПК]\d+|[ТО])$/.test(role),'unknown')
      if(role.length>1)mark(role[0]==='П'?'П':'С',role.slice(1))
    }else check([u,role,l,h].join()==='-,-,-,-','double role')
    mark('М',g[i][4])
    check(byCard.flatMap((v,j)=>v.has(n)?[j+1]:[]).join()===expand(g[i][4]).join(),'map '+n)
    table.push({n,old,tags,role,u,review:a[i][6],note:r[i][3],t:r[i][1],ct:ct.get(n)?.[1]||'-',range:old?'-':l+'–'+h})
  }
  return table
}

function render(t,files,notes){
 const previous={
 "1": [
  "[1 · отвод](scenes.md#s1)"
 ],
 "3": [
  "[309 · контекст](scenes.md#s309)"
 ],
 "6": [
  "[448 · отвод](scenes.md#s448)"
 ],
 "7": [
  "[448 · отвод](scenes.md#s448)"
 ],
 "9": [
  "[309 · пояснение](scenes.md#s309)",
  "[383 · пояснение](scenes.md#s383)",
  "[1601 · пояснение](scenes.md#s1601)"
 ],
 "11": [
  "[737 · пояснение](scenes.md#s737)"
 ],
 "12": [
  "[1064 · пояснение](scenes.md#s1064)"
 ],
 "13": [
  "[1122 · пояснение](scenes.md#s1122)"
 ],
 "15": [
  "[2170 · пояснение](scenes.md#s2170)"
 ],
 "16": [
  "[1195 · отвод](scenes.md#s1195)"
 ],
 "17": [
  "[753 · пояснение](scenes.md#s753)",
  "[2170 · пояснение](scenes.md#s2170)"
 ],
 "21": [
  "[230 · отвод](scenes.md#s230)"
 ],
 "22": [
  "[230 · отвод](scenes.md#s230)",
  "[938 · отвод](scenes.md#s938)"
 ],
 "23": [
  "[264 · отвод](scenes.md#s264)",
  "[1601 · пояснение](scenes.md#s1601)"
 ],
 "24": [
  "[2128 · отвод](scenes.md#s2128)"
 ],
 "25": [
  "[938 · отвод](scenes.md#s938)",
  "[1213 · контекст](scenes.md#s1213)"
 ],
 "28": [
  "[362 · пояснение](scenes.md#s362)",
  "[1303 · пояснение](scenes.md#s1303)"
 ],
 "29": [
  "[938 · отвод](scenes.md#s938)"
 ],
 "30": [
  "[264 · контекст](scenes.md#s264)",
  "[603 · отвод](scenes.md#s603)",
  "[1241 · отвод](scenes.md#s1241)"
 ],
 "32": [
  "[511 · пояснение](scenes.md#s511)"
 ],
 "34": [
  "[1544 · отвод](scenes.md#s1544)"
 ],
 "36": [
  "[511 · пояснение](scenes.md#s511)"
 ],
 "37": [
  "[500 · контекст](scenes.md#s500)"
 ],
 "38": [
  "[448 · отвод](scenes.md#s448)",
  "[500 · отвод](scenes.md#s500)"
 ],
 "39": [
  "[461 · контекст](scenes.md#s461)",
  "[500 · контекст](scenes.md#s500)",
  "[2059 · отвод](scenes.md#s2059)"
 ],
 "40": [
  "[362 · отвод](scenes.md#s362)",
  "[466 · отвод](scenes.md#s466)",
  "[1726 · отвод](scenes.md#s1726)"
 ],
 "42": [
  "[448 · контекст](scenes.md#s448)",
  "[559 · контекст](scenes.md#s559)"
 ],
 "44": [
  "[585 · контекст](scenes.md#s585)"
 ],
 "48": [
  "[665 · пояснение](scenes.md#s665)",
  "[1330 · контекст](scenes.md#s1330)",
  "[1501 · отвод](scenes.md#s1501)"
 ],
 "49": [
  "[1930 · спор](scenes.md#s1930)"
 ],
 "50": [
  "[2017 · отвод](scenes.md#s2017)",
  "[2036 · контекст](scenes.md#s2036)"
 ],
 "51": [
  "[665 · пояснение](scenes.md#s665)",
  "[1330 · контекст](scenes.md#s1330)",
  "[1501 · контекст](scenes.md#s1501)",
  "[1930 · спор](scenes.md#s1930)"
 ],
 "52": [
  "[1930 · спор](scenes.md#s1930)"
 ],
 "53": [
  "[1943 · контекст](scenes.md#s1943)"
 ],
 "56": [
  "[1943 · отвод](scenes.md#s1943)"
 ],
 "57": [
  "[1169 · контекст](scenes.md#s1169)"
 ],
 "62": [
  "[1195 · контекст](scenes.md#s1195)",
  "[1467 · контекст](scenes.md#s1467)",
  "[1767 · контекст](scenes.md#s1767)"
 ],
 "63": [
  "[1195 · контекст](scenes.md#s1195)",
  "[2084 · контекст](scenes.md#s2084)"
 ],
 "64": [
  "[1064 · контекст](scenes.md#s1064)",
  "[1213 · спор](scenes.md#s1213)"
 ],
 "65": [
  "[1064 · отвод](scenes.md#s1064)",
  "[1213 · контекст](scenes.md#s1213)",
  "[1587 · контекст](scenes.md#s1587)",
  "[1830 · контекст](scenes.md#s1830)"
 ],
 "66": [
  "[1149 · отвод](scenes.md#s1149)"
 ],
 "67": [
  "[1644 · спор](scenes.md#s1644)",
  "[1767 · пояснение](scenes.md#s1767)",
  "[2170 · контекст](scenes.md#s2170)"
 ],
 "68": [
  "[1169 · контекст](scenes.md#s1169)",
  "[1601 · отвод](scenes.md#s1601)",
  "[1644 · пояснение](scenes.md#s1644)",
  "[1691 · отвод](scenes.md#s1691)",
  "[1767 · пояснение](scenes.md#s1767)",
  "[2084 · контекст](scenes.md#s2084)",
  "[2170 · контекст](scenes.md#s2170)"
 ],
 "69": [
  "[1615 · контекст](scenes.md#s1615)",
  "[1637 · пояснение](scenes.md#s1637)"
 ],
 "88": [
  "[264 · контекст](scenes.md#s264)"
 ]
}
 const check=(v,s)=>{if(!v)throw Error(s)}
 const highlighted=(r,k)=>r.tags[k]&&r.tags[k].some(v=>v==='Ч'||v==='П')&&!r.tags[k].includes('М')
 const uniq=a=>[...new Set(a)]
 const groups=a=>a.reduce((z,i)=>{if(z.at(-1)?.[1]===i-1)z.at(-1)[1]=i;else z.push([i,i]);return z},[])
 const rows=groups(t.filter(r=>Object.keys(r.tags).some(k=>highlighted(r,k))).map(r=>r.n))
 const label=(x,y)=>x===y?String(x):x+'–'+y
 const ref=(n,m=n)=>'['+label(n,m)+'](../school102/index.tsv#L'+(n+1)+')'
 const card=k=>'['+k+'](guide.md#r'+k+')'
 const names=files['103/guide.md'].split('## [').slice(1).map(l=>l.split(']')[0])
 const line=r=>Object.entries(r.tags).map(([k,v])=>k+'='+v.join('')).join(' ')||'-'
 let idx=['SRT\tначало_мс\tзаметка\tисточники_по_карточкам\tфрагмент_99\tразбор_101\tразбор_102\tроль_102\tконтекст_102\tдобавление']
 const newLinks=new Map(),ch=new Map(),inverse=new Map()
 const arr=['# Восстановленные переходы к объяснениям Л1',
 '23 дополнения к 05fa608b. Исправлено после сверки 103Е. [Все темы](lookup.md) · [Все реплики](routes.tsv) · [Проверки и пределы](routes.md)',
 'Из 307 прежних пар в [103Г](../school103g/speech.tsv) уже есть 10 у карточки 69, №1035–1038 и 1491–1496. Остальные 297 требуют отдельной привязки. [Статус каждой пары](additions.tsv) сохраняет происхождение и различает новую ссылку и ссылку в основной карте.',
 'В каждой строке указаны карточки, для которых в краткой карте не было именно этой пары «реплика и карточка». Прошлые разборы 101 и 102 сохранены. Ссылка «читать вместе» даёт более широкий контекст в указателе. Пояснения принадлежат преподавателю.']
 check(rows.length===notes.length,'segments')
 const source="https://github.com/myenotshop/Crypto/blob/3202b5a466bfe208fd9463e20c4c46df8c6be348/%D0%BA%D1%83%D1%80%D1%81-%D1%82%D1%80%D0%B0%D0%BD%D1%81%D0%BA%D1%80%D0%B8%D0%BF%D1%86%D0%B8%D0%B8/1.%20%D0%9B%D0%B5%D0%BA%D1%86%D1%96%D1%8F%20%D0%A1%D1%82%D1%80%D1%83%D0%BA%D1%82%D1%83%D1%80%D0%B0%20%D1%80%D0%B8%D0%BD%D0%BA%D1%83.srt?plain=1#L"
 let pairs=0
 for(let [i,[a,b]] of rows.entries()){
    let [l,h,body]=notes[i]
    check(l<=a&&b<=h&&l>=1&&h<=2324&&body,'context')
    let kk=uniq(t.slice(a-1,b).flatMap(r=>Object.keys(r.tags).filter(k=>highlighted(r,k)))).sort((x,y)=>x-y)
    let print=[]
    for(let k of kk){
      const ns=t.slice(a-1,b).filter(r=>highlighted(r,k)).map(r=>r.n)
      pairs+=ns.length
      print.push(card(k)+' → '+groups(ns).map(([x,y])=>label(x,y)).join(', '))
      if(!ch.has(k))ch.set(k,[])
      ch.get(k).push('['+label(a,b)+'](restore.md#x'+a+')')
      for(let n of ns){newLinks.set(n,a)}
    }
    let links=uniq(t.slice(a-1,b).flatMap(r=>r.old?r.review.split(',').map(k=>'[101 · '+k+'](../school101/review.md#s'+k+')'):['[102 · '+r.u+'](../school102/reading.md#r'+r.u+')']))
    check(links.every(z=>!z.includes(' · -')),'review')
    arr.push('<a id="x'+a+'"></a>\n\n## №'+label(a,b)+' · читать вместе '+ref(l,h),'[Исходные строки SRT]('+source+(4*l-3)+'-L'+(4*h-1)+')',print.join(' · '),body,links.join(' · '))
 }
 check(pairs===307&&newLinks.size===231&&ch.size===16,'delta')
 for(let r of t) {
    idx.push([r.n,r.t,r.note,line(r),r.ct,r.review,r.u,r.role,r.range,newLinks.get(r.n)||'-'].join('\t'))
    for(let [k,vals] of Object.entries(r.tags))for(let v of vals){
      if(!inverse.has(k+v))inverse.set(k+v,[])
      inverse.get(k+v).push(r.n)
    }
 }
 const ix=['# От каждой карточки к материалу Л1','[Что означают буквы](routes.md) · [Обратный поиск](routes.tsv) · [23 дополнения](restore.md)',
 'Сначала читайте карточку и пояснение, затем открывайте номер в указателе. Буквы сохраняют вид ссылки в каждой редакции. Диапазоны показывают непрерывность адресов. Внутри них могут меняться говорящий, пример и смысл.']
 const onlyPages=review(t,mRoles,mNotes,mUrl).split('<a id="m').slice(1)
 let toc=[]
 const titles={'Ч':'чтение 101','П':'пояснение 102','М':'выбор 103','К':'контекст 101','С':'контекст 102','А':'указатель 99','В':'по показу 99','Д':'добавлено в 99Г','Ф':'тема фрагмента 99'}
 for(let [i,name] of names.entries()){
    const k=String(i+1)
    check(name.includes('№'+k+' · '),'title')
    if(!i||!names[i-1].startsWith(name.slice(0,4)))toc.push('['+name.slice(0,4)+'](#k'+k+')')
    ix.push('<a id="k'+k+'"></a>\n\n## ['+name+'](guide.md#r'+k+')')
    const parts=[]
    for(const b of onlyPages){
      const a=b.split('"')[0]
      if(b.includes('(guide.md#r'+k+')'))parts.push('['+a+'](only-map.md#m'+a+')')
    }
    if(parts.length)ix.push('**Только в подборке М** · '+parts.join(' · '))
    if(previous[k])ix.push('**Прежние темы сцен** · '+previous[k].join(' · '))
    if(k==='9')ix.push('**Продолжение ответа** · [Третья встречная и конец фразы о коррекции](phase.md#e1611) · [Первый LL](phase.md#e1614)')
    if(['9','24','25','27','29','64','69','88','89'].includes(k))ix.push('**Периоды** · [Контекст и поиск](period.md#p957) · [Все роли](period.md)')
    if(['25','27','29','32','34','56','67'].includes(k))ix.push('**Пример целиком** · [№1544–1554 · что можно было сделать](period.md#p1544)')
    if(['32','34'].includes(k))ix.push('**Различить два типа** · [№1451–1457 · к чему относятся 50%](scenes.md#half)')
    for(const [id,title,items] of [
      ['a','Возврат и число тел',[16,38,42,64,71]],
      ['b','Какие точки относятся к сравнению',[47,48,49,67,68]],
      ['c','На что не влияет прежний HL',[48,49,50,51,52,61,62]],
      ['d','Две даты на одной линии BOS',[48,62,64,75]]
    ])if(items.includes(i+1))ix.push('**Сверка архива** · ['+title+'](claims.md#'+id+')')
    if(k==='68')ix.push('**Дополнение преподавателя** · [№1666–1667](phase.md#e1667) · Продолжение вниз после условного выхода вверх в речи автора. [Контекст от №1661](phase.md#e1662). Отдельная привязка за пределами трёх прежних подборок.')
    if(ch.has(k))ix.push('**Восстановленные переходы** · '+ch.get(k).join(' · '))
    let list=[]
    for(let [v,title] of Object.entries(titles))if(inverse.has(k+v))list.push('- '+v+' · '+title+' · '+groups(inverse.get(k+v)).map(([a,b])=>ref(a,b)).join(', '))
    ix.push(list.join('\n')||'См. письменную карточку. В объединённых указателях здесь нет адреса реплики. Это не доказательство отсутствия упоминания в записи.')
 }
 ix.splice(2,0,toc.join(' · '))
 return {'routes.tsv':idx.join('\n')+'\n','restore.md':arr.join('\n\n')+'\n','lookup.md':ix.join('\n\n')+'\n'}
}

function validate(files,out) {
  function must(v,why){if(!v)throw Error(why)}
  const reverse=new Set(),forward=new Set(),claims=new Set(),actual=new Set()
  const tab=out['routes.tsv'].trimEnd().split('\n').slice(1)
  const raw=files['102/index.tsv'].trimEnd().split('\n').slice(1)
  const ids=new Map()
  let roles=0,only=0
  const row103=files['103/speech.tsv'].trimEnd().split('\n').slice(1)
  const row101=files['101/addresses.tsv'].trimEnd().split('\n').slice(1)
  const row99=files['99/reverse.tsv'].trimEnd().split('\n').slice(1)
  const sup=new Map(files['99/supplement.tsv'].trim().split('\n').slice(1).map(l=>l.split('\t')))
  const ct=files['99/context.txt'].trim().split('\n').map(l=>l.split('|'))
  function ns(s){let z=[];for(let m of s.matchAll(/(\d+)(?:[–-](\d+))?/g)){for(let i=+m[1];i<=+(m[2]||m[1]);i++)z.push(i)}return z.sort((a,b)=>a-b).join(',')}
  must(tab.length===2324,'count')
  for(let [ix,l] of tab.entries()){
    const [n,t,old,str,block,rev,u,role,h,x]=l.split('\t')
    const r=raw[ix].split('\t'),v=row101[ix].split('\t'),b=row99[ix].split('\t')
    must(+n===ix+1&&n===r[0]&&t===r[1]&&old===r[3]&&rev===v[6]&&u===r[5]&&role===r[6]&&h===(u==='-'?'-':r[7]+'–'+r[8]),'key')
    const ci=ct.findIndex(([range])=>{const [a,end]=range.split('-');return +a<=+n&&+n<=+end})
    must(block===(ci<0?'-':String(ci+1)),'context')
    const fields={'А':b[5],'В':b[9],'Д':sup.get(n)||'-','Ф':ci<0?'-':ct[ci][1],'Ч':v[4],'К':v[5],'М':row103[ix].split('\t')[4],'С':role[0]==='К'?role.slice(1):'-','П':role[0]==='П'?role.slice(1):'-'}
    const found={}
    let keys=new Set(),changed=false
    if(str!=='-')for(let p of str.split(' ')){
      const [k,c]=p.split('=')
      must(+k>=1&&+k<=89&&!keys.has(k)&&c,'card')
      keys.add(k)
      if(c==='М')only++
      if(/[ЧП]/.test(c)&&!c.includes('М')){claims.add(n+'/'+k);changed=true}
      for(let j of c){
        const key=n+'/'+k+'/'+j
        must(!reverse.has(key)&&Object.hasOwn(fields,j),'repeat')
        reverse.add(key)
        ;(found[j]??=[]).push(k)
      }
    }
    for(let [j,s] of Object.entries(fields))must(ns(s)===(found[j]||[]).join(','),'source '+n+' '+j)
    must(changed===(x!=='-'),'delta index')
    if(changed)ids.set(+n,+x)
  }
  for(let i=2084;i<=2091;i++){
    let [, , ,z,,p]=tab[i-1].split('\t')
    must(p==='2084'&&['64','69'].every(k=>z.split(' ').some(q=>q.startsWith(k+'=')&&q.includes('Ч')&&q.includes('М'))),'2084–2091')
  }
  let blocks=out['lookup.md'].split('<a id="k').slice(1)
  must(blocks.length===89,'lookup')
  let links=new Set(),back=new Set()
  for(let [j,b] of blocks.entries()){
    const k=j+1
    must(b.startsWith(k+'"></a>')&&b.includes('№'+k+' · ')&&b.includes('(guide.md#r'+k+')'),'heading')
    for(let m of b.matchAll(/restore\.md#x(\d+)/g))back.add(k+'/'+m[1])
    for(let l of b.split('\n').filter(s=>s.startsWith('- '))){
      const tag=l[2]
      for(let m of l.matchAll(/\[(\d+)(?:–(\d+))?\]\(\.\.\/school102\/index.tsv#L(\d+)\)/g)){
        must(+m[3]===+m[1]+1,'offset')
        for(let n=+m[1];n<=+(m[2]||m[1]);n++){
          forward.add(n+'/'+k+'/'+tag);roles++
        }
      }
    }
  }
  function equal(a,b){return a.size===b.size&&[...a].every(v=>b.has(v))}
  must(equal(forward,reverse)&&roles===forward.size,'inverse')
  const pages=out['restore.md'].split('<a id="x').slice(1)
  for(let p of pages){
    const [first,last,l,h,offset]=p.match(/## №(\d+)(?:–(\d+))? · читать вместе \[(\d+)–(\d+)\]\(\.\.\/school102\/index.tsv#L(\d+)\)/).slice(1)
    must(p.startsWith(first+'"></a>')&&+l<=+first&&+h>=+(last||first)&&+offset===+l+1,'window')
    must(p.includes(''+(4*l-3)+'-L'+(4*h-1)+')'),'SRT link')
    for(let i=+first;i<=+(last||first);i++)must(ids.get(i)===+first,'anchor')
    for(let m of p.matchAll(/\[(\d+)\]\(guide.md#r(\d+)\) → ([0-9–, ]+)/g)){
      must(m[1]===m[2],'target')
      links.add(m[1]+'/'+first)
      for(let num of ns(m[3]).split(',')){
        const pair=num+'/'+m[1]
        must(ids.get(+num)===+first&&!actual.has(pair),'pair')
        actual.add(pair)
      }
    }
  }
  must(equal(claims,actual)&&equal(links,back)&&pages.length===23&&actual.size===307&&ids.size===231,'all additions')
  return ['verified SRT '+tab.length,'cards '+blocks.length,'distinct cue/card pairs '+new Set([...reverse].map(s=>s.split('/').slice(0,2).join('/'))).size,'typed references '+roles,'only in 103 '+only,'restored pairs '+actual.size+' across '+ids.size+' cues in '+pages.length+' passages']
}

const notes=[
  [
    363,
    382,
    "Для классического движения автор измеряет откат примерно к половине отрезка от минимума до максимума предыдущего движения. Это база измерения. Положение HL требует отдельной проверки."
  ],
  [
    389,
    425,
    "Названы неглубокие откаты в двух примерах. Сопоставить с резюме №517–519. Описание 20–30 процентов и фразу о максимуме 20 процентов сохранить раздельно. Не ставить порог по среднему."
  ],
  [
    559,
    574,
    "График перевёрнут для объяснения снижения. В классическом примере коррекция идёт вверх, затем движение снова вниз. Упоминаются также импульсное снижение и боковики. Направление не определяет тип движения."
  ],
  [
    585,
    602,
    "До вычисления глубины нужно выбрать минимум и максимум. Автор задаёт вопрос, какие точки взять, и откладывает подробный ответ. Здесь ещё нет процедуры выбора."
  ],
  [
    703,
    716,
    "В титрах №705 и №708 стоит Hover, по предыдущему прослушиванию Люды — Lower. В №711–712 отчётливо различены подписи LH и LL в тексте. Затем идёт пример роста. Второе прослушивание остаётся открытым. Массовая замена слов недопустима."
  ],
  [
    733,
    736,
    "Требуются три тела за структурной точкой. Проверить роль самой точки. Обновление в сторону движения не следует автоматически называть сломом."
  ],
  [
    780,
    810,
    "Два тела пока недостаточны. После паузы третье прибавлено к двум на том же уровне. №796 читать с вариантами вопроса и пояснением №799–808. Правило подсчёта встречных при коррекции этим не установлено."
  ],
  [
    850,
    868,
    "Для продолжения вниз пример привязан к LL и трём телам ниже уровня. Автор допускает местную или более глубокую коррекцию. Дальнейшее снижение описывается как вероятное."
  ],
  [
    876,
    926,
    "Показаны разные интервалы одной свечи. У светлой растущей свечи на рисунке открытие внизу тела, закрытие наверху. По тени видно выход цены за пределы тела. Порядок всех движений внутри свечи по её форме не восстановить. Последнее — ограничение метода проверки."
  ],
  [
    927,
    938,
    "Для тёмной падающей свечи на том же примере открытие сверху тела и закрытие снизу. Не путать пояснение к цветовой схеме с правилом о допустимом цвете при прохождении уровня."
  ],
  [
    1035,
    1039,
    "В №1035–1036 автор сначала говорит, что вся свеча над HH не требуется. Затем в №1037–1038 говорит о закрытии и положении тела выше CONF. Долю пересечения и общее число тел из одной этой фразы не получить. Сопоставить с №733–736 и №1491–1496."
  ],
  [
    1068,
    1121,
    "Уровень строится от минимума свечи, образовавшей HL. Закрепление ниже него тремя телами автор называет сломом. Позже отдельно рассматривает обновление и продолжение вниз. Установленный слом сам по себе не гарантирует будущее снижение."
  ],
  [
    1122,
    1144,
    "Смежные вопросы различаются. На первый о трёх телах ниже HH и последующем росте в SRT нет однозначного ответа. В [первой записи прослушивания](../source.md#L7) «Да, це рахується» около 59:42 отнесено к первому вопросу. По [поздней сверке](../school101/review.md#s1122) адресат остаётся спорным. До независимого прослушивания сохраняем обе версии. №1142 отвечает на второй вопрос о позднем выходе за LH после выхода только тенью."
  ],
  [
    1145,
    1166,
    "Слом вниз после трёх тел допускает обратный разворот. Предыдущий структурный максимум служит обратным ориентиром в этом примере. Перспективный исход не подставлять в начальную оценку."
  ],
  [
    1328,
    1351,
    "Цвет, размер и расположение подписи помогают видеть выбранную вершину. Размеченный ориентир CONF не является состоявшимся выходом. Самопоправка о расположении относится к оформлению. В №1341–1343 Хомяк отдельно поясняет смысл CONF. В данном примере максимум при росте «є продовженням»."
  ],
  [
    1352,
    1377,
    "Пока движение внутри диапазона продолжается без подтверждения выше уровня, структурный минимум автор не ставит. Возможна более низкая точка. Подтверждение в примере требует выхода тремя телами."
  ],
  [
    1378,
    1389,
    "Последовательно названы первое, второе и третье тело. Лишь затем минимум всего рассматриваемого участка получает роль HL. Уровень проверки и время подтверждения — разные вещи."
  ],
  [
    1436,
    1454,
    "После личного объяснения трёх встречных вниз автор отмечает HH. Лишь затем выделяет границы, от которых оценивает глубину коррекции. Не перепутать очередность с названием точки."
  ],
  [
    1467,
    1489,
    "Пока цена торгуется внутри диапазона, автор ждёт и не назначает новый HL. В №1485–1486 поправляет оговорку о целях на структурные точки."
  ],
  [
    1483,
    1500,
    "Автор называет три выхода, отмечает возврат третьей ниже и засчитывает положение тела выше CONF. Затем ставит HL на минимуме всего хода. Не выводить отсюда ни долю тела, ни правило «двух достаточно». Сохранить расхождение с №2165–2168."
  ],
  [
    1526,
    1543,
    "Линия возможного BOS уже перенесена на новый минимум. Не связывать этот перенос с ещё не объявленным CONF в №1535."
  ],
  [
    1531,
    1554,
    "Первое тело, второе и третье, затем CONF и новый HL. В №1544–1554 ретроспективно обсуждается переход с дневного примера на 15 минут и час. Это не утверждение, что будущий результат был виден заранее, и не команда для входа."
  ],
  [
    1555,
    1565,
    "Началом коррекции автор объясняет постановку следующего HH. Далее он рисует линию BOS и собирается показать слом. Само появление линии не означает, что слом уже произошёл."
  ]
]

function review(table,decisions,notes,source) {
 const check=(v,s)=>{if(!v)throw Error(s)}
 const map=new Map(),keys=new Set()
 for(let r of table)for(let [k,l] of Object.entries(r.tags))if(l.join('')==='М'){
    if(!map.has(k))map.set(k,[])
    map.get(k).push(r.n)
    keys.add(k+'/'+r.n)
 }
 function group(ns){const ranges=[];for(let n of ns){if(ranges.at(-1)?.[1]===n-1)ranges.at(-1)[1]=n;else ranges.push([n,n])}return ranges}
 const units=group([...new Set([...map.values()].flat())].sort((a,b)=>a-b))
 const seen=new Set(),counter={'П':0,'К':0,'С':0},labels=new Map()
 for(let r of decisions.trim().split('\n')){
   const [k,...pairs]=r.split(' ')
   check(map.has(k)&&!seen.has(k)&&pairs.length===group(map.get(k)).length*2,'card '+k)
   seen.add(k)
   for(let [ix,[l,h]] of group(map.get(k)).entries()){
      let [n,v]=pairs.slice(2*ix)
      check(+n===l&&Object.hasOwn(counter,v),'mark '+k)
      counter[v]++
      labels.set(k+'/'+n,[h,v])
   }
 }
 check(seen.size===map.size&&notes.length===units.length,'missing')
 let out=['# 444 связи, выделенные только в краткой карте',
 'Предварительный разбор Люды по SRT и прежним записям. Независимая сверка открыта. [Карта](guide.md) · [Все редакции](lookup.md) · [Обратная проверка](routes.md)',
 'Здесь у пары «карточка и реплика» в таблице источников есть только буква М. Это не означает, что сама реплика встречается впервые. Внутри каждого пункта отдельно обозначено назначение каждой непрерывной ссылки в этой проверке. П — поясняет понятие или его применение в указанном контексте. К — помогает прочесть соседние условия. С — нужно сопоставить или различить, прямое доказательство по такой ссылке недопустимо. Буквы относятся только к этой странице.']
 const counts=Object.entries(counter).map(([k,v])=>k+' '+v).join(', ')
 out.push('Получилось '+map.size+' карточки, '+labels.size+' отдельные отсылки по карточкам и '+units.length+' участка речи. По назначению '+counts+'. При чтении вернуть обе границы указанного контекста. Любая реплика может затрагивать несколько понятий.')
 let nCues=0
 for(let [j,[a,b]] of units.entries()){
   let [lo,hi,note]=notes[j]
   check(lo<=a&&hi>=b&&note,'context '+a)
   const links=[]
   for(let [entry,[end,role]] of labels){
     const [k,n]=entry.split('/').map(Number)
     if(n<a||n>b)continue
     check(end<=b,'end')
     links.push('['+k+'](guide.md#r'+k+') · '+role+' · '+(end===n?n:n+'–'+end))
     for(let m=n;m<=end;m++)check(keys.delete(k+'/'+m),'duplicate')
   }
   nCues+=b-a+1
   out.push('<a id="m'+a+'"></a>\n\n## №'+(a===b?a:a+'–'+b)+' · [читать №'+lo+'–'+hi+']('+source+(lo*4-3)+'-L'+(hi*4-1)+')',links.join(' / '),note)
 }
 check(!keys.size&&nCues===337&&labels.size===64&&units.length===32,'unmatched')
 return out.join('\n\n')+'\n'
}
const mRoles="8 333 П\n9 1328 П 1410 К 1422 П\n13 703 С\n14 707 С\n15 1049 К\n17 838 П\n18 1289 П 1352 С\n19 1285 К\n22 300 К 665 П\n23 1621 К 1631 К\n25 963 П\n26 300 С\n27 976 К\n28 585 П 1269 К\n29 812 П 979 К 1025 К\n30 1023 К\n32 1455 С\n34 511 С 520 С\n36 457 К\n37 448 К\n40 433 П\n42 1256 К\n43 330 С\n46 676 П 1289 П 1352 П\n47 1273 К 1307 П 1517 К\n48 1273 К 1400 П\n49 1631 К\n50 1598 К\n51 649 С 1273 К\n52 658 С 700 К\n53 457 К\n54 665 П\n55 1023 К\n56 500 К\n65 1598 П 1627 П\n66 1523 К\n67 823 П\n68 864 К\n69 733 П 773 К 821 К\n71 943 П\n73 1057 С\n77 1295 К\n78 1285 К\n89 294 К 307 К"
const mNotes=[[294,308,"Сначала вопрос о преобладающем направлении, затем пересказ чужой оценки. 50% успеха не измерено. В №300–308 нет условия о совпадении со старшим направлением из письменной цитаты. Для соотношения масштабов читать №982–1021."],[328,342,"Границы предшествующего хода объясняют, откуда измеряется половина. Из этой речи нельзя восстановить конкретные подписи и шкалы на письменном рисунке."],[426,450,"Сначала личное ожидание отката и пропуск хода, затем краткое сравнение двух типов. С №448 начинается боковик. Для подробностей канала читать дальше. Здесь нет срока удержания."],[448,460,"Высказывание о частоте боковиков и накоплении сопоставляется с описанием диапазона. По нему не доказаны конкретный участник, его цель или точка выхода."],[500,520,"Правила постановки стопа и цели в диапазоне автор откладывает. В №511–516 перечисление и классический пример. Собственно импульсный тип в №517–519."],[511,520,"В №520 уже боковик. Ссылка из карточки импульсного движения нужна для различения третьего вида."],[585,602,"Качество определения крайних точек влияет на измерение коррекции и выбор типа. Вопрос о точном месте остаётся до следующих примеров."],[649,660,"Для №51 в ссылке дано снижение, для №52 — рост. Сохранить противопоставление. Прямое чтение для №51 начинается с №658, для №52 с №649. Не применять противоположное направление как определение."],[665,685,"Автор отличает впечатление на глаз от проверки точками. В показе роста называет и оформляет максимум. Оформление зелёным служит удобству."],[698,712,"№700–702 объясняют оформление. Карточка LH захватывает фразу о минимуме, LL — о максимуме. В №711 подписан LH, в №712 LL. Прежнее чтение звука расходится с SRT в №705 и №708. Независимый слух открыт."],[733,736,"Дано условие о телах за уровнем. Вопрос о том, какой уровень выбран, требует контекста, сам вид события из числа три не следует."],[767,785,"№773 — предположение о дальнейшем росте. Не устанавливает достаточность двух тел. Для счёта взять №780–810."],[812,825,"Уровень строят по краю свечи и проверяют на своём периоде. В №821–822 обсуждается возможное последующее действие. В №823–825 назван CONF. Из этих трёх строк отдельно направление не вывести."],[838,868,"Объяснение CONF при снижении сопоставляется с ростом. Условие о трёх телах у LL в №850–861. №864–866 о возможной глубине отката, не об обязательной дополнительной свече."],[941,948,"На вопрос о входе автор отделяет определение структуры от открытия позиции. Нельзя превращать этот ответ в разрешение входа."],[963,1004,"Рабочий масштаб и более старший контекст различаются. Месяц, неделя и день перечислены как роли в методике автора. Конкретный поиск в примере уточняется в №999–1002 на 15 минутах. Дневной график не назначает рабочий масштаб ученика."],[1023,1034,"Просьба сначала научиться определять структуру, затем вопрос о слабых свечах. При неясности автор говорит об ожидании, отказе от поиска и просмотре H4, если неясен H1. Не заменять правила выбранного периода автоматически."],[1049,1063,"99% в №1055 относится к уверенности автора в частоте использования приёма учениками. Это не оценка точности метода. В №1057–1059 звучит пример смены направления. Тождество конкретной письменной схеме не установлено."],[1253,1262,"Личный рассказ о двух позициях после примера возврата. Не подтверждает воспроизводимую точку входа и не показывает все условия работы в диапазоне."],[1269,1284,"Видимый рост выбран для начала демонстрации. Выбор начального участка не подтверждает отдельные HH, HL или весь ряд заранее. Длина обязательной истории не задана."],[1285,1302,"Названы три свечи и два локальных экстремума. Для вершины взять №1291–1296, для дна №1297–1302. В №1295–1296 есть условие об откате. Общее введение №1285–1288 не задаёт все сравнения верхов."],[1307,1329,"Разбирается отказ ставить вершину после одной встречной. Слова о личном приёме и показ трёх сводятся вместе только до №1329."],[1323,1329,"Последние две строки сообщают результат. Для основания прочитать предшествующий счёт трёх встречных."],[1352,1377,"Автор ждёт выхода за CONF перед постановкой структурного минимума HL. Сопоставление с локальной тройкой показывает различие задач. Из этого нельзя требовать CONF для самого наличия Swing."],[1383,1408,"После принятого продолжения уже можно определить опору возможного слома. Возможность провести линию не означает, что слом состоялся."],[1409,1419,"№1410 ссылается на предыдущую ситуацию. Дальше автор отказывается отмечать вершину при недостаточном числе встречных."],[1420,1446,"В титрах дважды «друга». Не заменять второе слово на третье. Условие о минимуме трёх прямо названо в №1443–1444."],[1447,1457,"В №1455–1457 обсуждается альтернативный импульсный ход. Ожидание половины в классическом примере выражено в №1451–1454."],[1507,1522,"Завершение действия при разметке. Фраза «і два» сама по себе не обосновывает правило двух свечей для HH или CONF."],[1520,1539,"Цена ещё внутри диапазона. №1523–1525 не удостоверяют CONF после слома. В этом показе затем идёт продолжение роста."],[1590,1614,"После слома вниз вначале ждут встречное движение. №1598–1600 — ожидание. В №1609–1614 после счёта автор отмечает первый LL."],[1621,1653,"В №1627–1630 оставлены две возможности. Тест LL с выносом отдельно от принятого продолжения. Для выбора LH нужен следующий фрагмент до №1653. В №1631–1637 его ещё нет."]]
const mUrl="https://github.com/myenotshop/Crypto/blob/3202b5a466bfe208fd9463e20c4c46df8c6be348/%D0%BA%D1%83%D1%80%D1%81-%D1%82%D1%80%D0%B0%D0%BD%D1%81%D0%BA%D1%80%D0%B8%D0%BF%D1%86%D0%B8%D0%B8/1.%20%D0%9B%D0%B5%D0%BA%D1%86%D1%96%D1%8F%20%D0%A1%D1%82%D1%80%D1%83%D0%BA%D1%82%D1%83%D1%80%D0%B0%20%D1%80%D0%B8%D0%BD%D0%BA%D1%83.srt?plain=1#L"
function run(files) {
  checkSource(files)
  const data=collect(files)
  const result=render(data,files,notes)
  result['only-map.md']=review(data,mRoles,mNotes,mUrl)
  const checks=validate(files,result)
  const cases=[
   ['routes.tsv','2089\t6217510\t79/61\t62=К 64=АВЧМ 67=К 69=АВЧМ','2089\t6217510\t79/61\t-'],
   ['lookup.md','[2084–2091](../school102/index.tsv#L2085)','[2090–2091](../school102/index.tsv#L2091)'],
   ['routes.tsv','1491\t4510480','1491\t4510481'],
   ['routes.tsv','1134\t3579560','1133\t3579560'],
   ['routes.tsv','67=К 69=К','67=Ч 69=К'],
   ['routes.tsv','49=К 63=ЧМ 64=Ч','49=К 63=ЧМ'],
   ['routes.tsv','34=П\t-\t-\t50\tП34','34=П\t-\t-\t50\tК34'],
   ['routes.tsv','1491\t4510480\t76/24\t67=Ч 69=Ч','1491\t4510480\t76/24\t67=Ч 69=ЧМ'],
   ['routes.tsv','\t79/91\t-\t-\t-\t158','\t79/91\t-\t-\t-\t157'],
   ['lookup.md','[563–569](../school102/index.tsv#L564)','[563–569](../school102/index.tsv#L565)'],
   ['lookup.md','[786–798](restore.md#x786)','[786–798](restore.md#x780)'],
   ['lookup.md','[904–926](../school102/index.tsv#L905)','[904–925](../school102/index.tsv#L905)'],
   ['restore.md','[69](guide.md#r69) → 1489–1496','[69](guide.md#r69) → 1489–1495'],
   ['restore.md','[1483–1500](../school102/index.tsv#L1484)','[1483–1499](../school102/index.tsv#L1484)'],
   ['restore.md','[9](guide.md#r9) → 1446','[9](guide.md#r47) → 1446']
  ]
  for(const [file,x,y] of cases){
    const tmp={...result,[file]:result[file].replace(x,y)}
    if(result[file]===tmp[file])throw Error('test absent '+x)
    let found=false
    try{validate(files,tmp)}catch(e){checks.push('rejected '+file+' '+e.message);found=true}
    if(!found)throw Error('accepted '+x)
  }
  validate(files,result)
  checks.push('rejected '+cases.length+'/'+cases.length+' then restored')
  for(let [x,y] of [['що не\n\n2090','що\n\n2090'],['01:43:37,510 -->','01:43:37,511 -->'],['\n2089\n','\n2090\n']]){
    const srt=files.srt.replace(x,y)
    let found=false
    try{checkSource({...files,srt})}catch(e){found=true;checks.push('source mutation rejected '+e.message)}
    if(!found)throw Error('source change undetected '+x)
  }
  checkSource(files)
  for(let v of [mRoles.replace('18 1289 П 1352 С','18 1289 П'),mRoles.replace('13 703 С','13 704 С'),mRoles.replace('14 707 С','14 707 А')]){
    let found=false
    try{review(data,v,mNotes,mUrl)}catch(e){found=true;checks.push('single-source mutation rejected '+e.message)}
    if(!found)throw Error('unexpected role')
  }
  checks.push('map-only 444 pairs, 337 cues, 64 ranges, 32 passages')
  return {...result,'routes-check.txt':checks.join('\n')+'\n'}
}

const files=Object.fromEntries(names.map(s=>[s,get('../school'+s)]))
files.srt=get("../../../курс-транскрипции/1. Лекція Структура ринку.srt")
const results=run(files)
for(const [p,v] of Object.entries(results)){
  if(process.argv[2]==='build')writeFileSync(new URL(p,import.meta.url),v)
  if(get(p)!==v)throw Error('stale '+p)
}
console.log(results['routes-check.txt'])
