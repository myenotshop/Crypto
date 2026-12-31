// 103Л. Read-only verifier for the teacher map. No learner answers, network or media.
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
function compile(read){
  const ok=(x,m)=>{if(!x)throw Error(m)}
  const tab=p=>read(p).trimEnd().split('\n').slice(1).map(l=>l.split('\t'))
  const S='../../../курс-транскрипции/1. Лекція Структура ринку.srt'
  const srt=read(S).trim().split(/\n\n+/).map(x=>x.split('\n'))
  const ms=t=>t.split(/[:,]/).reduce((v,n,i)=>v*(i===3?1000:60)+Number(n),0)
  const list=t=>t==='-'?[]:t.split(',').map(Number)
  const unique=a=>[...new Set(a)].sort((a,b)=>a-b)
  const ranges=t=>t.split(',').map(x=>{const [a,b]=x.split('-').map(Number);ok(a>=1&&a<=b&&b<=2324,'range');return [a,b]})
  const expand=t=>ranges(t).flatMap(([a,b])=>Array.from({length:b-a+1},(_,i)=>i+a))
  const group=a=>{const g=[];for(const i of unique(a)){if(g.at(-1)?.[1]===i-1)g.at(-1)[1]=i;else g.push([i,i])}return g.map(([a,b])=>a+'-'+b).join(',')}
  const label=(a,b)=>a===b?String(a):a+'–'+b
  const link=t=>ranges(t).map(([a,b])=>'['+label(a,b)+']('+S.replaceAll(' ','%20')+'#L'+(4*a-3)+'-L'+(4*b-1)+')').join(', ')
  const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
  const ids=a=>unique(a).join(',')||'-'
  const show=a=>unique(a).map(i=>'['+i+'](lesson.md#r'+i+')').join(' · ')||'—'
  const cards=read('../school103g/guide.md').split('<a id="r')
  const main=tab('../school103g/speech.tsv'), clocks=tab('../school102/index.tsv')
  const add=tab('additions.tsv'), flags=tab('../shift21/force_read.tsv'), patches=tab('clarify.tsv')
  const pairs=[1,2,3,4,5].flatMap(k=>tab('../shift21/paired0'+k+'.tsv').map((a,i)=>[...a,'../shift21/paired0'+k+'.tsv#L'+(i+2)]))
  ok(cards.length===90&&main.length===2324&&srt.length===2324&&clocks.length===2324,'counts')
  const byId=Array.from({length:2325},()=>({main:[],extra:[],note:[],force:[],context:[],sample:[],wide:[]}))
  const byCard=Array.from({length:90},()=>({main:[],extra:[],force:[],sample:[],note:null}))
  for(let i=1;i<=89;i++){
    const block=cards[i]
    ok(block.startsWith(i+'"></a>')&&block.includes('#c'+i+')'),'order')
    const line=block.split('Реплики для сверки · ')[1].split('\n')[0]
    for(const [,a,b,n] of line.matchAll(/\[(\d+)–(\d+)\]\(\.\.\/school102\/index\.tsv#L(\d+)\)/g)){
      ok(+a+1===+n,'pointer')
      for(const k of expand(a+'-'+b)){byId[k].main.push(i);byCard[i].main.push(k)}
    }
  }
  for(const [i,[k,t,u,p,c]] of main.entries()){
    const row=srt[i]
    ok(row.length===3&&row[0]===k&&+k===i+1&&equal([k,t,u,p],clocks[i].slice(0,4))&&equal(row[1].split(' --> ').map(ms),[+t,+u]),'time')
    ok(equal(byId[i+1].main,list(c)),'reverse')
  }
  const seen=new Set()
  for(const [n,t,c,,at,kind] of add){
    ok(+c>0&&+c<=89&&t===main[n-1][1]&&!seen.has(n+'/'+c),'addition')
    seen.add(n+'/'+c)
    const exists=byId[n].main.includes(+c)
    ok(kind===(exists?'103Г':'дополнение'),'origin')
    if(!exists){
      byId[n].extra.push(+c)
      byCard[c].extra.push([+n,+at])
    }
  }
  ok(seen.size===307&&byId.flatMap(x=>x.main).length===2669&&byId.flatMap(x=>x.extra).length===297,'pair counts')
  const original=k=>[...byId[k].main,...byId[k].extra]
  const markers=new Set()
  let touched=0,partial=0,distant=0
  for(const [i,[t,c,f,reading,reject]] of flags.entries()){
    const numbers=list(t), interval=expand(c)
    ok(f&&reading&&reject&&interval.length===unique(interval).length,'scope')
    for(const n of numbers){
      ok(!markers.has(n)&&interval.includes(n),'marker')
      markers.add(n);byId[n].force.push(i+2)
    }
    for(const k of interval)byId[k].context.push(i+2)
    const refs=unique(numbers.flatMap(original))
    if(!refs.length)distant++
    for(const card of refs){
      const missing=interval.filter(k=>!original(k).includes(card))
      touched++
      if(missing.length)partial++
      byCard[card].force.push([i+2,t,c,missing])
    }
  }
  ok(equal([flags.length,markers.size,touched,partial,distant],[59,66,95,33,14]),'flags')
  const outside=[],cases=new Set(),cross=[]
  for(const [i,[id,n,c,A,qa,B,qb,state,reading,path]] of pairs.entries()){
    const all=expand(c)
    ok(+id===i+1&&all.includes(+n)&&qa&&qb&&reading&&A&&B,'sample')
    if(state==='расхождение')cross.push(+id)
    for(const k of all){cases.add(k);byId[k].wide.push(+id)}
    byId[n].sample.push(+id)
    const refs=original(n)
    if(!refs.length)outside.push(+id)
    for(const card of refs)byCard[card].sample.push([id,n,c,state,path])
  }
  ok(pairs.length===137&&outside.length===47&&cases.size===1862&&equal(cross,[40,59,84,94]),'cases')
  for(const [n,t,title,body,path] of patches){
    const x=byCard[n]
    ok(x&&+n>0&&!x.note&&title&&body&&path,'note')
    x.note=[t,title,body,path]
    for(const i of expand(t))byId[i].note.push(+n)
  }
  ok(patches.length===26,'count notes')
  const form=(k,v)=>ok(srt[k-1][2].includes(v),'source '+k)
  for(const [k,v] of [[544,'але я не'],[749,'Якщо тіні немає'],[796,'Ні.'],[801,'додається до цих двох'],[813,'якщо немає'],[814,'тіні, то тіла'],[941,'лише'],[1052,'15 хвилин'],[1139,'і тільки'],[1140,'потім вийшла'],[1142,'Так, рахується'],[1233,'трохи'],[1248,'ми скіпаємо'],[1250,'Щойно вона назад повернеться'],[1251,'формувати рух'],[1376,'найнижчу точку всього'],[1451,'класичний'],[1453,'майже'],[1455,'імпульсний'],[1493,'вона'],[1539,'Тільки після'],[1547,'15 МТФ'],[1548,'годинний'],[1550,'денний'],[1600,'лонговими'],[1601,'шортові'],[1609,'є третя'],[1627,'можливо'],[1640,'третєї свічки'],[1653,'lower high'],[1875,'точку тіні'],[2166,'закрилась зверху'],[2168,'нижче рівня'],[2181,'тіло']])form(k,v)
  for(const [k,t] of [[9,'№2120 «Та важлива кількість саме»'],[9,'по тексту не установить'],[9,'эти две базы совпадают'],[9,'чёрную рядом со светлой'],[50,'две тёмные свечи'],[16,'если цена вернётся'],[32,'Переносить на него 0,5 нельзя'],[48,'всём участке'],[50,'встречное движение вверх'],[59,'если верхней тени нет'],[63,'позднему выходу'],[64,'не раскрывает'],[69,'за сброс счёта ошибочно'],[75,'три промежуточных снимка отсутствуют']])ok(byCard[k].note?.[2].includes(t),'meaning '+k)

  for(const [k,v] of [[2019,'три відмежі свічки'],[2150,'територіальне'],[2151,'це я відповів'],[2152,'Повтори, будь ласка, босс']])form(k,v)
  for(const str of ['вопрос о росте','по стерео не определить','«територіальне» из SRT не подтверждено на слух','другой вопрос о BOS','дочитывать №2017–2068','[Проверка звука 103У](channels.md)'])ok(byCard[9].note[2].includes(str),'sound 9')
  for(const [k,t] of [[69,'Это не правило подсчёта встречных свечей коррекции'],[15,'Это длительность объяснения'],[25,'Фактическое переключение не доказано'],[29,'выбор H1 или M15'],[29,'Три M15 не равны трём H1']])ok(byCard[k].note[2].includes(t),'period '+k)
  const gaps=tab('remaining.tsv')
  const sections=['# 40 отрезков вне коротких подборок','[Карта](lesson.md) · [Все номера](lesson.tsv) · [Предыдущая опись](../school102/README.md)',
    'Это оставшиеся участки после объединения адресов карточек, дополнений, уточнений и контекста двух проверок. В общей описи они были и раньше. Соседние карточки для чтения даны отдельно. Тире означает, что специальную привязку к навыку не назначали.']
  const unlinked=byId.flatMap((v,i)=>i&&Object.values(v).every(a=>!a.length)?[i]:[])
  ok(unlinked.length===264&&equal(group(unlinked).split(','),gaps.map(g=>g[0])),'remainder')
  const rem=new Map()
  const more=new Map()
  for(const [t,c,role,refs,body] of gaps){
    const [a,b]=ranges(t)[0]
    const [lo,hi]=ranges(c)[0]
    const adjacent=refs==='—'?[]:list(refs)
    ok(lo<=a&&hi>=b&&role&&body&&adjacent.every(x=>x>=1&&x<=89),'boundary')
    for(const k of expand(t))rem.set(k,a)
    for(const n of adjacent){
      if(!more.has(n))more.set(n,[])
      more.get(n).push('['+label(a,b)+' · '+role+'](remaining.md#u'+a+')')
    }
    sections.push('<a id="u'+a+'"></a>\n\n**№'+label(a,b)+' · '+role+'**  \n'+body+'\n\nТочный фрагмент · '+link(t)+'  \nС соседними репликами · '+link(c)+'  \n[Опись](../school102/index.tsv#L'+(a+1)+'-L'+(b+1)+') · Рядом · '+show(adjacent))
  }
  const lines=['# Л1 · Структура рынка · 89 карточек по порядку',
    '[Порядок проверки](join.md) · [40 фрагментов](remaining.md) · [Поиск по реплике](lesson.tsv) · [Полный контекст](contexts.md) · [Проверка по эпизодам](../shift21/paired_all.md)',
    'Преподавательская редакция 103Я6. [Слова о закрытии](voice-103ya6.md) · [BOS и CHoCH](terms-103ya4.md) · [Повторы рисунков](origin.md) · [Февраль и восстановление E](supplement.md) · [Выбор LH](lh-window.md) · [Как выбирают HL](hl-window.md) · [Swing и HH](swing.md) · [Периоды на слух](period-voice.md) · [Между репликами](between.md) · [Вопрос о коррекции](channels.md) · [Звук по снимкам](clip.md) · [Подсказки в соседних кадрах](cut.md) · [Поправка к счёту тел](return.md) · [График и зона](source-clock.md) · [Счёт свечей](sequence.md). По названиям открывается письменная основа. Ниже отдельно отмечены пояснения по SRT, случаи из показа и ограничения. Сопоставление с показом не подтверждает звук. Упражнения и экзамен закрыты.',
    'О — основание, У — условие, С — сопоставление, П — пример, Н — навигация. [Значения связей и исходная редакция](../school103g/guide.md).']
  const index=new Map()
  for(let i=1;i<=89;i++){
    const [unit,title]=cards[i].split('\n')[2].split(']')[0].slice(4).split(/ · №\d+ · /)
    ok(/^02\.[1-7]$/.test(unit)&&title,'card title')
    if(!index.has(unit))index.set(unit,[])
    index.get(unit).push('['+i+' '+title+'](#r'+i+')')
  }
  ok(index.size===7,'units')
  for(const [id,c] of index)lines.push('**'+id+'** · '+c.join(' / '))
  // Keep reviewed paragraphs separate from the generated output.
  const updates=new Map(), raw=read('map-updates.tsv')
  ok(createHash('sha256').update(raw).digest('hex')==='503171e0d6cfd080887346d51b281cdf6f66b75f6d04fc8fc8b497105ca66960','reviewed paragraphs')
  for(const [id,order,paragraph,...tail] of tab('map-updates.tsv')){
    const k=Number(id), list=updates.get(k)||[]
    ok(Number.isInteger(k)&&k>=1&&k<=89&&list.length+1===+order&&
      !tail.length&&paragraph.startsWith('[')&&!list.includes(paragraph),'card edit')
    list.push(paragraph)
    updates.set(k,list)
  }
  const extraLinks=[]
  const edit=(s,a,b)=>{ok(s.includes(a),'prior wording');return s.replace(a,b)}
  for(let i=1;i<=89;i++){
    const {main:core,extra,force,sample,note}=byCard[i]
    let block=('<a id="r'+cards[i]).trimEnd().replaceAll('](guide.md#r','](lesson.md#r').replaceAll('](timing.md#','](../school103g/timing.md#')
    if(i===32)block=edit(block,'в речи около половины. Это не строгое равенство.','в речи около половины, допускается и глубже, в №472 названо 70%. Это не строгое равенство.')
    if(i===49)block=edit(block,'**Изменение условия**','[Семь вершин мая и апреля](lh-window.md#peaks) · Последний локальный пик переместился с 12 на 14 мая. Наибольший верх остался 10 мая. Различать день вершины и момент, когда автор признал её LH.\n\n**Изменение условия**')
    if(i===63)block=edit(block,'**Изменение условия**','[Перенос ориентира](lh-window.md#voice) · В №1661–1667 BOS переносят на LH. Автор говорит об условии будущего слома вверх. На тот момент он оставляет продолжение вниз.\n\n**Изменение условия**')
    if(i===68)block=edit(block,'**Изменение условия**','[Что видно до слов о двух телах](lh-window.md#steps) · Между кадрами с тенью и двумя закрытиями пропуск 2150 мс. Оба вида попали на один лист. Закрыть его правый край при обсуждении первого вида.\n\n**Изменение условия**')
    if(i===78)block=edit(block,'**Изменение условия**','[Свечи 8–10 мая](lh-window.md#peaks) · По верхам тел 8 и 9 мая на одном уровне. По полным верхам обе уступают 10 мая. Отдельно проверять правую соседку каждой локальной вершины.\n\n**Изменение условия**')
    if(i===9)block=edit(block,'**Изменение условия**','[Чем отличаются тела и штрихи](supplement.md#geometry) · У последней тёмной закрытие ниже предыдущей тёмной, а минимум выше. Второй штрих проходит как минимум на 19 пикселей выше закрытия второй тёмной. Точную цену сравнения по нему не выводить.\n\n**Изменение условия**')
    if(i===47)block=edit(block,'**Изменение условия**','[Когда показаны три штриха](supplement.md#feb) · На 260623 все четыре свечи уже видны. Позже между 264046 и 264077 добавляется третий штрих. На 264071 их уже три, кадр получен и просмотрен Людочкой, [103Я13](screen-103ya13.md).\n\n**Изменение условия**')
    if(i===45)block=edit(block,'**Изменение условия**','[Слева уже знакомые свечи](origin.md#up) · В 02.4 этот фрагмент размечен HH и HL. Скрытие надписей не делает график новым.\n\n**Изменение условия**')
    if(i===59)block=edit(block,'**Изменение условия**','[Рост слева](origin.md#up) · Подписи подсказывают разбор 02.3. [Снижение справа](origin.md#down) · В 02.5 видно продолжение. Для разбора этой картинки не раскрывать его заранее.\n\n**Изменение условия**')
    if(i===75)block=edit(block,'**Изменение условия**','[Правая часть и продолжение](origin.md#down) · Участок снижения повторяет движение из 02.4. Дальнейший выход вверх за линию BOS нельзя переносить в состояние предыдущей картинки.\n\n**Изменение условия**')
    if(i===48)block=edit(block,'**Изменение условия**','[Январь · когда ставить HL](hl-window.md#voice) · В №1371 на слух вероятно «і кине зразу». Слова спорные. В №1372–1377 автор отвергает преждевременную отметку и просит ждать. Самая глубокая тень на участке у 22 января. В №1387–1388 к минимуму возвращаются после счёта трёх тел.\n\n**Изменение условия**')
    if(i===62)block=edit(block,'**Изменение условия**','[Две надписи HL](hl-window.md#bos) · На 258271 линия возможного BOS идёт от минимума 22 января. В стороне осталась копия для дальнейшей разметки. В №1400–1408 объясняют, где проверять будущий слом. Сам слом этим не подтверждён.\n\n**Изменение условия**')
    if(i===67)block=edit(block,'**Изменение условия**','[Уровень до события](hl-window.md#bos) · На 249157 над прежней вершиной есть CONF, а выхода ещё нет. На 254407 видны уже три тела за линией, хотя в №1385 говорят только о втором.\n\n**Изменение условия**')
    if(i===82)block=edit(block,'**Изменение условия**','[Почему нельзя брать ближайшую впадину](hl-window.md#series) · Внутри показанного участка девять локальных минимумов по правилу соседей. Последний у 7 февраля. Метка HL относится к более ранней свече 22 января. Число девять — пересчёт преподавателя.\n\n**Изменение условия**')
    if(i===18)block=edit(block,'**Изменение условия**','[Устный пример](swing.md#voice) · В №1292–1293 автор начинает заново описание правой соседки. Это повтор внутри тройки. В №1295–1296 условие отката относится к дальнейшей разметке.\n\n**Изменение условия**')
    if(i===46)block=edit(block,'**Изменение условия**','[Два соседних экстремума](swing.md#january) · На 244569 локальные вершина 3 января и минимум 4 января различимы по концам теней. В №1318–1319 автор пока не признаёт коррекцию. Наличие обеих точек само по себе не назначает HH и HL.\n\n**Изменение условия**')
    if(i===47)block=edit(block,'**Изменение условия**','[Январский пример](swing.md#time) · На 244847 виден локальный верх 8 января и две встречные. Три видны уже на 245723, внутри №1326, поэтому для решения по двум свечам этот кадр не показывать. О максимуме сказано в №1328–1329. На 247077 уже стоит HH. Не переносить эту подпись в начало примера.\n\n**Изменение условия**')
    if(i===78)block=edit(block,'**Изменение условия**','[Почему важен максимум](swing.md#december) · На 242608 верх тени 27 декабря выше обеих соседних. Верх тела этой свечи ниже верха тела правой соседки. Если брать тела вместо экстремумов, вершина потеряется.\n\n**Изменение условия**')
    if(i===79)block=edit(block,'**Изменение условия**','[Продолжение после локального пика](swing.md#december) · В этой же записи 30 декабря верх 27-го уже превышен. Локальное сравнение с 26-м и 28-м от этого не меняется.\n\n**Изменение условия**')
    if(i===80)block=edit(block,'**Изменение условия**','[Минимум и курсор](swing.md#december) · На 241669 перекрестие у 23 декабря, а в проверенной тройке 20–22 декабря самая глубокая тень у 21-го. Дата свечи не доказывает, что автор указывал именно на неё.\n\n**Изменение условия**')
    if(i===9)block=edit(block,'**Граница**','[На 19 снимках](source-clock.md#screen) не найден новый указатель, который позволил бы однозначно выбрать направление в №2126–2127. Между снимками остаются пропуски.\n\n**Граница**')
    if(i===47)block=edit(block,'**Изменение условия**','[До слов «перша протилежна»](between.md#early) · На 260073 уже есть тёмная с длинной нижней тенью, за 210 мс до начала №1422 по метке. Для состояния до её появления 259956 подтверждён, последний момент по записи не установлен.\n\n**Изменение условия**')
    if(i===68)block=edit(block,'**Изменение условия**','[Шесть снимков между №1638 и №1639](between.md#level) · Меняется длина линии CONF, высота та же. Третье тёмное тело видно на 294800 в №1640, на 294693 его ещё нет. Не считать перетаскивание линии новой свечой.\n\n**Изменение условия**')
    if(i===69)block=edit(block,'**Изменение условия**','[Временное выделение рисунка](between.md#edit) · Между №798 и №799 на 156768 больше закрашенных участков справа, чем на 156852. Последующее выделение на 157166 объединяет две слева и одну справа по смыслу речи. Не суммировать фигуры из разных редакций.\n\n**Изменение условия**')
    if(i===12)block=edit(block,'**Изменение условия**','[Сверка Г46–48](between.md#review) · В вопросе дан вынос одной тенью. Варианты с одним и двумя телами тут не проверены. До нового HH с CONF не назначать более низкий минимум подтверждённым HL по одному проколу.\n\n**Изменение условия**')
    if(i===16)block=edit(block,'**Изменение условия**','[Указатель у нижнего BOS в №1193](between.md#pointer) · На 223881 перекрестие на высоте линии. Вероятна речь о возврате выше уровня. На трёх доступных снимках самой №1194 перекрестие выше. Точную синхронность жеста и слова не утверждать.\n\n**Изменение условия**')
    if(i===49)block=edit(block,'**Изменение условия**','[Прошлый рост и текущее снижение](between.md#review) · Версию HH и HL в №1645–1647 поддерживают звук и возврат к прежнему рисунку. В расшифровке стоят lower high и lower low. Выбор нынешней LH читать дальше до №1654.\n\n**Изменение условия**')
    if(i===64)block=edit(block,'**Изменение условия**','**Где расходятся показ и речь** · В '+link('815-819')+' на рабочем периоде, дневном для примера, автор описывает три закрытия выше. В [предыдущем рисунке](../shift21/g51_later.md) второе тело по цвету и положению, вероятно, закрылось ниже. Отдельно отмечать, какая часть тела пересекла уровень, и на какой стороне закрылась свеча. Единого порога из этого не вывести.\n\n**Изменение условия**')
    if(i===30)block=edit(block,'**Изменение условия**','**Как читать разные интервалы** · На [кадре 355447](source-clock.md#zone) открыт часовой график BTCUSDT с отметкой зоны 4h. В '+link('1983-1989')+' автор приводит Америку как пример своей сессии и говорит о важной для него четырёхчасовой или дневной зоне. В '+link('1990-1995')+' он допускает другие факторы у других людей. При разборе различай интервал свечей, интервал зоны и торговую сессию. Упоминание дневной зоны не требует переключить график на дневные свечи.\n\n**Изменение условия**')
    if(i===64)block=edit(block,'**Изменение условия**','**Момент появления** · В '+link('1491-1492')+' третье тело с возвратом через CONF уже видно на [270811](return.md#march) за 503 мс до начала субтитра «третьою». Нельзя давать этот снимок в задаче, где нужно принять решение по первым двум.\n\n**Изменение условия**')
    if(i===69)block=edit(block,'**Граница**','[Две свечи и третья с возвратом](return.md#count) дают столько же закрытий за линией, сколько первые две до появления третьей. Число закрытий само по себе не отличает эти два состояния.\n\n**Граница**')
    if(i===75)block=edit(block,'**Изменение условия**','**Поправка к части 270 B** · На [285831](return.md#april) из 22–24 апреля ниже BOS закрылось тело только 24-го. У 23-го ниже тень. На 285989 уже видны 25-е и 26-е. Автор считает с 24-го, последняя из этой тройки возвращается выше. [Семь ссылок с разной ролью](return-links.tsv).\n\n**Изменение условия**')
    if(i===9)block=edit(block,'В учебном примере автор ждёт три встречные на том же масштабе.','В '+link('2036-2044')+' автор объясняет свой способ. Он ждёт как минимум три свечи против тренда на том же таймфрейме, на котором определяет тренд. [Почему важно не вырезать середину фразы](../shift21/seconds_speech.md).')
    if(i===9)block=edit(block,'**Граница**','В [№2046, 2050 и 2051](cut.md#within) видимая группа меняется ещё внутри каждой реплики. Если просят оценить только момент до следующей свечи, номер реплики недостаточен. По смене вида нельзя решить, обнулял ли автор счёт.\n\n**Граница**')
    if(i===16)block=edit(block,'**Граница**','[№1246–1247](cut.md#pages) · Рисунок с возвратом и отредактированный вариант без него находятся на одном листе. Не читать их как последовательные цены.\n\n**Граница**')
    if(i===47)block=edit(block,'**Граница**','[№1509](cut.md#pages) · Для состояния на 274026 нельзя показывать лист целиком. В соседней ячейке уже добавлены ещё две свечи.\n\n**Граница**')
    if(i===50)block=edit(block,'**Граница**','[№1609](cut.md#within) · На 290072 после минимума видны две светлые и две тёмные. На 290073 добавляется третья светлая. Между ними 17 мс по журналу. Нельзя признавать третью по снимку 290072 или показывать рядом с ним ответ.\n\n**Граница**')
    if(i===47)block=edit(block,'На второй встречной в №1416–1417 он ещё не ставит HH.', 'В №1416–1417 двух недостаточно. В №1418–1421 он отдельно называет одну, снова говорит «недостаточно» и отмечает продолжение роста. В №1423 прошлая встречная одновременно соседняя. В №1424 между тёмными видна светлая. Для сравнения, в №2050 он указывает на чёрную рядом со светлой. [Оба показа и границы вывода](compare.md). В марте на словах «ще одна» видны две тёмные и светлая. В №1508 на 273929 уже видна вторая светлая, обе сохраняются в №1509. Внутри №1510 на первом доступном снимке видны уже и третья тёмная, и следующая светлая. Обе тёмные были видны до №1507. Возможны и ожидание ещё одной, и пояснение к видимой. Точный момент решения неизвестен. [Порядок №1507–1513](sequence.md).')
    if(i===9||i===50)block=edit(block,'**Граница**','[Сравнение встречных свечей](compare.md) · [Время и связи](screen.md)\n\n**Граница**')
    if(i===16)block=edit(block,'В собственном примере автора №1231–1252 цена выходит телами и возвращается внутрь боковика.','Пример боковика начинается в №1231.')
    if(i===64)block=edit(block,'В №1035–1038 целиком над HH ставить свечу не требуется, но автор говорит о закрытии тела выше CONF.','В №1035–1036 слышно вероятное уточнение о целой свече над HH. В ответе №1037–1038 автор говорит о закрытии и положении тела выше CONF. Требование всей свечи вместе с тенью в ответе не поставлено.')
    if(i===64)block=edit(block,'В №1491–1496 он засчитывает третью, вернувшуюся ниже, потому что её тело формировалось выше CONF.','В №1491–1496 автор досчитывает до третьей, говорит «вона й ушла нижче» и о формировании тела выше CONF. Автор принимает продолжение. Точные цены из этих слов не следуют.')
    if(i===69)block=edit(block,'В №1491–1496 третья уходит ниже, автору достаточно формирования тела выше.','В №1491–1496 после счёта до третьей автор говорит об уходе ниже и считает достаточным формирование тела выше. Предмет местоимения «вона» оставлен открытым.')
    if(i===68)block=edit(block,'В №850–861 и 1638–1640 для продолжения вниз прямо фигурируют три тела ниже LL.','В №850–861 для продолжения вниз говорится о закреплении телами трёх свечей за минимумом. В №1638–1640 показан отдельный счёт.')
    if(note){
      const [t,title,body,path]=note
      const p='**'+title+'** · '+body+'\n\nСверка по SRT · '+link(t)+' · [Основание и ограничения]('+path+')'
      block=edit(block,'**Изменение условия**',p+'\n\n**Изменение условия**')
    }
    if(updates.has(i)){
      const parts=block.split('\n\n')
      ok(parts[0]==='<a id="r'+i+'"></a>'&&parts[1].startsWith('## ')&&parts[2],'paragraph target')
      parts.splice(3,0,...updates.get(i))
      block=parts.join('\n\n')
    }
    lines.push(block)
    if(more.has(i))lines.push('**Смежные фрагменты** · '+more.get(i).join(' · '))
    const groups=new Map()
    for(const [n,k] of extra){if(!groups.has(k))groups.set(k,[]);groups.get(k).push(n)}
    const refs=[]
    for(const [k,ns] of groups){
      const t=group(ns)
      refs.push(link(t)+' [пояснение](restore.md#x'+k+')')
      extraLinks.push(...expand(t).map(n=>n+'/'+i))
    }
    if(refs.length)lines.push('**Дополнительные реплики** · '+refs.join(' · '))
    if(note){
      const associated=unique(expand(note[0]).flatMap(k=>byId[k].sample)).filter(id=>!sample.some(s=>+s[0]===id))
      const related=unique(expand(note[0]).flatMap(k=>byId[k].force)).filter(id=>!force.some(s=>s[0]===id))
      const other=[...associated.map(id=>'[эпизод '+id+'](contexts.md#p'+id+')'),...related.map(id=>'[№'+flags[id-2][0]+'](contexts.md#f'+id+')')]
      if(other.length)lines.push('**К уточнению** · '+other.join(' · '))
    }
    if(force.length)lines.push('**Условия и вопросы** · '+force.map(([l,t,c,m])=>'[№'+t.replaceAll(',',', ')+'](contexts.md#f'+l+')'+(m.length?' с контекстом за пределами подборки':'')).join(' · '))
    if(sample.length)lines.push('**Архивные сверки** · '+sample.map(([id,n,c,state,path])=>'['+id+' · '+state+']('+path+') [№'+n+'](contexts.md#p'+id+')').join(' · '))
  }
  ok(extraLinks.length===297&&new Set(extraLinks).size===297,'extra routes')
  const ctx=['# Где искать оговорки и полные вопросы Л1','[Карта](lesson.md) · [Все реплики](lesson.tsv) · [Исходные замечания](../shift21/force_read.md) · [Окна двух разборов](../shift21/paired_all.md)',
    'Прямые карточки указаны по ключевой реплике в карте и дополнениях. Тире означает отсутствие такой прямой привязки. Уточнения 103Л показывают, где ещё разобран этот номер. Контекст даёт слова до и после. Совпадение номера не подтверждает правило.',
    '## Условия, отрицания и вопросы']
  for(const [i,[t,c,kind,reading]] of flags.entries()){
    const ns=list(t),initial=unique(ns.flatMap(original))
    const lost=initial.flatMap(j=>{const gap=expand(c).filter(k=>!original(k).includes(j));return gap.length?[show([j])+' → '+link(group(gap))]:[]})
    ctx.push('<a id="f'+(i+2)+'"></a>\n\n**[№'+t+' · '+kind+'](../shift21/force_read.tsv#L'+(i+2)+')** · '+reading+'\n\nЧитать · '+link(c)+'  \nПрямые карточки · '+show(initial)+'  \nУточнения · '+show(ns.flatMap(n=>byId[n].note))+(lost.length?'  \nЧто останется вне короткой подборки каждой карточки · '+lost.join(' / '):''))
  }
  ctx.push('## Контрольные места в 137 эпизодах','В каждом эпизоде взят один фрагмент. Оценки относятся к расшифровке и сохранённым разборам. Они не являются ответами Енота.')
  for(const [id,n,c,A,qa,B,qb,state,reading,path] of pairs){
    ctx.push('<a id="p'+id+'"></a>\n\n**[Эпизод '+id+' · №'+n+' · '+state+']('+path+')** · '+reading+'\n\nЧитать · '+link(c)+'  \nПрямые карточки · '+show(original(n))+'  \nУточнения · '+show(byId[n].note))
  }
  const out=['SRT\tс_мс\tдо_мс\tопись\tкарточки_103Г\tдополнения\tуточнения_103Л\tзаметка_строка\tконтекст_заметки\tэпизод_точка\tконтекст_эпизода\tостаток_от']
  for(let n=1;n<=2324;n++){
    const a=byId[n]
    out.push([...clocks[n-1].slice(0,4),...Object.values(a).map(ids),rem.get(n)||'-'].join('\t'))
  }
  const result={'remaining.md':sections.join('\n\n')+'\n','lesson.md':lines.join('\n\n')+'\n','contexts.md':ctx.join('\n\n')+'\n','lesson.tsv':out.join('\n')+'\n'}
  const stats={main:byId.filter(x=>x.main.length).length, withExtra:byId.filter(x=>x.main.length||x.extra.length).length,notes:byId.filter(x=>x.note.length).length,notesOnly:byId.filter(x=>!x.main.length&&!x.extra.length&&x.note.length).length,
    examplesOutside:outside.length,examplesMoved:outside.filter(id=>byId[pairs[id-1][1]].note.length).length,
    flagsOutside:distant, flagsMoved:flags.filter(([t])=>list(t).every(n=>!original(n).length)&&list(t).some(n=>byId[n].note.length)).length,
    links:byId.reduce((v,x)=>v+x.note.length,0),touched,partial}
  return {result,stats}
}
function checkJoin(read){
  const {result,stats}=compile(read)
  const ensure=(x,m)=>{if(!x)throw Error(m)}
  const log=[]
  const test=(p,a,b,msg)=>{
    ensure(read(p).includes(a),'no fixture '+msg)
    try{compile(q=>q===p?read(q).replace(a,b):read(q))}
    catch(e){ensure(e.message===msg,'wrong reason '+e.message+' wanted '+msg);log.push('rejected '+p+' '+msg);return}
    throw Error('missed '+p)
  }
  const s='../../../курс-транскрипции/1. Лекція Структура ринку.srt'
  for(const [k,a,b] of [[544,'боковики, але я не','боковики, але я'],[749,'Якщо тіні немає','Коли тінь є'],[801,'додається до цих двох','скасовує ці дві'],[1140,'потім вийшла','тільки тінь'],[1250,'Щойно вона назад повернеться','Вона вже повернулася'],[1453,'0,5, куди ми вже майже','0,5, куди ми вже'],[1539,'Тільки після того, як в мене сформувався конфірм','Перед тим, як в мене сформувався конфірм'],[1600,'уже лонговими','уже шортовими'],[2166,'вона закрилась зверху','вона закрилась знизу']])test(s,a,b,'source '+k)
  test('../school103g/speech.tsv','1140\t3599640','1140\t3599641','time')
  test('../school103g/guide.md','[1231–1252](../school102/index.tsv#L1232)','[1231–1249](../school102/index.tsv#L1232)','reverse')
  test('additions.tsv','1532\t4631680\t67','1532\t4631680\t69','addition')
  test('additions.tsv','1532\t4631680\t67\tЧ\t1532\tдополнение','1532\t4631680\t67\tЧ\t1532\t103Г','origin')
  test('remaining.tsv','1123-1134','1123-1133','remainder')
  test('remaining.tsv','1350-1351\t1346-1355','1350-1351\t1351-1355','boundary')
  test('clarify.tsv','эти две базы совпадают','базы различаются','meaning 9')
  test('clarify.tsv','№2120 «Та важлива кількість саме»','пропуск','meaning 9')
  test('clarify.tsv','по тексту не установить','известно','meaning 9')
  test('clarify.tsv','чёрную рядом со светлой','прошлую светлую','meaning 9')
  test('clarify.tsv','две тёмные свечи','одна свеча','meaning 50')
  test('clarify.tsv','если цена вернётся','цена уже вернулась','meaning 16')
  test('clarify.tsv','встречное движение вверх','встречное движение вниз','meaning 50')
  test('clarify.tsv','за сброс счёта ошибочно','за сброс счёта правильно','meaning 69')
  test('../shift21/force_read.tsv','1139\t1135-1144','1139\t1140-1144','marker')
  test('../shift21/paired03.tsv','84\t1453\t1447-1457','84\t1453\t1454-1457','sample')
  test(s,'три відмежі свічки','три ведмежі свічки','source 2019')
  test(s,'територіальне','три свічки','source 2150')
  test('clarify.tsv','по стерео не определить','по стерео определена','sound 9')
  test('clarify.tsv','«територіальне» из SRT не подтверждено на слух','новый термин','sound 9')
  test('clarify.tsv','другой вопрос о BOS','подтверждение коррекции','sound 9')
  test('clarify.tsv','дочитывать №2017–2068','дочитывать №2017–2044','sound 9')
  test('clarify.tsv','Это не правило подсчёта встречных свечей коррекции','Так считать встречные свечи','period 69')
  test('clarify.tsv','Это длительность объяснения','Это интервал графика','period 15')
  test('clarify.tsv','Фактическое переключение не доказано','Переход состоялся','period 25')
  test('clarify.tsv','выбор H1 или M15','обязательно H1 и затем M15','period 29')
  test('clarify.tsv','Три M15 не равны трём H1','Три M15 равны трём H1','period 29')
  test('map-updates.tsv','43\t1\t','44\t1\t','reviewed paragraphs')
  test('map-updates.tsv','[Слух и кадры](cursor.md)','', 'reviewed paragraphs')
  test('map-updates.tsv','[Проверка опоры A](prior-point-103ya3.md)','пропуск','reviewed paragraphs')
  test('map-updates.tsv','[Два объяснения](terms-103ya4.md#scale)','пропуск','reviewed paragraphs')
  test('map-updates.tsv','[Поправка на слух](voice-103ya6.md#close)','пропуск','reviewed paragraphs')
  test('map-updates.tsv','[Закрытие завершающей свечи](g68.md#close3)','пропуск','reviewed paragraphs')
  test('../school103g/guide.md','в речи около половины. Это не','в речи ровно половина. Это не','prior wording')
  const rows=result['lesson.tsv'].trim().split('\n').slice(1).map(l=>l.split('\t'))
  ensure(rows.every((a,i)=>a.length===12&&+a[0]===i+1&&a.slice(4).some(v=>v!=='-')&&((a[11]==='-')===a.slice(4,11).some(v=>v!=='-'))),'full')
  const parts=result['lesson.md'].split('<a id="r')
  const byCard=new Set(),byNumber=new Set()
  for(const r of rows)for(const j of [4,5,6])if(r[j]!=='-')for(const k of r[j].split(','))byNumber.add(j+'/'+k+'/'+r[0])
  for(let k=1;k<90;k++){
    const block=parts[k]
    for(const [line,col] of [['Реплики для сверки · ',4],['**Дополнительные реплики** · ',5],['Сверка по SRT · ',6]]){
      const content=block.split(line)[1]?.split('\n')[0]||''
      for(const [,a,b,target] of content.matchAll(/\[(\d+)(?:–(\d+))?\]\(([^)]+)\)/g)){
        ensure(target.endsWith(col===4?'#L'+(+a+1):'#L'+(4*a-3)+'-L'+(4*(b||a)-1)),'cue range')
        for(let j=+a;j<=+(b||a);j++)byCard.add(col+'/'+k+'/'+j)
      }
    }
  }
  ensure(byNumber.size===2966+651&&byCard.size===byNumber.size&&[...byNumber].every(x=>byCard.has(x)),'card directions '+byCard.size)
  const ids=new Set()
  for(const [name,contents] of Object.entries(result)){
    for(const [,id] of contents.matchAll(/<a id="(\w+)">/g)){ensure(!ids.has(name+'#'+id),'duplicate target');ids.add(name+'#'+id)}
  }
  let refs=0
  for(const [name,contents] of Object.entries(result)){
    for(const [,file,id] of contents.matchAll(/\]\(((?:contexts|remaining|lesson)\.md)?#(\w+)\)/g)){
      ensure(ids.has((file||name)+'#'+id),'missing '+id);refs++
    }
  }
  ensure(ids.size===325&&refs>1000,'headings')
  log.push('checks '+log.length+' / cards and cues '+byCard.size+' / anchors '+ids.size+' / internal references '+refs)
  log.push(JSON.stringify(stats))
  return {...result,'join-check.txt':log.join('\n')+'\n'}
}
const read=p=>readFileSync(new URL(p,import.meta.url),'utf8').replace(/\r\n/g,'\n')
const outputs=checkJoin(read)
for(const [name,value] of Object.entries(outputs)){
  if(process.argv[2]===name)process.stdout.write(value)
  else if(process.argv.length===2&&read(name)!==value)throw Error('stale '+name)
}
if(process.argv.length===2)console.log(outputs['join-check.txt'])
