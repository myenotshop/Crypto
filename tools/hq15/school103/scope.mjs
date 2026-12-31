// Teacher-side navigation only. Offline comparison on UTF-8 files with LF endings.
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
const get=name=>readFileSync(new URL(name,import.meta.url),'utf8')
const paths=[
  "tools/hq14/skills_l1.tsv",
  "tools/hq15/shift21/skill_context.tsv",
  "tools/hq15/school103/routes.tsv",
  "tools/hq15/school103/speech.tsv",
  "tools/hq15/school103/guide.md",
  "курс-транскрипции/1. Лекція Структура ринку.srt",
  "учебная-база/уроки/02.1.md",
  "учебная-база/уроки/02.2.md",
  "учебная-база/уроки/02.3.md",
  "учебная-база/уроки/02.4.md",
  "учебная-база/уроки/02.5.md",
  "учебная-база/уроки/02.6.md",
  "учебная-база/уроки/02.7.md"
]
const blobs=[
  "091affd17baf9d7b0f06946b89ffe624d69ffd52",
  "e57039191f7dc56b4d62553664146a3a831a07c0",
  "2628d777b83d84edd475db1f15f74b6e14b2830c",
  "345b5b8fa9a97c6a449987ccc7966c5d57f5bdf5",
  "445316d35c130f790a80f526b9af67c17f5e4bb3",
  "45d0ac0def60d0c09432429e7ca7e7dc8a0949a3",
  "2727570f9c37deb34bf272d97c1fe5d8b50c307e",
  "6316c0723224ad96ddebf14b71482d701f2e19c6",
  "01884eb1cc6062b95f64eb6fd7074160396d4dee",
  "9604412323917a1956d57e377c585b2e544ae784",
  "572f8bcc0e15ad9a903902d966232772b41e8798",
  "9f9db5d733a9182cfaa28030176df5d62597d325",
  "cf7e8c70298df49cbe730e95d3138d9400996efe"
]
function compare(inputs,notes,notesBack){
const [skills,supplement,routes,speech,guide,srt,...written]=inputs
const ensure=(a,k)=>{if(!a)throw Error(k)}
const table=t=>t.trimEnd().split('\n').slice(1).map(s=>s.split('\t'))
const rows=table(skills), ext=table(supplement), rt=table(routes), sp=table(speech)
const cues=srt.trim().split(/\n\n/).map((v,i)=>{const z=v.split('\n');ensure(+z[0]===i+1,'cue id');ensure(z.length===3,'lines');return z[2]})
for(const [k,s] of [[353,'скоріш за все'],[357,'скоріш за все'],[1006,'15-хвилинний'],[1009,'локальний босс'],[1142,'Так, рахується'],[1380,'нижча'],[1520,'можливий'],[1663,'Якщо'],[1843,'точно не БОС'],[2044,'бажано'],[2089,'що не'],[2202,'зазвичай']])ensure(cues[k-1]?.includes(s),'phrase '+k)
ensure(written[0].includes('Розподіл')&&written[0].includes('Ринковий цикл')&&written[2].includes('50-70%')&&written[4].includes('допомагаю❗')&&written[5].includes('максимум вище')&&written[5].includes('мінімум нижче'),'text')
const names=Array.from(guide.matchAll(/^## \[(02\.[1-7]) · №(\d+) · (.*?)\]\(\.\.\/school100\/\1\.md#c\2\)$/gm))
ensure(names.length===89&&names.every((r,j)=>+r[2]===j+1&&written[+r[1].slice(-1)-1].startsWith('# '+r[1])),'card order')
ensure(rows.length===12&&ext.length===13&&sp.length===2324&&rt.length===2324&&cues.length===2324,'shape')
const arr=n=>Array.from({length:n},(_,i)=>i+1)
const expand=(s,max=2324)=>s==='-'?[]:s.split(',').flatMap(q=>{
 ensure(/^[1-9]\d*(-[1-9]\d*)?$/.test(q),'number')
 const [a,b=a]=q.split('-').map(Number);ensure(a<=b&&b<=max,'range');return arr(b-a+1).map(j=>a+j-1)})
const list=a=>a.join(',')||'-'
function ranges(a){let g=[];for(const i of a){if(g.at(-1)?.[1]===i-1)g.at(-1)[1]=i;else g.push([i,i])}return g}
const compact=a=>list(ranges(a).map(([a,b])=>a===b?a:a+'-'+b))
const base=new Set(),added=new Set()
const parts=rows.map((v,i)=>{
 const a=expand(v[5]),e=ext[i],b=[...expand(e[3]),...expand(e[4])]
 ensure(+e[0]===i+1&&+v[0]===i+1&&a.length===+e[1]&&b.length===+e[5]&&new Set([...a,...b]).size===+e[6]&&a.length+b.length===+e[6],'skill '+(i+1))
 a.forEach(n=>base.add(n));b.forEach(n=>added.add(n))
 return new Set([...a,...b])
})
const selected=new Set([...base,...added])
ensure(base.size===722&&selected.size===915&&parts.reduce((n,v)=>n+v.size,0)===1027,'counts')
const hits=arr(89).map(()=>({before:[],after:[],choice:[],kept:[],course:[],weak:[]}))
const chosen=[],miss=[],reset=[]
for(let k of arr(2324)){
 const r=rt[k-1],s=sp[k-1]
 ensure(+r[0]===k&&+s[0]===k&&s[1]===r[1]&&s[3]===r[2],'cue order '+k)
 const m=expand(s[4],89),other=[]
 if(m.length){chosen.push(k);if(!selected.has(k))miss.push(k)}
 if(r[3]!=='-')for(let p of r[3].split(' ')){
  const [x,y]=p.split('='),h=hits[+x-1]
  ensure(h&&/^[ЧКПСМАВДФ]+$/.test(y),'route '+k)
  if(base.has(k))h.before.push(k)
  if(selected.has(k)){h.after.push(k);if(/^[ФКС]+$/.test(y))h.weak.push(k)}
  if(y.includes('М')){other.push(+x);h.choice.push(k);if(selected.has(k))h.kept.push(k)}
 }
 ensure(list(other)===list(m),'M '+k)
}
const ids=fn=>hits.flatMap((h,i)=>fn(h)?[i+1]:[])
ensure(list(ids(h=>!h.before.length))==='1,2,6,7,10,33,70,72,76,83,87','prior')
ensure(list(ids(h=>!h.after.length))==='1,2,6,7,10,33,70,83,87','extended')
ensure(list(ids(h=>h.after.length&&h.after.length===h.weak.length))==='76','context')
ensure(list(ids(h=>!h.choice.length))==='6,7,70,83,87','written')
ensure(list(ids(h=>h.choice.length&&!h.kept.length))==='1,2,10,15,21,22,23,26,33,45,54,56,76','missing M')
ensure(chosen.length===1234&&miss.length===507&&ranges(miss).length===56,'outside')
const answers=notes.trimEnd().split('\n').map(s=>s.split('|'))
ensure(answers.length===56,'note count')
const link=i=>'['+i+'](guide.md#r'+i+')'
const lesson=(a,b)=>'['+a+(b>a?'–'+b:'')+'](https://github.com/myenotshop/Crypto/blob/ed64488c2990217f1c4ef8cbcc7659d05438c908/'+encodeURI(paths[5])+'?plain=1#L'+(4*a-3)+'-L'+(4*b-1)+')'
const sorted=s=>[...new Set(s)].sort((a,b)=>a-b)
const mapTable=['карточка\tраздел\tтема\tвсе_адреса_до\tвсе_адреса_после\tтолько_ФКС_после\tМ_всего\tМ_после\tМ_вне\tнавыки_по_совпадению_М\tначала_участков_вне']
const cross=['# Л1 · Где чтение 12 навыков требует продолжения','','[Основания и ограничения](scope.md) · [89 карточек](scope.tsv) · [Шкала времени](../school102/index.tsv)','','Нумерация в первом столбце относится к субтитрам. В третьем — к письменным карточкам. Навык указывает, при чтении какого старого описания полезно восстановить это место. Это предложение Люды. Вторая проверка открыта. Смежные пропуски в подборке объединены механически. Для смысла читать последнюю колонку вместе со всеми диапазонами во второй.','','| Вне подборки | Читать вместе | Карточки М | Навык | Вид | Что меняется |','|---|---|---|---|---|---|']
const reverse=arr(12).map(()=>[])
for(const [i,[a,b]] of ranges(miss).entries()){
 const [id,skills,ctx,role,meaning]=answers[i],ks=expand(skills,12),block=expand(ctx)
 ensure(+id===a&&meaning?.length>20&&role&&ks.length&&answers[i].length===5,'note '+a)
 const segment=arr(b-a+1).map(j=>j+a-1)
 ensure(segment.every(n=>block.includes(n))&&new Set(block).size===block.length,'scope '+a)
 reset.push(...segment)
 const cards=sorted(segment.flatMap(n=>expand(sp[n-1][4],89)))
 ks.forEach(k=>reverse[k-1].push(a))
 cards.forEach(c=>hits[c-1].course.push(a))
 cross.push('| '+lesson(a,b)+' | '+ranges(block).map(([x,y])=>lesson(x,y)).join(', ')+' | '+cards.map(link).join(', ')+' | '+list(ks)+' | '+role+' | '+meaning+' |')
}
ensure(list(reset)===list(miss),'partition')
for(const [i,h] of hits.entries()){
 const missing=h.choice.filter(n=>!selected.has(n))
 const bySkill=parts.flatMap((set,j)=>h.choice.some(n=>set.has(n))?[j+1]:[])
 ensure(h.kept.length+missing.length===h.choice.length&&(!missing.length||h.course.length),'reverse '+i)
 mapTable.push([i+1,names[i][1],names[i][3],h.before.length,h.after.length,h.weak.length,h.choice.length,h.kept.length,compact(missing),list(bySkill),list(h.course)].join('\t'))
}
cross.push('','## От прежнего навыка к началу участка','','[Старые описания](../../hq14/skills_l1.tsv) · [Вернуться к ограничениям](scope.md)','','| № | Навык | Начала участков вне выборки |','|---|---|---|')
reverse.forEach((ns,j)=>{ensure(ns.length,'orphan skill');cross.push('| '+(j+1)+' | '+rows[j][1]+' | '+ns.map(n=>'['+n+'](../school102/index.tsv#L'+(n+1)+')').join(', ')+' |')})
const back=mapTable.slice(1).flatMap(s=>expand(s.split('\t')[8]))
ensure(list(sorted(back))===list(miss),'reverse union')
const complement=sorted([...selected].filter(k=>!chosen.includes(k)))
const common=chosen.filter(k=>selected.has(k))
const both=sorted([...selected,...chosen])
const noCard=complement.filter(k=>rt[k-1][3]==='-')
ensure(complement.length===188&&ranges(complement).length===27&&both.length===1422&&common.length===727,'counts inverse')
ensure(compact(noCard)==='48-54,157-162,1145-1148,1170,1506,1531,2116','no card')
const via=['# Л1 · Какие 188 реплик потеряет чтение только по карте М','','[Сравнение](scope.md) · [Обратная разность](outside.md) · [Старые навыки](../../hq14/skills_l1.tsv) · [Все адреса](routes.md)','','В 915 номерах после дополнений к навыкам остаются 188 вне подборки М. Здесь номера навыков вычислены по источникам. В пределах 27 участков отдельно указаны номера без адреса письменной карточки в объединённой карте. Они сохраняют собственные записи и роли в [указателе 102](../school102/reading.md). Остальные могут иметь другие связи. Выводы Люды для сопоставления. Перепроверить текст, речь и показ отдельно.','','| Вне М | Читать вместе | Навык | Без адреса карточки | Что сохраняем |','|---|---|---|---|---|']
const inv=notesBack.trimEnd().split('\n'),done=[]
ensure(inv.length===27,'inverse rows')
for(const [i,[a,b]] of ranges(complement).entries()){
 const [n,seq,reading]=inv[i].split('|'),block=expand(seq),segment=arr(b-a+1).map(j=>a-1+j)
 ensure(+n===a&&reading?.length>26&&segment.every(k=>block.includes(k))&&new Set(block).size===block.length,'inverse '+a)
 const skills=parts.flatMap((set,j)=>segment.some(k=>set.has(k))?[j+1]:[])
 const blanks=segment.filter(k=>noCard.includes(k))
 ensure(blanks.every(k=>rt[k-1][6]!=='-'&&['Т','О'].includes(rt[k-1][7])),'address 102')
 done.push(...segment)
 via.push('| '+lesson(a,b)+' | '+ranges(block).map(([x,y])=>lesson(x,y)).join(', ')+' | '+list(skills)+' | '+compact(blanks)+' | '+reading+' |')
}
ensure(list(done)===list(complement)&&list(sorted([...reset,...done,...common]))===list(both),'inverse partition')
return {'inside.md':via.join('\n')+'\n','scope.tsv':mapTable.join('\n')+'\n','outside.md':cross.join('\n')+'\n'}
}
function audit(input,notes,notesBack){
 const log=['Л1 103 · преподавательская карта, V8 · без новой попытки Енота',
 '12 описаний, 89 карточек, 7 разделов, 2324 номера SRT',
 '722 уникальных адреса, 915 после дополнений, 1234 выбрано в М, 727 общих',
 '507 вне 915, 56 участков, 71 карточка М с пересечением, 13 без пересечения, 5 без М']
 log.push('188 вне М, 27 участков, 21 без адреса карточки, 1422 в объединении')
 const r=compare(input,notes,notesBack)
 const reject=(f,name)=>{try{f()}catch(e){log.push('отклонено · '+name+' · '+e.message);return}throw Error('accepted '+name)}
 const check=(a,b)=>{if(a!==b)throw Error('output differs')}
 for(const [i,a,b,name] of [
 [0,'448-459','448-458','граница 1'],
 [1,'1702-1704','1703-1705','перекрытие'],
 [2,'33=АМ 40=А','33=А 40=А','М 350'],
 [2,'51=ФМ 52=АВФМ 61=ВФ 63=Ф 76=Ф\t10','51=ФМ 52=АВФМ 61=ВФ 63=Ф 76=АФ\t10','тема вместо связи'],
 [3,'236\t663240','236\t663241','время'],
 [4,'№33 ·','№34 ·','карточка 33'],
 [5,'то, скоріш за все, в даному','то в даному','оговорка'],
 [5,'і пошукати 15-хвилинний','і пошукати денний','период'],
 [5,'це точно не БОС','це точно БОС','отрицание'],
 [5,'В тілі свічки, зазвичай,','В тілі свічки','объём'],
 [6,'Ринковий цикл','-','цикл'],
 [8,'50-70%','50%','диапазон'],
 [10,'допомагаю❗','допомагаю','незавершённая фраза'],
 [11,'максимум вище','максимум не нижче','верх'],
 [11,'мінімум нижче','мінімум не вище','низ'],
 [-1,'333-361|','333-360|','обрыв'],
 [-1,'2184|6,7,12','2184|6,7,13','лишний навык'],
 [-1,'1135|5,7','1136|5,7','начало'],
 [-1,'990-1014,1833-1846','990-1014','второй источник'],
 [-2,'2116|2113','2117|2113','раннее Так'],
 [-2,'774-810','774-796','короткое Ні'],
 [-2,'1229|1222-1252','1229|1222-1230','роль возврата'],
 [2,'65/11\t-\t-\t-\t11\tТ','65/11\t-\t-\t-\t11\tОШ','нет адреса 102'],
 [-1,'1352-1389|Показ','1352-1389|Вывод','роль']
 ]){
   const cp=[...input],old=i===-1?notes:i===-2?notesBack:cp[i],s=old.replace(a,b)
   if(s===old)throw Error('fixture '+name)
   if(i>=0)cp[i]=s
   reject(()=>check(JSON.stringify(compare(cp,i===-1?s:notes,i===-2?s:notesBack)),JSON.stringify(r)),name)
 }
 return {...r,'scope-check.txt':log.join('\n')+'\n'}
}
const data=paths.map(p=>get('../../../'+p))
const out=audit(data,get('scope-notes.txt'),get('inside-notes.txt'))
for(const [i,v] of data.entries()){
 const sha=createHash('sha1').update('blob '+Buffer.byteLength(v)+'\0').update(v).digest('hex')
 if(sha!==blobs[i])throw Error('Source changed: '+paths[i])
}
for(const [p,v] of Object.entries(out))if(get(p)!==v)throw Error('Recheck '+p)
console.log(out['scope-check.txt'])
