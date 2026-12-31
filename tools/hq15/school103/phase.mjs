// Teacher index only. No network, media, learner, model client or assessment keys.
import {readFileSync,writeFileSync} from 'node:fs'
const get=p=>readFileSync(new URL(p,import.meta.url),'utf8')
const names=["78/cue_notes.json","81/frames.tsv","89/extrema.tsv","89/README.md","102/index.tsv","103g/edges.tsv","103g/impact.tsv","103/routes.tsv","103/between-show.tsv"]
const order='up1 min1 high1 target line1 up2 min2 high2 line2 shadow downBodies down oldTop alternative counter low open level test two word three point aside top line3 ifUp stillDown'
const preconditions={min1:'up1',target:'high1',line1:'min1',up2:'target',min2:'up2',line2:'min2',shadow:'line2',downBodies:'line2',down:'downBodies',oldTop:'down high2',alternative:'down oldTop',counter:'down',low:'counter',open:'low',level:'low',test:'level',two:'level',word:'level',three:'two',point:'three',top:'three',line3:'top',ifUp:'line3',stillDown:'three'}
const source="https://github.com/myenotshop/Crypto/blob/1edc9690eceee9edcc1c8ee45c59e0323a350ebe/%D0%BA%D1%83%D1%80%D1%81-%D1%82%D1%80%D0%B0%D0%BD%D1%81%D0%BA%D1%80%D0%B8%D0%BF%D1%86%D0%B8%D0%B8/1.%20%D0%9B%D0%B5%D0%BA%D1%86%D1%96%D1%8F%20%D0%A1%D1%82%D1%80%D1%83%D0%BA%D1%82%D1%83%D1%80%D0%B0%20%D1%80%D0%B8%D0%BD%D0%BA%D1%83.srt?plain=1#L"
const bounds=["1489/1496/67","1497/1499/48","1507/1514/47","1519/1522/67","1526/1530/62","1532/1535/67","1536/1539/48","1555/1559/47","1560/1571/62","1576/1580/64","1582/1587/64","1588/1589/62","1590/1592/63","1593/1597/65","1598/1611/9","1612/1614/50","1627/1630/65","1631/1633/68","1634/1636/68","1638/1638/68","1639/1639/68","1640/1640/68","1641/1643/49","1644/1647/48","1648/1653/49","1661/1662/63","1663/1665/63","1666/1667/68"]
function check(v,msg){if(!v)throw Error(msg)}
function tab(s){return s.trimEnd().split('\n').slice(1).map(x=>x.split('\t'))}
function times(t){
  const m=t.match(/^(\d\d):(\d\d):(\d\d),(\d\d\d)$/)
  check(m,'format')
  return ((+m[1]*60 + +m[2])*60 + +m[3])*1000 + +m[4]
}
function show(n){return [Math.floor(n/3600000),Math.floor(n/60000)%60,Math.floor(n/1000)%60].map(i=>String(i).padStart(2,'0')).join(':')+','+String(n%1000).padStart(3,'0')}
function evidence(f){
  const src=f.srt.trimEnd().split('\n\n')
  const idx=tab(f['102/index.tsv']),links=tab(f['103/routes.tsv'])
  const rows=src.map((p,j)=>{
    const [n,range,t,...etc]=p.split('\n'),[lo,hi]=range.split(' --> ').map(times)
    const r=idx[j],s=links[j]
    check(!etc.length&&+n===j+1&&n===r[0]&&s[0]===n&&s[1]===r[1]&&s[2]===r[3]&&lo===+r[1]&&hi===+r[2]&&hi>lo,'index '+n)
    return {n:+n,lo,hi,t,topics:s[3].split(' ').map(x=>+x.split('=')[0])}
  })
  check([rows,idx,links].every(t=>t.length===2324),'complete')
  const frames=tab(f['81/frames.tsv']).map(([id,t,set,cue])=>{
    const n=rows.find(r=>r.lo<=+t&&+t<r.hi)?.n
    check((n?String(n):'-')===cue&&Math.round(+id*1000/60)===+t,'frame '+id)
    return {id:+id,t:+t,n:n||0,set}
  })
  check(frames.length===579&&frames.every((q,i)=>!i||q.t>frames[i-1].t),'frame order')
  const at=k=>frames.find(q=>q.id===k)
  const transition=tab(f['103/between-show.tsv']).filter(r=>[294693,294800].includes(+r[0]))
  check(transition.length===2&&transition.every(([id,time,part,page,cell,zoom,y,x,count],i)=>
      +id===[294693,294800][i]&&at(+id)?.t===+time&&at(+id)?.n===1639+i&&+y===671&&+count===2+i)
      &&at(294800).t-at(294693).t===1783&&frames.indexOf(at(294693))+1===frames.indexOf(at(294800)),'two to three')
  const notes=JSON.parse(f['78/cue_notes.json'])
  for(let [id,n,part] of [[290072,1609,''],[290073,1609,''],[294138,1635,'тень ниже'],[294627,1638,'два тела'],[294831,1640,'третье'],[295207,1642,'обведены']]){
    check(at(id)?.n===n,'match '+id)
    if(part)check(notes.some(([a,b,u,s])=>a<=n&&n<=b&&s.includes(String(id))&&s.includes(part)),'evidence '+id)
  }
  const interval=(a,b)=>frames.filter(x=>x.t>=rows[a-1].lo&&x.t<rows[b-1].hi)
  check(!interval(1526,1539).length&&!interval(1650,1667).length,'unexpected frames')
  const before=at(295880),after=at(303211)
  check(before?.t===4931333&&after?.t===5053517&&frames.indexOf(before)+1===frames.indexOf(after),'display gap')
  check(before.t<rows[1660].lo&&rows[1661].hi<after.t&&f['89/README.md'].includes('295880 и 303211'),'line transfer')
  const peaks=[]
  const ext=tab(f['89/extrema.tsv'])
  check(ext.length===61,'bars')
  for(let [id,len] of [[294213,19],[294380,19],[295855,23]]){
    const bars=ext.filter(r=>+r[0]===id)
    check(bars.length===len,'view')
    const lows=bars.map(r=>+r[5])
    for(let [i,r] of bars.entries()){
      const local=i>0&&i<bars.length-1&&lows[i]<lows[i-1]&&lows[i]<lows[i+1]
      check(+r[1]===at(id).t&&+r[2]===at(id).n&&Number(local)===+r[6],'local '+id)
      check(r[3]===new Date(Date.UTC(2021,3,25+i)).toISOString().slice(0,10),'bar order')
    }
    const max=bars.filter(r=>+r[5]===Math.min(...lows))
    const latest=bars.filter(r=>+r[6]).at(-1)
    check(max.length===1&&max[0][3]==='2021-05-10'&&latest[3]===(len===23?'2021-05-14':'2021-05-12'),'peak')
    peaks.push([id,len,max[0][3],latest[3]])
  }
  return {rows,frames,before,after,peaks}
}
function graph(f){
  const all=tab(f['103g/edges.tsv']),calls=tab(f['103g/impact.tsv'])
  const nodes=Array.from({length:89},(_,i)=>i+1)
  const adj=new Map(nodes.map(i=>[i,[]]))
  for(let [a,b,role,v] of all){
    check((['основание','условие'].includes(role)?'1':'0')===v,'role')
    if(v==='1')adj.get(+a).push(+b)
  }
  check(all.length===365&&calls.length===89&&[...adj.values()].flat().length===145,'graph size')
  const reach=(root)=>{
    const got=new Map(),queue=[[root]]
    for(let path of queue){
      for(let next of adj.get(path.at(-1))){
        check(next!==root,'cycle')
        if(!got.has(next)){got.set(next,[...path,next]);queue.push([...path,next])}
      }
    }
    return got
  }
  let routes=new Map(nodes.map(i=>[i,reach(i)]))
  for(let [i,[k,d,indirect,count]] of calls.entries()){
    const dest=nodes.filter(j=>routes.get(j).has(+k))
    const listed=[d,indirect].filter(x=>x!=='-').flatMap(x=>x.split(',').map(Number)).sort((a,b)=>a-b)
    check(+k===i+1&&dest.length===+count&&listed.join()===dest.join(),'impact')
  }
  return routes
}
function parse(text){
  return text.trimEnd().split('\n').map(l=>{
    const [a,b,c,id,deps,s,phrase]=l.split('|')
    return {a:+a,b:+b,c:+c,id,deps:deps?deps.split(' '):[],s,phrase}
  })
}
function walk(list,available,skip=new Set()){
  const known=new Set()
  for(let e of list){
    if(e.b>available.length)break
    if(skip.has(e.id)||!e.deps.every(x=>known.has(x)))continue
    check(available.slice(e.a-1,e.b).some(z=>z.t.includes(e.phrase)),'wording '+e.id)
    check(/[.!?…]$/.test(available[e.b-1].t.trim()),'unfinished '+e.id)
    if(e.id==='counter')check(available[1609].t.endsWith('це в мене')&&available[1610].t.trim()==='корекція.','split phrase')
    known.add(e.id)
  }
  return [...known]
}
function trace(f,list) {
  const {rows,frames,before,after,peaks}=evidence(f)
  const paths=graph(f)
  const seen=new Map(),added=[]
  for(let [j,e] of list.entries()){
    check(e.a<=e.b&&e.a>(list[j-1]?.b||0)&&!seen.has(e.id)&&e.deps.every(x=>seen.has(x)),'sequence '+e.id)
    check([e.a,e.b,e.c].join('/')===bounds[j]&&e.s&&e.phrase,'scope '+e.id)
    if(!rows.slice(e.a-1,e.b).some(r=>r.topics.includes(e.c)))added.push(e.id)
    seen.set(e.id,e)
  }
  check(added.join()==='stillDown','new route')
  check(list.length===28&&list.map(x=>x.id).join(' ')===order,'order')
  for(let [id,inputs] of Object.entries(preconditions)){
    check(seen.get(id).deps.join(' ')===inputs,'prerequisite '+id)
  }
  check(list.every(x=>Object.hasOwn(preconditions,x.id)||!x.deps.length),'extra prerequisite')
  check(seen.get('line3').b===1662&&seen.get('down').b===1589&&seen.get('oldTop').b===1592&&seen.get('low').b===1614&&seen.get('point').b===1643,'endpoints')
  check(seen.get('ifUp').s.startsWith('Только условие')&&seen.get('ifUp').c===63&&seen.get('stillDown').c===68,'direction')
  const report=[]
  for(let cut=1488;cut<=1667;cut++){
    const known=walk(list,rows.slice(0,cut))
    const expected=list.filter(r=>r.b<=cut).map(r=>r.id)
    check(known.join()===expected.join(),'prefix')
    const last=known.at(-1)||'-'
    const has=id=>known.includes(id)
    const label=has('line3')?'LH':has('oldTop')?'HH':'-'
    check(label===(cut>=1662?'LH':cut>=1592?'HH':'-'),'anchor')
    check(has('counter')===(cut>=1611)&&has('down')===(cut>=1589)&&has('low')===(cut>=1614)&&has('three')===(cut>=1640)&&has('point')===(cut>=1643)&&has('top')===(cut>=1653),'time')
    check(!has('ifUp')||has('line3'),'condition')
    const n=frames.filter(x=>x.t<=rows[cut-1].hi&&x.t>=rows[1488].lo).length
    report.push([cut,rows[cut-1].hi,last,known.length,label,+has('down'),+has('low'),+has('three'),+has('point'),+has('top'),+has('ifUp'),n].join('\t'))
  }
  const changes=new Map()
  for(let item of list){
    let afterDrop=new Set(walk(list,rows,new Set([item.id])))
    let affected=list.filter(e=>!afterDrop.has(e.id)&&e!==item).map(e=>e.id)
    changes.set(item.id,affected)
  }
  for(let id of ['word','shadow','aside','test','ifUp','line1','point'])check(!changes.get(id).length,'unneeded '+id)
  for(let [key,required,safe] of [['three','point top line3 ifUp stillDown','down oldTop low'],['counter','low level point top line3','down oldTop'],['high2','oldTop alternative','down three line3'],['up2','min2 line2 down','line1 min1']]){
    check(required.split(' ').every(x=>changes.get(key).includes(x))&&safe.split(' ').every(x=>!changes.get(key).includes(x)),'drop '+key)
  }
  return {rows,frames,before,after,peaks,paths,report,changes}
}
function build(f,raw){
  const list=parse(raw)
  const {rows,frames,before,after,peaks,paths,report,changes}=trace(f,list)
  const byId=x=>list.find(e=>e.id===x)
  const tag=(a,b)=>'[№'+a+(a===b?'':'–'+b)+']('+source+(4*a-3)+'-L'+(4*b-1)+')'
  const ref=id=>'[№'+byId(id).b+'](#e'+byId(id).b+')'
  const path=(a,b)=>paths.get(a).get(b).map(k=>'['+k+'](../school103g/guide.md#r'+k+')').join(' → ')
  const d=[
    '# Л1 · Когда можно назвать слом и когда меняется обратная опора',
    '[Условия проверки](phase-start.md) · [180 срезов](prefix.tsv) · [Проверки](phase-check.txt) · [Вернуться к 89 карточкам](lookup.md)',
    '**Один разобранный показ. Первая линия, требуется независимая сверка.** На '+ref('down')+' Хомяк уже назвал слом вниз. Он поставит первый LL на '+ref('low')+', назовёт LH на '+ref('point')+' и скажет о переносе на '+ref('line3')+'. Обратный уровень между этими событиями автор сначала связывает с прошлой вершиной HH на '+ref('oldTop')+'. Приписать ему на этом шаге знание будущего LH было бы ошибкой.',
    '## Что нельзя превращать в обязательные условия',
    'У [карты изменений](../school103g/impact.tsv) 103Г теперь 145 связей с ролью основания или условия из 365. Сверены все 89 списков зависимых карточек. Стрелка здесь ведёт от темы к теме, которую придётся пересмотреть при правке. Одновременное требование всех этих признаков на текущей свече привело бы к следующим ошибкам.',
    '| Если читать связь буквально | Как разбирать именно этот показ |\n|---|---|\n'+[
      [path(53,51)+' и '+path(53,52),'Для определения флета проверяется отсутствие обоих направленных рядов. Одновременное наличие обоих рядов не требуется.'],
      [path(12,69),'Для более низкого HL в разобранном исключении важно отсутствие закрепления тремя телами за прежней опорой. Учитывать весь контекст №1783–1829.'],
      [path(57,51)+' и '+path(57,52),'Сначала выбрать прежний ряд. Перед сломом вниз в этом показе был рост. Не требовать уже построенного снижающегося ряда.'],
      [path(62,49)+' и '+path(62,50),'Решение автора о сломе опирается на ход у структурного минимума. Оба новых экстремума относятся к последующей части показа.'],
      [path(63,49),'Различать первое назначение обратного уровня от HH и более позднее переназначение на LH.'],
      [path(65,50),'После BOS допустимы варианты. Наличие нового LL нельзя требовать для обсуждения этих вариантов уже в №1593–1597.']
    ].map(r=>'| '+r.join(' | ')+' |').join('\n'),
    'Это проверка способа чтения учебной карты. Доказательств такой ошибки в ответах Енота здесь нет. Граф редактирования остаётся прежним.',
    'В [предыдущей редакции](https://github.com/myenotshop/Crypto/blob/dad1d0342e4ac66f81552d08074e9787891d1fd9/tools/hq15/school103/phase.md#e1610) граница проходила между №1610 и №1611 внутри предложения. Перенесена на 520 мс до конца фразы. Счёт трёх завершён в №1609, автор называет коррекцию к концу №1611. На №1610 шаг теперь ещё открыт. Первый LL по-прежнему назван к концу №1614. Вставку о периодах между №1539 и №1555 читать [полностью](period.md#p1544).',
    '## Хронология от роста до продолжения снижения',
    'Время означает конец последней строки SRT в группе. Номера в столбце «Опора» ведут на конец более ранней группы. Это реконструкция объяснения по знакомому примеру. Опоры выбраны вручную, некоторые условны. Пропуски между группами доступны в [построчном указателе](routes.tsv).',
    '| Речь | Конец SRT | Карточка | Опора | Что установлено и где граница |\n|---|---|---|---|---|\n'+list.map(e=>[
      '<a id="e'+e.b+'"></a>'+tag(e.a,e.b),show(rows[e.b-1].hi),'['+e.c+'](lookup.md#k'+e.c+')',e.deps.map(ref).join(' + ')||'—',e.s
    ].join(' | ')).map(x=>'| '+x+' |').join('\n'),
    'Добавление к [карточке 68](lookup.md#k68) — '+tag(1666,1667)+' с условием '+tag(1663,1665)+' перед ним. Это отдельное дополнение к трём прежним подборкам. В исходной таблице маршрутов его нет.',
    'Сверено с [разбором №1507 Штаба 1.6](../shift21/one_more.md). Автору достаточно увиденного. Фраза «ще одна» не позволяет установить, сколько встречных свечей он уже учитывал. При переносе в упражнение нельзя задавать по этой реплике порог в одну свечу.',
    '## Что видно по изображениям',
    'В [описи](../school81/frames.tsv) проверены время и попадание в реплику для '+frames.length+' отметок. Для №1644–1647 см. [отдельную проверку 65 снимков](gesture.md). Сверены прежние [наблюдения](../school78/cue_notes.json) и [замеры](../school89/README.md). Нового просмотра непрерывного видео не было. По [более точной сверке](between-show.tsv#L10-L11) на 294693 в №1639 ещё два тела, на 294800 в №1640 уже три. Между этими соседними адресами отбора 1783 мс по округлённым меткам. Прежние 294627 и 294831 давали более широкий интервал. На 295207 отмечен участок. Реплика №1639 со словом confirma не устанавливает момент, когда автор принял продолжение.',
    '| Кадр | Свечей в замере | Высший пик участка | Последний локальный пик |\n|---|---|---|---|\n'+peaks.map(r=>'| '+r.join(' | ')+' |').join('\n'),
    'На трёх видах одного участка верхняя точка (минимальная экранная координата y) отличается от последней локальной вершины. Сравнение соседей выполнено только для уже отобранного изображения. Нельзя переносить знание правого соседа на время самой вершины. Даты принадлежат показу автора. Эти кадры не образуют три новых задачи и не задают рабочий таймфрейм.',
    'На '+before.id+' ('+show(before.t)+') видна прежняя линия, на '+after.id+' ('+show(after.t)+') другая. Интервал между наблюдениями '+((after.t-before.t)/1000).toFixed(3).replace(".",",")+' с. [Г49](../shift21/g49_show.md) уточняет, что у LH есть линия BOS, у последнего зелёного HH её уже нет, а историческая у HL сохранилась. Это предел разрешения подборки. Время рисования линии и задержку относительно речи по этим точкам определить нельзя.',
    '## Память пробелов',
    'Владелец проверки — Люда. Нужна независимая сверка Светы по исходному фрагменту с указанием времени, кадра и расхождений. До неё все четыре вопроса открыты. При расхождении сохранить обе версии и перепроверить перечисленные ниже зависимые шаги.',
    ...[
      [1,1526,1539,'Нет PNG внутри отрывка. Сопоставить минимумы, сначала отмеченный и названный после нового CONF, с точками привязки линии до и после. Для связи №1560–1571 нужен тот же масштаб и совпадение реального уровня. До проверки связь с последним HL условна.'],
      [2,1638,1641,'На 294693 ещё видны два тела, на 294800 уже три. Это границы появления на экране. Момент закрытия третьей свечи и смысл слова в №1639 проверять отдельно. Упоминание CONF в №1639 само по себе не подтверждает принятие двух тел.'],
      [3,1644,1647,'[В 00](names.md#switch) первая линия слышит HH и HL при сравнении с прежним ростом. Нужны второй слух и сверка указания по оригиналу. Закрыть при однозначной привязке. До этого сравнение не подменяет указание о высшей точке №1648–1653.'],
      [4,1661,1667,'В №1650–1667 нет PNG в 00 и E. На [отдельном JPG 01-22-51](https://github.com/myenotshop/Crypto/blob/e2a88cee7d00870f89a78ac9ab03a40615b5494d/tools/bos17/review17/visual.md) у LH есть BOS, у HL остался прежний BOS, от HH линия не идёт. Имя JPG и часы 20:26:53 не доказывают, что это 298292. В прежних записях сторон есть расхождение по 298292, на 13 мс позже конца №1662. Проверить последний кадр со старой и первый с новой линией с учётом сдвига экрана. Если было удаление, отдельно записать промежуток без линии. До этого перенос подтверждён по речи и разнесённым наблюдениям.']
    ].map(([i,a,b,msg])=>'**G103-'+i+'** · '+tag(a,b)+' · '+show(rows[a-1].lo)+'–'+show(rows[b-1].hi)+' · '+msg),
    '## Если убрать одно основание',
    'Для каждой из 28 групп скрывали только её, оставляя остальные реплики. В таблице указаны группы, которые больше нельзя обосновать по выбранной цепочке. Слова остаются в источнике. Потеря обоснования не доказывает противоположное.',
    '| Скрыт шаг | Затронуты другие шаги |\n|---|---|\n'+list.map(e=>'| '+ref(e.id)+' | '+(changes.get(e.id).map(ref).join(', ')||'нет')+' |').join('\n'),
    'Удаление №1643 не лишает опоры №1653, №1662 и №1665. На №1648–1653 Хомяк заново называет весь признак LH для рассматриваемого отрезка после №1640. При удалении №1639 вывод по третьему телу сохраняется. При удалении №1640 основание для последующей разметки LH теряется, а уже сделанный вывод о сломе вниз сохраняется. При удалении №1555–1559 теряется привязка к прежнему HH, новый выбор вершины по участку по-прежнему обоснован.',
    '## Проверка расчёта',
    'Команда из этой папки — node phase.mjs. Сверяет с сохранёнными результатами. Флаг build пересобирает три производных файла. Исходная версия проверена в V8. Пересборка 103Е проверена также в Node.js 24.24.',
    'Для каждого окончания №1488–1667 проверка получает только начало субтитров до этой границы. В prefix.tsv отмечены завершённые группы и последняя явно назначенная в речи обратная опора. HH до конца №1661 в этом столбце не доказывает, что старая линия ещё отображалась. png_count — число отметок описи от начала №1489 по границу включительно. План и короткие текстовые признаки подготовлены по полному знакомому показу. Автоматическая проверка подтверждает согласованность порядка, она не оценивает понимание смысла, полноту слов или самостоятельную точность Енота.'
  ]
  const checks=['Known example, teacher analysis only','2324 cues, 579 frame references, 61 bars in three views, 89 cards, 145/365 links','180 prefixes, 28 removals, 1 extra link to card 68']
  function reject(name,source,steps,reason){
    try{trace(source,steps)}catch(err){
      check(err.message.includes(reason),name+' unexpected: '+err.message)
      checks.push(name+' rejected: '+err.message);return
    }
    throw Error(name+' accepted')
  }
  for(const [id,field,value,reason] of [
    ['down','deps',['low'],'sequence'],['oldTop','deps',['top'],'sequence'],['word','deps',['three'],'sequence'],
    ['top','deps',['point'],'prerequisite'],['point','deps',[],'prerequisite'],['line3','deps',['oldTop'],'prerequisite'],['low','deps',['down'],'prerequisite'],
    ['ifUp','s','Фактический слом','direction'],['stillDown','c',63,'scope'],['line3','b',1661,'scope'],['ifUp','c',68,'scope'],['counter','b',1610,'scope'],['low','a',1611,'sequence']
  ])reject(id+' '+field,f,list.map(x=>x.id===id?{...x,[field]:value}:x),reason)
  for(const [k,s,v,reason] of [
    ['srt','01:20:38,270\nкорекція.','01:20:38,270\nструктура.','split phrase'],['srt','і нашу точку lower high.','і нашу точку lower high,','unfinished point'],
    ['srt','01:19:31,760','01:19:31,761','index 1589'],['srt','Якщо зараз','Зараз','wording ifUp'],
    ['103/between-show.tsv','671\t1474\t2\t-\n294800','671\t1474\t3\t-\n294800','two to three'],
    ['103/between-show.tsv','294800\t4913333','294800\t4913334','two to three'],
    ['81/frames.tsv','294831\t4913850\t0E\t1640','294831\t4913850\t0E\t1639','frame 294831'],
    ['81/frames.tsv','303211\t5053517','303211\t5053518','frame 303211']
  ])reject(reason,{...f,[k]:f[k].replace(s,v)},list,reason)
  return {'phase.md':d.join('\n\n')+'\n','phase-check.txt':checks.join('\n')+'\n','prefix.tsv':['cut\tend_ms\tlast_group\tgroups\tlast_spoken_anchor\tdown\tlow\tthree\tpoint\ttop\tifUp\tpng_count',...report].join('\n')+'\n'}
}
const files=Object.fromEntries(names.map(s=>[s,get('../school'+s)]))
files.srt=get("../../../курс-транскрипции/1. Лекція Структура ринку.srt")
const results=build(files,get('phase.txt'))
for(const [p,v] of Object.entries(results)){
  if(process.argv[2]==='build')writeFileSync(new URL(p,import.meta.url),v)
  if(get(p)!==v)throw Error('stale '+p)
}
console.log(results['phase-check.txt'])
