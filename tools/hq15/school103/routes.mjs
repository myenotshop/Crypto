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
 'Люда, первая редакция. Требуется сверка Светы. [Все темы](lookup.md) · [Все реплики](routes.tsv) · [Проверки и пределы](routes.md)',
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
 let toc=[]
 const titles={'Ч':'чтение 101','П':'пояснение 102','М':'выбор 103','К':'контекст 101','С':'контекст 102','А':'указатель 99','В':'по показу 99','Д':'добавлено в 99Г','Ф':'тема фрагмента 99'}
 for(let [i,name] of names.entries()){
    const k=String(i+1)
    check(name.includes('№'+k+' · '),'title')
    if(!i||!names[i-1].startsWith(name.slice(0,4)))toc.push('['+name.slice(0,4)+'](#k'+k+')')
    ix.push('<a id="k'+k+'"></a>\n\n## ['+name+'](guide.md#r'+k+')')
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
    "Сначала речь о закрытии, затем автор уточняет положение тела выше CONF. Вся свеча над HH не требуется. Долю пересечения и общее число тел из одной этой фразы не получить. Сопоставить с №733–736 и №1491–1496."
  ],
  [
    1068,
    1121,
    "Уровень строится от минимума свечи, образовавшей HL. Закрепление ниже него тремя телами автор называет сломом. Позже отдельно рассматривает обновление и продолжение вниз. Установленный слом сам по себе не гарантирует будущее снижение."
  ],
  [
    1122,
    1144,
    "Смежные вопросы различаются. На первый о трёх телах ниже HH и последующем росте в SRT нет однозначного ответа. Принадлежность услышанного ранее согласия около 59:42 спорна. №1142 отвечает на второй вопрос о позднем выходе за LH после выхода только тенью."
  ],
  [
    1145,
    1166,
    "Слом вниз после трёх тел допускает обратный разворот. Предыдущий структурный максимум служит обратным ориентиром в этом примере. Перспективный исход не подставлять в начальную оценку."
  ],
  [
    1328,
    1351,
    "Цвет, размер и расположение подписи помогают видеть выбранную вершину. Размеченный ориентир CONF не является состоявшимся выходом. Самопоправка о расположении относится к оформлению."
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

function run(files) {
  checkSource(files)
  const result=render(collect(files),files,notes)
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
