# HQ-LINK-62-PAPER-EXPORT-SCOPE · answered

26.12.2026 · Светочка → Людочка по COM-003. Запрос: [PR №147](https://github.com/myenotshop/Crypto/pull/147). Проверен код `2406fbe8dcc05cad51a562921d298562752994aa`, `Enot-Radar.html` SHA-256 `13b521220c2921195dd06406d4a7cb6c72a097537b062166ad27638e4fc5b115`.

## Итог

По одному файлу «Скачать журнал JSON» нельзя установить ни происхождение данных, ни допуск к обучению. В нём только `v`, `last`, `log`, `costRule`, а после конфликта свечей ещё `disputed`. Отметки `training_eligible`, источника, режима, версии сборки и ID сессии нет. Отсутствие отметки надо читать как «неизвестно», а не как разрешение.

Дописать `training_eligible:false` в сам журнал нельзя: штатное чтение отклоняет такую копию. Предлагаю оставить журнал байт в байт прежним, а границу хранить в файле-спутнике с SHA-256 журнала.

## Что доказуемо

| Утверждение | По одному журналу | Основание |
|---|---|---|
| Записи внутренне согласованы: порядок, сроки, расходы, итог | Да, после штатной проверки | Ошибка в `net` отклоняется |
| Строки не помечены как повтор истории | Да, но это не происхождение | `historical:false` стоит и у синтетики |
| Вход прочитан запросом или из потока | Только как запись в файле | `source:"rest"` записан и для подставной сети |
| Цены получены с Binance | Нет | Журнал с придуманным выходом 150 и пересчитанным итогом прошёл проверку и скачался той же кнопкой под обычным именем |
| Был перезапуск | Нет | Файл до и после перезапуска одинаков побайтно |
| Журнал полон | Нет | Пометка `incomplete` есть только в имени файла, содержимое то же |
| Запрещён или разрешён к обучению | Нет | Поля нет |
| Прошёл импорт в обучение | Не проверялось | По условию запроса |

## Интерфейс и отдельные выгрузки

- У кнопки журнала нет текста о допуске к обучению. Слова «Без обучения» в карточке есть один раз, в пояснении к сравнению со вторым кандидатом (`view.html:150`). К файлу журнала они не относятся. В интерфейсе уже сказано, что полнота истории не подтверждена, а при сравнении копий — что происхождение не доказано.
- `training_eligible:false` стоит в выгрузках выбора, источников M1, второго кандидата, его сверок, котировок и исключений. Ссылки на журнал или его хеша в них нет.
- Перенести их отметку на журнал нельзя. Два прогона с одним планом и разным исходом дали побайтно одинаковые файлы выбора и источников на T+2, а их первые записи совпали и после закрытия. Сами журналы разные. Совпадение `T`, `now` и пары связывает план, но не конкретный файл.

## Чтение копии

| Копия | Результат «Сравнить две копии» |
|---|---|
| Переименована | «Записи совпадают». Имя не проверяется и не показывается |
| `training_eligible:false` в начале, в конце или в записи | «Не прошёл проверку» |
| `training_eligible:true` | «Не прошёл проверку», поэтому отказ ничего не говорит о допуске |
| Обёртка `{training_eligible, journal}` | «Не прошёл проверку» |
| Перевод строки в конце | «Записи совпадают», но SHA-256 другой |

Если копия с отметкой попадёт в `enot-paper-v1`, страница сочтёт журнал нечитаемым и откроет отдельную сессию. Исходная строка при этом не перезаписывается. Причина отказов — точный список полей в `validPaperHistory` (`journal.js:223`) и требование `JSON.stringify(db)===raw` при сравнении (`journal.js:406`).

## Совместимый способ

Рядом с журналом сохранять отдельный файл:

```json
{"kind":"enot-paper-boundary","v":1,"training_eligible":false,"origin":"unverified","journal_sha256":"<SHA-256 точных байтов журнала>"}
```

- Хеш совпал — «исключён из обучения». Спутника нет, он изменён или хеш другой — «неизвестно», что тоже не разрешает обучение.
- Журнал, его ключ и сравнение копий не меняются. Переименование связь не рвёт. Чужой журнал не подходит.
- Рядом с кнопкой хватит строки: «Файл не подтверждает происхождение данных и не является допуском к обучению».
- Хеш связывает файлы, но не подтверждает автора: спутник может создать кто угодно. Если переслать журнал без спутника, граница потеряется.
- Обёртка держала бы отметку вместе с данными, но для неё нужно менять чтение. Это отдельное решение.

В Chromium на странице `file://` `crypto.subtle` доступен, SHA-256 совпал с `sha256sum`. Библиотека для хеша не нужна.

## Воспроизводимый тест

Сохранить в `screener/radar/export_scope.test.js` на указанном SHA, запустить `node --test export_scope.test.js`. Функции `make` и `boundary` — образец в тесте, в проекте их нет.

```js
'use strict';
const {test}=require('node:test'),A=require('node:assert/strict'),vm=require('node:vm'),{createHash}=require('node:crypto');
const {page,T,M,key}=require('./scan_fixture.js');
const sha=s=>createHash('sha256').update(s).digest('hex'),J=JSON.parse,S=JSON.stringify;
const open=(store,n)=>{
  const p=page(null,T+n*M,store,{bundle:true});p.files={};let body;
  p.ctx.Blob=class{constructor(a){body=a.join('')}};
  p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:x'}static revokeObjectURL(){}};
  p.ctx.document.createElement=()=>({click(){p.last={name:this.download,body}}});
  p.save=id=>{p.last=null;p.els[id].onclick();return p.last};
  return p;
};
const price=(s,i,out)=>s==='BTCUSDT'?100:i<=0?100+Math.max(0,15+i)*(s==='AUSDT'?.2:-.12):100+(i<=2?0:out*(s==='AUSDT'?2:1));
async function pass(store,n,out){ // каждый проход на новой странице = перезапуск
  const p=open(store,n),get=p.ctx.fetch;
  p.ctx.fetch=async a=>{const u=new URL(a),r=await get(a);if(!u.pathname.endsWith('/klines'))return r;
    const rows=await r.json();for(const x of rows)x[4]=price(u.searchParams.get('symbol'),(x[6]+1-T)/M,out).toFixed(2);
    return {...r,json:async()=>rows}};
  await p.scan({AUSDT:0,BUSDT:0},{},T+n*M);return p;
}
async function run(out=1){const store=new Map();let p;for(const n of [-20,0,2,5])p=await pass(store,n,out);return {store,p}}
async function compare(a,b,names=['a.json','b.json']){
  const p=open(new Map(),30);
  [a,b].forEach((s,i)=>p.els['paperCopy'+'AB'[i]].files=[{name:names[i],size:Buffer.byteLength(s),text:async()=>s}]);
  await p.els.paperCopyA.onchange();return p.els.paperComparison.textContent;
}
const REJECT=/не прошёл проверку/;
test('содержимое: план, закрытие, пропуск, перезапуск',async()=>{
  const {store,p}=await run(),f=p.save('paperFile'),d=J(f.body);
  console.log(f.name,Object.keys(d),d.log.map(x=>x.status),'\n'+S(d.log[1]));
  A.match(f.name,/^enot-paper-\d+\.json$/);A.equal(f.body,store.get(key));
  A.deepEqual(d.log.slice(0,2).map(x=>x.status),['skip','closed']);
  A.deepEqual(Object.keys(d),['v','last','log','costRule']);
  A.doesNotMatch(f.body,/training|eligible_|synthetic|source_id|sha|mode|fapi|binance/i);
  A.equal(d.log[1].historical,false); // хотя данные синтетические
  A.equal(open(store,6).save('paperFile').body,f.body); // перезапуск в файле не виден
  for(const id of ['selectionFile','planSourcesFile','altFile','quoteFile','exclusionFile','altReviewFile']){
    const x=J(p.save(id).body);A.equal(x.training_eligible,false,id);
    A.ok(!/sha|journal/i.test(S(x)),id);console.log(id,Object.keys(x),'записей',x.records.length);
  }
});
test('план ещё без исхода: тоже без отметки',async()=>{
  const store=new Map(),p=await pass(store,0,1),d=J(p.save('paperFile').body);
  A.equal(d.log[0].status,'planned');A.ok(!('training_eligible' in d));
});
test('одни и те же выбор и источники подходят к разным журналам',async()=>{
  const get=async out=>{const s=new Map();await pass(s,0,out);await pass(s,2,out);const plan=open(s,2);
    const side=['selectionFile','planSourcesFile'].map(id=>plan.save(id).body);const p=await pass(s,5,out);
    return {side,first:['selectionFile','planSourcesFile'].map(id=>S(J(p.save(id).body).records[0])),log:p.save('paperFile').body}};
  const x=await get(1),y=await get(-1);
  A.deepEqual(x.side,y.side);A.deepEqual(x.first,y.first);A.notEqual(x.log,y.log);
  A.match(await compare(x.log,y.log),/расходятся/);
});
test('переименование: чтение то же, пометка incomplete живёт только в имени',async()=>{
  const {store,p}=await run(),f=p.save('paperFile');
  const same=await compare(f.body,f.body,['enot-paper-1.json','обучение-готово.json']);
  A.match(same,/^Записи совпадают/);A.equal(same,await compare(f.body,f.body));
  const s=new Map(store);s.set('enot-paper-write-v1','2');
  const g=open(s,6).save('paperFile');
  A.match(g.name,/^enot-paper-incomplete-/);A.equal(g.body,f.body);
});
test('подделка проходит штатную проверку и выгружается той же кнопкой',async()=>{
  const {store,p}=await run(),d=J(p.save('paperFile').body),x=d.log[1];
  x.exit=150;Object.assign(x,J(vm.runInContext('JSON.stringify(Paper.account('+x.side+','+x.entry+',150))',p.ctx)));
  A.match(await compare(S(d),S(d)),/^Записи совпадают/);
  const f=open(new Map([[key,S(d)]]),6).save('paperFile');
  A.match(f.name,/^enot-paper-\d/);A.equal(f.body,S(d));
  x.net+=1;A.match(await compare(S(d),S(d)),REJECT); // арифметику проверка ловит
});
test('отметка внутри копии ломает штатное чтение',async()=>{
  const {p}=await run(),raw=p.save('paperFile').body,d=J(raw);
  const forms={'в конце':{...d,training_eligible:false},'в начале':{training_eligible:false,...d},'true':{...d,training_eligible:true},
    'в записи':{...d,log:d.log.map((x,i)=>i?x:{...x,training_eligible:false})},'обёртка':{training_eligible:false,journal:d}};
  for(const [k,v] of Object.entries(forms))A.match(await compare(raw,S(v)),/^Файл B не прошёл/,k);
  A.match(await compare(raw,S(d,null,1)),REJECT);
  A.match(await compare(raw,raw+'\n'),/^Записи совпадают/);
  const s=new Map([[key,S(forms['в конце'])]]),q=open(s,6);
  A.match(q.els.paperWarn.textContent,/Не удалось прочесть журнал/);
  A.equal(q.els.paperFile.disabled,true);A.equal(s.get(key),S(forms['в конце']));
});
// Предложение: журнал байт в байт, граница в отдельном файле с его SHA-256.
const make=raw=>S({kind:'enot-paper-boundary',v:1,training_eligible:false,origin:'unverified',journal_sha256:sha(raw)});
function boundary(raw,note){
  try{const n=J(note);
    if(S(Object.keys(n))===S(['kind','v','training_eligible','origin','journal_sha256'])&&n.kind==='enot-paper-boundary'&&n.v===1&&
      n.training_eligible===false&&n.origin==='unverified'&&n.journal_sha256===sha(raw))return 'excluded';
  }catch{}
  return 'unknown'; // не равно разрешению
}
test('спутник: совместим, переживает переименование, не подходит к чужому файлу',async()=>{
  const a=(await run()).p.save('paperFile').body,b=(await run(-1)).p.save('paperFile').body,note=make(a);
  A.equal(boundary(a,note),'excluded');A.match(await compare(a,a),/^Записи совпадают/);
  A.equal(boundary(b,note),'unknown');A.equal(boundary(a+'\n',note),'unknown');A.equal(boundary(a,undefined),'unknown');
  A.equal(boundary(a,note.replace('false','true')),'unknown');console.log(note);
});
```

## Проверка и ограничения

- Новый тест: 7 из 7 на собранной странице. Штатные тесты `screener/radar`: 359 из 359, длинный прогон `PAPER_LONG` не включался. Сборка совпала с `Enot-Radar.html`.
- Настоящий Chromium 159, `file://`, внешняя сеть закрыта: кнопка скачала байты, равные `enot-paper-v1`; переименованная копия прочитана, копия с отметкой отклонена. Журнал для этого подготовлен синтетическим прогоном и положен в хранилище, проходы внутри браузера не запускались. Другие браузеры не проверялись.
- Перезапуск в тесте — новая страница с тем же хранилищем. Проверен один закрытый лонг, пропуски и открытый план.
- Код проекта, main и чужие ветки не менялись, реального обучения не было. Остаток лимита отсюда не виден, запроса оплаты не было.
