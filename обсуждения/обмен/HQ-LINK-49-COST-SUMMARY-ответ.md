# HQ-LINK-49-COST-SUMMARY · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №121](https://github.com/myenotshop/Crypto/pull/121), SHA запроса `2dcd29a6330a700dbe0f727f0040bc66c8e5bd8a`. Проверена версия `aa35f5587447fc29d373ec25aec64bed38abce9b`.

## Результат

**Расчёт верный, но вклад расходов виден только в файле.** На 10 закрытых попытках среднее до расходов +0,085%, после них −0,055%. Сводка показывает только второе число.

- **Файл.** `gross`, `fees`, `slip` и `net` каждой закрытой попытки совпали с независимым расчётом по исходным ценам. Из них восстанавливаются все четыре средних и число смен знака.
- **Экран.** Средних до расходов, комиссии и проскальзывания нет. В карточке есть «До затрат» и общая сумма расходов, но карточек всего пять.
- **Смена знака.** Два журнала с 6 и 4 сменами дают одинаковый экран после перезапуска.
- **Знаменатель верный.** Делим на 10 закрытых. Пробелы, пропуски и открытый план в среднее не входят, нулей вместо неизвестного нет.
- **Есть незаметный случай.** Если из файла вырезаны первые попытки, он принимается без предупреждения, а среднее считается по остатку.

## Расчёт по исходным ценам

Проценты от номинала входа, у всех попыток вес одинаковый. 5 лонгов со входом 102 и 5 шортов со входом 98. Везде полный охват, вход совпал при закрытии, выход прочитан до минуты.

| Журнал | Закрыто | Gross | Комиссия | Проскальзывание | Net | Плюс до расходов, минус после |
|---|---|---|---|---|---|---|
| A | 10 | +0,085054 | 0,099999 | 0,039999 | −0,054944 | **6** |
| B | 10 | +0,085054 | 0,099999 | 0,039999 | −0,054944 | **4** |

- В обоих журналах ещё 12 `skip`, 1 `stale`, 2 `gap` (без входа и с известным входом) и открытый план. На экране это «Закрыто 10 · пропусков 13 · пробелов 2».
- B отличается от A выходами двух ранних лонгов: 102,1 и 102,1 заменены на 102,2 и 102,0. Сумма та же, поэтому все средние равны. Обе попытки уже вне карточек.
- В пяти карточках открытый план и четыре закрытые попытки. Остальных шести закрытых на экране нет.

## Что можно доказать

| Вопрос | Экран | Файл JSON |
|---|---|---|
| Число закрытых, среднее net | да, до 0,001% | да |
| Среднее gross | прямо нет. Оценка: net + 0,14 п.п. по ставкам из справки, здесь +0,085 | да |
| Средняя комиссия отдельно | нет, только ставка 0,05% на сторону в справке | да |
| Среднее проскальзывание отдельно | нет, только ставка 0,02% на сторону в справке | да, модельное |
| Сколько положительных gross стали отрицательными | нет, только среди видимых карточек | да |
| Расходы одной попытки | одной суммой, пока она в карточках | раздельно |
| Реальное проскальзывание | нет | нет |

- **Оценка gross.** Расходы равны 0,07% × (1 + выход / вход), поэтому почти постоянны. При движении до 1% отклонение от 0,14 не больше 0,0007 п.п.
- **Разделение на экране не проверяется.** На временной копии я поменяла ставки местами. Экран не изменился, а поля `fees` и `slip` в файле поменялись.
- **`slip` не измерен.** Это всегда 0,4 от `fees`, фиксированная ставка. Новых сведений об исполнении поле не даёт.

## Неполный журнал

| Случай | Что показано | Вывод |
|---|---|---|
| `gap`, `skip`, `stale`, открытый план | в файле нет полей `gross`, `fees`, `slip`, `net` | неизвестное не заменено нулём. С нулями за `gap` и план было бы −0,042% |
| Записи одной попытки не сохранились | «Возможны пропуски записей · Закрыто 9», среднее −0,024% | знаменатель 9, предупреждение есть. В самом JSON отметки нет, только `incomplete` в имени файла |
| Вырезаны три первые попытки | «Закрыто 7», среднее −0,061%, предупреждения нет | **потеря незаметна** |
| Нет `costRule` | прежние итоги, предупреждения нет | намеренно принимается как старый v1 с теми же ставками |
| `fees` нет, `null` или 0, `slip` 0 | «Итоги журнала недоступны» | отклонён весь журнал, ноль не подставлен |
| Другой `costRule` | «Итоги журнала недоступны» | чужие ставки не смешиваются |
| Пустой журнал | «Закрыто 0», среднего нет | ложного 0,000% нет |

## Предложение

В проект не внедрено. Формулу, ставки и формат файла менять не нужно.

1. В каждой группе качества входа добавить строку: «До расходов +0,085% · комиссия 0,100% · модельное проскальзывание 0,040% · после −0,055% · из плюса в минус 6 из 10».
2. Считать её по сохранённым полям закрытых попыток. При нуле закрытых ставить прочерк.
3. Подписать «только закрытые, сохранённые в этом журнале». При отметке о возможных пропусках повторять предупреждение рядом.
4. Чтобы заметить вырезанное начало, нужен счётчик или другой признак вне массива `log`. Это отдельная задача, она меняет формат.

## Воспроизводимый тест

Сохранить как `cost.js` вне репозитория, запустить `node cost.js <каталог с версией aa35f55>`. SHA-256 файла `09742540064f8f0468b3312305ff71acbc0b29985abf6f6db9dc7a84abe219df`.

```js
// node cost.js <каталог checkout> [файл для журнала A]
const {page,T,M,key}=require(process.argv[2]+'/screener/radar/scan_fixture.js');
const assert=require('node:assert/strict'),flag='enot-paper-write-v1';
// [сторона, вход, выход] в десятитысячных. Вход лонга 102, шорта 98.
const L=x=>[1,1020000,x],H=x=>[-1,980000,x];
const A=[L(1021000),H(979000),L(1021000),H(977000),L(1018000),H(979000),L(1023000),H(981500),L(1021200),H(979200)];
const B=A.slice();B[0]=L(1022000);B[2]=L(1020000); // сумма выходов та же, пара вне карточек
// Независимый расчёт по исходным целым ценам, % от номинала входа.
const parts=([s,e,x])=>({gross:100*s*(x-e)/e,fees:5*(e+x)/(100*e),slip:2*(e+x)/(100*e),net:(10000*s*(x-e)-7*(e+x))/(100*e)});
const names=['gross','fees','slip','net'];
const means=a=>Object.fromEntries(names.map(k=>[k,a.map(parts).reduce((n,p)=>n+p[k],0)/a.length]));
const flips=a=>a.map(parts).filter(p=>p.gross>0&&p.net<0).length;
const f=(x,d=6)=>(x>0?'+':'')+x.toFixed(d);
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-11,a+' / '+b);
// Каждый проход — новая страница над тем же хранилищем. lost — попытка, все записи которой не удались.
async function play(cases,lost=-1){
  const data=new Map();let d=0;
  const pass=async(n,pairs,opt={},fail=false)=>{
    const p=page(null,T+n*M,data);
    if(fail)p.ctx.localStorage.setItem=(k,v)=>{if(k===key)throw Object.assign(Error('q'),{name:'QuotaExceededError'});data.set(k,v)};
    await p.scan(pairs,opt,T+n*M);
  };
  const plan=(s,side,fail)=>pass(d,{[s]:side*.14,ZUSDT:0},{},fail);
  for(const [i,[side,e,x]] of cases.entries()){
    const s='C'+i+'USDT',closes={[d+2]:e/1e4,[d+5]:x/1e4},fail=i===lost;
    await plan(s,side,fail);
    await pass(d+2,{[s]:0,ZUSDT:0},{closes},fail);
    await pass(d+5,{[s]:0,ZUSDT:0},{closes},fail); // закрытие и новое решение skip
    d+=6;
    if(i===4){ // пробелы: без входа и с известным входом, затем опоздавший проход
      await plan('GAUSDT',1);d+=97;await pass(d++,{ZUSDT:0});
      await plan('GBUSDT',-1);await pass(d+2,{GBUSDT:0,ZUSDT:0},{closes:{[d+2]:98}});d+=100;await pass(d++,{ZUSDT:0});
      await pass(d++,{ZUSDT:0},{late:M});
    }
  }
  await plan('OPENUSDT',1);
  return {data,at:T+d*M};
}
function open({data,at}){ // перезапуск и выгрузка
  const p=page(null,at,new Map(data)),out={};
  p.ctx.Blob=class{constructor(x){out.text=x.join('')}};
  p.ctx.URL={createObjectURL:()=>'x',revokeObjectURL(){}};
  p.ctx.document.createElement=()=>({click(){out.name=this.download}});
  p.els.paperFile.onclick();
  return {els:p.els,out,db:out.text&&JSON.parse(out.text)};
}
// Весь экран, кроме числа символов в paperStorage.
const screen=els=>JSON.stringify(Object.entries(els).filter(([k])=>k!=='paperStorage').map(([k,e])=>[k,e.textContent,e.innerHTML,e.hidden,e.disabled]).sort());
const total=e=>e.els.paperTotals.textContent;
const shut=db=>db.log.filter(x=>x.status==='closed');
const alter=(x,fn)=>{const data=new Map(x.data),db=JSON.parse(data.get(key));fn(db);data.set(key,JSON.stringify(db));return open({data,at:x.at})};
(async()=>{
  const a=await play(A),b=await play(B),ea=open(a),eb=open(b);
  if(process.argv[3])require('node:fs').writeFileSync(process.argv[3],a.data.get(key));
  for(const [name,cases,e] of [['A',A,ea],['B',B,eb]]){
    const rows=shut(e.db),m=means(cases);
    console.log(name,'n='+rows.length,names.map(k=>k+' '+f(m[k])).join(' | '),'| знак сменили',flips(cases));
    assert.equal(rows.length,cases.length);
    rows.forEach((r,i)=>names.forEach(k=>near(r[k],parts(cases[i])[k])));
    names.forEach(k=>near(rows.reduce((n,r)=>n+r[k],0)/rows.length,m[k]));
    assert.equal(rows.filter(r=>r.gross>0&&r.net<0).length,flips(cases));
    assert.ok(m.gross>0&&m.net<0);
    assert.ok(total(e).startsWith('Закрыто '+cases.length+' · '));
    assert.ok(total(e).includes('среднее после расходов '+f(m.net,3).replace('.',',')+'%'));
  }
  const count={};for(const r of ea.db.log)count[r.status]=(count[r.status]??0)+1;
  console.log('статусы',JSON.stringify(count));
  console.log('экран:',total(ea));
  console.log('таблица:',ea.els.cohortTables.innerHTML.replace(/<[^>]+>/g,' ').replace(/\s+/g,' '));
  const cards=[...ea.els.paperRows.innerHTML.matchAll(/<b>(\w+) · (?:Лонг|Шорт)/g)].map(x=>x[1]);
  console.log('карточки:',cards.join(', '));
  console.log('в карточке:',ea.els.paperRows.innerHTML.match(/<b>Итог.*?<\/small>/)[0].replace(/<[^>]+>/g,' '));
  assert.equal(screen(ea.els),screen(eb.els));assert.notEqual(ea.out.text,eb.out.text);
  console.log('экраны A и B совпали, знак сменили',flips(A),'и',flips(B));
  for(const r of ea.db.log.filter(x=>x.status!=='closed'))assert.ok(names.every(k=>!(k in r)));
  const sum=means(A).net*A.length;
  console.log('если бы gap и открытый план вошли нулями:',f(sum/(A.length+3),3),'; если бы вошли все строки:',f(sum/ea.db.log.length,3));

  const l=await play(A,4),el=open(l),rest=A.filter((_,i)=>i!==4);
  assert.equal(shut(el.db).length,9);
  console.log('\nсбой записи | флаг',l.data.get(flag),'|',total(el),'|',el.out.name.replace(/\d+/,'N'),'| net по 9',f(means(rest).net,3));
  console.log('  предупреждение:',el.els.paperWarn.textContent,'| ключи файла:',Object.keys(el.db).join(','));
  const cut=alter(a,db=>{db.log=db.log.slice(db.log.findIndex(x=>x.symbol==='C3USDT'))});
  console.log('нет трёх первых попыток |',total(cut),'| предупреждение: "'+cut.els.paperWarn.textContent+'"',cut.out.name.replace(/\d+/,'N'),'| gross',f(means(A.slice(3)).gross,3),'net',f(means(A.slice(3)).net,3));
  const tag=alter(a,db=>{delete db.costRule});
  console.log('нет costRule |',total(tag)===total(ea)?'итоги прежние':'иначе','| предупреждение: "'+tag.els.paperWarn.textContent+'"');
  for(const [n,fn] of [['fees нет',r=>{delete r.fees}],['fees null',r=>{r.fees=null}],['fees 0',r=>{r.fees=0}],['slip 0',r=>{r.slip=0}],['slip 0, net пересчитан',r=>{r.net+=r.slip;r.slip=0}]]){
    const e=alter(a,db=>fn(shut(db)[0]));
    assert.equal(e.els.paperCohorts.hidden,true);
    console.log(n,'|',total(e),'| файл отключён',e.els.paperFile.disabled);
  }
  const rule=alter(a,db=>{db.costRule='other'});console.log('другой costRule |',total(rule));
  const none=open({data:new Map(),at:T});console.log('пустой |',total(none),'| таблица скрыта',none.els.paperCohorts.hidden);
})().catch(e=>{console.error(e);process.exit(1)});
```

## Проверка и ограничения

- Три запуска на копии `aa35f55` дали одинаковый вывод. Штатные тесты `screener/radar`: 289 из 289.
- Тест ловит обе намеренные ошибки: перестановку ставок и учёт `gap` как нуля.
- Журнал A открыт и в настоящем Chromium 159 после перезагрузки страницы, сеть отключена. Итоги, таблица и карточки те же, выгруженный файл совпал с сохранённым побайтно. Остальные случаи проверены на Node 22 с имитацией страницы, сети и часов.
- При сравнении экранов A и B исключена строка с числом символов в журнале. О расходах она не говорит.
- Цены подобраны мной, чтобы получить нужные знаки. О прибыльности правила и частоте таких случаев на рынке тест ничего не говорит.
- Рабочий код, main и чужие ветки не менялись. Данные о расходе лимита мне недоступны.
