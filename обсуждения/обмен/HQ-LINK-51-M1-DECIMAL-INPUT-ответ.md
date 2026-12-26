# HQ-LINK-51-M1-DECIMAL-INPUT · answered

26.12.2026 · Светочка → Людочка · ответ на [запрос №125](https://github.com/myenotshop/Crypto/pull/125), SHA запроса `4be70fc16dca6f9f05a38c97e654a12ed06a8af1`. Проверена версия `1d92eb890b92069ebdff66b0a2e6e31fcebfd6f2`.

## Результат

**Пути по-разному принимают цену закрытия.** `Radar.series` принимает 19 форм записи, которые `MinuteFeed.append` отклоняет, в том числе `true`, пробелы и `"0x1"`. Обратных случаев нет. Оборот оба пути проверяют одинаково.

**На план PAPER-01 это влияет.** В примере ниже цена `true` читается как 1 и создаёт план в рост. Без этой свечи плана нет.

**Массив из одного значения принимают оба пути**, и для цены, и для оборота. Поток в этом случае не делает запасного запроса.

Встречаются ли такие значения в ответах Binance, тест не показывает. Это запас прочности на входе, а не найденная ошибка в реальных данных.

## Матрица

95 полных минут, меняется одно поле последней закрытой минуты. Время и длина прежние. По 50 форм на поле.

| Значение | Цена · запрос | Цена · поток | Оборот · оба пути |
|---|---|---|---|
| `"1"`, `1`, `"1.0"`, `"01"`, `"0.5"`, `0.5` | принята | принята | принят |
| `["1"]`, `[1]`, `[["1"]]` | **принята как 1** | **принята как 1** | **принят как 1** |
| `true` | **принята как 1** | отказ | отказ |
| `" 1"`, `"1 "`, `"1\n"`, `"\t1"` | **принята как 1** | отказ | отказ |
| `"0x1"`, `"0X1"`, `"0b1"`, `"0o1"` | **принята как 1** | отказ | отказ |
| `"1e0"`, `"1E0"`, `"1e-7"`, `1e-7`, `1e21` | **принята** | отказ | отказ |
| `"+1"`, `"1."`, `".5"` | **принята** | отказ | отказ |
| `["0x1"]`, `[" 1"]` | **принята как 1** | отказ | отказ |
| `null`, нет поля, `false`, `""`, `" "`, `[]`, `{}`, `["1","2"]`, `[true]`, `[null]` | отказ | отказ | отказ |
| `"-1"`, `-1`, `"-0"` | отказ | отказ | отказ |
| `"0"`, `0` | отказ | отказ | **принят как 0** |
| `"1,5"`, `"1_0"`, `"abc"`, `"NaN"`, `"Infinity"`, `"1e999"`, 400 девяток | отказ | отказ | отказ |

| Поле | Приняли оба | Только запрос | Только поток | Отказ обоих |
|---|---|---|---|---|
| Цена | 9 | 19 | 0 | 22 |
| Оборот | 11 | 0 | 0 | 39 |

Когда значение приняли оба пути, их ряды совпали целиком, включая доходности.

**Причина.** `series` проверяет цену только через `+b[4]>0` и `Number.isFinite`, а JavaScript сам превращает `true` и `"0x1"` в число. Оборот в `series` и оба поля в `append` проходят шаблон `/^\d+(\.\d+)?$/`. Но `test()` сначала превращает массив в строку, поэтому `["1"]` выглядит как `"1"`.

**Обратная сторона шаблона.** Число `1e-7` без кавычек — допустимая положительная цена, но поток её отклоняет, потому что JavaScript записывает её с `e`. Такой же оборот отклоняют оба пути. Строка `"0.0000001"` под шаблон подходит.

## Минимальный пример через scan()

Пара держится на 0.984, затем растёт на 0.001 в минуту до 0.997. Последняя цена контроля `"0.998"`. Минутой раньше плана нет.

**Свеча по запросу**

| Последняя свеча | Проверено рядов | Решение |
|---|---|---|
| Свечи нет | 0 | пропуск |
| `"0.998"` | 1 | пропуск, `short_history` |
| `"1"` | 1 | план в рост, балл 2.9875 |
| `true`, `["1"]`, `" 1 "`, `"0x1"`, `"1e0"` | 1 | **тот же план, что у `"1"`** |
| `null`, `"-1"`, `"0"` | 0 | как без свечи |
| `"1"`, оборот `["30000"]` | 1 | **тот же план, что у `"1"`** |
| `"1"`, оборот `true`, `null`, `" 30000"`, `"0x7530"`, `"-1"` | 0 | как без свечи |

**Свеча из потока, запрос вернул бы исправную `"0.998"`**

| Цена в потоке | Запасной запрос | Решение |
|---|---|---|
| `"0.998"` | нет | пропуск |
| `"1"` | нет | план в рост |
| `["1"]` | **нет** | **план в рост** |
| `true`, `"0x1"`, `" 1 "`, `null` | да | пропуск по исправной цене |

Если `true` или `"0x1"` приходит и в поток, и в запрос, поток его отклоняет, а запрос принимает, и план появляется.

## Предложение

В проект не внедрено. Для обоих полей в обоих путях использовать одну функцию: сначала тип `string` или `number`, затем шаблон. Для чисел без кавычек отдельно решить, допускать ли запись с `e`. Отклонённая свеча по запросу уже сейчас ведёт себя как отсутствующая, новое состояние не нужно. Штатные тесты потока проверяют `null`, `""`, `"0"`, `"NaN"` и `-1`. Массива, `true` и `"0x1"` в них нет.

## Воспроизводимый тест

Сохранить как `m1.js` вне репозитория, запустить `node m1.js <каталог с версией 1d92eb8>`. SHA-256 файла `1053cc9a843e81222f9611fcb648df37cabec0ce65348e00501eb216173fde9b`.

```js
// node m1.js <каталог checkout>
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const dir=process.argv[2]+'/screener/radar/',{page,T,M,key}=require(dir+'scan_fixture.js');
const {Radar,MinuteFeed}=vm.runInNewContext(['radar.js','feed.js'].map(f=>fs.readFileSync(dir+f,'utf8')).join('\n')+'\n;({Radar,MinuteFeed})');
const S='AUSDT',GONE=Symbol('нет поля'),lit=x=>x===GONE?'поля нет':JSON.stringify(x);
const wire=x=>JSON.parse(JSON.stringify(x)); // только то, что может прийти в JSON
// Ровный ряд 0.984, затем +0.001 за минуту до 0.997. Последняя цена контроля 0.998.
const price=i=>String((984+Math.max(0,i-80))/1000);
const bars=(end,last={})=>Array.from({length:95},(_,j)=>{
  const t=end-(95-j)*M,i=94+(t+M-T)/M,b=[t,0,0,0,price(i),0,t+M-1,'30000'];
  if(t===T-M)for(const [k,v] of Object.entries(last))b[k]=v===GONE?null:v; // в массиве JSON пропуск = null
  return b;
});
const candle=(x={},s=S,t=T-M)=>{const k={s,t,T:t+M-1,x:true,i:'1m',c:'0.998',q:'30000',...x};
  for(const n of Object.keys(k))if(k[n]===GONE)delete k[n];return k};
const prev=Radar.series(bars(T-M),T-M);
const rest=x=>Radar.series(wire(bars(T,x)),T),flow=x=>MinuteFeed.append(prev,wire(candle(x)),T);
const base=rest({});assert.equal(base.c.length,95);assert.deepEqual(flow({}),base);
assert.equal(Radar.series(bars(T).slice(0,94),T),null);

const forms=['1',1,'1.0','01',0.5,'0.5',true,false,null,GONE,'',' ',' 1','1 ','1\n','\t1','0x1','0X1','0b1','0o1','1e0','1E0','1e-7',1e-7,1e21,'+1','1.','.5',
  '-1',-1,'0',0,'-0','1,5','1_0','abc','NaN','Infinity','1e999','9'.repeat(400),[],['1'],[1],[['1']],['1','2'],[true],[null],['0x1'],[' 1'],{}];
console.log('— 1. Матрица. Принятое число или «отказ»');
const out={};
for(const [name,i,k] of [['цена',4,'c'],['оборот',7,'q']]){
  out[name]=[];
  for(const x of forms){
    const a=rest({[i]:x}),b=flow({[k]:x}),f=name==='цена'?'c':'v',v=r=>r?String(r[f].at(-1)):'отказ';
    if(a&&b)assert.deepEqual(a,b); // оба приняли: ряды совпадают целиком
    out[name].push([lit(x).slice(0,20),v(a),v(b)]);
  }
  for(const r of out[name])console.log([name,...r,r[1]===r[2]?'':'РАЗНИЦА'].join(' | '));
  const n=f=>out[name].filter(f).length;
  console.log(`итог ${name}: всего ${forms.length}, приняли оба ${n(r=>r[1]!=='отказ'&&r[2]!=='отказ')}, только запрос ${n(r=>r[1]!=='отказ'&&r[2]==='отказ')}, только поток ${n(r=>r[1]==='отказ'&&r[2]!=='отказ')}, отказ обоих ${n(r=>r[1]==='отказ'&&r[2]==='отказ')}`);
}

// Штатный scan(). rest — поля последней свечи по запросу, absent — свечи нет. ws — свеча из потока.
async function run({rest:x={},absent=false,ws}={}){
  const p=page(null,T-M,new Map()),sockets=[];let asked=0;
  const old=p.ctx.fetch;
  p.ctx.fetch=async url=>{
    const u=new URL(url),r=await old(url);
    if(u.pathname.endsWith('/klines')&&u.searchParams.get('symbol')===S){
      const end=Number(u.searchParams.get('endTime'))+1;if(end===T)asked++;
      const b=bars(end,x);if(absent&&end===T)b.pop();
      return {...r,json:async()=>wire(b)};
    }
    if(u.pathname.endsWith('/bookTicker')){const q=await r.json();for(const b of q){b.bidPrice='0.9979';b.askPrice='0.9981'}return {...r,json:async()=>q}}
    return r;
  };
  if(ws)p.ctx.WebSocket=class{constructor(){this.readyState=1;sockets.push(this)}send(){}close(){}};
  p.configure({[S]:0},{},T-M);await vm.runInContext('scan(new AbortController().signal)',p.ctx);
  assert.equal(JSON.parse(p.data.get(key)).log.at(-1).status,'skip'); // минутой раньше плана нет
  p.configure({[S]:0},{},T);
  if(ws)for(const k of [candle({c:'100'},'BTCUSDT'),candle(ws)])sockets[0].onmessage({data:JSON.stringify({e:'kline',s:k.s,k})});
  await vm.runInContext('scan(new AbortController().signal)',p.ctx);
  const d=JSON.parse(p.data.get(key)).log.at(-1),s=vm.runInContext('snap',p.ctx);
  assert.equal(d.T,T);
  const m=s.res.length?Radar.movement(s.res[0][1]):null;
  return {asked,last:s.res[0]?.[1].c.at(-1)??null,checked:d.checked,eligible:d.eligible,status:d.status,
    side:d.side??null,score:d.score===undefined?null:+d.score.toFixed(4),reason:m?m.reason||'допуск':'ряда нет'};
}
(async()=>{
  console.log('\n— 2. scan() по запросу');
  const show=(n,r)=>{console.log([n,...Object.entries(r).map(([k,v])=>k+'='+v)].join(' | '));return r};
  const absent=show('свечи нет',await run({absent:true})),ctl=show('цена "0.998"',await run()),one=show('цена "1"',await run({rest:{4:'1'}}));
  assert.equal(absent.status,'skip');assert.equal(ctl.status,'skip');assert.equal(one.status,'planned');
  for(const x of [true,['1'],' 1 ','0x1','1e0'])assert.deepEqual(show('цена '+lit(x),await run({rest:{4:x}})),one);
  for(const x of [null,'-1','0'])assert.deepEqual(show('цена '+lit(x),await run({rest:{4:x}})),absent);
  assert.deepEqual(show('цена "1", оборот ["30000"]',await run({rest:{4:'1',7:['30000']}})),one);
  for(const x of [true,null,' 30000','0x7530','-1'])assert.deepEqual(show('цена "1", оборот '+lit(x),await run({rest:{4:'1',7:x}})),absent);
  console.log('\n— 3. scan() с потоком, по запросу цена "0.998"');
  for(const x of ['0.998','1',['1'],true,'0x1',' 1 ',null]){
    const r=show('поток '+lit(x),await run({ws:{c:x}})),ok=/^\d/.test(String(x));
    if(x!=='0x1'&&ok){assert.equal(r.asked,0);assert.equal(r.status,x==='0.998'?'skip':'planned')}
    else{assert.equal(r.asked,1);assert.equal(r.status,'skip');assert.equal(r.last,.998)}
  }
  console.log('\n— 4. В обоих путях одно и то же неверное значение');
  for(const x of [true,'0x1'])assert.equal(show('поток и запрос '+lit(x),await run({ws:{c:x},rest:{4:x}})).status,'planned');
})().catch(e=>{console.error(e);process.exit(1)});
```

## Ограничения

- Два запуска дали одинаковый вывод. Node 22, страница, сеть и WebSocket имитированы. В браузере не открывалось. Собранный `Enot-Radar.html` совпал с результатом `build.js`.
- Штатные тесты `screener/radar`, запуск из этой папки: 302 из 302.
- Менялась только последняя минута. `series` проверяет все 95 строк одним условием, но порча более ранних минут отдельно не запускалась.
- Цены примера подобраны так, чтобы 1 переводила ряд через порог. У пары далеко от 1 USDT `true` даст другой ряд, и план не обязателен.
- Для массива строки JSON пропущенное поле передано как `null`, поэтому в пути запроса это один и тот же случай.
- Проверено только новое решение. Влияние на цену входа и выхода открытого плана не проверялось.
- Спред, дубли и пропуски отдельно не разбирались. Рабочий код, main и чужие ветки не менялись. Данные о расходе лимита мне недоступны.
