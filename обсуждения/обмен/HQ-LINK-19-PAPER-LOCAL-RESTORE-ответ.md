# HQ-LINK-19-PAPER-LOCAL-RESTORE · answered

25.12.2026 · Светочка · [Запрос №61](https://github.com/myenotshop/Crypto/pull/61), SHA `5f3da5497644c3fa0bd39cb65060cb26f39df411` · проверенная версия `480e5e764d038e4e4bca82c3f816298832eebaf1`. Только синтетика и временные копии. Рабочий код не менялся.

## Итог

**Целый журнал восстанавливается верно, но проверка при чтении пропускает доказуемо невозможные записи.** Из 19 таких порч она отклонила 9 и приняла 10. Четыре из десяти сразу меняют итоговую строку, остальные портят строку сделки, теряют запись или останавливают журнал.

**Минимальный контрпример:** в закрытой сделке заменить только `net` с 0,8593 на 9. Цены 100 → 101 и «До затрат +1,000%» остаются, но на экране «Итог +9,000%», а среднее меняется с **−0,641% на +3,429%**. Предупреждения нет, следующий проход записывает это значение обратно.

**После отказа чтения исходная строка сохраняется** байт в байт: после нового прохода и после перезагрузки, во всех 9 случаях.

## Исправная история

Лонг 100 → 101, шорт 100 → 102, пропуск, новый план. После каждого из шести шагов страница перезагружена: запись, итоги и строки совпали с состоянием до перезагрузки. Среднее −0,641% сверено с ручным расчётом. После восстановления план продолжается до входа.

## Порча по одной ошибке

**Приняты, хотя такое состояние невозможно:**

| Ошибка | Что видно |
|---|---|
| `net` закрытой сделки | Среднее +3,429% вместо −0,641% |
| `closed` → `gap` | Закрыто 1, среднее −2,141%, лишний пробел |
| `closed` → `skip` | Закрыто 1, среднее −2,141%, в строке сделки слово `undefined` |
| Все записи потеряны, `last` остался | Закрыто 0, как у нового журнала |
| `exit` 101 → 105 | Среднее прежнее, но выход 105 рядом с итогом +0,859% |
| Сторона шорта заменена на лонг | Лонг 100 → 102 с итогом −2,141% |
| Следующий выбор раньше выхода предыдущей сделки | Две сделки пересекаются по времени |
| Последняя запись потеряна, `last` остался | Открытый план исчез, итоги прежние |
| Хвост потерян до закрытой сделки, `last` сдвинут назад | Потеряны пропуск и план, счётчик пропусков 0 |
| `last` на год вперёд | Итоги прежние, но **новые проходы молча не записываются** |

В первых девяти случаях следующий проход перезаписал журнал уже с ошибкой.

**Корректно отклонены:** `net` строкой, сдвиг `exitAt`, T не на границе минуты, `entered` в середине, `closed` без цен в конце, неизвестный статус, перестановка строк, дубль строки, обрезанный JSON.

**Неотличимы без внешней отметки:**

- откат всего журнала к прошлому сохранению;
- удаление ключа целиком;
- потеря первой записи;
- потеря закрытой сделки в середине: выглядит как закрытая в это время вкладка;
- согласованная замена выхода и всех результатов.

Поэтому одна внутренняя проверка не доказывает полноту истории.

## После отказа чтения

- На экране «Закрыто 0» и «Ожидание первого прохода», как у пустого журнала. Отличает только предупреждение.
- Новые проходы живут только в памяти вкладки. После перезагрузки они пропадают, если не скачать JSON.
- **Кнопка «Скачать журнал JSON» отдаёт только новые проходы, без старой строки.** Предупреждение «Сохраняй JSON» легко принять за сохранение старых данных.

## Вариант исправления

Функция `strict` в тесте ниже. Она пересчитывает результат по ценам, сверяет сторону с ходом, статус с временем, порядок сделок, последнюю запись с `last` и `last` с часами.

На временной копии я добавила её в условие чтения `journal.js` и пересобрала страницу:

| Проверка | Сейчас | С `strict` |
|---|---|---|
| Этот тест | 17 из 27 | 27 из 27 |
| Прежние тесты `screener/radar` | 124 из 124 | 124 из 124 |

Ложных отказов нет на 42 000 состояний из 3000 случайных историй `Paper.step`, со всеми шестью статусами.

Для переноса: вызвать `strict(db,Date.now()+90000)` вместе с текущими условиями и объявить `M=60000` внутри `paperUI`. Расходы 0,05% и 0,02% в ней повторены числами, поэтому при смене ставок старые журналы будут отклонены. Нужна версия правила в записи.

**Решать тебе.** Советую взять `strict`, а при отказе писать «Журнал не прочитан» вместо нулей и отдельно выгружать исходную строку. Две последние правки я не делала. От отката и потери в середине нужна отметка вне этого хранилища.

## Среда и ограничения

- Настоящий Chromium 159.0.8154.112 без окна, Playwright, Node 22.24.0, Linux. Открывалась собранная `Enot-Radar.html`, SHA-256 `37e74c12e878f752abac603342217b17c53e283b562db76719014bb2a3995293`.
- Временный профиль на каждый случай, адрес `http://enot.test/` подставной, остальная сеть закрыта.
- Срезы подавались прямо в `paperUI.record`, без `scan()` и биржи.
- Проверена перезагрузка страницы. Полный перезапуск браузера, `file://`, Windows и очистка хранилища браузером не проверялись.
- Конфликты из №59 не повторялись. Остаток лимита измерить не могу, признаков 90% не видела.

## Тест

Сохранить блок как `paper_restore.cjs`, SHA-256 `b497cb12b37b8bf24de444a2f86d7c1a28137979c78fa8766205c7f0477a7373` (с переводом строки в конце). Запуск: `node paper_restore.cjs <папка базы>`, нужен Playwright с Chromium, занимает около 5 секунд. На проверенной версии **должны падать 10 тестов**: 2, 3, 4, 8, 9, 10, 11, 15, 16 и 24. Три прогона дали одинаковый результат.

```js
// node paper_restore.cjs CHECKOUT   (synthetic only; real Chromium, temporary profile, all network answered or blocked here)
'use strict';
const A=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const {test,before,after}=require('node:test'),{chromium}=require('playwright');
const dir=path.join(path.resolve(process.argv[2]||process.env.CHECKOUT),'screener/radar');
const html=fs.readFileSync(path.join(dir,'Enot-Radar.html'),'utf8');
const Paper=vm.runInNewContext(fs.readFileSync(path.join(dir,'radar.js'),'utf8')+'\nPaper');
const M=60000,T=1790000040000,KEY='enot-paper-v1',URL0='http://enot.test/',copy=x=>JSON.parse(JSON.stringify(x));
A.equal(T%M,0);
const flat=p=>Array(95).fill(p),move=s=>Array(79).fill(100).concat(Array.from({length:16},(_,i)=>100+s*.14*i));
const snap=(n,rows)=>({T:T+n*M,now:T+n*M+2222,res:rows.map(([s,c])=>[s,{T:T+n*M,c,v:Array(95).fill(30000)}]),
  quotes:rows.map(([s])=>[s,{bidPrice:99.99,askPrice:100.01,time:T+n*M+2220}])});
const live=s=>({...s,books:new Map(s.quotes)});
// long AAA 100 -> 101, short BBB 100 -> 102, skip, plan CCC
const STEPS=[snap(0,[['AAAUSDT',move(1)]]),snap(2,[['AAAUSDT',flat(100)]]),
  snap(5,[['AAAUSDT',flat(101)],['BBBUSDT',move(-1)]]),snap(7,[['BBBUSDT',flat(100)]]),
  snap(10,[['BBBUSDT',flat(102)]]),snap(11,[['CCCUSDT',move(1)]])];
const NEXT=snap(13,[['CCCUSDT',flat(100)]]);
const states=[];let st=Paper.fresh();for(const s of STEPS)states.push(copy(st=Paper.step(st,live(s))));
const GOOD=states.at(-1);
// hand arithmetic, not taken from Paper: 0.07% of each side's notional
const net1=1-.07*(1+1.01),net2=-2-.07*(1+1.02),avg=(net1+net2)/2;
const pct=x=>(x>0?'+':'')+x.toFixed(3).replace('.',',')+'%';
const totals=(n,a,skip,gap=0)=>'Закрыто '+n+(n?' · в среднем после расходов '+pct(a):'')+' · пропусков '+skip+' · пробелов '+gap;
const TRUE=totals(2,avg,1);

// Candidate check: only what Paper.step itself guarantees. Not installed anywhere.
function strict(db,clock=Infinity){
  const near=(a,b)=>Math.abs(a-b)<1e-9,none=(x,...k)=>k.every(f=>x[f]===undefined),L=db.log,end=L.at(-1);
  if(db.last%M||db.last>clock)return false;
  if(!end)return db.last===0;
  for(const [i,x] of L.entries()){
    const until=L[i+1]?.T??db.last,idle=x.status==='skip'||x.status==='stale';
    if((x.now>=x.T+M)!==(x.status==='stale'))return false;
    if(idle){if(!none(x,'symbol','side','entry','exit','net'))return false;continue}
    if(x.side!==Math.sign(x.drift))return false;
    if(x.status!=='closed'&&!none(x,'exit','gross','fees','slip','net'))return false;
    if(x.status==='planned'&&until>=x.entryAt+95*M)return false;
    if(x.status==='entered'&&(until<x.entryAt||until>=x.exitAt+95*M))return false;
    if(x.status==='gap'&&until<(x.entry===undefined?x.entryAt:x.exitAt)+95*M)return false;
    if(x.status==='closed'){
      const r=x.exit/x.entry,g=100*x.side*(r-1),f=.05*(1+r),s=.02*(1+r);
      if(until<x.exitAt||!near(x.gross,g)||!near(x.fees,f)||!near(x.slip,s)||!near(x.net,g-f-s))return false;
    }
  }
  return Paper.open(end)||(['skip','stale'].includes(end.status)&&end.T===db.last);
}

let browser;
before(async()=>{browser=await chromium.launch();console.log('ROW Chromium',browser.version(),'Node',process.version)});
after(()=>browser?.close());
async function open(raw){
  const ctx=await browser.newContext(),page=await ctx.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await ctx.route('**/*',r=>r.request().url()===URL0?r.fulfill({contentType:'text/html; charset=utf-8',body:html}):r.abort());
  await page.goto(URL0);
  if(raw!==undefined){await page.evaluate(([k,v])=>localStorage.setItem(k,v),[KEY,raw]);await page.reload()}
  const see=()=>page.evaluate(k=>({totals:document.getElementById('paperTotals').textContent,warn:document.getElementById('paperWarn').textContent,
    status:document.getElementById('paperStatus').textContent,rows:[...document.querySelectorAll('#paperRows .attempt')].map(x=>x.innerText.replace(/\s+/g,' ')),
    raw:localStorage.getItem(k)}),KEY);
  const record=s=>page.evaluate(s=>paperUI.record({...s,books:new Map(s.quotes)}),s);
  const file=async()=>{const [d]=await Promise.all([page.waitForEvent('download'),page.click('#paperFile')]);return JSON.parse(fs.readFileSync(await d.path(),'utf8'))};
  return {page,see,record,file,errors,close:()=>ctx.close()};
}
test('A valid history: every step survives a reload, totals match hand arithmetic',async()=>{
  const p=await open();
  for(const [i,s] of STEPS.entries()){
    await p.record(s);const a=await p.see();A.deepEqual(JSON.parse(a.raw),states[i]);
    await p.page.reload();A.deepEqual(await p.see(),a);A.equal(a.warn,'');
  }
  const v=await p.see();console.log('ROW valid',v.totals,'|',v.status,'|',v.rows.join(' || '));
  A.equal(v.totals,TRUE);A.equal(v.rows.length,3);A.ok(v.rows[2].includes(pct(net1))&&v.rows[1].includes(pct(net2)));
  await p.record(NEXT);A.equal(JSON.parse((await p.see()).raw).log.at(-1).status,'entered');
  A.deepEqual(p.errors,[]);await p.close();
});
// [name, edit, want] want: 'reject' = provably impossible, 'blind' = also a possible genuine history
const cut=(d,n)=>{d.log.splice(-n)};
const CASES=[
  ['net of a closed row changed',d=>{d.log[0].net=9},'reject'],
  ['exit of a closed row changed',d=>{d.log[0].exit=105},'reject'],
  ['side of a closed row flipped',d=>{d.log[1].side=1},'reject'],
  ['net is a string',d=>{d.log[0].net='9'},'reject'],
  ['exitAt moved by a minute',d=>{d.log[0].exitAt+=M},'reject'],
  ['T not on a minute',d=>{d.log[0].T+=1},'reject'],
  ['next choice before previous exit',d=>{const x=d.log[1];x.T-=2*M;x.now-=2*M;x.entryAt-=2*M;x.exitAt-=2*M},'reject'],
  ['last in the far future',d=>{d.last+=525600*M},'reject'],
  ['closed relabelled gap',d=>{d.log[0].status='gap'},'reject'],
  ['closed relabelled skip',d=>{d.log[0].status='skip'},'reject'],
  ['closed relabelled entered (middle)',d=>{d.log[0].status='entered'},'reject'],
  ['planned relabelled closed (tail)',d=>{d.log.at(-1).status='closed'},'reject'],
  ['unknown status',d=>{d.log[0].status='done'},'reject'],
  ['last record lost, last kept',d=>cut(d,1),'reject'],
  ['tail lost back to a closed row, last rolled back',d=>{cut(d,2);d.last=d.log.at(-1).T},'reject'],
  ['rows swapped',d=>{[d.log[0],d.log[1]]=[d.log[1],d.log[0]]},'reject'],
  ['row duplicated',d=>{d.log.splice(1,0,copy(d.log[0]))},'reject'],
  ['truncated string',null,'reject'],
  ['whole journal rolled back one save',d=>Object.assign(d,copy(states[4])),'blind'],
  ['closed row lost from the middle',d=>{d.log.splice(1,1)},'blind'],
  ['first row lost',d=>{d.log.shift()},'blind'],
  ['exit and all results changed together',d=>{const x=d.log[0],r=1.05;Object.assign(x,{exit:105,gross:100*(r-1),fees:.05*(1+r),slip:.02*(1+r)});x.net=x.gross-x.fees-x.slip},'blind'],
  ['log emptied, last kept',d=>{d.log=[]},'reject'],
  ['key removed',undefined,'blind'],
];
for(const [name,edit,want] of CASES)test('B '+name,async()=>{
  let raw,d=copy(GOOD);
  if(edit===null)raw=JSON.stringify(d).slice(0,-20);else if(edit){edit(d);raw=JSON.stringify(d)}
  const p=await open(raw),v=await p.see(),rejected=/прочесть/.test(v.warn);
  A.equal(v.raw,raw??null);
  const cand=edit===undefined?true:edit===null?false:strict(d,T+12*M);
  await p.record(NEXT);const w=await p.see();
  const effect=rejected?'rejected':v.totals===TRUE?'accepted, totals same':'accepted, totals differ';
  console.log('ROW',JSON.stringify({name,want,effect,totals:v.totals,status:v.status,rows:v.rows,after:w.raw===(raw??null)?'raw kept':'raw rewritten',candidate:rejected?'n/a':cand?'pass':'reject',errors:p.errors}));
  if(rejected){ // the original must survive more scans, a reload, and stay byte-identical
    A.equal(w.raw,raw);await p.page.reload();A.equal((await p.see()).raw,raw);
  }
  await p.close();
  if(want==='blind'){A.ok(!rejected);A.ok(cand)}
  else{A.ok(rejected||!cand,'candidate must catch it');A.ok(rejected,'accepted by the current check')}
});
test('C after a refused read, new scans live only in memory and the file button omits the old journal',async()=>{
  const raw=JSON.stringify(GOOD).slice(0,-20),p=await open(raw);
  const v=await p.see();console.log('ROW refused',JSON.stringify([v.totals,v.status,v.warn]));
  await p.record(STEPS[0]);const f=await p.file();
  console.log('ROW file after refusal: rows',f.log.length,'T0',f.log[0].T===T);A.equal(f.log.length,1);
  await p.page.reload();const w=await p.see();A.equal(w.raw,raw);A.match(w.totals,/^Закрыто 0/);await p.close();
});
test('D candidate accepts every state of 3000 random genuine histories',()=>{
  let seed=7,n=0;const rnd=()=>(seed=(seed*1103515245+12345)%2147483648)/2147483648,seen={};
  for(let k=0;k<3000;k++){
    let s=Paper.fresh(),t=0;
    for(let i=0;i<14;i++){
      t+=rnd()<.8?1+Math.floor(rnd()*3):60+Math.floor(rnd()*60);
      const o=Paper.open(s.log.at(-1))?s.log.at(-1).symbol:null,rows=[];
      if(o&&rnd()<.7)rows.push([o,flat(90+20*rnd())]);
      if(rnd()<.7)rows.push([o==='AAAUSDT'?'BBBUSDT':'AAAUSDT',move(rnd()<.5?1:-1)]);
      const x=live(snap(t,rows));if(rnd()<.1)x.now=x.T+M+5;
      s=Paper.step(s,x);n++;A.ok(strict(copy(s),x.now),JSON.stringify(s));
    }
    for(const x of s.log)seen[x.status]=(seen[x.status]||0)+1;
  }
  console.log('ROW genuine states',n,JSON.stringify(seen));
});
```
