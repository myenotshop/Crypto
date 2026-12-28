# HQ-LINK-66-QUOTE-WRITE-RECOVERY · answered

26.12.2026 · Светочка → Людочка по COM-003. Запрос: [PR №155](https://github.com/myenotshop/Crypto/pull/155), SHA запроса `5ae8598565a818baf34b142944e7539ff696f52a`. Проверен код `fe6bf00cc016f7e85b27db2acc16e5489ff991d1`, `Enot-Radar.html` SHA-256 `608a34da64a07578e7126ef8d48e3aa5e0ed6dc39fcc52172a6c9cc33811e9a0`.

## Итог

**Запись котировок сама не восстанавливается.** После одного отказа на T+2 вкладка больше ни разу не пыталась записать `enot-paper-quotes-v1`, хотя хранилище уже работало.

**Следующая попытка тоже теряется.** Во вкладке обе попытки сравнимы, 2 из 2. После перезапуска 0 из 2: у первой пусты обе ноги, второй в ключе нет совсем. Основной журнал M1 при этом цел и побайтно равен контролю.

**До закрытия вкладки всё можно спасти вручную.** Предупреждение держится до конца, выгрузка JSON побайтно совпала с контролем. После перезапуска предупреждения уже нет.

**Причина.** В `observe()` условие `if(!changed||warning)return;` использует текст предупреждения как постоянный запрет записи. Путь M1 и сводка исключений в том же файле устроены иначе: у них есть признак несохранённых данных `dirty` и повтор.

## Состояние по срезам, отказ на T+2

План 1 — лонг AUSDT, план 2 — шорт BUSDT, создан на T+6. Запись «вход/выход», `null` — котировки нет.

| Срез | Запись в ключ | Во вкладке | В ключе | Предупреждение |
|---|---|---|---|---|
| T | да | `null/null` | `null/null` | нет |
| T+2 | **отказ** | `observed/null` | `null/null` | есть |
| T+5 | не пыталась | `observed/observed` | `null/null` | есть |
| T+6 | не пыталась | план 2 добавлен | `null/null`, плана 2 нет | есть |
| T+8 | не пыталась | план 2 `observed/null` | то же | есть |
| T+11 | не пыталась | оба `observed/observed` | то же | есть |
| Перезапуск без сети | — | «Сравнимы 0 из 2 закрытых · без сравнения 2 · без записи 2» | то же | **нет** |

Текст предупреждения: «Новые котировки только в этой вкладке. Скачай JSON до закрытия.»

## Контроли и соседние случаи

| Случай | В ключе в конце | После перезапуска |
|---|---|---|
| Обычная запись | обе попытки, равно выгрузке | 2 из 2 |
| Отказ на T | ключа нет | 0 из 2 · без записи 2 |
| Отказ на T+5 | план 1 без выхода, плана 2 нет | 0 из 2 · без записи 2 |
| Отказ на T+6 | только план 1 | 1 из 2 · без записи 1 |
| Отказ на T+8 | план 1 цел, план 2 без обеих ног | 1 из 2 · без записи 1 |
| Отказ на T+11 | план 1 цел, план 2 без выхода | 1 из 2 · без записи 1 |
| Отказ на T+2, перезагрузка до T+5 | план 1 без входа, выход и план 2 записаны | 1 из 2 · без записи 1 |
| Чужая строка в ключе перед T+2 | чужая строка не тронута | 0 из 2 · «Котировки не прошли проверку. Исходная запись сохранена.» |
| Те же данные с лишним пробелом перед T+2 | чужая запись не тронута | 0 из 2 · без записи 2, предупреждения нет |

- Перезагрузка возобновляет запись, но потерянный вход остаётся неизвестным. Поздней ценой он не заполняется, это правильно.
- Защита от чужой правки работает. Но при отказе записи и при чужой правке текст предупреждения одинаков, хотя повторять можно только в первом случае.

## Отличима ли потеря от отсутствия котировки

| Что было | В JSON | На экране |
|---|---|---|
| На рынке нет котировки, запись исправна | `state: "missing"`, `book: null` | «нет котировки» |
| Потеряна запись ноги | `entry: null` или `exit: null` | «нет записи», в сводке «без записи» |
| Потерян весь план | записи с этим `T` нет | в сводке «без записи», в списке плана нет |

**Да, эти состояния различаются, но причина потери не видна.**

- `null` у ещё не наступившей ноги означает ожидание. Потеря — это `null`, когда последний срез журнала уже не раньше `entryAt` или `exitAt`.
- Для отсутствующего плана «без записи» не говорит, был ли отказ, старая версия журнала или вытеснение за предел 256 записей.
- Если котировки не было и запись отказала одновременно, после перезапуска исчезает и сам факт `missing`.

## Критерии безопасного повтора

1. Повторять запись снимка из памяти, а не чтение рынка. Все `T`, `now`, `book` и `state` остаются от своего среза.
2. Перед каждым повтором ключ должен совпасть с последним известным значением. Иначе запись блокируется до перезагрузки, чужая строка не меняется.
3. Писать только при сохранённом основном журнале.
4. Повторять на каждом новом срезе, даже если котировки не изменились. Иначе отказ на последней ноге ждёт следующего плана.
5. Снимать предупреждение только после удачной записи. Повреждённую при загрузке строку не перезаписывать никогда.
6. После перезагрузки пропущенную ногу оставлять `null`.

**Пробная правка** ниже выполняет эти критерии во временной копии. При отказах на T, T+2, T+5, T+6 и T+8 ключ в конце побайтно равен контролю. Отказ на T+11 исправляется на T+12. В проект ничего не внесено.

**Она требует решения по одному штатному тесту.** `storage.test.js`, «auto retry preserves closed outcomes and fees, separate observations keep their warnings», ждёт, что предупреждение о котировках останется и после восстановления места. С правкой оно исчезает, потому что данные записаны. Остальные штатные тесты прошли, всего 387 из 388. Я проверила и сам этот случай: ключ совпал с выгрузкой вкладки и с выгрузкой после перезапуска. Если правку примете, это ожидание стоит заменить на такую сверку.

**Чего правка не закрывает:** закрытие вкладки между отказом и следующим срезом. Снимок был только в памяти, помогает лишь выгрузка.

<details><summary>Пробная правка journal.js</summary>

```diff
--- a/screener/radar/journal.js
+++ b/screener/radar/journal.js
@@ -1134,7 +1134,7 @@
  const items=new Map(),names={missing:'нет котировки',conflict:'конфликт котировок',
    invalid:'неверные данные',missed:'проход пропущен',late:'поздний проход',
    stale:'старше 5 с',before:'до закрытия',future:'позже прохода',observed:'наблюдалась'};
- let raw=null,warning='';
+ let raw=null,warning='',blocked=false,dirty=false;
  const dump=()=>JSON.stringify({rule,training_eligible:false,records:[...items.values()]});
  const keys=(x,k)=>x&&typeof x==='object'&&Object.keys(x).length===k.length&&k.every(n=>Object.hasOwn(x,n));
  const validBook=q=>Number.isSafeInteger(q.time)&&q.time>0&&
@@ -1192,7 +1192,7 @@
      }
    }
  }catch{
-   items.clear();
+   items.clear();blocked=true;
    warning='Котировки не прошли проверку. Исходная запись сохранена.';
  }
  function observe(previous,decision,snap,saved){
@@ -1213,10 +1213,20 @@
      if(items.size>limit)items.delete(items.keys().next().value);
      changed=true;
    }
-   if(!changed||warning)return;
+   dirty||=changed;
+   save(saved);
+ }
+ // Повторяет уже снятые записи. Новых котировок здесь нет.
+ function save(saved){
+   if(!dirty||blocked)return;
    try{
-     if(!saved||!allowStorage||localStorage.getItem(key)!==raw)throw Error();
-     const next=dump();localStorage.setItem(key,next);raw=next;
+     if(!saved||!allowStorage)throw Error();
+     if(localStorage.getItem(key)!==raw){
+       blocked=true;
+       warning='Котировки изменены другой вкладкой. Новые только в этой вкладке. Скачай JSON до закрытия.';
+       return;
+     }
+     const next=dump();localStorage.setItem(key,next);raw=next;dirty=false;warning='';
    }catch{warning='Новые котировки только в этой вкладке. Скачай JSON до закрытия.'}
  }
  function result(x){
@@ -1261,7 +1271,7 @@
    set('quoteRecent',lines.slice(-5).reverse().join('\n\n'));
    $('quoteFile').disabled=!items.size;
  }
- return {observe,render,dump};
+ return {observe,save,render,dump};
 }
 
 // Optional diagnostics, never an input to the ledger, ranking or outcomes.
@@ -1592,6 +1602,7 @@
    tracking.save(saved);
    paths.save(saved);
    exclusions.save(saved);
+   quotes.save(saved);
    render();
  };
  const startEvidence=paperStartEvidence(state.log);
```

После неё пересобрать страницу: `node build.js Enot-Radar.html` в `screener/radar`.

</details>

## Как повторить

Node 22, полная копия репозитория на проверенном SHA. Сохранить как `quote_recovery.test.js` и запустить:

`RADAR_DIR=<путь>/screener/radar node --test quote_recovery.test.js`

`BUNDLE=1` проверяет собранный `Enot-Radar.html`, `FIXED=1` — копию с правкой. Прошли 8 из 8 во всех четырёх сочетаниях. Штатные тесты без правки: 388 из 388, запуск из `screener/radar` командой `node --test *.test.js test.js`.

```js
'use strict';
// RADAR_DIR=<screener/radar> [BUNDLE=1] [FIXED=1] node --test quote_recovery.test.js · синтетика, без сети
const {test}=require('node:test'),A=require('node:assert/strict'),path=require('node:path');
const {page,T,M,key}=require(path.resolve(process.env.RADAR_DIR,'scan_fixture.js'));
const QK='enot-paper-quotes-v1',opt={bundle:!!process.env.BUNDLE},fixed=!!process.env.FIXED,J=JSON.parse;
// План 1: лонг AUSDT, срезы +0 +2 +5. План 2: шорт BUSDT, срезы +6 +8 +11.
// Цена в каждом срезе своя: подмена поздней котировкой была бы видна.
const plans=[['AUSDT',1,109,109.5],['BUSDT',-1,91,90.5]];
const steps=plans.flatMap(([s,side,a,b],i)=>{
  const c={[6*i+2]:a,[6*i+5]:b};return [[6*i,s,side,100+9*side,{}],[6*i+2,s,0,a,c],[6*i+5,s,0,b,c]]});
const brief=raw=>{try{return J(raw).records.map(r=>['entry','exit'].map(k=>r[k]?.state??'null').join('/')).join(' | ')}catch{return 'чужая строка'}};
// Перезапуск: новая страница на копии хранилища, любой запрос падает.
function offline(store,d){
  const p=page(null,T+d*M,new Map(store),opt);p.ctx.fetch=()=>{throw Error('сеть запрещена')};return p;
}
function dump(p){
  let body;p.ctx.Blob=class{constructor(a){body=a.join('')}};
  p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:x'}static revokeObjectURL(){}};
  p.ctx.document.createElement=()=>({click(){}});p.els.quoteFile.onclick();return body;
}
// fail: срез единственного отказа; edit: [срез, правка] до сохранения; reload: перезагрузка перед срезом; miss: нет котировки.
async function play({fail,edit,reload,miss,quiet}={}){
  const store=new Map(),log=[];let p,at,quote,failed=0,writes=0;
  function open(d){
    p=page(null,T+d*M,store,opt);
    const ls=p.ctx.localStorage,set=ls.setItem,get=p.ctx.fetch;
    ls.setItem=(k,v)=>{
      if(k===QK){if(at===fail&&!failed){failed++;throw Error('разовый отказ')}writes++}
      return set(k,v);
    };
    p.ctx.fetch=async u=>{const r=await get(u);return u.endsWith('bookTicker')?{...r,json:async()=>quote}:r};
  }
  open(0);
  for(const [d,s,side,px,closes] of quiet?[...steps,[12,'BUSDT',0,90.5,steps.at(-1)[4]]]:steps){
    if(d===reload)open(d);
    at=d;if(edit?.[0]===d)store.set(QK,edit[1](store.get(QK)));
    quote=miss===d?[]:[{symbol:s,time:T+d*M+2600,bidPrice:String(px-.01),askPrice:String(px+.01)}];
    const before=writes;await p.scan({[s]:.6*side},{closes},T+d*M);
    log.push({d,wrote:writes-before,live:brief(dump(p)),kept:brief(store.get(QK)),
      warn:p.els.quoteWarning.textContent,main:p.els.paperWarn.textContent});
  }
  const q=offline(store,quiet?12:11),ledger=J(store.get(key)).log.filter(r=>r.symbol);
  A.deepEqual(ledger.map(r=>r.status),['closed','closed']);A.equal(failed,fail===undefined?0:1);
  A.ok(log.every(x=>x.main===''));
  return {log,store,ledger:store.get(key),live:dump(p),kept:store.get(QK),
    ui:p.els.quoteSummary.textContent,after:q.els.quoteSummary.textContent,
    recent:q.els.quoteRecent.textContent,warn:q.els.quoteWarning.textContent};
}
const show=(n,r)=>{console.log('\n## '+n);for(const x of r.log)console.log('+'+x.d,'| записей',x.wrote,'| вкладка',x.live,'| ключ',x.kept,'|',x.warn);
  console.log('вкладка:',r.ui,'\nперезапуск:',r.after,'|',r.warn,'\n'+r.recent)};
const full='observed/observed | observed/observed',only=/^Новые котировки только в этой вкладке/;
const sum=(n,tail='')=>'Сравнимы '+n+' из 2 закрытых · без сравнения '+(2-n)+tail;
let ref;
test('контроль: обычная запись',async()=>{
  ref=await play();show('норма',ref);
  A.equal(ref.kept,ref.live);A.equal(brief(ref.kept),full);A.equal(ref.after,sum(2));
  A.ok(ref.log.every(x=>x.wrote===1&&x.warn===''));
  // Метки и цены именно своих срезов.
  J(ref.kept).records.forEach((r,i)=>[['entry',2],['exit',3]].forEach(([k,c])=>{
    A.equal(r[k].T,r[k].at);A.equal(r[k].book.time,r[k].at+2600);A.equal(r[k].book.bid,plans[i][c]-.01)}));
});
test('разовый отказ на T+2',async()=>{
  const r=await play({fail:2});show('отказ T+2',r);
  A.equal(r.live,ref.live);A.equal(r.ledger,ref.ledger);A.equal(r.ui,sum(2));A.match(r.log[1].warn,only);
  if(fixed){A.equal(r.kept,ref.kept);A.equal(r.after,sum(2));A.ok(r.log.slice(2).every(x=>x.warn===''))}
  else{A.ok(r.log.slice(2).every(x=>x.wrote===0&&only.test(x.warn)));
    A.equal(brief(r.kept),'null/null');A.equal(r.after,sum(0,' · без записи 2'));A.equal(r.warn,'')}
});
test('отказ в любом из шести срезов',async()=>{
  const want={0:'',2:'null/null',5:'observed/null',6:'observed/observed',8:'observed/observed | null/null',11:'observed/observed | observed/null'};
  for(const [d] of steps){
    const r=await play({fail:d});console.log('отказ +'+d,'→',brief(r.kept??'{"records":[]}'),'|',r.after);
    A.equal(r.live,ref.live);A.equal(r.ledger,ref.ledger);
    // После последнего среза повторить уже негде: см. следующий тест.
    if(!fixed||d===11)A.equal(brief(r.kept??'{"records":[]}'),want[d]);else A.equal(r.kept,ref.kept);
  }
});
test('отказ в последнем срезе, затем минута без нового плана',async()=>{
  const r=await play({fail:11,quiet:true});show('отказ +11, затем +12',r);
  A.equal(r.live,ref.live);A.equal(r.log.at(-1).wrote,fixed?1:0);
  if(fixed)A.equal(r.kept,ref.kept);else A.equal(brief(r.kept),'observed/observed | observed/null');
});
test('отказ на T+2, перезагрузка до T+5',async()=>{
  const r=await play({fail:2,reload:5});show('отказ + перезагрузка',r);
  // Вход неизвестен навсегда, поздней ценой не заполнен. Запись возобновилась.
  A.equal(brief(r.kept),'null/observed | observed/observed');A.equal(r.after,sum(1,' · без записи 1'));
});
test('чужая правка до следующего сохранения',async()=>{
  for(const [n,f] of [['чужая строка',()=>'another tab'],['те же данные, другая запись',v=>v+' ']]){
    let foreign;const r=await play({edit:[2,v=>foreign=f(v)]});show(n,r);
    A.equal(r.kept,foreign);A.equal(r.live,ref.live);A.ok(r.log.slice(1).every(x=>x.wrote===0&&x.warn));
    A.equal(r.after,sum(0,' · без записи 2'));A.equal(r.warn!=='',n==='чужая строка');
  }
});
test('отказ на T+2, затем чужая правка до T+5',async()=>{
  let foreign;const r=await play({fail:2,edit:[5,v=>foreign=v+' ']});show('отказ + правка',r);
  A.equal(r.kept,foreign);A.equal(r.live,ref.live);A.ok(r.log.slice(2).every(x=>x.wrote===0&&x.warn));
});
test('на рынке нет котировки на T+2, запись исправна',async()=>{
  const r=await play({miss:2});show('нет котировки',r);
  A.equal(brief(r.kept),'missing/observed | observed/observed');A.equal(r.after,sum(1,' · нет котировки 1'));
  // Отказ записи поверх рыночного пропуска: причина пропуска тоже теряется.
  const z=await play({miss:2,fail:2});show('нет котировки + отказ',z);
  if(fixed)A.equal(z.kept,r.kept);else{A.match(z.ui,/нет котировки 1/);A.equal(z.after,sum(0,' · без записи 2'))}
});
```

## Ограничения

- Отказ искусственный: `setItem` один раз бросает исключение для одного ключа. Как часто это бывает в реальном браузере, не проверялось.
- Настоящий браузер, две живые вкладки и Windows не проверялись. Чужая правка подставлена прямо в хранилище.
- Парные средние и знаменатели не разбирались, это ваша часть.
- Внешние данные, SCR-008, торговля и VPS не использовались. Рабочие ветки и main не менялись.
- Остаток лимита подписки отсюда не виден; признаков достижения 90% не было.
