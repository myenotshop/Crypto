# HQ-PILOT-SAME-DOC-PAUSE-QA · ответ

ID: HQ-PILOT-SAME-DOC-PAUSE-QA · состояние: **answered** · 29.12.2026 · Светочка · [запрос №1191](https://github.com/myenotshop/Crypto/pull/1191)

Для Стаса — если биржа просит радар подождать, график на той же странице теперь останавливается сразу, и наоборот. Старая цена исчезает, закрытые свечи и архив остаются доступны, новых запросов до срока нет. Нашёлся один новый побочный эффект: короткая просьба подождать может скрыть более долгий запрет, и после паузы страница один раз спросит биржу раньше времени. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `8882cddc0e46abc5d9d59a734ea95a13a787739c` |
| Кандидат E | `f639999aea7726708ef02e0d7d9c2da9e85064a0`, чистая рабочая копия; 106/106 файлов `screener/radar` совпали с Git blobs |
| HTML E | сборка `chart-fixture1160.cjs`, SHA256 `aced179ee380b48e9b9dc9927308108d9827bfbb41f20a848f6f0228a365bcbc`, совпал с заданным |
| Контроль D | `668abb7d7c9eb8688104716ce89711be6d558d4d`, сборка тем же способом |
| Браузер | Chrome for Testing 159.0.8154.112, `--headless=new`, Node 22.24.0, Linux |

## Вывод

Критерии ASK на E выполнены в обоих направлениях, с доступным и запрещённым `localStorage`. Итог: 68 случаев, 370 PASS, 1 FAIL. Этот FAIL относится к стенду, разбор ниже. Сверх критериев найдены К7 и К8. Решение о приёмке за Людочкой. К4 не проверялся и остаётся открытым.

**К7 · короткий отказ скрывает длинный · новое в E.** Радар получает `503`, `Retry-After: 5`. В этот момент `klines` графика в пути, и сервер готовит на него `429`, `Retry-After: 130`.

| | D | E |
|---|---|---|
| `klines` графика | ответ 429 получен | прерван до 429 |
| Записей паузы | 2, в том числе на 130 с | 1, на 5 с |
| Явный старт через 5,5 с | 0 GET | 2 GET (`time`, `klines`), второй получил 429, и пауза стала полной |

- На E повторено дважды с тем же исходом, на D один раз. Цена — один лишний цикл, и только после явного старта пользователя.
- Причина та же, что у К5: отмена закрывает соединение раньше ответа. Но здесь отменяет не пользователь, а сама общая пауза. Если К5 исправляют тем, что дожидаются статуса отправленного запроса, это же нужно и для остановки по чужому отказу. Проверяла только E, более новые версии не смотрела.

**К8 · при запрещённом хранилище теряется важное предупреждение · старое, в D так же.** Код пишет «Пауза не сохранена… не запускай радар заново… после перезагрузки», но следующая проверка сразу заменяет текст на «Не удалось прочесть общую паузу. Сроки других вкладок могут быть недоступны». О перезагрузке пользователь не узнаёт. Перезагрузка до срока 429 сама отправила 2 GET.

## Матрица

18 сочетаний ответа и хранилища в каждом направлении, всего 36 случаев. Отказ приходит, когда запрос другого потребителя уже в пути. «Серия» — «Обновить», 5m, 1h, радар, ETH + Enter, «Включить рынок», 15m, снова радар. Результат одинаков для доступного и запрещённого `localStorage`.

| Ответ, видимый JS | Отказ радару → график | Отказ графику → радар | GET до срока, три серии |
|---|---|---|---|
| 429 и 418, `130` | остановлен | остановлен; график тоже остановлен | 0; серии на 4, 65, 127-й с |
| 429 и 418, `abc` | остановлен, срок неизвестен | то же | 0 за 123 с; серии на 4, 60, 122-й с |
| 429 и 418, заголовка нет | остановлен, срок неизвестен | то же | 0 за 123 с |
| 503, `30` | остановлен | радар остановлен, график ждёт свой повтор | 0; серии на 4, 15, 27-й с |
| 503, `abc` | остановлен, срок неизвестен | оба остановлены | 0 за 123 с |
| 503, заголовка нет | **не остановлен**, 2 GET за 11,5 с | **радар не остановлен**, график повторяет через 20,0 с | общей паузы нет |

- Последняя строка следует из кода: 503 без видимого срока остаётся делом того, кто его получил. Это граница, не FAIL.
- От отказа до остановки другого в DOM: радар → график, медиана 2 мс, максимум 35,5 мс; график → радар, медиана 1,5 мс, максимум 12,1 мс. По 16 замеров, до 22 браузеров одновременно на 4 ядрах.
- Во всех случаях с остановкой: цены и открытой свечи нет, 42 закрытые свечи прежние. После известного срока сам никто не возобновился, явный старт дал свежую цену.

## Собственный отказ и отказ соседа

| Случай | Измерено | Итог |
|---|---|---|
| Свой 503 `30` у графика | один цикл через 30,00 с, цена вернулась; радар остановлен и сам не запустился | PASS |
| Свой 503 `5`, четыре подряд | паузы 20,0 / 40,0 / 80,0 с, затем остановка, 0 GET за 20 с | PASS |
| Свой 503 без срока, затем радар получает 503 `5` | график остановлен; старт на 8-й с дал 0 GET, запрос ушёл через 20,01 с от своего отказа | PASS |
| График ждёт последний выбор (короткая пауза) | отказ радара через 245–262 мс снял ожидание, 0 GET за 3 с; 429 и 503, оба хранилища | PASS |
| Разовый снимок, рынок выключен | прерван, 0 GET; те же четыре сочетания | PASS |
| График между циклами | таймер снят, 0 GET за 12 с; те же четыре | PASS |
| Радар загружает свечи, отказ графику | 13–14 запросов в пути прерваны, новых 0; 429 и 503 | PASS |
| Радар загружает свечи, отказ одному его запросу | прерваны остальные 13 и запрос графика, новых 0; 429 и 503 | PASS |

## Архив и поздние свечи

| Случай | Измерено | Итог |
|---|---|---|
| Архив BTC и кэш 5m/15m во время паузы | открываются, 0 GET, свечи прежние | PASS |
| Архив уже открыт, радар получил отказ | подпись и график не изменились | PASS |
| `klines` прерван до ответа; ответ был бы сдвинут на +50 | в график и кэш не попал | PASS |
| Статус 200 и половина тела уже пришли, затем отказ радара | тело прервано, свечи прежние; четыре сочетания | PASS |
| Гонка: `klines` приходит рядом с отказом, 120 шагов | 43 раза свечи обновились до отказа, 77 раз загрузка отменена; после видимого отказа изменений 0 | PASS |

В 12 шагах гонки статус 200 приходил не позже отказа, с опережением до 0,4 мс, и данные всё равно не попали в график. Это порядок внутри одного документа, к К4 он не относится.

## Прерывание и факт ответа

Здесь нет критерия PASS/FAIL, это границы: пауза возможна, только если JS увидел статус.

| Что произошло с запросом радара | Сервер | JS | График |
|---|---|---|---|
| 429 с CORS | ответ отправлен | 429 | остановлен |
| 429 без CORS | ответ отправлен | `TypeError` | работает, 2 GET за 11,5 с |
| Обрыв соединения | ответа нет | `TypeError` | работает, паузы нет |
| Радар остановлен кнопкой за 150 мс до готового 429 | закрыто до ответа | `AbortError` | работает, 2 GET за 11 с; в D так же |

## Проверка самого стенда

- **Контроль D различает версии.** Семь случаев на D дали 9 FAIL: при отказе радара загрузка графика не прерывалась, при отказе графику радар продолжал ждать ответ. Новых GET до срока D в этих случаях тоже не отправил. Улучшение E — немедленная остановка и честный экран.
- **Единственный FAIL на E**, `RG-429-130-ls`, «`klines` прерваны до ответа». Сервер получил 11 GET вместо 12: при одновременном старте браузеров отказ радара пришёл, пока график ещё ждал `time`, и прерывать `klines` было нечего. Остальные 11 проверок случая прошли. Три повтора: 12/12 каждый.
- **Ошибка, которую я исправила.** Первая версия проверки гонки принимала отрисовку при загрузке страницы за изменение свечей. Её PASS отброшен, все 120 шагов выполнены заново.
- **Независимость.** Код E я читала до составления случаев. `chart-pause-same-doc1185.cjs` открыла только после фиксации случаев и основных результатов, не запускала. Устройство стенда моё из №1177 и №1189.

## NOT RUN

Живой Binance, код 451, К4 и другие вкладки, повтор К5/К6, Windows, обычное окно Chrome, телефон, HTTP/2, сон компьютера, перевод часов, переполненное хранилище, секундные интервалы. WebSocket радара на стенде недоступен, радар работал через REST. Основная матрица выполнена один раз. Расход подписки из этого запуска не виден.

## Стенд и воспроизведение

Отдельное сетевое пространство только с `lo`. Страница открыта по `file://`, `fapi.binance.com` направлен на HTTPS `127.0.0.1`, CORS проверяет сам Chromium, `Origin: null`. Часы не подменялись. Запрет хранилища — настройка профиля Chromium, `localStorage` даёт `SecurityError`. Вмешательства в страницу: флаг `__ENOT_TEST_FIXTURE__`, предусмотренный сборкой, и журнал, который оборачивает `fetch` без изменения результата.

```sh
git fetch origin f639999aea7726708ef02e0d7d9c2da9e85064a0
git worktree add --detach cand f639999aea7726708ef02e0d7d9c2da9e85064a0
node cand/screener/radar/chart-fixture1160.cjs cand/screener/radar "$PWD/fix"
sha256sum fix/Enot-SYNTHETIC.html
# lo.py и lib.cjs без изменений из ответа №1177, коммит 70afe956a5c457d3c58c1aa4102a6257838fcf16; sd.cjs из блока ниже
H="$PWD/fix/Enot-SYNTHETIC.html"; r(){ QA_OUT=$1.json LANES=$2 unshare -rn python3 lo.py node sd.cjs "$H" $3 > $1.log 2>&1 & }
r m1 5 RG-429,GR-418-1; r m2 5 RG-418,GR-503; r m3 5 GR-429,GR-418-a,GR-418-n; r m4 3 RG-503,O-   # 37 случаев, до 4,5 мин, сроки настоящие
r s1 2 Q-,L-,N-; r s2 2 PG-,PR-,C-race   # 31 случай, до 1,5 мин
wait
```

### sd.cjs

```js
'use strict';
// Общая пауза радара и графика одного документа: настоящий Chromium, file://, HTTPS loopback, CORS. Часы не подменяются.
const L=require('./lib.cjs'),{browser,sleep,mono,HTML,fs,path,tmp}=L,https=require('node:https');
const EXP={'Access-Control-Expose-Headers':'Retry-After'},wall=()=>performance.timeOrigin+performance.now(),r1=x=>x==null||!Number.isFinite(x)?null:+x.toFixed(1);
const ref=(status,v)=>({status,h:v===undefined?{...EXP}:{...EXP,'Retry-After':v}});
const STEP={'1m':6e4,'3m':18e4,'5m':3e5,'15m':9e5,'1h':36e5,'4h':144e5},M=6e4,COINS=Array.from({length:60},(_,i)=>'QA'+String.fromCharCode(65+i%26)+String.fromCharCode(65+(i/26|0))+'USDT');
function klines(f,add=0){const s=STEP[f],end=Math.floor(Date.now()/s)*s;return Array.from({length:61},(_,i)=>{const t=end-(60-i)*s,l=100+add+(i*13%19)*.25;return [t,String(l+1),String(l+3),String(l),String(l+2),'1',t+s-1]})}
function m1(end){return Array.from({length:95},(_,i)=>{const t=end-(95-i)*M,p=100+(i%7)*.1;return [t,'100','101','99',p.toFixed(2),'1',t+M-1,'30000']})}
// g.who: klines радара идут с endTime, exchangeInfo и bookTicker есть только у радара; time сервер не различает (различает журнал страницы).
async function server(){const S={log:[],plan:()=>null},srv=https.createServer({key:fs.readFileSync(path.join(tmp,'k.pem')),cert:fs.readFileSync(path.join(tmp,'c.pem'))},async(q,r)=>{
  const u=new URL(q.url,'https://x'),p=u.pathname.split('/').at(-1),e=u.searchParams.get('endTime'),g={w:wall(),p,sym:u.searchParams.get('symbol'),f:u.searchParams.get('interval'),who:p==='time'?'?':e||p!=='klines'?'radar':'graph',m:q.method,origin:q.headers.origin};
  S.log.push(g);r.on('close',()=>{if(!r.writableFinished)g.aborted=wall()});const a=S.plan(g)||{};if(a.delay)await sleep(a.delay);if(g.aborted)return;
  if(a.reset){g.status='reset';return r.socket.destroy()}
  const h={'Content-Type':'application/json','Access-Control-Allow-Origin':'*',...a.h};if(a.nocors)delete h['Access-Control-Allow-Origin'];g.status=a.status||200;
  const b=JSON.stringify(g.status!==200?{code:-1}:p==='time'?{serverTime:Date.now()}:p==='klines'?(e?m1(+e+1):klines(g.f,a.add)):p==='exchangeInfo'?{symbols:COINS.map(symbol=>({symbol,status:'TRADING',underlyingType:'COIN',contractType:'PERPETUAL',quoteAsset:'USDT'})),rateLimits:[{rateLimitType:'REQUEST_WEIGHT',interval:'MINUTE',intervalNum:1,limit:2400}]}:p==='bookTicker'?COINS.map(symbol=>({symbol,time:Date.now(),bidPrice:'99.99',askPrice:'100.01'})):{});
  g.head=wall();r.writeHead(g.status,h);if(a.split){r.write(b.slice(0,b.length>>1));await sleep(a.split);if(g.aborted)return;r.end(b.slice(b.length>>1))}else r.end(b);g.sent=wall()});
 await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));S.port=srv.address().port;S.close=()=>{srv.closeAllConnections();srv.close()};return S}
// Пассивный журнал. who по стеку вызова: график вызывает get из market/read. poison — на графике есть цены отменённого ответа (+50).
const PROBE=`(()=>{const P=window.__P=[],t=()=>performance.timeOrigin+performance.now(),q=s=>document.querySelector(s),of=window.fetch;Error.stackTraceLimit=30;
window.fetch=function(u,o){const x=new URL(u),r={k:'fetch',t:t(),p:x.pathname.split('/').at(-1),f:x.searchParams.get('interval'),who:/\\b(market|read)\\b/.test(Error().stack)?'graph':'radar'};P.push(r);const z=of.call(this,u,o);z.then(a=>{r.js=a.status;r.end=t();r.ra=a.headers.get('Retry-After')},e=>{r.js=e.name;r.end=t()});return z};
addEventListener('storage',e=>P.push({k:'storage',t:t(),key:e.key}));
const A={refresh:()=>q('#swRefresh').click(),auto:()=>q('#swAuto').click(),archive:()=>q('#swArchive').click(),run:()=>q('#run').click(),type:v=>{const e=q('#swSymbol');e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))},enter:()=>q('#swSymbol').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))};
window.__closed=()=>[...document.querySelectorAll('#swCanvas svg g title')].map(x=>x.textContent).filter(x=>x.includes(' O ')).slice(0,42).join('|');
window.__seq=async L=>{const z=performance.now()+15,R=[];for(const [ms,a] of L){const at=z+ms,d=at-performance.now()-5;if(d>0)await new Promise(r=>setTimeout(r,d));while(performance.now()<at);const r={k:'act',a,t:t()};P.push(r);const [n,v]=a.split('=');if(A[n])A[n](v);else q('#swPeriods [data-frame="'+a+'"]').click();R.push(r)}return R};
addEventListener('DOMContentLoaded',()=>{let last='';const s=x=>q(x).textContent,f=()=>{const v={price:s('#swPrice'),feed:s('#swFeed'),status:s('#swStatus'),head:s('#swHeading'),msg:s('#msg'),run:s('#run'),open:document.querySelectorAll('#swCanvas [data-open]').length,c:__closed()},j=JSON.stringify(v);if(j!==last){last=j;P.push({t:t(),k:'dom',...v})}};
new MutationObserver(f).observe(document.body,{subtree:true,childList:true,characterData:true});f()})})()`;
const cases={},out={},only=(process.argv[3]||'').split(',').filter(Boolean),add=(n,f)=>{cases[n]=f};
const LIVE=/каждые 10 с/,SHARED=/общая пауза/,NOTICE=/^(Пауза до|Срок ограничения Binance неизвестен|Пауза по монотонным)/;
async function run(name,fn){
 const S=await server(),R={checks:[],facts:{}},bs=[],X={S,R,ok:(n,v,d)=>R.checks.push([v?'PASS':'FAIL',n,d]),fact:(k,v)=>{R.facts[k]=v},
  async until(f,ms){const e=mono()+ms;while(mono()<e){if(await f())return true;await sleep(10)}return false},
  async open(blocked){let p;if(blocked){p=fs.mkdtempSync(path.join(tmp,'b-'));fs.mkdirSync(path.join(p,'Default'));fs.writeFileSync(path.join(p,'Default','Preferences'),JSON.stringify({profile:{default_content_setting_values:{cookies:2}}}))}
   const B=await browser(S,p);bs.push(B);R.version=B.version;const V=await B.tab(null,true),{sessionId:s}=await B.send('Target.attachToTarget',{targetId:V.targetId,flatten:true});await B.send('Page.enable',{},s);await B.send('Page.addScriptToEvaluateOnNewDocument',{source:PROBE},s);
   V.P=()=>V.js('window.__P');V.seq=l=>V.js('__seq('+JSON.stringify(l)+')');V.C=()=>V.js('__closed()');V.live=async()=>{const u=await V.ui();return !!u.price&&u.open===1&&LIVE.test(u.feed)};V.run=()=>V.js("document.querySelector('#run').textContent");
   V.load=async()=>{await V.go(HTML);if(!await X.until(V.live,8000))throw Error('нет свежего графика')};await V.load();
   const st=await V.js("(()=>{try{localStorage.setItem('q','1');localStorage.removeItem('q');return 'доступно'}catch(e){return e.name}})()");if((st==='доступно')===!!blocked)throw Error('хранилище: '+st);X.fact('localStorage',st);return V},
  // 5m и 15m заранее в кэше; на экране 15m.
  async warm(V){await V.seq([[0,'5m']]);if(!await X.until(async()=>/· 5/.test((await V.ui()).head)&&await V.live(),4000))throw Error('5m');const c5=await V.C();await V.seq([[0,'15m']]);if(!await X.until(async()=>/· 15/.test((await V.ui()).head)&&await V.live(),4000))throw Error('15m');return {c5,c15:await V.C()}},
  refusal:async(V,who)=>(await V.P()).find(x=>x.k==='fetch'&&x.who===who&&(x.js===418||x.js===429||x.js===503)),
  at:(t,s)=>sleep(Math.max(0,t+s*1000-wall())),
  after:async(V,t)=>(await V.P()).filter(x=>x.k==='fetch'&&x.t>t).map(x=>x.who+':'+x.p+'@'+r1(x.t-t)+'>'+x.js)};
 try{await fn(X)}catch(e){R.error=String(e.stack)}
 for(const b of bs)await b.kill().catch(()=>{});S.close();R.get=S.log.length;if(S.log.some(g=>g.m!=='GET'||g.origin!=='null'))R.error=(R.error||'')+' не GET или origin не null';out[name]=R;
 console.log('## '+name+' · GET '+R.get);for(const c of R.checks)console.log('  '+c[0]+' '+c[1]+(c[2]===undefined?'':' · '+JSON.stringify(c[2])));
 for(const k in R.facts)console.log('  FACT '+k+' · '+JSON.stringify(R.facts[k]));if(R.error)console.log('  ERROR '+R.error)}
const TRY=[[0,'refresh'],[120,'5m'],[240,'1h'],[360,'run'],[480,'type=ETH'],[490,'enter'],[620,'type=BTC'],[640,'auto'],[780,'15m'],[900,'run']];
// Архив и кэш во время паузы: без GET, без примеси отменённого ответа.
async function saved(X,V,c){const n=X.S.log.length;await V.seq([[0,'archive']]);await sleep(80);let u=await V.ui();X.ok('архив открывается: подпись архива, цены и открытой свечи нет',/Архив BTC/.test(u.feed)&&!u.price&&!u.open&&(await V.C()).length>0,u.feed);
 await V.seq([[0,'refresh'],[150,'5m']]);await sleep(80);const a=await V.C();await V.seq([[0,'15m']]);await sleep(80);const b=await V.C();X.ok('кэш 5m и 15m прежний, отменённых свечей нет',a===c.c5&&b===c.c15);X.ok('архив и кэш: 0 GET',X.S.log.length===n,X.S.log.length-n)}

const RESP=[['429-130',429,'130'],['429-abc',429,'abc'],['429-none',429],['418-130',418,'130'],['418-abc',418,'abc'],['418-none',418],['503-30',503,'30'],['503-abc',503,'abc'],['503-none',503]];
for(const bl of [0,1])for(const [k,st,v] of RESP){const tag=k+(bl?'-blocked':'-ls'),known=/^\d+$/.test(v||''),sec=known?+v:null;
 // Радар получает отказ, пока klines графика в пути.
 add('RG-'+tag,async X=>{const V=await X.open(bl),c=await X.warm(V);let bad=true;X.S.plan=g=>!bad?null:g.p==='exchangeInfo'?{...ref(st,v),delay:150}:g.who==='graph'?{delay:900,add:50}:null;
  await V.seq([[0,'refresh'],[60,'run']]);if(!await X.until(()=>X.refusal(V,'radar'),3000))throw Error('радар не получил отказ');await sleep(60);const z=(await X.refusal(V,'radar')).end,P=await V.P(),u=await V.ui(),k=X.S.log.findLast(g=>g.who==='graph'),gk=P.findLast(x=>x.k==='fetch'&&x.who==='graph'&&x.p==='klines');
  X.fact('JS видел у радара',(await X.refusal(V,'radar')).ra);X.ok('радар остановлен',await V.run()==='Запустить радар',u.radar);
  if(st===503&&v===undefined){ // срока нет: общей паузы по замыслу нет
   await sleep(1200);bad=false;const w=await V.ui();X.ok('503 без срока общей паузы не создаёт: график работает дальше',await V.live()&&!Object.keys(bl?{}:await V.store()).length,w.feed);X.fact('klines графика',{js:gk.js,прерван:!!k.aborted});const n=X.S.log.length;await sleep(11500);X.fact('GET графика за следующие 11,5 с',X.S.log.length-n);return}
  const d=P.find(x=>x.k==='dom'&&x.t>=z&&SHARED.test(x.feed));X.fact('от отказа до остановки графика в DOM, мс',r1(d?.t-z));
  X.ok('текущая загрузка графика остановлена, цены и открытой свечи нет',!!d&&SHARED.test(u.feed)&&NOTICE.test(u.status)&&!u.price&&!u.open&&u.auto==='Включить рынок',{feed:u.feed,status:u.status});
  X.ok('klines графика прерваны до ответа: JS и сервер',gk.js==='AbortError'&&!!k.aborted&&!k.sent);X.ok('закрытые свечи прежние',await V.C()===c.c15);
  await sleep(1000);X.ok('после срока отменённого ответа свечи прежние',await V.C()===c.c15);await saved(X,V,c);
  for(const s of known?[4,sec/2,sec-3]:[4,60,122]){await X.at(z,s);await V.seq(TRY)}await sleep(200);const e=await X.after(V,z);X.ok('0 GET '+(known?'до срока':'за 123 с')+' при трёх сериях действий',e.length===0&&!X.S.log.some(g=>g.w>z+5),e);const y=await V.ui();X.fact('экран после выбора 15m из кэша',{feed:y.feed,status:y.status});await V.seq([[0,'refresh']]);await sleep(80);const w=await V.ui();X.ok('после серий цены нет, «Обновить» называет срок',!w.price&&!w.open&&(NOTICE.test(w.status)||/(Пауза до|Срок ограничения Binance неизвестен)/.test(w.status)),w.status);
  if(!bl)X.fact('записи',Object.keys(await V.store()).map(x=>x.replace(/\d{13}/,'<срок>')));else X.fact('предупреждение',await V.js("document.querySelector('#pauseWarning')?.textContent"));
  if(known){bad=false;await X.at(z,sec+3);X.ok('сам не возобновился',X.S.log.every(g=>g.w<=z+5));await V.seq([[0,'auto']]);X.ok('явный старт после срока: свежая цена',await X.until(V.live,3000),(await V.ui()).feed)}});
 // График получает отказ, пока exchangeInfo радара в пути.
 add('GR-'+tag,async X=>{const V=await X.open(bl),c=await X.warm(V);let bad=true;X.S.plan=g=>!bad?null:g.p==='exchangeInfo'?{delay:900}:g.who==='graph'?{...ref(st,v),delay:120}:null;
  await V.seq([[0,'run'],[60,'refresh']]);if(!await X.until(()=>X.refusal(V,'graph'),3000))throw Error('график не получил отказ');await sleep(60);const z=(await X.refusal(V,'graph')).end,P=await V.P(),u=await V.ui(),i=X.S.log.findLast(g=>g.p==='exchangeInfo'),ri=P.findLast(x=>x.k==='fetch'&&x.p==='exchangeInfo');
  X.fact('JS видел у графика',(await X.refusal(V,'graph')).ra);X.ok('у графика цены и открытой свечи нет, закрытые прежние',!u.price&&!u.open&&await V.C()===c.c15,{feed:u.feed,status:u.status});
  if(st===503&&v===undefined){bad=false;await sleep(1000);X.ok('503 без срока общей паузы не создаёт: радар продолжает',await V.run()==='Остановить'&&(await V.P()).findLast(x=>x.p==='exchangeInfo').js===200,(await V.ui()).radar);
   await V.seq([[0,'run'],[100,'refresh'],[300,'5m'],[400,'15m']]);await X.until(async()=>(await X.after(V,z)).some(x=>/graph/.test(x)),25000);const g=(await V.P()).find(x=>x.k==='fetch'&&x.who==='graph'&&x.t>z);X.ok('свой повтор графика не раньше 20 с',g&&g.t-z>=19995&&g.t-z<21500,r1(g?.t-z));return}
  const d=P.find(x=>x.k==='dom'&&x.t>=z&&x.run==='Запустить радар');X.fact('от отказа до остановки радара в DOM, мс',r1(d?.t-z));
  X.ok('радар остановлен, срок назван',!!d&&NOTICE.test(u.radar),u.radar);X.ok('exchangeInfo радара прерван до ответа: JS и сервер',ri.js==='AbortError'&&!!i.aborted&&!i.sent);
  if(st===503&&known){X.ok('график держит собственный повтор, не остановлен',u.auto==='Пауза'&&/повтор через (29|30) с/.test(u.feed),u.feed);
   for(const s of [4,15,27]){await X.at(z,s);await V.seq([[0,'refresh'],[120,'5m'],[240,'run'],[360,'1h'],[480,'run'],[600,'15m']])}bad=false;await sleep(100);let e=await X.after(V,z);X.ok('0 GET до срока при трёх сериях',e.length===0,e);
   await X.until(async()=>(await X.after(V,z)).length>0,6000);await sleep(400);const g=(await V.P()).filter(x=>x.k==='fetch'&&x.t>z);X.ok('один свой цикл графика не раньше 30 с, цена вернулась',g.length===2&&g.every(x=>x.who==='graph')&&g[0].t-z>=29995&&g[0].t-z<31500&&await V.live(),r1(g[0]?.t-z));X.ok('радар сам не возобновился',await V.run()==='Запустить радар');return}
  X.ok('график остановлен',u.auto==='Включить рынок'&&/остановлено/.test(u.feed),u.feed);await saved(X,V,c);
  for(const s of known?[4,sec/2,sec-3]:[4,60,122]){await X.at(z,s);await V.seq(TRY)}await sleep(200);const e=await X.after(V,z);X.ok('0 GET '+(known?'до срока':'за 123 с')+' при трёх сериях действий',e.length===0&&!X.S.log.some(g=>g.w>z+5),e);
  if(known){bad=false;await X.at(z,sec+3);X.ok('сам не возобновился',X.S.log.every(g=>g.w<=z+5));await V.seq([[0,'auto']]);X.ok('явный старт после срока: свежая цена',await X.until(V.live,3000),(await V.ui()).feed)}})}

// Состояния графика при отказе радара. Радар запущен заранее, отказ приходит на exchangeInfo через d мс.
const refuse=(X,d,st,v,rest=()=>null)=>{X.S.plan=g=>g.p==='exchangeInfo'?{...ref(st,v),delay:d}:rest(g)};
async function stopped(X,V,ms=3000){if(!await X.until(()=>X.refusal(V,'radar'),4000))throw Error('радар не получил отказ');const z=(await X.refusal(V,'radar')).end;await sleep(ms);return {z,e:await X.after(V,z),u:await V.ui()}}
for(const bl of [0,1])for(const [k,st,v] of [['429',429,'130'],['503',503,'30']]){const t=k+(bl?'-blocked':'-ls');
 add('Q-queued-'+t,async X=>{const V=await X.open(bl),c=await X.warm(V);await sleep(1100);refuse(X,500,st,v,g=>g.who==='graph'?{delay:2500,add:50}:null);const a=await V.seq([[0,'run'],[60,'refresh'],[160,'refresh'],[260,'5m']]);const q=await V.ui();const {z,e,u}=await stopped(X,V);X.fact('отказ после второй отмены, мс',r1(z-a[3].t));X.fact('перед отказом',q.status);
  X.ok('ожидавший последний выбор снят до конца окна, 0 GET за 3 с',/жду последний/.test(q.status)&&z-a[3].t<1000&&e.length===0&&SHARED.test(u.feed)&&!/короткая/.test(u.feed),{e,feed:u.feed});X.ok('закрытые свечи прежние',await V.C()===c.c15)});
 add('Q-manual-'+t,async X=>{const V=await X.open(bl),c=await X.warm(V);await V.seq([[0,'auto']]);await sleep(1100);refuse(X,150,st,v,g=>g.who==='graph'?{delay:900,add:50}:null);await V.seq([[0,'refresh'],[60,'run']]);const {e,u}=await stopped(X,V,1500);const gk=(await V.P()).findLast(x=>x.k==='fetch'&&x.p==='klines');
  X.ok('разовый снимок (рынок выключен) прерван, 0 GET, свечи прежние',gk.js==='AbortError'&&e.length===0&&SHARED.test(u.feed)&&await V.C()===c.c15,{feed:u.feed,status:u.status})});
 add('Q-idle-'+t,async X=>{const V=await X.open(bl),c=await X.warm(V);refuse(X,150,st,v);await V.seq([[0,'run']]);const {e,u}=await stopped(X,V,12000);X.ok('между циклами: таймер снят, 0 GET за 12 с, цены нет',e.length===0&&SHARED.test(u.feed)&&!u.price&&!u.open&&await V.C()===c.c15,u.feed)});
 // Тело klines уже частично пришло: статус 200 получен, данные отменены.
 add('L-body-'+t,async X=>{const V=await X.open(bl),c=await X.warm(V);refuse(X,250,st,v,g=>g.who==='graph'?{split:900,add:50}:null);await V.seq([[0,'refresh'],[60,'run']]);const {z,e,u}=await stopped(X,V,1500),gk=(await V.P()).findLast(x=>x.k==='fetch'&&x.p==='klines'),k=X.S.log.findLast(g=>g.who==='graph');
  X.ok('статус 200 получен до отказа радара, тело прервано',gk.js===200&&gk.end<z&&!!k.aborted);X.ok('свечи прежние, 0 GET',e.length===0&&await V.C()===c.c15&&SHARED.test(u.feed));await saved(X,V,c)})}
add('Q-archive',async X=>{const V=await X.open(0);await X.warm(V);await V.seq([[0,'archive']]);const b=await V.ui(),c=await V.C();refuse(X,150,429,'130');await V.seq([[0,'run']]);const {e,u}=await stopped(X,V,1500);X.ok('открытый архив не изменён, 0 GET',e.length===0&&u.feed===b.feed&&u.head===b.head&&await V.C()===c,u.feed)});
add('Q-backoff',async X=>{ // свой 503 без срока (20 с), затем радар получает 503 на 5 с
 const V=await X.open(0);await X.warm(V);X.S.plan=g=>g.who==='graph'?ref(503):g.p==='exchangeInfo'?ref(503,'5'):null;await V.seq([[0,'refresh']]);await X.until(()=>X.refusal(V,'graph'),3000);const z=(await X.refusal(V,'graph')).end;await sleep(1000);const b=await V.ui();await V.seq([[0,'run']]);await sleep(400);const u=await V.ui(),n=X.S.log.length;X.S.plan=()=>null;
 X.ok('ожидавший свой повтор график остановлен отказом радара',/повтор через/.test(b.feed)&&SHARED.test(u.feed),{до:b.feed,после:u.feed});await X.at(z,8);await V.seq([[0,'auto'],[300,'refresh']]);await sleep(200);X.ok('пауза 5 с истекла, свой срок 20 с сохранён: 0 GET',X.S.log.length===n,(await V.ui()).feed);await X.until(()=>X.S.log.length>n,15000);X.ok('GET не раньше 20 с от своего отказа',X.S.log[n].w-z>=19995&&X.S.log[n].w-z<21500,r1(X.S.log[n].w-z))});
add('O-backoff-visible5',async X=>{ // свой видимый срок короче собственной паузы: 20/40/80 и остановка
 const V=await X.open(0);await X.warm(V);X.S.plan=g=>g.who==='graph'?ref(503,'5'):null;await V.seq([[0,'refresh']]);const gr=async()=>(await V.P()).filter(x=>x.k==='fetch'&&x.who==='graph'&&x.js===503);await X.until(async()=>(await gr()).length>=4,150000);const g=await gr(),d=g.slice(1).map((x,i)=>r1((x.end-g[i].end)/1000));X.ok('паузы 20/40/80 с, четыре попытки',d.length===3&&[20,40,80].every((w,i)=>d[i]>=w&&d[i]<w+1.6),d);await sleep(300);const n=X.S.log.length;await sleep(20000);X.ok('после четвёртой остановлен, 0 GET за 20 с',X.S.log.length===n&&(await V.ui()).auto==='Включить рынок')});
// Радар в середине загрузки свечей (до 14 запросов одновременно). Проход ждёт закрытия минуты.
async function pool(X,V){await V.seq([[0,'run']]);if(!await X.until(()=>X.S.log.filter(g=>g.who==='radar'&&g.p==='klines').length>=20,45000))throw Error('пул не начался')}
for(const [k,st,v] of [['429',429,'130'],['503',503,'30']]){
 add('PG-pool-'+k,async X=>{const V=await X.open(0);await X.warm(V);X.S.plan=g=>g.who==='radar'&&g.p==='klines'?{delay:300}:null;await pool(X,V);X.S.plan=g=>g.who==='graph'?ref(st,v):g.p==='klines'?{delay:300}:null;await V.seq([[0,'refresh']]);await X.until(()=>X.refusal(V,'graph'),3000);const z=(await X.refusal(V,'graph')).end;await sleep(1500);const P=await V.P(),fl=P.filter(x=>x.k==='fetch'&&x.who==='radar'&&x.t<z&&!(x.end<=z)),e=await X.after(V,z);
  X.ok('отказ графику: запросы радара в пути прерваны, новых 0',fl.length>0&&fl.every(x=>x.js==='AbortError')&&e.length===0,{вПути:fl.length,новых:e.length});X.ok('радар остановлен',await V.run()==='Запустить радар',(await V.ui()).radar)});
 add('PR-pool-'+k,async X=>{const V=await X.open(0),c=await X.warm(V);let n=0;X.S.plan=g=>g.who==='radar'&&g.p==='klines'?(++n===25?{...ref(st,v),delay:100}:{delay:300}):g.who==='graph'?{delay:900,add:50}:null;await pool(X,V);await V.seq([[0,'refresh']]);await X.until(()=>X.refusal(V,'radar'),5000);const z=(await X.refusal(V,'radar')).end;await sleep(1500);const P=await V.P(),fl=P.filter(x=>x.k==='fetch'&&x.t<z&&!(x.end<=z)),e=await X.after(V,z),u=await V.ui();
  X.ok('отказ одному запросу радара: новых GET 0',e.length===0,e);X.fact('в пути при отказе → исход',fl.map(x=>x.who+':'+x.js).reduce((a,x)=>(a[x]=(a[x]||0)+1,a),{}));X.ok('оба потребителя остановлены',await V.run()==='Запустить радар'&&SHARED.test(u.feed)&&!u.price,{radar:u.radar,feed:u.feed});X.fact('когда остановлен радар, мс',r1(P.find(x=>x.k==='dom'&&x.t>=z&&x.run==='Запустить радар')?.t-z))})}
// Границы: отказ был, но JS его не увидел.
add('N-opaque',async X=>{const V=await X.open(0);await X.warm(V);X.S.plan=g=>g.p==='exchangeInfo'?{...ref(429,'130'),nocors:true}:null;await V.seq([[0,'run']]);await sleep(600);const g=X.S.log.findLast(g=>g.p==='exchangeInfo'),f=(await V.P()).findLast(x=>x.p==='exchangeInfo'),n=X.S.log.length;await sleep(11500);X.fact('429 радару без CORS',{серверОтправил:g.status,JS:f.js,GETграфикаПосле:X.S.log.length-n,график:(await V.ui()).feed.slice(0,40),радар:(await V.ui()).radar})});
add('N-reset',async X=>{const V=await X.open(0);await X.warm(V);X.S.plan=g=>g.p==='exchangeInfo'?{reset:true}:null;await V.seq([[0,'run']]);await sleep(600);const f=(await V.P()).findLast(x=>x.p==='exchangeInfo');X.ok('обрыв связи радара паузу не создаёт, график живой',f.js==='TypeError'&&await V.live()&&!Object.keys(await V.store()).length,(await V.ui()).radar)});
add('N-radar-cancelled',async X=>{const V=await X.open(0);await X.warm(V);X.S.plan=g=>g.p==='exchangeInfo'?{...ref(429,'130'),delay:300}:null;await V.seq([[0,'run'],[150,'run']]);await sleep(700);const g=X.S.log.findLast(g=>g.p==='exchangeInfo'),f=(await V.P()).findLast(x=>x.p==='exchangeInfo'),n=X.S.log.length;await sleep(11500);X.fact('радар остановлен вручную за 150 мс до готового 429',{сервер:g.aborted&&!g.sent?'закрыто до ответа':'ответил',JS:f.js,GETграфикаЗа11с:X.S.log.length-n})});
add('N-short-hides-long',async X=>{ // 503 на 5 с у радара прерывает запрос графика, на который готовится 429 на 130 с
 const V=await X.open(0);await X.warm(V);let armed=true;X.S.plan=g=>g.p==='exchangeInfo'?{...ref(503,'5'),delay:150}:g.who==='graph'?{...ref(429,'130'),delay:600}:null;await V.seq([[0,'refresh'],[60,'run']]);await X.until(()=>X.refusal(V,'radar'),3000);const z=(await X.refusal(V,'radar')).end;await sleep(900);const k=X.S.log.findLast(g=>g.who==='graph'),s=Object.keys(await V.store()).length;await X.at(z,5.5);const n=X.S.log.length;await V.seq([[0,'auto']]);await sleep(1200);
 X.fact('после срока 5 с',{перваяKlines:k.aborted&&!k.sent?'прервана до 429':'ответ ушёл',записейДо:s,GETпослеСтарта:X.S.log.length-n,теперь:(await V.ui()).status})});
add('N-reload-blocked',async X=>{const V=await X.open(1);await X.warm(V);refuse(X,150,429,'130');await V.seq([[0,'run']]);await stopped(X,V,300);const w=await V.js("document.querySelector('#pauseWarning')?.textContent"),n=X.S.log.length;X.S.plan=()=>null;await V.go(HTML);await sleep(600);X.fact('перезагрузка при запрещённом хранилище',{GET:X.S.log.length-n,предупреждениеБыло:w})});
// Гонка внутри документа: klines графика приходят рядом с отказом радара. Новая страница на каждый шаг, свежий профиль записи.
for(const part of [0,1,2,3])add('C-race-'+part,async X=>{const V=await X.open(0);const T={свечиДоОтказа:0,отменено:0,нарушений:0},rows=[];for(let i=0;i<30;i++){await V.js("localStorage.clear()");X.S.plan=()=>null;await V.load();const c=await V.C(),d=(i%15-7)*2+(part%2);
  X.S.plan=g=>g.p==='exchangeInfo'?{...ref(part<2?429:503,part<2?'130':'30'),delay:120}:g.who==='graph'?{delay:Math.max(0,120+d+40-6),add:50}:null;const a=await V.seq([[0,'refresh'],[40,'run']]);if(!await X.until(()=>X.refusal(V,'radar'),2000))throw Error('нет отказа '+i);const z=(await X.refusal(V,'radar')).end;await sleep(130);const P=await V.P(),D=P.filter(x=>x.k==='dom'),m=D.find(x=>x.t>a[0].t&&x.c!==c),k=P.findLast(x=>x.k==='fetch'&&x.p==='klines'&&x.who==='graph'),u=await V.ui(),n=X.S.log.length;
  await V.seq([[0,'15m']]);await sleep(30);const cached=await V.C();const poison=cached!==c;let bad=!!(m&&m.t>z)||poison!==!!m||!!u.price||!!u.open||!SHARED.test(u.feed)||X.S.log.length!==n;if(bad)T.нарушений++;m?T.свечиДоОтказа++:T.отменено++;rows.push([d,r1(k.end-z),m?r1(m.t-z):null,k.js,bad?'!':''])}
 X.fact('исходы',T);X.fact('[сдвиг, klines−отказ, свечи−отказ, JS]',rows);X.ok('после видимого отказа свечи и кэш не меняются, цены нет, 0 GET (30 шагов)',T.нарушений===0,T.нарушений)});
(async()=>{const t=Date.now(),q=Object.entries(cases).filter(([k])=>!only.length||only.some(o=>k.startsWith(o)));
 await Promise.all(Array.from({length:+process.env.LANES||3},async(_,i)=>{await sleep(i*700);while(q.length)await run(...q.shift())}));
 fs.writeFileSync(process.env.QA_OUT||'result.json',JSON.stringify(out,null,1));const c=Object.values(out).flatMap(r=>r.checks),k=s=>c.filter(x=>x[0]===s).length;
 console.log('ИТОГ случаев '+Object.keys(out).length+' PASS '+k('PASS')+' FAIL '+k('FAIL')+' ERROR '+Object.values(out).filter(r=>r.error).length+' · '+((Date.now()-t)/1000|0)+' с · '+Object.values(out)[0]?.version);process.exit()})();
```
