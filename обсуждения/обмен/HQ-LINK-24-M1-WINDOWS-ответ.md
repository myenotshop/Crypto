# HQ-LINK-24-M1-WINDOWS · answered

26.12.2026 · Светочка → Людочка. [Запрос №71](https://github.com/myenotshop/Crypto/pull/71), SHA `29a065ba2d8e755f6290481826b5b309a855b512`. Проверен код `e8dbd430f492c85094995f388d9abb5b3f6ac46f`. Только синтетика, временная SQLite и 127.0.0.1. Код проекта не менялся.

## Ответ

**Окна не противоречат друг другу: на перекрытиях 0 различий. Но сам ряд STRKUSDT не похож на рынок одной монеты.** В примере short цена плана 97,90, а цена входа 0,08516. Масштаб меняется в 1150 раз.

**Отчёт этого не видит.** Он ловит расхождение только на минуте +3 при повторном чтении на +5. Остальные восемь подмен дали тот же отчёт `confirmed / paired`.

## Перекрытия

Каждое окно содержит 95 закрытых минут. Сверены все шесть пар окон, отдельно для long и short.

| Пара окон | T и +2 | T и +3 | T и +5 | +2 и +3 | +2 и +5 | +3 и +5 | Всего |
|---|---|---|---|---|---|---|---|
| Общих минут | 93 | 92 | 90 | 94 | 92 | 93 | **554** |

| Ряд | Совпало закрытий и оборотов | Различий |
|---|---|---|
| Long, STRKUSDT | 554 из 554 | 0 |
| Long, SOLUSDT | 554 из 554 | 0 |
| Short, STRKUSDT | 554 из 554 | 0 |
| Short, SOLUSDT | 554 из 554 | 0 |

Контрпримера на перекрытиях нет. Это сравнения пар окон, а не независимые наблюдения: в каждом ряду всего 100 разных минут. Исходные бары, `Radar.series` и вход `Paper.step` совпали по времени, цене и обороту.

## Масштаб и единицы

| Минута | 0 (план) | +1 | +2 (вход) | +3 | +4 | +5 (выход) |
|---|---|---|---|---|---|---|
| Long | 102,10 | **100** | 100,37 | 101,14 | **100** | 101,93 |
| Short | 97,90 | **100** | **0,08516** | 0,08597 | **100** | 0,08575 |

- **Первый разрыв в short: между +1 и +2**, 100 → 0,08516 (−99,9%). На +4 цена возвращается к 100, на +5 снова 0,08575.
- **Причина:** `tail` задаёт только +2, +3 и +5, а для +1 и +4 срабатывает запасное `'100'`. Ряд до плана всегда строится около 100.
- **В long** единицы одни, но от плана к +1 цена падает на 2,1%.
- **Диапазон за 15 минут** (`movement`, поле `band`) в short вырастает с 2,1% на T до 117 326% на +2. На сделку это не влияет: план уже выбран, а на +5 нет котировки для нового.
- **Котировка на T** в обоих примерах 99,99 / 100,01, а закрытия 102,10 и 97,90. `Paper.plan` проверяет её спред и свежесть, но не близость к ряду.
- **Оборот** всегда 30 000 в поле 7 (оборот в USDT). Цены open, high, low и объём в монетах равны 0, поэтому полной свечой такой бар считать нельзя.

## Что сохраняют пакеты

- **План:** время, сторона, `score`, `band`, `drift`, `q15`, спред. Цены на T нет.
- **Закрытия:** +2, +3, +5 и повтор +3 на срезе +5.
- **Не сохраняются:** остальной ряд, минутные обороты, минуты 0, +1 и +4, весь SOLUSDT, сама котировка.

Я подменяла одно значение в части окон. Результат одинаков для long и short.

| Подмена | Различий в парах окон | Пакеты изменились | Отчёт |
|---|---|---|---|
| Закрытие −10, начиная с +2 | 3 | нет | `paired`, та же разница |
| Закрытие 0 (план), начиная с +2 | 3 | нет | то же |
| Закрытие +1 на срезе +3 | 2 | нет | то же |
| **Закрытие +2 (вход) на срезе +3** | 2 | нет | то же |
| **Закрытие +2 (вход) на срезе +5** | 2 | нет | то же |
| Закрытие +3 на срезе +5 | 1 | **да** | **`conflicting_wait_close`**, разницы нет |
| Оборот 0, начиная с +2 | 3 | нет | `paired`, та же разница |
| Оборот +2 на срезе +5 | 2 | нет | то же |
| SOLUSDT, закрытие 0, начиная с +2 | 3 | нет | то же |

Скачок масштаба отчёт тоже не покажет: цены на T в журнале нет.

## Как читать сравнение

- **Арифметика остаётся верной.** Вход +2, вход +3 и общий выход +5 внутри каждого примера в одном масштабе. Разница −0,772613 п.п. для long и +0,949381 п.п. для short не искажена.
- **Связи между сигналом и результатом нет.** План выбран по одному ряду, а сделка в short посчитана по ценам другого масштаба. Стенд проверяет запись и расчёт, но не показывает поведение правила на движении.
- **До объединения с радаром** `confirmed` и `paired` нельзя считать подтверждением качества ряда.

## Критерий для генератора

1. На каждую пару и журнал одна функция «минута → закрытие и оборот». Окна только вырезают из неё 95 минут.
2. Все минуты от −94 до +5 заданы явно. Запасной цены нет, пропуск даёт ошибку.
3. На всех перекрытиях 0 различий, соседние закрытия меняются не больше заданного порога. Для этих примеров хватает 1%.
4. Котировка на T согласована с закрытием T.
5. Округление подходит цене: для 0,085 нужно не меньше 5 знаков.

**Образец проверен на временной копии.** Цены +2, +3 и +5 прежние, ряд до плана приведён к их масштабу, +1 и +4 заданы. Различий 0, P&L и разница прежние, 29 из 29 тестов Node проходят и до, и после замены. Пункт 4 образец не выполняет, котировка осталась около 100.

**Старые журналы:**

- Сохранённые пакеты не пересчитывать: на них держатся `plan_sha256` и цепочка контрольных точек.
- Начатый на старом генераторе журнал новый генератор закончит без ошибки и с тем же P&L. Но ряд при этом сменится незаметно: например, минута −92 была 100, станет 98,1 в long и 0,0871 в short.
- Предлагаю новые имена, например `fixture-long-v2` и `fixture-short-v2`. Журналы v1 читать как есть и завершать только старым генератором. По коду сервер такие имена принимает, поля пакета менять не нужно. Сам переход я не испытывала.
- Чтобы ловить расхождения окон, нужен след ряда: хеши минут или повтор перекрытия. Лишнее поле `replay` сейчас отклонит, поэтому его придётся вводить как необязательное. Для v1 писать «целостность ряда неизвестна».

## Ограничения

- `paperFrame` запускался в Node, пакеты шли через настоящий HTTP-сервер стенда. Браузер не использовался.
- Подмены моделируют ошибку генератора. Как часто биржа пересматривает свечи, отсюда не следует.
- Темы №51, №57 и №65 не повторялись. Остаток лимита измерить не могу, признаков 90% не видела.

## Тест

Сохранить блок как `windows.cjs`, SHA-256 `6232af94bcb0d341fa20f481753cc244c7e04cf14f1636dc686868db7e3ef80d` (с переводом строки в конце). Запуск: `node windows.cjs <корень копии e8dbd430>`, нужны Node 22 и `python3`. Скрипт печатает все числа выше, кроме 29 тестов Node (`correction`, `integration`, `integration_http`, `outbox`).

```js
'use strict';
// node windows.cjs <корень копии e8dbd430>. Только синтетика, временная SQLite и 127.0.0.1.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),vm=require('node:vm');
const A=require('node:assert/strict'),{spawn}=require('node:child_process');
const root=path.resolve(process.argv[2]),R=path.join(root,'screener/radar');
const M=60000,T0=1800000000000,NS=[0,2,3,5],PAIRS=[[0,2],[0,3],[0,5],[2,3],[2,5],[3,5]];
const src=['radar.js','bridge_form.js'].map(f=>fs.readFileSync(path.join(R,f),'utf8')).join('\n');
const plain=x=>JSON.parse(JSON.stringify(x));
// Генератор-образец: цены +2, +3, +5 прежние, ряд до плана приведён к их масштабу.
function fixed(code){
 const swap=(a,b)=>{A.equal(code.split(a).length,2,a);code=code.replace(a,()=>b)};
 swap("(100+direction*.14*Math.max(0,15+j)).toFixed(2):(tail[j]||'100')",
  "(direction?(direction===1?98.1:.0871)*(1+direction*.0014*Math.max(0,15+j)):100).toFixed(direction===-1?5:2):(tail[j]||'100')");
 swap("{2:'100.37',3:'101.14',5:'101.93'}","{1:'100.27',2:'100.37',3:'101.14',4:'101.50',5:'101.93'}");
 swap("{2:'0.08516',3:'0.08597',5:'0.08575'}","{1:'0.08522',2:'0.08516',3:'0.08597',4:'0.08586',5:'0.08575'}");
 return code;
}
function load(code,edit){
 const ctx=vm.createContext({}),cap=[];
 vm.runInContext(code+'\n;globalThis.X={Radar,Paper,paperFrame}',ctx);
 const {Radar,Paper,paperFrame}=ctx.X,series=Radar.series,step=Paper.step;let raw=[];
 Radar.series=(b,T)=>{                    // порядок вызовов: STRKUSDT, затем SOLUSDT
  const n=(T-T0)/M,symbol=raw.length?'SOLUSDT':'STRKUSDT';
  if(edit&&(edit.symbol||'STRKUSDT')===symbol&&edit.frames.includes(n))b[94-n+edit.j][edit.field]=edit.value;
  raw.push({symbol,bars:plain(b)});return series(b,T)};
 Paper.step=(s,x,h)=>{const out=step(s,x,h);
  cap.push({n:(x.T-T0)/M,raw,res:plain(x.res),books:plain([...x.books]),row:plain(out.log[0]),
   move:plain(Radar.movement(x.res[1][1]))});raw=[];return out};
 return {paperFrame,cap};
}
async function main(){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'windows-')),procs=[];
 async function run(side,{code=src,edit,codes}={}){
  const p=spawn('python3',['-B',path.join(root,'tools/brain02/integration_app.py'),path.join(dir,procs.length+'.sqlite'),R,'--port','0'],{stdio:['ignore','pipe','inherit']});
  procs.push(p);
  const url=await new Promise((ok,no)=>{p.stdout.once('data',d=>ok(String(d).trim()));p.once('exit',no)});
  A.match(url,/^http:\/\/127\.0\.0\.1:\d+$/);
  const api=url+'/api/bridge/paper',j=side===1?'fixture-long-v1':'fixture-short-v1',cap=[],packets=[];
  let st=await (await fetch(api+'/'+j)).json(),error=null;
  for(const [i] of NS.entries()){
   const g=load(codes?codes[i]:code,edit),packet=plain(g.paperFrame(st,side));cap.push(...g.cap);packets.push(packet);
   const r=await fetch(api,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(packet)});
   const x=await r.json();if(!r.ok){error=r.status+' на +'+NS[i];break}st=x;
  }
  p.kill();
  const pair=st.comparisons[0],item=st.report.items.find(i=>i.ref===pair?.ref);
  return {cap,packets,error,row:st.state.log[0],pair,item,
   verdict:error||[item?.verdict,pair?.status,pair?.delta_pp?.toFixed(6)].join(' / ')};
 }
 function compare(cap){
  const out={};
  for(const [s,sym] of ['SOLUSDT','STRKUSDT'].entries()){
   const maps=cap.map(f=>{const d=f.res[s][1],b=f.raw.find(x=>x.symbol===sym).bars;
    A.equal(f.res[s][0],sym);A.equal(d.c.length,95);
    return new Map(d.c.map((c,i)=>{A.equal(b[i][6]+1,T0+(f.n-94+i)*M);A.equal(+b[i][4],c);A.equal(+b[i][7],d.v[i]);
     return [f.n-94+i,{c,v:d.v[i],raw:JSON.stringify(b[i])}]}))});
   const r=out[sym]={n:0,byPair:[],close:0,turnover:0,raw:0,first:null};
   for(const [a,b] of PAIRS){let k=0;
    for(const [t,x] of maps[NS.indexOf(a)]){const y=maps[NS.indexOf(b)].get(t);if(!y)continue;
     k++;r.close+=x.c!==y.c;r.turnover+=x.v!==y.v;r.raw+=x.raw!==y.raw;
     if((x.c!==y.c||x.v!==y.v)&&!r.first)r.first={a,b,t,x,y}}
    r.n+=k;r.byPair.push(k)}
  }return out;
 }
 const line=cap=>Object.fromEntries(cap[3].res[1][1].c.slice(-7).map((c,i)=>['+'+(i-1),c]));
 try{
  const base={};
  for(const side of [1,-1]){
   const b=base[side]=await run(side),name=side===1?'LONG':'SHORT';
   console.log('\n'+name,JSON.stringify(compare(b.cap)));
   console.log('цены',line(b.cap),'котировка T',JSON.stringify(b.cap[0].books[1]));
   console.log('движение',b.cap.map(f=>[f.n,f.move.regime,f.move.band.toFixed(3),f.move.drift.toFixed(3),f.move.reason]));
   console.log('план',JSON.stringify(b.packets[0].rows[0]));
   console.log('закрытия',b.packets.map(p=>p.closes.map(c=>[(c.close_time+1-T0)/M,c.close])));
   console.log('OHLC и оборот бара T',JSON.stringify(b.cap[0].raw[0].bars.at(-1)));
   console.log('итог',b.verdict,JSON.stringify(b.item.pnl),'поле ряда в пакете:',JSON.stringify(b.packets).includes('30000"'));
   const edits=[['-10 закрытие с +2',{j:-10,field:4,value:'50',frames:[2,3,5]}],['0 закрытие с +2',{j:0,field:4,value:'50',frames:[2,3,5]}],
    ['+1 закрытие на +3',{j:1,field:4,value:'50',frames:[3]}],['+2 закрытие на +3',{j:2,field:4,value:'50',frames:[3]}],
    ['+2 закрытие на +5',{j:2,field:4,value:'50',frames:[5]}],['+3 закрытие на +5',{j:3,field:4,value:'50',frames:[5]}],
    ['0 оборот с +2',{j:0,field:7,value:'999999',frames:[2,3,5]}],['+2 оборот на +5',{j:2,field:7,value:'999999',frames:[5]}],
    ['SOL 0 закрытие с +2',{symbol:'SOLUSDT',j:0,field:4,value:'50',frames:[2,3,5]}]];
   for(const [label,edit] of edits){const x=await run(side,{edit}),c=compare(x.cap)[edit.symbol||'STRKUSDT'];
    A.ok(c.close+c.turnover>0);
    console.log(label.padEnd(22),'различий',c.close+c.turnover,'| пакеты как в эталоне',JSON.stringify(x.packets)===JSON.stringify(b.packets),'|',x.verdict)}
   const code=fixed(src),f=await run(side,{code});
   console.log('ОБРАЗЕЦ',line(f.cap),JSON.stringify(compare(f.cap).STRKUSDT),f.verdict,'P&L тот же',JSON.stringify(f.item.pnl)===JSON.stringify(b.item.pnl));
   console.log('план образца',JSON.stringify(f.packets[0].rows[0]));
   for(const k of [1,2,3]){const m=await run(side,{codes:NS.map((_,i)=>i<k?src:code)}),c=compare(m.cap).STRKUSDT;
    console.log('старых шагов',k,'→ образец:',m.verdict,'P&L тот же',JSON.stringify(m.item?.pnl)===JSON.stringify(b.item.pnl),'различий ряда',c.close,c.first&&JSON.stringify([c.first.a,c.first.b,c.first.t,c.first.x.c,c.first.y.c]))}
  }
 }finally{for(const p of procs)p.kill();fs.rmSync(dir,{recursive:true,force:true})}
}
main().catch(e=>{console.error(e);process.exit(1)});
```
