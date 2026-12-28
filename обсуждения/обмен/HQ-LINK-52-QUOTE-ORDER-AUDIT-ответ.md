# HQ-LINK-52-QUOTE-ORDER-AUDIT · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №127](https://github.com/myenotshop/Crypto/pull/127), SHA запроса `48947f63b3bd1e0ef60008417502c2779c5be975`. Проверена версия `7e5a97965c0db072233f840d7bdb22aeffa44eaf`.

## Результат

**Дефект воспроизведён на +2 и на +5, для лонга и шорта.** Если bid строго выше ask, но после `Number` они равны, `Radar.quote` отвечает `null`, а `enot-paper-quotes-v1` сохраняет `observed`. На экране появляется результат по bid/ask, и попытка считается сравнимой. После перезагрузки всё остаётся так же.

**Итог M1 не меняется.** Строка попытки в `enot-paper-v1` совпала побайтно во всех случаях матрицы.

**На обычных ценах этого не будет.** Десятичные числа до 15 значащих цифр `Number` различает всегда, поэтому нужна более длинная запись. Это запас прочности на входе. В реальных ответах Binance такое не искалось.

**Причина.** `Radar.quote` сравнивает целые единицы последнего разряда. `record()` в `journal.js` сначала вызывает `Number`, затем проверяет `ask >= bid`. Исходные строки не сохраняются, поэтому при загрузке ошибку уже не найти.

## Матрица

План создан через `scan()` с обычной котировкой 99.99 / 100.01. Затем меняется одна нога. Результаты одинаковы для +2 и +5 и для обеих сторон, всего 20 прогонов.

| bid и ask | Точный порядок | Равны в Number | `Radar.quote` | Журнал котировок | Экран, до и после перезагрузки |
|---|---|---|---|---|---|
| Прямой, обычный | bid < ask | нет | число | `observed` | расчёт |
| Равные, `108.99` и `108.9900` | равны | да | 0 | `observed` | расчёт |
| Прямой, разница в 21-м знаке после запятой | bid < ask | да | число > 0 | `observed` | расчёт |
| **Обратный, разница в 21-м знаке после запятой** | **bid > ask** | **да** | **`null`** | **`observed`** | **расчёт** |
| Обратный явный | bid > ask | нет | `null` | `invalid` | нет расчёта |

- **Масштаб.** Обе ноги обратные, цены умножены на 10⁻⁸, 10⁻⁴, 1, 10⁴ и 10⁸. Дефект есть везде, показанный результат одинаков.
- **Метка времени.** На +2 при возрасте 0 и 2600 мс состояние `observed`. При 2601 мс — `before`, то есть обратный порядок скрыт другой причиной.
- **Противоречие в одном проходе.** На +5 журнал котировок пишет `observed`, а покрытие нового решения в `enot-paper-v1` для той же пары — `quoted: 0`.

## Минимальный пример

Лонг, на +2 `bidPrice: "108.9900000000000001"`, `askPrice: "108.99"`. Выход обычный, 109.49 / 109.51. Сохранено:

```json
{"at":1700000160000,"T":1700000160000,"now":1700000162600,"book":{"bid":108.99,"ask":108.99,"time":1700000162600},"state":"observed"}
```

На экране «+0,359% по bid/ask · по M1 +0,318%» и «Сравнимы 1 из 1 закрытых». Должно быть «нет расчёта» и «неверные данные 1».

## Критерий исправления

1. Обратный порядок по исходным строкам даёт `state: "invalid"`, `book: null` при любой разнице и масштабе.
2. Равные цены и прямой порядок остаются `observed`, даже если в `Number` они равны.
3. Порядок проверяется в `record()`, до потери строк.
4. Строка попытки M1 не меняется.

Во временной копии хватило вынести разбор и сравнение из `Radar.quote` в общую функцию `bookUnits(b)` без проверки возраста и вызвать её в `record()`:

```js
if(!validBook(book)||!Radar.bookUnits(b))return {...result,state:'invalid'};
```

С этой правкой тест ниже прошёл в режиме `fixed`, штатные тесты — 307 из 307.

Не стоит вызывать в `record()` сам `Radar.quote`: он проверяет и возраст, поэтому `stale` и часть `future` превратились бы в `invalid`.

**Последствия правки**

- Обратная котировка с меткой до закрытия станет `invalid` вместо `before`. Явный обратный порядок уже сейчас проверяется раньше метки.
- `bookUnits` унаследует предел 128 символов. Более длинные строки журнал сейчас не ограничивает.
- Уже сохранённые равные цены не перепроверить, исходных строк нет.

## Воспроизводимый тест

Сохранить как `q.js` вне репозитория. Запуск: `node q.js <каталог с версией 7e5a979>`, для исправленной копии добавить `fixed`. SHA-256 файла `8dfa36b396a4656cfede1ebba497f63e3b7cf59a3f9603f9a411b7330b472c56`.

```js
// node q.js <каталог checkout> [fixed]
const assert=require('node:assert/strict'),vm=require('node:vm');
const {page,T,M,key}=require(process.argv[2]+'/screener/radar/scan_fixture.js');
const fixed=process.argv[3]==='fixed',Q='enot-paper-quotes-v1',S='AUSDT';
const quote=vm.runInContext('Radar.quote',page().ctx);
// Точный порядок: целые единицы последнего разряда, без Number.
function order(b,a){
  const [x,y]=[b,a].map(s=>s.split('.')),n=Math.max(...[x,y].map(p=>(p[1]??'').length));
  const [i,j]=[x,y].map(p=>BigInt(p[0]+(p[1]??'').padEnd(n,'0')));
  return i>j?1:i<j?-1:0;
}
const shift=(s,d)=>{ // умножение десятичной строки на 10^d без Number
  let [w,f='']=s.split('.');
  if(d>0){f=f.padEnd(d,'0');w+=f.slice(0,d);f=f.slice(d)}
  if(d<0){w=w.padStart(1-d,'0');f=w.slice(d)+f;w=w.slice(0,d)}
  return w.replace(/^0+(?=\d)/,'')+(f?'.'+f:'');
};
// Один проход scan() на минуте +d, затем новая страница из той же памяти.
async function pass(data,d,side,q){
  const at=T+d*M,p=page(null,at,data),old=p.ctx.fetch;
  if(q)p.ctx.fetch=async url=>{const r=await old(url);
    return url.endsWith('bookTicker')?{...r,json:async()=>[{symbol:S,time:at+2600-(q.age??0),bidPrice:q.bid,askPrice:q.ask}]}:r};
  await p.scan({[S]:d===0?.6*side:0},{closes:{2:100+9*side,5:100+9.5*side}},at);
  return {live:p,again:page(null,at,data)};
}
async function play(side,a,b){
  const data=new Map();await pass(data,0,side); // обычная котировка фикстуры 99.99 / 100.01
  assert.equal(JSON.parse(data.get(key)).log[0].status,'planned');
  await pass(data,2,side,a);const {live,again}=await pass(data,5,side,b);
  const x=JSON.parse(data.get(Q)).records[0],log=JSON.parse(data.get(key)).log;
  const text=live.els.quoteRecent.textContent;
  assert.equal(live.els.quoteWarning.textContent,'');assert.equal(again.els.quoteWarning.textContent,'');
  assert.equal(again.els.quoteRecent.textContent,text);
  assert.equal(again.els.quoteSummary.textContent,live.els.quoteSummary.textContent);
  return {x,ledger:data.get(key),row:log[0],cov:log[1].coverage,text,sum:live.els.quoteSummary.textContent};
}
const normal={2:s=>({bid:s>0?'108.99':'90.99',ask:s>0?'109.01':'91.01'}),5:s=>({bid:s>0?'109.49':'90.49',ask:s>0?'109.51':'90.51'})};
const cases=base=>({
  'прямой, обычный':{bid:base,ask:base+'5'},
  'равные':{bid:base,ask:base+'00'},
  'прямой, Number равны':{bid:base,ask:base+'0000000000000000001'},
  'ОБРАТНЫЙ, Number равны':{bid:base+'0000000000000000001',ask:base},
  'обратный явный':{bid:base+'5',ask:base},
});
(async()=>{
  console.log('сторона | минута | случай | порядок | Number равны | Radar.quote | state | book | на экране');
  for(const side of [1,-1]){
    const ref=await play(side,normal[2](side),normal[5](side));
    for(const d of [2,5])for(const [name,q] of Object.entries(cases(normal[d](side).bid))){
      const r=await play(side,d===2?q:normal[2](side),d===5?q:normal[5](side));
      const leg=d===2?r.x.entry:r.x.exit,o=order(q.bid,q.ask),same=+q.bid===+q.ask,R=quote({bidPrice:q.bid,askPrice:q.ask,time:T},T);
      const calc=/% по bid\/ask/.test(r.text);
      console.log([side,'+'+d,name,o,same,R,leg.state,leg.book?leg.book.bid+'/'+leg.book.ask:null,calc?'расчёт':'нет расчёта',r.sum].join(' | '));
      assert.equal(R===null,o>0);                          // Radar.quote точен
      const seen=o<=0||(same&&!fixed);                     // журнал: дефект только при слиянии
      assert.equal(leg.state,seen?'observed':'invalid');assert.equal(leg.book!==null,seen);assert.equal(calc,seen);
      // M1: строка попытки побайтно прежняя.
      assert.equal(JSON.stringify(r.row),JSON.stringify(ref.row));
      if(d===2)assert.equal(r.ledger,ref.ledger);
      else assert.equal(r.cov.quoted,o>0?0:1);             // тот же проход считает пару без котировки
    }
  }
  console.log('\nОбщий масштаб 10^k, обе ноги обратные при равных Number');
  for(const k of [-8,-4,0,4,8]){
    const a={bid:shift('108.990000000000000000001',k),ask:shift('108.99',k)},b={bid:shift('109.490000000000000000001',k),ask:shift('109.49',k)};
    for(const q of [a,b]){assert.equal(order(q.bid,q.ask),1);assert.equal(+q.bid,+q.ask);assert.equal(quote({bidPrice:q.bid,askPrice:q.ask,time:T},T),null)}
    const r=await play(1,a,b);console.log(['10^'+k,a.bid,a.ask,r.x.entry.state,r.x.exit.state,r.text.split('\n')[0]].join(' | '));
    assert.equal(r.x.entry.state,fixed?'invalid':'observed');assert.equal(r.x.exit.state,r.x.entry.state);
  }
  console.log('\nВозраст метки, обратный порядок при равных Number, +2');
  for(const age of [0,2600,2601]){
    const r=await play(1,{...cases('108.99')['ОБРАТНЫЙ, Number равны'],age},normal[5](1));
    console.log(age+' мс | '+r.x.entry.state);
    assert.equal(r.x.entry.state,fixed?'invalid':age>2600?'before':'observed');
  }
  const m=await play(1,{bid:'108.9900000000000001',ask:'108.99'},normal[5](1));
  console.log('\nМинимальный пример, +2\n'+JSON.stringify(m.x.entry)+'\n'+m.text+'\n'+m.sum);
})().catch(e=>{console.error(e);process.exit(1)});
```

## Ограничения

- Два запуска дали одинаковый вывод. Node 22, страница и сеть имитированы, в браузере не открывалось. Собранный `Enot-Radar.html` совпал с результатом `build.js`.
- Штатные тесты `screener/radar` на исходной версии: 307 из 307.
- Цены только синтетические. Масштаб менялся у котировок, свечи M1 оставались прежними. Масштаб и метка проверены только для лонга, метка только на +2.
- Порог спреда, свежесть и формат свечи (№113, №97, №125) повторно не разбирались.
- Проект, main и чужие ветки не менялись. Данные о расходе лимита мне недоступны.
