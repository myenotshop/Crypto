// Teacher index only. No network, media, learner, model client or assessment keys.
import {readFileSync,writeFileSync} from 'node:fs'
const get=p=>readFileSync(new URL(p,import.meta.url),'utf8')
const inputs=[
  "учебная-база/видео-разборы/v2/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/0fc5111c5c4625212cb625bdacda0cee184420ae3d73f9ec804ee8f47da55187.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/58251733f6836c5f1dabfeefff9359f7183ef181b362fdcd695c588593c0a98f.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/d7633738dad923aee2cecbb999b8a712421dd4f641f5267cd592762060b9d7bd.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/5af671f2207f198e2af82dd79a5af11bcd0b437bc732c4e34856ca404c53fa11.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/9e7f0252fc981a922898cf816b216a10283f038ab0d246d828bf21923c09723d.json",
  "курс-транскрипции/1. Лекція Структура ринку.srt",
  "tools/hq15/school81/frames.tsv",
  "tools/hq15/school91/checks.txt",
  "tools/hq15/school93/trace.tsv",
  "tools/hq15/school98/positions.tsv",
  "tools/hq15/school98/final.tsv",
  "tools/hq15/school79/cue_notes.json",
  "tools/hq15/school75/cue_notes.json",
  "tools/hq15/school78/cue_notes.json",
  "tools/hq15/school93/README.md",
  "tools/hq15/school91/README.md",
  "tools/hq15/school89/README.md",
  "tools/hq15/school103/scene-notes.txt",
  "tools/hq15/school103g/impact.tsv",
  "tools/hq15/school103g/guide.md",
  "tools/hq15/school103g/edges.tsv",
  "tools/hq15/shift21/questions.md",
  "tools/hq15/shift21/reading2.md",
  "tools/hq15/shift21/round21.md"
]
function check(ok,msg){if(!ok)throw Error(msg)}
const table=s=>s.trimEnd().split('\n').slice(1).map(l=>l.split('\t'))
const join=v=>v.join(',')||'-'
const rev='76f6d47f2cfa22b36781e654fd35e9317a927a6f'
const link=(i,n)=>'https://github.com/myenotshop/Crypto/blob/'+rev+'/'+inputs[i].split('/').map(encodeURIComponent).join('/')+'#L'+n
const blocks=[194,195,196,197,269,281,282,283,284,329,330,361,362,363,364,365]
function inspect(f){
 const [summary,c1,c2,c3,c4,c5,srt,frame,path,trace,pos,finish,voice3,voice1,voice2,p93,p91,p89,choices,impact,guide,edges,questions,reading,round]=f
 const head=JSON.parse(summary)
 check(head.chunks.length===14&&head.cues===2324,'manifest')
 const disputed=choices.trimEnd().split('\n').flatMap(l=>{
   let [a,b]=l.split('|')
   return b.split(' ').filter(x=>x.endsWith('?')).map(k=>a+'/'+k.slice(0,-1))
 })
 check(disputed.join()==='1213/64,1644/67,1930/49,1930/51,1930/52','scope')
 const clock=s=>{let [h,m,v,u]=s.split(/[:,]/).map(Number);return ((h*60+m)*60+v)*1000+u}
 const cues=srt.trimEnd().split('\n\n').map((l,i)=>{
   let [k,t,s,...rest]=l.split('\n'),[a,b]=t.split(' --> ').map(clock)
   check(+k===i+1&&s&&a<b&&!rest.length,'cue '+k)
   return {n:+k,a,b,s}
 })
 check(cues.length===2324&&cues.every((q,i)=>!i||cues[i-1].b<=q.a),'order')
 const at=t=>cues.find(x=>x.a<=t&&x.b>t)?.n||0
 const pts=new Map()
 for(let [id,t,cat,n] of table(frame)){
   check((at(+t)||'-')+''===n&&Math.round(+id*1000/60)===+t&&!pts.has(+id),'frame '+id)
   pts.set(+id,cat)
 }
 check(pts.size===579,'frames')
 const src=new Map(),picked=new Map(),events=new Map()
 for(let [j,[i,first]] of [[8,191],[10,245],[11,273],[13,329],[14,356]].entries()){
   const chunk=f[j+1],items=JSON.parse(chunk)
   check(inputs[j+1].endsWith('/'+head.chunks[i-1]+'.json'),'chunk')
   let offset=0
   for(let [h,row] of items.entries()){
     const index=h+first
     let mark=chunk.indexOf('"Claude Code": {',offset)
     check(mark>=offset,'record')
     offset=mark+10
     if(!blocks.includes(index))continue
     let A=row.Codex,B=row['Claude Code']
     check(A.first===B.first&&A.last===B.last&&A.lines.join()===B.lines.join()&&JSON.stringify(A.shown)===JSON.stringify(B.shown),'views '+index)
     src.set(index,link(j+1,chunk.slice(0,mark).split('\n').length))
     picked.set(index,[A,B])
     for(let [id,t] of A.shown){
       check(Math.round(id*1000/60)===t&&A.first<=id&&id<=A.last&&!events.has(id),'stamp '+id)
       const z=[A.zoom.includes(id)?'A':'',B.zoom.includes(id)?'B':''].join('')||'-'
       events.set(id,{id,t,n:at(t),part:index,zoom:z,png:pts.get(id)||'-'})
     }
     for(let item of [A,B])check(item.zoom.length===4&&new Set(item.zoom).size===4&&item.zoom.every(id=>events.get(id)?.part===index),'zoom '+index)
   }
 }
 check(events.size===723&&picked.size===16,'parts')
 const get=(n,s)=>picked.get(n)[s==='A'?0:1]
 const clause=(n,side,part,phrase)=>check(get(n,side)[part].includes(phrase),'archive '+n+side+' '+phrase)
 const exact=(n,part)=>check(cues[n-1].s.includes(part),'line '+n)
 for(let [n,part] of [[1233,'тілом трохи свічок'],[1234,'повертається'],[1248,'скіпаємо'],[1250,'повернеться'],[1251,'формувати рух'],[1645,'lower high'],[1647,'lower low'],[1648,'нисхідному'],[1650,'Від точки мінімума'],[1651,'найвищій точці'],[1653,'lower high'],[1930,'повпливає'],[1934,'при нисхідному...'],[1936,'Ось цей'],[1939,'Ні.'],[1940,'не впливає'],[1942,'Знову вниз'],[2160,'який я протягнув']])exact(n,part)
 check(cues[1929].s===cues[1936].s&&cues[1930].s===cues[1937].s,'repeat')
 check(voice1.includes('тілом трьох свічок')&&reading.includes('тілом трьох свічок')&&voice2.includes('хавер хай и хавер лоу')&&p89.includes('на слух у Люды HH и HL')&&round.includes('Независимый слух открыт'),'hearing')
 check(voice3.includes('Влияет ли HL')&&voice3.includes('Конкретный объект не установлен')&&questions.includes('Здесь вопрос о влиянии'),'question')
 clause(194,'A','gaps','количество свечей')
 clause(194,'B','rules','несколько свечей')
 clause(194,'B','rules','нижняя граница боковика совпадает')
 clause(194,'A','rules','первоначально находятся выше')
 clause(197,'A','rules','формирование движения')
 clause(197,'B','rules','начала формировать движение')
 clause(282,'A','observations','возле средней зелёной вершины HH')
 clause(282,'B','observations','у второго HH')
 clause(282,'A','observations','зелёной подписи HL')
 clause(282,'B','observations','обведена точка HL')
 clause(282,'B','observations','295880 (01:22:11,333, пауза перед 1648). Разметка не изменилась.')
 clause(283,'B','observations','обведена красным отметка CONF. Кадр 295881')
 clause(330,'A','rules','нельзя распространять')
 clause(330,'B','rules','который преподаватель не произносит')
 clause(330,'B','observations','между репликами 1939')
 clause(330,'B','observations','ещё 1940')
 check(summary.split('\n')[28].includes('Девіація — винос под границу боковика с возвратом.'),'summary return')
 check(head.summary['Claude Code'].observations.includes('BOS от HL 28 марта')&&summary.split('\n')[27].includes('BOS от HL 28 марта'),'old summary')
 for(let [i,s,t] of [[269,'A','начинается у HL 25 марта'],[269,'B','от точки HL (25 марта)'],[330,'A','25 марта 2021'],[361,'B',"чт 25 Мар '21 – сб 24 Апр '21"],[361,'A','левый остаётся на 25 марта'],[362,'A','Правая граница выделенной горизонтали теперь находится у 28 марта'],[362,'A','Начальная точка осталась на 25 марта'],[362,'B','подсказка показывает воскресенье 28 марта'],[362,'B','воскресенье 25 апреля'],[363,'A','От HL 25 марта'],[364,'A','HL за 25 марта'],[365,'B',"чт 25 Мар '21» до «чт 22 Апр '21"]])clause(i,s,'observations',t)
 check(get(362,'A').zoom.join()==='384088,384198,384250,384284'&&get(362,'B').zoom.join()===get(362,'A').zoom.join(),'same zoom')
 check(p91.includes('у отметки HL 25 марта')&&p93.includes('дата 25.03.2021')&&p93.includes('На 347731 выделена именно линия'),'same HL')
 const expected=new Map([[230460,1233],[230556,1234],[285659,1585],[295615,1645],[295705,0],[295750,1647],[295786,1647],[295880,0],[347284,1936],[347294,1936],[347731,1939],[347737,1939],[347836,1940],[347853,1940],[347921,0],[347923,0],[347940,0],[384079,2159],[384088,2159],[384198,2160],[384250,2160],[384284,2161],[384392,2162],[384566,2164],[384885,2166],[385569,0]])
 for(let [id,n] of expected)check(events.get(id)?.n===n,'sync '+id)
 for(let id of [347836,347853,347923,347940,384088,384198,384250,385569])check(!pts.has(id),'not in sets '+id)
 for(let id of [230460,230556,285659,295615,295705,295750,295786,347731,347737,347921,384079,384284])check(pts.has(id),'in sets '+id)
 check(cues[2169].a-events.get(385569).t===280,'before 2170')
 check(events.get(347923).t-cues[1939].b===467&&cues[1938].b-events.get(347737).t===113&&events.get(295705).t-cues[1645].b===157,'gaps')
 for(let [data,col,a,b] of [[trace,8,1930,1940],[finish,7,2159,2164]]){
   let sub=table(data).filter(t=>+t[0]>=a&&+t[0]<=b)
   check(sub.length===b-a+1,'size')
   for(let v of sub){
     const q=cues[+v[0]-1]
     check(q.a===+v[1]&&q.b===+v[2]&&join([...pts.keys()].filter(id=>at(Math.round(id*1000/60))===q.n))===v[col],'prior '+q.n)
   }
 }
 const cut=path.split('\n').filter(x=>x.startsWith('path ')).map(x=>{
   let [,id,t,n,y,e,xs]=x.match(/^path (\d+) (\d+) (\d+) line y, extended, ink x (\d+) ([01]) (\[.*\])$/)
   let v=events.get(+id)
   check(pts.has(+id)&&v.n===+n&&v.t===+t,'path '+id)
   return [+id,+y,+e,JSON.parse(xs)]
 })
 check(cut.map(x=>x[3].length).join()==='1,1,2,2,2,2,2,2,2,1,1,1'&&cut.map(x=>x[2]).join()==='0,0,0,0,1,1,1,1,1,1,1,1','path split')
 const changes=[cut[5][1]-cut[4][1],cut[6][1]-cut[5][1],...cut[6][3].map((x,i)=>x-cut[5][3][i])]
 check(changes.join()==='0,38,-186,-186','pan')
 const bars=table(pos).filter(x=>+x[0]>=384079&&+x[0]<=385366)
 check(bars.length===16&&bars.every(([id,t,cat,n,,day,x])=>events.get(+id)?.t===+t&&events.get(+id).n===+n&&pts.get(+id)===cat&&+x===1555+(+day-24)*14),'april')
 const deps=new Set(),ids=[49,51,52,64,67],all=table(edges),tests=table(impact)
 for(let k of ids){
   check(guide.includes('id="r'+k+'"'),'card')
   const direct=all.filter(([consumer,base,,on])=>on==='1'&&+base===k).map(x=>+x[0]).sort((a,b)=>a-b)
   check((direct.join()||'-')===tests[k-1][1],'impact')
   let reach=new Set([k])
   for(let i of reach)for(let [consumer,base,,on] of all)if(on==='1'&&+base===i)reach.add(+consumer)
   reach.delete(k)
   const target=tests[k-1].slice(1,3).filter(s=>s!=='-').flatMap(x=>x.split(',').map(Number))
   check(reach.size===target.length&&target.every(x=>reach.has(x)),'impact')
   for(let j of reach)if(!ids.includes(j))deps.add(j)
 }
 const sorted=[...deps].sort((a,b)=>a-b)
 return {events,src,cut,cues,sorted,head,disputed}
}
function build(f){
 const {events,src,cut,cues,sorted,head,disputed}=inspect(f)
 const section=(a,b)=>'[№'+a+'–'+b+']('+link(6,4*a-3)+'-L'+(4*b-1)+')'
 const part=n=>'['+n+']('+src.get(n)+')'
 const card=k=>'['+k+'](lookup.md#k'+k+')'
 const names={a:[16,38,42,64,71],b:[47,48,49,67,68],c:[48,49,50,51,52,61,62],d:[48,62,64,75]}
 const cards=k=>names[k].map(card).join(' · ')
 const all=[...events.values()],picks=all.filter(x=>x.zoom!=='-')
 const ts=['часть_с_нуля\tкадр\tмс\tреплика_по_времени\tвыбрано_на_увеличение\tв_описи_81\tразница_от_начала_реплики_мс\tдо_конца_реплики_мс']
 for(let {id,t,n,part,zoom,png} of all)ts.push([part,id,t,n||'-',zoom,png,n?t-cues[n-1].a:'-',n?cues[n-1].b-t:'-'].join('\t'))
 const frame=id=>'['+id+'](evidence.tsv#L'+(2+all.findIndex(x=>x.id===id))+')'
 const where=ids=>'| Кадр | Время, мс | Реплика SRT | Увеличение | PNG в описи |\n|---|---|---|---|---|\n'+ids.map(id=>{
   const e=events.get(id);check(e,'reference '+id);return '| '+[frame(id),e.t,e.n||'между',e.zoom,e.png].join(' | ')+' |'
 }).join('\n')
 check(picks.length===101&&picks.filter(x=>x.png!=='-').length===42&&picks.filter(x=>x.zoom==='AB').length===27&&picks.filter(x=>!x.n).length===16,'counts')
 check(sorted.join()==='12,16,30,48,53,54,55,57,61,62,63,65,66,68,69,71,74,86,88,89','propagation')
 const page=['# Л1 · Что можно сохранить при расхождении источников',
   '[Пять спорных связей](scenes.md) · [Числа и кадры](evidence.tsv) · [Как проверено](claims-start.md) · [Ограничения и повтор](claims-check.txt)',
   '**Итог первой стороны.** Разделила смысл ответа, положение точки и способ показа. Разобрала три спорных фрагмента и отдельно проверила дату опоры в последующем показе. Пять спорных связей №64, 67, 49, 51 и 52 остаются в прежнем списке до встречной проверки. Историческая сводка B содержит спорную дату HL.',
   'A — Codex, B — Claude Code в сохранённых разборах. Номера частей считаются с нуля. Это прежние ответы на одной записи, без повторного просмотра и без нового согласования. «Увеличение» означает выбор кадра в поле zoom. «PNG» указывает, был ли снимок в [описи 81](../school81/frames.tsv), 0 и E — две подборки. Прочерк в этом столбце не отрицает наличие кадра у модели при первой обработке. Номер реплики определён только по времени между началом включительно и концом исключительно. Между репликами SRT могла звучать речь.',
   '<a id="a"></a>\n\n## 1. Возврат и число тел · '+cards('a'),
   '**Сохранить.** В '+section(1222,1252)+' есть две альтернативы. Пока цена снаружи и может продолжить падение, в этом примере автор ждёт. Для обсуждаемого сценария он описывает возврат в диапазон и начало движения внутри. В '+part(197)+' обе стороны сохранили эту вторую часть. В [сводке B]('+link(0,29)+') хорошо виден запрет при отсутствии возврата. Обратное заключение о достаточности самого возврата из него не следует.',
   '**Спор по №64.** В №1233 SRT даёт «трохи», при первом прослушивании Люда записала «трьох». [Повтор 1.6](../shift21/reading2.md) сделан той же стороной. В '+part(194)+' A не устанавливает число, B пишет о нескольких свечах и отдельно признаёт ограничение схемы. Даже если второе прослушивание подтвердит три, речь в этой фразе идёт о выходе. Число тел для возвращения из неё не выводится.',
   'Отдельное расхождение касается границы. A различает первоначальные местные впадины и более низкий структурный HL, B в наблюдениях тоже видит впадины выше линии, но в выводах отождествляет нижнюю границу с BOS от HL. [Измерения](../school91/checks.txt) показывают пересечения продления одной линии. На [17 снимках](valleys.md) каждый из пяти предыдущих местных минимумов выше этой линии, ближайший на 17 пикселей при основном пороге. Это проверка рисунка. Слова автора о возврате в диапазон не задают точную границу по пикселям.',
   'На '+frame(230460)+' и '+frame(230494)+' ещё только одно пересечение. На '+frame(230556)+' и '+frame(230591)+' уже два. Линию на '+frame(230640)+' продлили после обратного пересечения. Одного такого пересечения недостаточно, чтобы доказать возврат внутрь диапазона. Между '+frame(231284)+' и '+frame(231972)+' оба пересечения сдвинуты на 186 пикселей влево, уровень на 38 вниз. Расстояние 76 пикселей сохраняется. В '+part(196)+' после правки рисунка на '+frame(232559)+' и '+frame(232676)+' осталось одно пересечение. Склеивать разные версии рисунка в рыночную последовательность нельзя. Соседние условия есть также в '+part(195)+'.',
   '<a id="b"></a>\n\n## 2. Какое движение сравнивают · '+cards('b'),
   '**Сохранить.** В '+section(1641,1653)+' автор от текущей LH возвращается к предыдущему росту, потом снова разбирает снижение. В №1648–1649 он прямо противопоставляет два направления словами «аналогічно, тільки просто навпаки». См. [состояния обводки](gesture.md). На первом фрагменте он сравнивает ход от вершины до продолжения и выбирает низ. На втором от минимума до продолжения находит высшую точку для LH. Обе части раздельно представлены в '+[281,282,283,284].map(part).join(', ')+'. Более поздний LH нельзя требовать при первом сломе вниз. [Сверка Штаба 1.6](../shift21/skill_context.md) обнаружила в прежней карточке 4 обрыв на №1652. Сохранять и №1653, где назван lower high. Пунктуация в №1652 сама по себе позволяла закончить чтение слишком рано. [Порядок](phase.md#e1643).',
   '**Спор по №67.** Слова lower high и lower low из №1645 и №1647 сохранены в расшифровке. [Слух Люды](../school78/cue_notes.json) и обе записи о рисунке поддерживают HH и HL. У A и B в части 282 совпадают два выбранных увеличения из четырёх, включая '+frame(295705)+'. Снимок с обводкой CONF на 157 мс позже конца №1646. На '+frame(295750)+' и '+frame(295786)+' обе стороны описывают зелёную HL по разным кадрам. Это отличает сравнение с ростом от последующего снижения. Природу расхождения в словах без независимого прослушивания установить нельзя. [Что именно читала Света](../shift21/round21.md).',
   where([295615,295705,295750,295786,295880]),
   '**295880.** В 282 B пишет «Разметка не изменилась». Подпись HL осталась, красная обводка у неё исчезла. На следующем 295881 в 283 B отмечает обводку CONF. См. [границы сверки с PNG](gesture.md).',
   '<a id="c"></a>\n\n## 3. Что именно отрицает автор · '+cards('c'),
   '**Сохранить.** В '+section(1919,1942)+' отрицание относится к влиянию указанного прежнего HL на рассматриваемый LL. В №1930–1931 и №1937–1938 вопрос повторён дословно. В '+section(1740,1745)+' речь о появлении. [Разбор двух формулировок](../shift21/questions.md). Одинаковый короткий ответ не делает вопросы одинаковыми. Тождество исходных сообщений зрителя неизвестно.',
   '**Уточнение к прежней пометке.** Адрес прежнего HL поддержан выделением в №1939 и [проверкой 93](../school93/README.md). Там различимы две ручки горизонтали. В №1936 на кадрах '+frame(347284)+' и '+frame(347294)+' такого выделения ещё нет. Неопределённость объекта в №1942 сохраняется отдельно. В №1933–1934 формулировка о снижении оборвана. Не достраивать её подстановкой LH и не выводить из отрицания состав растущего или снижающегося ряда. Так ограничены №49, 51 и 52.',
   'В '+part(329)+' и '+part(330)+' оба разбора сообщают об отрицании. B помечает обобщение как собственный вывод. Оно не становится фразой автора. В тексте наблюдений B время '+frame(347737)+' описано как промежуток, хотя до конца №1939 оставалось 113 мс. Наоборот, '+frame(347923)+' назван кадром №1940, хотя его отметка позже окончания на 467 мс. В [таблице 93](../school93/trace.tsv) разграничение времени уже было. Для №1940 есть описания на кадрах 347836 и 347853, но ни одного PNG внутри самой реплики в описи 81. Нельзя заменять их картинкой после ответа.',
   where([347284,347294,347731,347737,347836,347853,347921,347923,347940]),
   '<a id="d"></a>\n\n## 4. 25 и 28 марта · '+cards('d'),
   '**Поправка к чтению архива.** В [итоговой сводке B]('+link(0,28)+') линия BOS приведена от HL 28 марта. У отмеченного HL линия начинается **25 марта 2021 года** по шкале графика. [Сравнение трёх свечей](lows.md) отдельно учитывает сомнение B в 259. Совпадение цены линии с концом тени не проверено. В [16 доступных снимках](anchor.md) синяя дата под левой ручкой везде 25 марта. Подсказка 28 марта известна по журналу увеличений. Какой конец линии перемещался в недостающем промежутке, по этим PNG не установлено. Сама реплика '+section(2159,2161)+' даты не содержит. В качестве нового правила курса даты не используются.',
   '- Ранний показ в '+part(269)+' после правки линии. Обе записи связывают начало линии с 25 марта. [Проверка 91](../school91/README.md) связывает 285659 с той же отметкой. [Проверка 93](../school93/README.md) видит 25 марта у левого края на 347731 и 347737.\n- В '+part(361)+' обе стороны на 384079 определяют диапазон с 25 марта до 24 апреля. В '+part(362)+' у A и B совпали все четыре выбранных увеличения. A прямо различает неподвижное начало 25 марта и сдвиг правой границы к 28 марта. B пишет о подсказке 28 марта при приближении метки к HL. Затем курсор последовательно у 25 и 24 апреля. Статус подсказки не позволяет датировать сам минимум.\n- В '+part(363)+' и '+part(364)+' A продолжает указывать 25 марта. В '+part(365)+' B указывает на диапазон от 25 марта до 22 апреля на 385569. Этот кадр на 280 мс раньше начала №2170. Разбирается один прежний пример. Повторные описания не считаются независимыми случаями.',
   where([285659,347737,384079,384088,384198,384250,384284,384392,384566,384885,385569]),
   'В 16 [замерах](../school98/positions.tsv) от 384079 до 385366 вертикаль на датах 24–27 апреля имеет шаг 14 пикселей за сутки. На 384079 и 384284 одна координата x=1555, хотя между ними по журналам менялось положение. Отдельно сравниваются стрелка, вертикаль, ручка линии и свеча. [Счёт 24–26 апреля](../school98/README.md) не изменён. На 384198 исходный PNG в проверенных подборках отсутствует. По краям интервала нельзя доказать каждое движение внутри него.',
   '## Память пробелов',
   'Ответственная за получение адресных подтверждений — Люда. Требуется независимая проверка Светы в существующем диалоге. По всем строкам повтор на оригинале второй стороной открыт.',
   '| Код | Что нужно, чтобы снять ограничение | До проверки |\n|---|---|---|\n| 103-64 | Отдельно вслушаться в №1233 и записать фразу. Независимо сверить [пять впадин](valleys.md) и смысл нижней границы | Не задавать число для возврата и не отождествлять две границы |\n| 103-67 | Сверить звук №1644–1647 с движением от HH к CONF и обводкой HL. Привязать названия к направлению | Не исправлять транскрипцию по картинке |\n| 103-49 | Проверить на звуке обрыв №1933–1934 и объект №1942 по экрану | Не добавлять отсутствующую LH |\n| 103-51 | Сопоставить восходящую часть вопроса с конкретным выделенным минимумом и предыдущей вершиной | Не обобщать отрицание на все HL |\n| 103-52 | Различить обсуждаемый LL и условия принятия нового нисходящего ряда по полному примеру | Не делать из одного ответа критерий всего ряда |\n| 103-HL | Для 384088, 384198 и 384250 нужны сами снимки, на 384284 видна левая ручка. Сверить обе ручки и даты. При смещении начала пересмотреть вывод о 25 марта | Не считать новую дату курсора новой опорой |',
   'При изменении смысла пяти спорных карточек объединённый [список пересмотра 103Г](../school103g/impact.tsv) затронет ещё '+sorted.length+' других карточек. '+sorted.map(card).join(' · ')+'. Само уточнение времени или исправление подписи архива не меняет правила этих карточек. Сохранены исходные записи и разногласия. Решение о допуске не принималось.']
 return {'claims.md':page.join('\n\n')+'\n','evidence.tsv':ts.join('\n')+'\n'}
}
function audit(f){
 const r=build(f)
 const log=['V8 · school103 · existing archive and SRT · no learner attempt','5 disputed scene/card links, 3 excerpts, separate HL date review','16 archive parts x 2 versions, 723 recorded times','101 distinct zoom frames, 27 selected by both, 42 in stored PNG index, 16 between SRT cues','12 path measurements, 16 vertical guides, 17 cue records from prior charts']
 const validate=out=>{
   let tab=out['evidence.tsv'].trimEnd().split('\n'),page=out['claims.md']
   check(tab.length===724,'rows')
   let seen=new Set()
   for(let m of page.matchAll(/\[(\d+)\]\(evidence.tsv#L(\d+)\)/g)){
     check(tab[+m[2]-1]?.split('\t')[1]===m[1],'wrong frame')
     seen.add(m[1])
   }
   check(seen.size===33,'used '+seen.size)
   for(let [i,s] of [[0,'summary'],[1,'194'],[2,'269'],[3,'282'],[4,'330'],[5,'362'],[6,'SRT']]){
     const re=link(i,0).split('#L')[0]
     check(page.includes(re+'#L'),'anchor '+s)
   }
   for(let m of page.matchAll(/\[(\d+)\]\((https:[^)]*)#L(\d+)\)/g)){
     const idx=inputs.findIndex((s,i)=>link(i,0).split('#L')[0]===m[2])
     check(idx>=1&&idx<=5&&f[idx].split('\n')[+m[3]-1]?.trim()==='"Claude Code": {','archive anchor')
   }
   for(let code of ['64','67','49','51','52','HL'])check(page.includes('| 103-'+code+' |'),'gap '+code)
 }
 validate(r)
 function reject(func,reason){
   try{func()}catch(e){check(e.message.startsWith(reason),'wrong rejection '+reason+' '+e.message);log.push('rejected '+e.message);return}
   throw Error('accepted '+reason)
 }
 for(let [i,a,b,reason] of [
  [0,'BOS от HL 28 марта','BOS от HL 25 марта','old summary'],
  [1,'формирование движения после возврата','касание линии','archive 197A'],
  [3,'зелёной подписи HL','зелёной подписи LL','archive 282A'],
  [4,'ещё 1940','уже после 1940','archive 330B'],
  [5,'Начальная точка осталась на 25 марта','Начальная точка 28 марта','archive 362A'],
  [5,'подсказка показывает воскресенье 28 марта','подсказка показывает 25 марта','archive 362B'],
  [6,'тілом трохи свічок','тілом трьох свічок','line 1233'],
  [6,'від даного рівня lower high до нового','від даного рівня higher high до нового','line 1645'],
  [6,'при нисхідному...','при нисхідному.','line 1934'],
  [6,'01:36:35,730','01:36:35,615','frame 347737'],
  [7,'295705\t4928417\t0E\t-','295705\t4928417\t0E\t1646','frame 295705'],
  [7,'347921\t5798683\tE\t-','347923\t5798717\tE\t-','not in sets 347923'],
  [8,'x 777 1 [1520]\npath 232607','x 777 1 [1520, 1588]\npath 232607','path split'],
  [8,'[1520, 1596]','[1520, 1597]','pan'],
  [9,'347731,347737\t347731\t','347731\t347731\t','prior 1939'],
  [10,'27\t1597\t1588\t553','26\t1597\t1588\t553','april'],
  [18,'49? 51? 52?','49? 51? 52+','scope'],
  [21,'16\t64\tусловие\t1','16\t64\tусловие\t0','impact']
 ]){
   const copy=[...f]
   copy[i]=copy[i].replace(a,b)
   check(copy[i]!==f[i],'absent '+reason)
   reject(()=>inspect(copy),reason)
 }
 reject(()=>validate({...r,'claims.md':r['claims.md'].replace('[347737](evidence.tsv','[347731](evidence.tsv')}),'wrong frame')
 reject(()=>validate({...r,'claims.md':r['claims.md'].replace('| 103-HL |','| skipped |')}),'gap HL')
 return {...r,'claims-check.txt':log.join('\n')+'\n'}
}
const results=audit(inputs.map(p=>get('../../../'+p)))
for(const [p,v] of Object.entries(results)){
  if(process.argv[2]==='build')writeFileSync(new URL(p,import.meta.url),v)
  if(get(p)!==v)throw Error('stale '+p)
}
console.log(results['claims-check.txt'])
