// Teacher index only. No network, media, learner, model client or assessment keys.
import {readFileSync,writeFileSync} from 'node:fs'
const get=p=>readFileSync(new URL(p,import.meta.url),'utf8')
const names=["81/map.tsv","101/all.tsv","103/routes.tsv","99/reverse.tsv","65/cue_notes.json","66/cue_notes.json","67/cue_notes.json","69/cue_notes.json","70/cue_notes.json","72/cue_notes.json","74/cue_notes.json","75/cue_notes.json","76/cue_notes.json","78/cue_notes.json","79/cue_notes.json","99/decision.md","101/review.md","103/impact.tsv","103/guide.md","103/phase.txt","81/frames.tsv","103/lookup.md","103/prefix.tsv","103/phase.md"]
function check(v,m){if(!v)throw Error(m)}
function table(s){return s.trimEnd().split('\n').slice(1).map(x=>x.split('\t'))}
function nums(s){
 if(s==='-'||s==='—')return []
 let z=[]
 for(let t of s.split(/, */)){check(/^\d+([–-]\d+)?$/.test(t),'format '+s);let [a,b=a]=t.split(/[–-]/).map(Number);check(b>=a&&b<=2324,'order');for(let i=a;i<=b;i++)z.push(i)}
 return z
}
function fmt(ns){let v=[];for(let n of ns)if(v.at(-1)?.[1]===n-1)v.at(-1)[1]=n;else v.push([n,n]);return v.map(([l,h])=>l===h?String(l):l+'–'+h).join(', ')||'—'}
function group(f) {
 const m=table(f['81/map.tsv']),a=table(f['101/all.tsv']),r=table(f['103/routes.tsv']),w=table(f['99/reverse.tsv'])
 const notes=new Map()
 for(let k of Object.keys(f).filter(x=>x.endsWith('/cue_notes.json'))){
   for(let [j,[l,h,,t]] of JSON.parse(f[k]).entries()){
     let key=k.split('/')[0]+'/'+(j+1)
     for(let n=l;n<=h;n++){check(!notes.has(n),'two notes '+n);notes.set(n,{l,h,t,key})}
   }
 }
 check(r.length===2324&&w.length===r.length&&notes.size===r.length&&m.length===112&&a.length===m.length,'sources')
 let cursor=1,ls=[]
 for(let [i,[x,y,,src,len,,,,desc]] of m.entries()){
   let ids=nums(x+'-'+y), cards=nums(src), links=new Map()
   check(+x===cursor&&+len===ids.length&&x===a[i][0]&&y===a[i][1]&&cards.join()===nums(a[i][2]).join()&&desc===a[i][7],'scene '+x)
   cursor=+y+1
   for(let n of ids){
     let [num,time,note,str]=r[n-1]
     check(+num===n&&num===w[n-1][0]&&time===w[n-1][1]&&note===notes.get(n)?.key&&note===w[n-1][3],'row '+n)
     if(str!=='-')for(let q of str.split(' ')){
       const [k,kind]=q.split('=')
       check(+k>=1&&+k<=89&&kind&&!links.get(+k)?.includes(n),'tags')
       if(!links.has(+k))links.set(+k,[])
       links.get(+k).push(n)
     }
   }
   for(let k of new Set([...cards,...links.keys()])){
     let direct=links.get(k)||[],inScene=cards.includes(k),unlinked=ids.filter(n=>!direct.includes(n))
     ls.push({k,i:i+1,x:+x,y:+y,desc,inScene,direct,unlinked})
   }
 }
 check(cursor===2325,'end')
 return {ls,notes,r}
}
const labels={'+':'Пояснение','~':'Контекст','?':'Спор','-':'Отвод'}
const source="https://github.com/myenotshop/Crypto/blob/dad1d0342e4ac66f81552d08074e9787891d1fd9/%D0%BA%D1%83%D1%80%D1%81-%D1%82%D1%80%D0%B0%D0%BD%D1%81%D0%BA%D1%80%D0%B8%D0%BF%D1%86%D0%B8%D0%B8/1.%20%D0%9B%D0%B5%D0%BA%D1%86%D1%96%D1%8F%20%D0%A1%D1%82%D1%80%D1%83%D0%BA%D1%82%D1%83%D1%80%D0%B0%20%D1%80%D0%B8%D0%BD%D0%BA%D1%83.srt?plain=1#L"
const bind=["1|1-|","230|21- 22-|2","264|23- 30~ 88~|21 89","309|3~ 9+|32","362|28+ 40-|46","383|9+|34","448|6- 7- 38- 42~|37","461|39~|56","466|40-|32","500|37~ 38- 39~|36 42","511|32+ 36+|40 42","559|42~|36","585|44~|28","603|30-|39","665|48+ 51+|46 47","737|11+|47","753|17+|67 69","938|22- 25- 29-|30 56","1064|12+ 64~ 65-|48 62","1122|13+|49 63","1149|66-|65","1169|57~ 68~|65 66","1195|16- 62~ 63~|61","1213|25~ 64? 65~|16","1241|30-|56 71","1303|28+|9 47","1330|48~ 51~|47 67","1467|62~|48 67","1501|48- 51~|47 67","1544|34-|25 29 32 56 67","1587|65~|62","1601|9+ 23+ 68-|50","1615|69~|68","1637|69+|68 49","1644|67? 68+|48 49","1691|68-|63 69","1726|40-|76","1767|62~ 67+ 68+|61 66","1830|65~|61 71","1930|49? 51? 52?|48 22","1943|53~ 56-|55 71","2017|50-|9 23","2036|50~|9","2059|39-|9","2084|63~ 68~|64 69","2128|24-|23 29","2170|15+ 17+ 67~ 68~|61 69"]
const section=(a,b)=>'[№'+a+'–'+b+']('+source+(a*4-3)+'-L'+(b*4-1)+')'
function run(f,raw,period){
 const {ls,notes,r}=group(f)
 const head=f.srt.trimEnd().split('\n\n').map((s,i)=>{
   const [n,span,t,...etc]=s.split('\n')
   const [a,b]=span.split(' --> ').map(v=>{let [h,m,s,u]=v.split(/[:,]/).map(Number);return ((h*60+m)*60+s)*1000+u})
   check(!etc.length&&+n===i+1&&+r[i][1]===a&&a<b&&t,'srt '+n)
   return t
 })
 check(head.length===2324,'srt size')
 const text=(a,b)=>head.slice(a-1,b).join(' ')
 for(let [a,b,word] of [
   [1451,1454,'Якщо це класичний трендовий рух'],[1453,1454,'Діапазон 0,5'],[1455,1456,'Якщо б це був імпульсний'],[767,772,'таймфреймі, на якому ми визначаємо тренд'],[815,819,'на якому ви працюєте'],[823,825,"близько п'яти хвилин"],[931,937,'close, закриття, буде знизу'],
   [957,962,'нижчих ТФ'],[990,995,'на годинку або 15 М'],[999,1002,'не буду шукати на денному таймфреймі'],[999,1002,'на 15 хвилинах'],[1005,1012,'на наступних уроках'],[1027,1034,'не шукати позицій'],[1033,1034,'перейдіть на чотири годинки'],[1051,1052,'послухати ці 15 хвилин'],
   [1547,1548,'можна було'],[1551,1554,'можна було'],[1551,1554,'при формуванні'],[1609,1611,'і є третя. Тепер я точно знаю, що це в мене корекція.'],[1612,1614,'lower low'],
   [1773,1776,'Ммм, ні'],[2037,2039,'мінімум, три свічки цього таймфрему'],[2044,2044,'бажано'],[2089,2090,"не обов'язково"],[2138,2139,'не є істинною'],[2178,2183,'Без різниці'],[2202,2202,'зазвичай'],[2289,2290,'будь-якому']
 ])check(text(a,b).includes(word),'phrase '+a+' '+word)
 check(f.lesson.includes('на денному (1D)')&&f.lesson.includes('на меншому годинному (1h)')&&f.lesson.includes('дочекавшись корекції'),'lesson')
 check(f['99/decision.md'].split('\n')[8].includes('Второго слуха в 99Г нет'),'hearing')
 check(f['103/phase.txt'].includes('1598|1611|9|counter|')&&f['103/phase.txt'].includes('1612|1614|50|low|')&&f['103/phase.md'].includes('id="e1611"'),'split')
 const prefix=table(f['103/prefix.tsv'])
 check(prefix.length===180&&prefix.every(([n,,last],i)=>+n===i+1488&&(+n<1609||+n>1614||last===(+n<1611?'alternative':+n<1614?'counter':'low'))),'cut')
 const gaps=ls.filter(x=>!x.direct.length)
 const rows=raw.trimEnd().split('\n'),values=period.trimEnd().split('\n')
 const by=new Map(),seen=new Set(),count={'+':0,'~':0,'?':0,'-':0}
 const book=['# Л1 · Какие прежние темы не находятся по тем же номерам', '[От карточки](lookup.md) · [Весь список совпадений и различий](scene-links.tsv) · [Периоды](period.md) · [Проверки](scene-check.txt)',
   'Взяла исходные темы целых сцен из [карты 81](../school81/map.tsv) и сравнила с [переходами к отдельным репликам](routes.tsv). Если у темы в пределах сцены нет ни одного прямого адреса, открыла прежнее пояснение и сохранила своё решение ниже. Проверка учитывает даже тематические привязки. Внутри частично совпавших фрагментов остаются другие риски. Сравнение касается двух указателей, а не всех упоминаний в проекте.',
   'Например, по №9 можно было найти ожидание в №1598–1600. Дальше по этой же карточке не было ссылки на счёт встречных и название коррекции. А в №938–956 прежняя пометка периода опережала сам вопрос. Возвращать все старые метки как факты нельзя.',
   'Пояснение — использовать для чтения пункта в этих границах. Контекст — сравнить, не использовать в одиночку. Спор — оставить вопрос открытым. Отвод — исходная тема сохранена как история без постановки нового правила. «Соседние» ведут к уже имеющимся адресам. Выводы Люды требуют сверки Светы. Старые решения не заменены.']
 const card=k=>'['+k+'](lookup.md#k'+k+')'
 for(let [j,l] of rows.entries()){
   let [s,keys,vias,reason,...rest]=l.split('|'),z=+s
   check([s,keys,vias].join('|')===bind[j]&&!rest.length&&reason,'choice '+s)
   let part=ls.filter(x=>x.x===z),first=part[0],terms=[]
   check(first&&f['101/review.md'].includes('id="s'+s+'"></a>\n\n## '+s+'–'+first.y+' · '),'review '+s)
   for(let p of keys.split(' ')){
     const k=+p.slice(0,-1),type=p.at(-1),key=s+'/'+k
     check(!by.has(key)&&labels[type]&&gaps.some(x=>x.x===z&&x.k===k),'pair '+key)
     by.set(key,type);count[type]++;terms.push(card(k)+' '+labels[type])
   }
   let via=vias?vias.split(' ').map(Number):[]
   check(via.every(k=>part.some(t=>t.k===k&&t.direct.length)),'via '+s)
   book.push('<a id="s'+s+'"></a>\n\n## '+s+'–'+first.y+' · '+first.desc,
     terms.join(' · '),reason,
     section(z,first.y)+' · [Прежнее пояснение](../school101/review.md#s'+s+')'+(via.length?' · Соседние '+via.map(card).join(', '):'')+
     (z===1601?' · [Полная фраза](phase.md#e1611)':z===1544?' · [Смена периода](period.md#p1544)':''))
   seen.add(z)
 }
 check(seen.size===47&&by.size===gaps.length&&gaps.length===82&&rows.length===47&&ls.length===660,'gap count')
 const full=ls.filter(x=>x.inScene&&!x.unlinked.length).length,partial=ls.filter(x=>x.inScene&&x.direct.length&&x.unlinked.length).length
 check(full===92&&partial===152&&ls.filter(x=>!x.inScene).length===334,'matching')
 book.splice(2,0,'У 326 прежних сочетаний темы и сцены в 92 случаях номер найден у всех реплик, в 152 у части, в 82 ни у одной. Ещё 334 сочетания есть только в построчном указателе. У '+seen.size+' сцен разобраны отличия по '+new Set(gaps.map(x=>x.k)).size+' карточкам. '+Object.keys(labels).map(t=>labels[t]+' — '+count[t]).join(', ')+'. Это характеристика навигации. Баллов ученику не начисляет.')
 book.splice(5,0,'<a id="half"></a>\n\n## К какому движению относятся 50%',
   'В '+section(1447,1450)+' сначала даны границы HL и HH. Затем в '+section(1451,1454)+' звучит условие классического движения, вопрос о глубине и ответ около половины. С '+section(1455,1457)+' начинается условная альтернатива про импульсный вариант. [Сверка 240 B Штаба 1.6](../shift21/recheck.md) показала перенос числа на другую ветку. Из одной величины в №1544–1546 тип всего движения не выводится. [Классический ход](lookup.md#k32) · [Импульсный тренд](lookup.md#k34)')
 const flat=['сцена\tот\tдо\tкарточка\tтема_81\tадреса_103\tроль_при_отсутствии']
 for(let {k,i,x,y,inScene,direct} of ls)flat.push([i,x,y,k,+inScene,fmt(direct),labels[by.get(x+'/'+k)]||'—'].join('\t'))
 const periods=ls.filter(x=>x.k===29)
 check(values.length===periods.length&&periods.length===19&&periods.flatMap(x=>x.direct).length===304,'period count')
 const frames=table(f['81/frames.tsv'])
 check(frames.length===579&&frames.every(q=>+q[1]<+r[1543][1]||+q[1]>=+r[1554][1]),'display')
 const p=['# Л1 · Какой период и для какой задачи',
   '[Карточка 29](lookup.md#k29) · [02.2, письменный пример](../../../учебная-база/уроки/02.2.md) · [Почему расходятся указатели](scenes.md)',
   'В письменном примере при росте на D1 ждут коррекцию на H1. В №982–1004 автор уже описал дневной откат и факторы. Он допускает H1 либо M15 для поиска, затем выбирает M15. Фраза о переходе с H1 на H4 в №1033–1034 касается затруднения при оценке структуры. Три разные задачи нельзя объединять в обязательную лестницу периодов.',
   '**Рамка проекта Стаса.** Для внутридневного разбора держать M15 и H1 раздельно. Дневной показ автора хранить как показ. Если не назван период подсчёта свечей, вывод о числе закрытий на нём остаётся открытым. Три M15 могут закончиться внутри одного ещё незакрытого H1. Если известны только итоговые цены H1, положение всех отдельных M15 из них не восстановить. Это методическое ограничение. Исполнение сделок и переключение программы здесь не предусмотрены.',
   'Ниже все 19 сцен, где тема №29 обозначена в карте 81 либо встречается хотя бы один раз среди 304 строк с этим адресом в 103. Ссылка открывает контекст целиком. Поиск по словам дал бы ложные совпадения. В '+section(1049,1056)+' пятнадцать минут относятся к вниманию слушателей, в '+section(823,825)+' пять минут относятся к длительности объяснения.']
 for(let [i,row] of values.entries()){
   let [range,title,meaning,...extra]=row.split('|'),{x,y,direct,inScene}=periods[i]
   check(range===x+'-'+y&&title&&meaning&&!extra.length,'window '+range)
   p.push('<a id="p'+x+'"></a>\n\n## '+title+' · '+section(x,y),meaning,'Прежняя пометка всей сцены · '+(inScene?'есть':'нет')+'  \nАдреса 103 для №29 · '+fmt(direct)+'  \n[Первичные записи по репликам](../school102/index.tsv#L'+(x+1)+'-L'+(y+1)+')')
 }
 p.push('## Что проверить второй стороне',
   '[103Х · прослушивание десяти отрывков](period-voice.md). В №192 различимы час и четыре часа. Для №1547 нет прямого подтверждения переключения. Независимое прослушивание остаётся открытым. Ниже первоначальная постановка.',
   'Первая редакция Люды. Сопоставлены письменный пример, SRT и сохранённые записи. В №189–192 нужен независимый слух. В №1544–1554 нужен показ с видимым периодом и порядком формирования опор. До этого не приписывать автору фактический переход к M15 в этой точке или возможность узнать исход заранее. Смена периода у зоны, поиск локального события и проверка закрытия требуют разных доказательств. [Связи для пересмотра](impact.tsv#L30) охватывают 39 других карточек только в случае изменения самого правила №29. Здесь уточнена навигация.')
 return {'scenes.md':book.join('\n\n')+'\n','scene-links.tsv':flat.join('\n')+'\n','period.md':p.join('\n\n')+'\n'}
}
function audit(f,raw,period) {
 const result=run(f,raw,period)
 const checks=['V8 · teacher cross-check, no student or closed data','112 scenes, 2324 notes-to-cues, 326 original pairs, 578 routed pairs, 244 shared','82 missing pairs in 47 scenes on 45 cards: 20 readings, 30 context, 5 disputed, 27 exclusions','19 windows for card 29, 304 tagged cues']
 function verify(out,lookup){
   const tags={'+':'пояснение','~':'контекст','-':'отвод','?':'спор'}
   const expected=raw.trim().split('\n').flatMap(l=>{let [n,z]=l.split('|');return z.split(' ').map(t=>[+t.slice(0,-1),n,tags[t.at(-1)]].join('/'))}).sort()
   let items=lookup.split('<a id="k').slice(1),got=[],returning=[]
   check(items.length===89,'cards')
   for(let [j,b] of items.entries()){
     for(let m of b.matchAll(/\[(\d+) · ([а-я]+)\]\(scenes.md#s(\d+)\)/g)){
       check(m[1]===m[3],'address')
       got.push([j+1,m[3],m[2]].join('/'))
     }
     if([25,27,29,32,34,56,67].includes(j+1))check(b.includes('period.md#p1544'),'period backlink')
     if([32,34].includes(j+1))check(b.includes('scenes.md#half'),'type backlink')
   }
   check(got.sort().join()===expected.join(),'backlinks')
   for(let page of out['scenes.md'].split('<a id="s').slice(1)){
     const n=page.split('"')[0]
     for(let m of page.split('\n')[4].matchAll(/\[(\d+)\]\(lookup.md#k(\d+)\) ([А-Яа-я]+)/g)){
       check(m[1]===m[2],'card id')
       returning.push([m[1],n,m[3].toLowerCase()].join('/'))
     }
   }
   check(returning.sort().join()===expected.join(),'reverse roles')
   let unique=new Set(),found=[],grid=f['103/routes.tsv'].split('\n')
   for(let [i,a,b,k,old,ids,role] of table(out['scene-links.tsv'])){
     check(!unique.has(i+'/'+k),'duplicate');unique.add(i+'/'+k)
     let all=nums(a+'-'+b).filter(n=>grid[n].split('\t')[3].split(' ').some(z=>z.split('=')[0]===k))
     check(fmt(all)===ids,'ranges')
     if(role!=='—')found.push([+k,a,role.toLowerCase()].join('/'))
   }
   check(unique.size===660&&found.sort().join()===expected.join(),'table')
   check(out['period.md'].includes('id="p1544"')&&out['period.md'].includes('№1544–1554')&&f['103/phase.md'].includes('period.md#p1544'),'case')
   check(f['103/impact.tsv'].split('\n')[29].split('\t')[3]==='39','impact')
   check(f['103/guide.md'].split('<a id="r').length===90,'guide')
 }
 verify(result,f['103/lookup.md'])
 checks.push('all 660 address rows re-read, 82 paired links and roles checked both ways')
 const reject=(func,reason)=>{
   try{func()}catch(e){check(e.message.startsWith(reason),'wrong rejection '+e.message);checks.push('rejected '+e.message);return}
   throw Error('accepted '+reason)
 }
 for(let [name,before,after,why] of [
   ['srt','на годинку','в годинку','phrase 990'],['srt','Якщо це класичний трендовий рух, куди','Якщо це імпульсний трендовий рух, куди','phrase 1451'],
   ['srt','Але можна було, розуміючи','Але можна, розуміючи','phrase 1551'],['srt','Тепер я точно знаю, що це в мене','Тепер я знаю, що це в мене','phrase 1609'],
   ['srt','казав, що не','казав, що так','phrase 2089'],['lesson','на меншому годинному (1h)','на меншому (15m)','lesson'],
   ['103/phase.txt','1598|1611|9|','1598|1610|9|','split'],['103/prefix.tsv','1610\t4837750\talternative','1610\t4837750\tcounter','cut'],
   ['103/routes.tsv','1547\t4662500','1547\t4662501','row 1547'],['81/map.tsv','1544\t1554\tР\t25,29,34','1544\t1554\tР\t25,29,32','scene 1544']
 ])reject(()=>run({...f,[name]:f[name].replace(before,after)},raw,period),why)
 reject(()=>run(f,raw.replace('9+ 23+ 68-','9+ 23+ 68+'),period),'choice 1601')
 reject(()=>run(f,raw,period.replace('1544-1554','1547-1550')),'window')
 reject(()=>verify(result,f['103/lookup.md'].replace('scenes.md#s1601','scenes.md#s1602')),'address')
 reject(()=>verify(result,f['103/lookup.md'].replaceAll('period.md#p1544','period.md#p1547')),'period backlink')
 reject(()=>verify({...result,'scene-links.tsv':result['scene-links.tsv'].replace('1547–1550','1548–1550')},f['103/lookup.md']),'ranges')
 return {...result,'scene-check.txt':checks.join('\n')+'\n'}
}
const files=Object.fromEntries(names.map(s=>[s,get('../school'+s)]))
files.srt=get("../../../курс-транскрипции/1. Лекція Структура ринку.srt")
files.lesson=get('../../../учебная-база/уроки/02.2.md')
const results=audit(files,get('scene-notes.txt'),get('period-notes.txt'))
for(const [p,v] of Object.entries(results)){
  if(process.argv[2]==='build')writeFileSync(new URL(p,import.meta.url),v)
  if(get(p)!==v)throw Error('stale '+p)
}
console.log(results['scene-check.txt'])
