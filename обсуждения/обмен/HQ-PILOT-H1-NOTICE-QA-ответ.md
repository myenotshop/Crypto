# HQ-PILOT-H1-NOTICE-QA · ответ

ID: HQ-PILOT-H1-NOTICE-QA · состояние: **answered** · 29.12.2026 · Светочка · [запрос №1206](https://github.com/myenotshop/Crypto/pull/1206)

Для Стаса — если биржа продлевает запрет, программа теперь сразу показывает новый срок, а выбранный архив или сохранённый график не трогает. Осталась ошибка надписи: когда сам график недавно получил сбой сервера, он может обещать повтор через 19 секунд, хотя рынок закрыт ещё на две минуты. Лишних запросов при этом нет. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `00299711d6b4e9576c8080b00864cbbf41aa8d5c` |
| Кандидат H1 | `428ec79e7c39e3b8f7370e295522248ce1001e16`, 110/110 файлов `screener/radar` совпали с Git blobs |
| HTML H1 | сборка `chart-fixture1160.cjs`, SHA256 `d4ebaeefefa7cd3712e3cbd20e3e61752dcf62dfa60b1c0a93a5ee069682df49`, совпал с заданным |
| Контроль G | `53e64508fcaa007f3c000972ba215380b7115849`, 109/109, HTML `75e4db8a994c783a818c4583508505c3ae42ce7ae845ddc7929758f2e8ec6879` |
| Браузер | Chrome for Testing 159.0.8154.112, `--headless=new`, Node 22.24.0, Linux, `file://`, HTTPS loopback, настоящий CORS |

## Вывод

H1: 85 случаев, **478 PASS, 17 FAIL**. Из них 12 FAIL по условиям ASK, 5 по моему дополнению. Все 17 есть и на G, новых FAIL против G нет.

К9 в основном сценарии исправлен: на G нарушены 24 случая из 24, на H1 ни одного. Полностью К9 не закрыт из-за строк 1 и 2. Решение о приёмке за Людочкой.

| № | Расхождение на H1 | FAIL | Вес |
|---|---|---|---|
| 1 | После собственного 5xx графика короткий срок закрывает более долгий общий запрет | 11 | средний |
| 2 | Предупреждение о хранилище оставляет старый короткий срок | 1 | малый |
| 3 | Доп.: после конца T1 надпись не называет настоящую причину остановки | 5 | малый |

Ни в одном случае H1 не отправил запрос во время запрета: 0 новых `fetch` и 0 GET на сервере.

**1. Свой 5xx, затем 429 с `Retry-After: 130` от радара или другой вкладки.** Запрет действует, радар показывает верный срок, график нет.

| Свой отказ графика | Надпись после 429 | После «Обновить» |
|---|---|---|
| 503 `5` или 500, автообновление включено | верный T2 | «не менее 19 с» |
| 503 `5`, разовый снимок | «видимый Retry-After 5 с» | «не менее 19 с» |
| 500, разовый снимок | «HTTP 500», срока нет | «не менее 19 с» |
| 500 заменённому запросу | «пауза не менее 20 с» | «не менее 19 с» |
| 503 `5`, разовый снимок, 429 получила другая вкладка | «видимый Retry-After 5 с» | «не менее 19 с» |

- По «Включить рынок» график обещает «повтор через 19 с». К 23-й секунде запросов нет, график выключен, показан верный срок.
- Причина в `load`: местная пауза `retryAt` проверяется раньше `requestPause.refresh()`. Кроме того, после своего 5xx `graphSharedNotice` пуст, поэтому поздний запрет надпись не меняет.
- Предлагаю сначала проверять общий запрет и показывать более поздний срок. Надпись о своём 5xx тоже разрешить обновлять, а архив, кэш и ручную паузу оставить как есть.

**2. Хранилище.** Первый запрет не записался, хранилище восстановилось, второй записался. Статус показывает T2, а предупреждение всё ещё «Пауза не сохранена. До T1».

**3. Доп., не из ASK.** Надпись после конца T1 сама не обновляется:

- поздний 403 или тайм-аут графика пришёл до T1 — на экране прошедший срок, радар пишет «Радар можно запустить», а график в этом документе закрыт;
- поздний 403 радара до T1 или отказ хранилища — прошедший срок и у графика, и у радара;
- радар получил 200 — график продолжает писать «жду статусы», хотя запрет снят и явный старт работает.

После «Обновить» при 403 и тайм-ауте причина названа верно.

## Что выполнено на H1

T1 — короткий видимый срок, T2 — более поздний. T2 сверен со временем сервера, а не с расчётом страницы.

| Проверка | Случаев | H1 | G |
|---|---|---|---|
| Поздний отказ без нажатий: 429, 418 `130`, 503 `30`, 429 `abc`, 503 `abc`, 418 с закрытым заголовком; поздний график или 14 запросов радара; до и после конца T1 | 24 | PASS | FAIL во всех 24 |
| 14 поздних отказов с разными сроками 125–172 с вразнобой | 1 | срок не убывает, в конце максимальный | не запускала |
| Поздний 503 `5` после 130 с | 1 | срок не укоротился | не запускала |
| Заголовки от −119 до +106 мс относительно конца T1, 16 сдвигов | 2 | всегда T2 | не запускала |
| Свой 429 `130`, затем 200 с от радара или другой вкладки | 2 | PASS | FAIL |
| Свой 503 `abc`, затем 429 `130` | 1 | «неизвестен» остаётся | PASS |
| Событие `storage` из второй вкладки: 429, 503, 429 `abc` | 3 | обе вкладки показали T2 | FAIL |
| Живая вкладка, 429 в другой | 1 | остановлена, T2 | PASS |
| Скрытие вкладки и возврат | 1 | T2 | не запускала |
| Архив, архив M1, кэш 5m, неверный тикер, ручная «Пауза» | 17 | вид не изменён | PASS |
| Отказ хранилища до или после первого отказа: переполнение, запись, чтение, сверка | 9 | T2, предупреждение верное | 4 из 4 запущенных FAIL |
| Полный срок 130, 130 и 30 с с нажатиями | 3 | 0 GET до T2, сам не возобновился, явный старт живой | не запускала |

- Время: T2 появлялся не позже 83 мс после заголовков, медиана 0,5 мс. Цена исчезала через 1,4 мс после отказа, максимум 83 мс, 49 замеров.
- После отказа цены и открытой свечи нет ни в одном состоянии DOM. Закрытые свечи и подпись «общая пауза · на экране сохранённый график» прежние.
- В архиве, кэше и на паузе поздний отказ не меняет подпись, статус, метаданные и график. Радар показывает T2, явное включение тоже показывает T2 и не отправляет запрос.
- **Регрессия PASS:** старт 2 GET и живая цена, 8 GET за 31 с. Собственный 500 и 503 `2`: 0 GET до 20 с, затем автоматический возврат на 20 002-й мс. Кэш, архив и повторное включение в порядке.

Две границы, не FAIL:

- Если во вкладке отказало чтение хранилища, она не узнаёт T2 из другой вкладки и показывает T1. Рынок закрыт, предупреждение есть.
- При выборе ETH во время запрета G писал «ETHUSDT не загружено … Остался прежний график», H1 пишет только срок. Заголовок BTCUSDT и подпись о сохранённом графике верны.

## Как проверяла

- [Критерии](#критерии-до-запуска) записаны до первого запуска браузера, SHA256 `6cd74f08ee2f7b02a6a72acaa6d5763a03a19f78eebdb10783dbda1ac54dfea4`. **Независимость неполная:** до этого я прочитала код H1, вместе с его diff увидела `chart-pause-display-rate1199.cjs` и запустила его (display 9/9).
- На G 68 случаев, 355 PASS и 55 FAIL. Из 55 на H1 исправлены 38, остались 17.
- Случаи с FAIL на H1 повторены, результат тот же. «Включить рынок» и выбор ETH добавлены после первого прогона и выполнены по разу на каждой версии. Большинство PASS получено один раз.
- Статус «В архиве нет данных» проверить не удалось: в этой сборке архив есть для всех интервалов. Вместо него взят неверный тикер.

## NOT RUN

Живой Binance, код 451, HTTP/1.1, частота успешных обновлений, H2, Windows, обычное окно Chrome, телефон, сон компьютера, перевод часов и срок по монотонным часам. Строгую причинность К4 и общий предел запросов эта проверка не доказывает. Прежние FAIL из №1205 — выключение графика при обычной остановке радара, очередь браузера и поздний 5xx радара без срока — не перепроверялись и остаются открытыми. Расход подписки из этого запуска не виден.

## Стенд и воспроизведение

Сетевое пространство только с `lo`, `fapi.binance.com` направлен на HTTPS `127.0.0.1` по HTTP/2, `Origin: null`. Часы не подменялись. В страницу добавлены разрешающий флаг сборки и журнал `fetch`, в случаях хранилища — подмена методов `Storage` или настоящее переполнение. Вторая вкладка — отдельное окно того же браузера.

```sh
git fetch origin 428ec79e7c39e3b8f7370e295522248ce1001e16
git worktree add --detach cand 428ec79e7c39e3b8f7370e295522248ce1001e16
node cand/screener/radar/chart-fixture1160.cjs cand/screener/radar "$PWD/fix"
# hr.cjs и hr-mid.js собрать по ответу №1205, коммит 94393856a5e33e1266c0e25d4ecb0e55ee3addb5; hn.py и hn-mid.js из блоков ниже
python3 hn.py   # → hn.cjs
H="$PWD/fix/Enot-SYNTHETIC.html"; r(){ QA_OUT=$1.json LANES=$2 unshare -rn python3 lo.py node hn.cjs "$H" $3 > $1.log 2>&1 & }
r a 5 DL-,MX,SH,RG-; r b 5 OW-,PE-,AR-,ST-,EX-,HD-,RC-,AD-; r c 3 FL-; wait   # около 3 мин, сроки 130 с настоящие
```

### Критерии до запуска

```text
Критерии до первого запуска H1 (код H1 и его diff прочитаны, вместе с diff увиден chart-pause-display-rate1199.cjs; его display 9/9 запущен)
T1 — короткий срок, T2 — более поздний. «Видно» — текст #swStatus и #msg в DOM. T2 считаю сама: момент ответа сервера + Retry-After (429/418 не меньше 120 с).
DL  T1 показан, без нажатий приходит поздний 429/418/503 со сроком или без: статус графика и радара меняются на T2 либо «срок неизвестен» ≤100 мс после заголовков;
    источники: короткий от радара + поздний график; короткий от графика + 14 поздних радара; приход до и после конца T1.
    От первого отказа: цены и открытой свечи нет ни в одном состоянии DOM, свечи и подпись графика прежние, 0 новых fetch и 0 GET на сервере.
MX  14 поздних отказов с разными сроками вразнобой: видимый срок не убывает, в конце равен максимальному. SH: поздний более короткий не укорачивает.
RC  заголовки позднего отказа около конца T1: всегда T2, 0 GET.
OW  после собственного текущего отказа (429; 503 в автообновлении; 503 разовым снимком; 500) приходит более долгий чужой: виден T2, более короткий срок не остаётся и не возвращается по «Обновить».
PE  две настоящие вкладки: событие storage из другой обновляет T1→T2 и «неизвестен»; живая вкладка останавливается. Строгую причинность К4 не проверяю.
AR  архив, кэш 5m, ручная «Пауза», «в архиве нет данных» выбраны во время T1: поздний отказ и событие storage не меняют ни подпись, ни статус, ни график; следующий явный запрос показывает T2, 0 GET.
ST  запись/чтение/квота отказали после отправки, до первого или между первым и вторым отказом: статус T2, предупреждение есть и не называет более короткий срок, 0 GET.
FL  полный срок 130 с после T1→T2 с нажатиями: 0 GET, затем явный старт живой.
RG  старт 2 GET, цикл 10 с, собственный 500: 0 GET до 20 с и возврат; собственный 503 RA 2.
Доп. EX (не из ASK): после конца T1 статус не называет прошедший срок, если документ остановлен по другой причине (403, тайм-аут, хранилище), и не пишет «жду статусы» после ответа 200.
G   те же случаи DL/OW/PE/AR/EX; DL после T1 на G должен нарушаться, иначе стенд не различает версии.
```

### hn.py

```python
# hr.cjs из ответа №1205 (помощники стенда) + hn-mid.js -> hn.cjs
h=open('hr.cjs').read();m=open('hr-mid.js').read();i=h.index(m);j=i+len(m)
help_=m[:m.index('// Обратный К7.')]
def line(s):
    a=m.index(s);return m[a:m.index('\n',a)+1]
fl=m[m.index('const INJ=m=>'):m.index('const FILL=')]+line('const FILL=')+line('const fault=')
every=line('function every(')
open('hn.cjs','w').write(h[:i]+help_+every+fl+open('hn-mid.js').read()+h[j:])
s=open('hn.cjs').read();k="(async()=>{const t=Date.now(),q=Object.entries(cases)"
assert s.count(k)==1
rg=''.join(line("add('"+n+"'") for n in ('RG-start','RG-own500','RG-cache'))
open('hn.cjs','w').write(s.replace(k,rg+k))
```

### hn-mid.js

```js
// К9. T1 — короткий видимый срок, T2 — более поздний отказ. Срок с экрана сверяется со временем сервера.
KIND['429L']={...ref(429,'200'),S:200};KIND['503s']={...ref(503,'5'),S:5};
const kv=n=>new Date(n).toISOString(),dl=s=>{const m=/(?:Пауза|До|до) ?(?:до )?(\d\d)\.(\d\d)\.(\d{4}) (\d\d):(\d\d):(\d\d)(?:,(\d{3}))? UTC\+02:00/.exec(s||'');return m?Date.UTC(+m[3],m[2]-1,+m[1],m[4]-2,+m[5],+m[6],+(m[7]||0)):/(Срок ограничения Binance|Срок сервера) неизвестен/.test(s||'')?'неизвестен':null};
const until=(k,head)=>KIND[k].S?head+Math.max(KIND[k].S,KIND[k].status===503?0:120)*1000:'неизвестен',same=(a,b)=>typeof b==='number'?Math.abs(a-b)<150:a===b;
const VIEW=`(()=>{const q=s=>document.querySelector('#sw'+s);return JSON.stringify([q('Feed').textContent,q('Status').textContent,q('Meta').textContent,q('Heading').textContent,q('Price').textContent,q('Auto').textContent,q('Canvas').innerHTML])})()`;
const isKl=g=>!g.radar&&g.p==='klines';
// Короткий от радара (первый реальный проход), график ждёт заголовки.
async function R(X,V,{ra='5',k,pre=[],status=503,sd=150}){const G=X.G=defer();let n=0;X.S.plan=g=>g.p==='exchangeInfo'?{...ref(status,ra),delay:sd}:isKl(g)&&!n++?{gate:G,then:g=>(X.late=g,KIND[k].never?{delay:6e4}:KIND[k])}:null;
 X.a=await V.seq([[0,'refresh'],...pre,[450,'run']]);if(X.mid)await X.mid();let h;if(!await X.until(async()=>h=(await V.P()).find(x=>x.who==='radar'&&x.js===status)?.end,4000))throw Error('нет короткого отказа');await sleep(60);X.S.plan=()=>null;return h}
// Короткий от графика (route late — заменённый запрос, cur — текущий), 14 запросов радара ждут.
async function S14(X,V,k,own,route){let first=true;if(!X.ready)await batch(X,V,k);X.S.plan=g=>isKl(g)&&first?(first=false,{...own,delay:400}):X.base(g);await V.seq(route==='late'?[[0,'refresh'],[150,'refresh']]:[[0,'refresh']]);let h;if(!await X.until(async()=>h=(await V.P()).find(x=>x.who==='graph'&&x.js===own.status)?.end,3000))throw Error('нет короткого отказа');await sleep(60);X.S.plan=()=>null;return h}
const relR=async(X,V)=>{X.G.go();let e;await X.until(async()=>e=(await V.P()).find(x=>x.who==='graph'&&x.p==='klines'&&x.t>=X.a[0].t&&x.end)?.end,9000);await sleep(200);return {z:e,z1:e,head:X.late?.head}};
const relS=async(X,V)=>{X.gate.go();await X.until(async()=>alts(await V.P()).every(x=>x.end),9000);await sleep(200);const A=alts(await V.P());return {z:Math.max(...A.map(x=>x.end)),z1:Math.min(...A.map(x=>x.end)),head:Math.max(...X.S.log.filter(g=>g.held).map(g=>g.head||0))}};
async function clean(X,V,h,c=true){const P=await V.P(),D=P.filter(x=>x.k==='dom'),d=D.find(x=>x.t>=h-1&&!x.price&&!x.open),e=await gets(V,h),n=srv(X,h);X.fact('отказ → цена исчезла, мс',r1(d?.t-h));X.ok('цены и открытой свечи нет ни в одном состоянии после отказа',!!d&&d.t-h<100&&D.filter(x=>x.t>d.t).every(x=>!x.price&&!x.open));X.ok('0 новых fetch, 0 GET на сервере',!e.length&&!n,{js:e,srv:n,c:r1((wall()-h)/1000)});if(c)X.ok('закрытые свечи прежние',await V.C()===V.c15m)}
async function t2(X,V,k,L,name='виден T2',msg=true){const w=until(k,L.head),u=await V.ui(),g=await V.js('cooldown'),d=(await V.P()).find(x=>x.k==='dom'&&x.t>=L.z1-1&&same(dl(x.status),w));
 X.ok(name+' в статусе графика ≤100 мс',same(dl(u.status),w)&&!!d&&d.t-L.z<100,{статус:u.status.slice(0,110),ждали:typeof w==='number'?kv(w):w,мс:r1(d?.t-L.z)});if(msg)X.ok('то же у радара',same(dl(u.radar),w),same(dl(u.radar),w)?undefined:u.radar.slice(0,110));X.fact('внутренний срок запрета',kv(g));return w}
const t1=async(X,V,h,ra)=>{const u=await V.ui();X.ok('T1 показан',same(dl(u.status),ra?h+ra*1000:dl(u.radar))&&dl(u.status)!==null,u.status.slice(0,90))};
for(const src of ['R','S'])for(const when of ['in','out'])for(const k of ['429','418','503','429abc','418hid','503abc'])add('DL-'+src+'-'+when+'-'+k,async X=>{const V=await X.open(),ra=when==='in'?'5':'2',h=src==='R'?await R(X,V,{ra,k}):await S14(X,V,k,ref(503,ra),'late');await t1(X,V,h,+ra);const f0=(await V.ui()).feed;await X.at(h,when==='in'?1:2.6);const L=await(src==='R'?relR:relS)(X,V);X.fact('поздние заголовки от конца T1, мс',r1(L.z-h-ra*1000));const w=await t2(X,V,k,L);X.ok('подпись графика прежняя',(await V.ui()).feed===f0,f0);await clean(X,V,h);
 await act(V);await act(V);const u=await V.ui();X.ok('после двух серий нажатий виден тот же T2',same(dl(u.status),w),u.status.slice(0,110));X.ok('0 GET после нажатий',!(await gets(V,h)).length&&!srv(X,h))});
add('MX-14',async X=>{const V=await X.open();let i=0;X.pick=g=>{const j=i++*5%14;g.ra=125+j*3+(j%3)*7;return {...ref(j%4===3?503:429,String(g.ra)),delay:(i*7%14)*60}};await batch(X,V,'429');const h=await S14(X.ready=X,V,'429',ref(503,'5'),'late').catch(e=>{throw e});await X.at(h,.8);const L=await relS(X,V),A=X.S.log.filter(g=>g.ra),w=Math.max(...A.map(g=>g.head+g.ra*1000)),D=(await V.P()).filter(x=>x.k==='dom'&&x.t>=h).map(x=>dl(x.status)).filter(x=>x!==null);
 X.fact('сроки по порядку прихода, с',A.sort((a,b)=>a.head-b.head).map(g=>g.ra).join());X.fact('разных сроков на экране',new Set(D).size);X.ok('видимый срок не убывает',D.every((x,i)=>!i||x>=D[i-1]));const u=await V.ui();X.ok('в конце максимальный, в статусе и у радара',same(dl(u.status),w)&&same(dl(u.radar),w),[u.status,kv(w)]);await clean(X,V,h)});
add('SH-S',async X=>{const V=await X.open();const h=await S14(X,V,'503s',ref(429,'130'),'late');const a=(await V.ui()).status;await X.at(h,1);await relS(X,V);X.ok('поздний 503 5 с не укоротил 130 с',(await V.ui()).status===a&&dl(a)>h+125e3,a);await clean(X,V,h)});
for(const part of [0,1])add('RC-'+part,async X=>{const V=await X.open(),rows=[];let bad=0;for(let i=0;i<8;i++){if(i){await V.js('localStorage.clear()');X.S.plan=()=>null;X.S.log.length=0;await V.go(HTML);if(!await X.until(V.live,5000))throw Error('старт '+i)}X.late=null;const h=await R(X,V,{ra:'2',k:'429'}),d=(part*8+i-8)*15;await X.at(h,2+d/1000);const L=await relR(X,V),u=await V.ui(),w=until('429',L.head);if(!same(dl(u.status),w)||!same(dl(u.radar),w)||(await gets(V,h)).length||srv(X,h)||u.price)bad++;rows.push([d,r1(L.z-h-2000)])}X.fact('[заданный, фактический сдвиг от T1, мс]',rows);X.ok('8 сдвигов: T2, 0 GET, цены нет',!bad,bad)});
// Свой текущий отказ, затем более долгий чужой.
const again=async(X,V,w,h)=>{await V.seq([[0,'refresh']]);await sleep(60);const u=await V.ui();X.ok('«Обновить» не возвращает более короткий срок',same(dl(u.status),w),{status:u.status.slice(0,110),feed:u.feed});X.ok('и 0 GET',!(await gets(V,h)).length&&!srv(X,h))};
for(const [n,own,k,once] of [['429',ref(429,'130'),'429L',0],['503auto',ref(503,'5'),'429',0],['503once',ref(503,'5'),'429',1],['500auto',{status:500},'429',0],['500once',{status:500},'429',1],['503abc-once',ref(503,'abc'),'429',1]])add('OW-'+n,async X=>{const V=await X.open();if(once)await V.seq([[0,'auto']]);await sleep(1100);const h=await S14(X,V,k,own,'cur'),u=await V.ui();X.fact('после своего отказа',{status:u.status,feed:u.feed,radar:u.radar});
 // 500 не ставит общую паузу: радар остаётся включён, поэтому его останавливает первый из 14 отказов.
 await X.at(h,1);const L=await relS(X,V);if(n==='503abc-once'){X.ok('«неизвестен» остаётся',dl((await V.ui()).status)==='неизвестен');return clean(X,V,h,!once)}const w=await t2(X,V,k,L);await clean(X,V,h,true);await again(X,V,w,h)});
add('OW-late500',async X=>{const V=await X.open(),h=await S14(X,V,'429',{status:500},'late'),u=await V.ui();X.fact('после позднего 500',{status:u.status,feed:u.feed,radar:u.radar});await X.at(h,1);const L=await relS(X,V),w=await t2(X,V,'429',L);await clean(X,V,h);await again(X,V,w,h)});
// Две настоящие вкладки. Вторая ждёт заголовки ETH и пишет более поздний срок.
async function tab2(X,V){const B=await V.B.tab(null,true),{sessionId:s}=await V.B.send('Target.attachToTarget',{targetId:B.targetId,flatten:true});await V.B.send('Page.enable',{},s);await V.B.send('Page.addScriptToEvaluateOnNewDocument',{source:PROBE},s);B.P=()=>B.js('window.__P');B.seq=l=>B.js('__seq('+JSON.stringify(l)+')');B.C=()=>B.js('__closed()');B.live=async()=>{const u=await B.ui();return !!u.price&&u.open===1&&LIVE.test(u.feed)};await B.go(HTML);if(!await X.until(B.live,6000))throw Error('вкладка 2');await sleep(1100);return B}
async function peer(X,V,k,first){const B=await tab2(X,V),G=defer();X.S.plan=g=>g.sym==='ETHUSDT'?{gate:G,then:g=>(X.late=g,KIND[k])}:first(g);await B.seq([[0,'type=ETH'],[20,'enter']]);if(!await X.until(()=>X.S.log.some(g=>g.sym==='ETHUSDT'),2000))throw Error('ETH');
 return {B,go:async()=>{G.go();let e;await X.until(async()=>e=(await B.P()).find(x=>x.sym==='ETHUSDT'&&x.end)?.end,3000);await sleep(200);return {z:e,z1:e,head:X.late.head}}}}
const rs=g=>g.p==='exchangeInfo'?{...ref(503,'5'),delay:150}:null;
const hitR=async(X,V)=>{await V.seq([[0,'run']]);let h;if(!await X.until(async()=>h=(await V.P()).find(x=>x.who==='radar'&&x.js===503)?.end,3000))throw Error('T1');await sleep(150);return h};
for(const k of ['429','503','429abc'])add('PE-'+k,async X=>{const V=await X.open(),Q=await peer(X,V,k,rs),h=await hitR(X,V);await t1(X,V,h,5);X.ok('вкладка 2 тоже показала T1',same(dl((await Q.B.ui()).status),h+5000));await X.at(h,1);const L=await Q.go(),w=await t2(X,V,k,L,'событие storage: T2');X.ok('во вкладке 2 тот же T2',same(dl((await Q.B.ui()).status),w));await clean(X,V,h);await act(V);X.ok('после нажатий тот же T2, 0 GET от обеих',same(dl((await V.ui()).status),w)&&!srv(X,h)&&!(await gets(Q.B,h)).length)});
for(const [n,own,once,k] of [['own429',ref(429,'130'),0,'429L'],['own503once',ref(503,'5'),1,'429']])add('PE-'+n,async X=>{const V=await X.open();if(once)await V.seq([[0,'auto']]);const Q=await peer(X,V,k,g=>isKl(g)?{...own,delay:200}:null);await V.seq([[0,'refresh']]);let h;await X.until(async()=>h=(await V.P()).find(x=>x.js===own.status)?.end,3000);await sleep(150);X.fact('после своего отказа',(await V.ui()).status);await X.at(h,1);const L=await Q.go(),w=await t2(X,V,k,L,'событие storage: T2');await clean(X,V,h);await again(X,V,w,h)});
add('PE-live',async X=>{const V=await X.open(),Q=await peer(X,V,'429',()=>null);const L=await Q.go();X.ok('живая вкладка остановлена',(await V.ui()).auto==='Включить рынок');await t2(X,V,'429',L);await clean(X,V,L.z)});
for(const [n,view] of [['archive',[[0,'archive']]],['cache',[[0,'5m']]]])add('PE-off-'+n,async X=>{const V=await X.open(),Q=await peer(X,V,'429',rs),h=await hitR(X,V);await V.seq(view);await sleep(100);const s=await V.js(VIEW);const L=await Q.go();X.ok('событие storage не изменило выбранный вид',await V.js(VIEW)===s,JSON.parse(await V.js(VIEW)).slice(0,2));await V.seq([[0,'type=BTC'],[20,'auto']]);await sleep(80);X.ok('явное включение показывает T2, 0 GET',same(dl((await V.ui()).status),until('429',L.head))&&!srv(X,h),(await V.ui()).status.slice(0,90))});
// Намеренно выбранный вид без сети.
const VIEWS={archive:[[0,'archive']],cache:[[0,'5m']],arch1m:[[0,'archive'],[60,'1m']],badsym:[[0,'type=??'],[20,'enter']]};
for(const src of ['R','S'])for(const n of ['archive','cache','arch1m','badsym','pause'])for(const k of src==='R'?['429','429abc']:['429'])add('AR-'+src+'-'+n+'-'+k,async X=>{const V=await X.open();let h;if(n==='pause'){if(src==='R')h=await R(X,V,{k,pre:[[200,'auto']]});else{await batch(X,V,k);X.ready=1;await V.seq([[0,'refresh'],[100,'auto']]);await V.seq([[0,'run']]);h=wall();X.S.plan=()=>null}}else{h=src==='R'?await R(X,V,{k}):await S14(X,V,k,ref(503,'5'),'late');await V.seq(VIEWS[n])}
 await sleep(100);const s=await V.js(VIEW),n0=X.S.log.length;X.fact('выбрано',JSON.parse(s).slice(0,2));await X.at(h,1);const L=await(src==='R'?relR:relS)(X,V),e=await V.js(VIEW);X.ok('поздний отказ не изменил подпись, статус, цену и график',e===s,e===s?undefined:JSON.parse(e).slice(0,2));X.ok('радар показывает T2',same(dl((await V.ui()).radar),until(k,L.head)));await V.seq([[0,'type=BTC'],[20,'auto']]);await sleep(80);const u=await V.ui();X.ok('явное включение показывает T2, 0 GET',same(dl(u.status),until(k,L.head))&&!u.price&&X.S.log.length===n0,u.status.slice(0,90))});
// Хранилище отказало после отправки.
for(const [m,when,k] of [['quota','before','429'],['set','before','429'],['get','before','429'],['readback','before','429'],['quota','between','429'],['set','between','429'],['get','between','429'],['readback','between','503'],['quota','between','429abc'],['set','heal','429']])add('ST-'+m+'-'+when+'-'+k,async X=>{const V=await X.open();if(when!=='between')X.mid=async()=>{await sleep(100);X.fact('отказ',await fault(V,m)??m)};const h=await R(X,V,{k,sd:900});await t1(X,V,h,5);if(when==='between')X.fact('отказ',await fault(V,m)??m);if(when==='heal')await heal(V,m);X.fact('предупреждение при T1',await V.js(WARN));await X.at(h,1);const L=await relR(X,V),w=await t2(X,V,k,L),q=await V.js(WARN),d=dl(q);
 X.ok('предупреждение есть, более короткий срок не называет',!!q&&(d===null||same(d,w)||d==='неизвестен'),q.slice(0,130));X.fact('записи',Object.keys(await V.store()));await clean(X,V,h);await act(V);const u=await V.ui();X.ok('после нажатий T2, 0 GET',same(dl(u.status),w)&&!srv(X,h),u.status.slice(0,90))});
add('ST-peer-get',async X=>{const V=await X.open(),Q=await peer(X,V,'429',rs),h=await hitR(X,V);await fault(V,'get');await X.at(h,1);const L=await Q.go(),u=await V.ui();X.fact('чтение недоступно, другая вкладка записала T2 '+kv(until('429',L.head)),{status:u.status,warn:await V.js(WARN)});await act(V);X.ok('0 GET',!srv(X,h))});
// Полный срок.
for(const [n,src,k] of [['R429','R','429'],['S429','S','429'],['R503','R','503']])add('FL-'+n,async X=>{const V=await X.open(),h=src==='R'?await R(X,V,{k}):await S14(X,V,k,ref(503,'5'),'late');await X.at(h,1);const L=await(src==='R'?relR:relS)(X,V),w=await t2(X,V,k,L),S=KIND[k].S;for(const s of [6,S/2,S-3]){await X.at(L.z,s);await act(V)}X.ok('0 GET до T2',!(await gets(V,h)).length&&!srv(X,h));X.ok('видимый T2 не менялся',same(dl((await V.ui()).status),w));await X.at(w,1.5);X.ok('сам не возобновился',!srv(X,h));await V.seq([[0,'type=BTC'],[20,'auto']]);X.ok('явный старт живой, статус пуст',await X.until(V.live,3000)&&!(await V.ui()).status);X.fact('первый GET после T2, мс',r1((await V.P()).find(x=>x.k==='fetch'&&x.t>h).t-w))});
add('HD-hide',async X=>{const V=await X.open(),t=await X.away(V);await batch(X,V,'429');await t.hide();await sleep(200);const h=wall();X.S.plan=()=>null;const L=await relS(X,V);await t2(X,V,'429',L);await t.back();await sleep(300);await t2(X,V,'429',L,'после возврата T2');X.ok('0 GET',!(await gets(V,h)).length&&!srv(X,h))});
// Доп.: прошедший срок на экране, когда документ остановлен по другой причине.
for(const [src,k] of [['R','403'],['R','timeout'],['S','403'],['S','timeout'],['S','200']])add('EX-'+src+'-'+k,async X=>{const V=await X.open(),h=src==='R'?await R(X,V,{ra:'5',k}):await S14(X,V,k,ref(503,k==='200'?'2':'5'),'late');
 if(k==='200'){await X.at(h,2.2);await V.seq([[0,'refresh']]);await sleep(60);X.fact('при ожидании',(await V.ui()).status);await relS(X,V);await sleep(1500);const u=await V.ui();X.ok('Доп.: после ответов 200 статус не пишет «жду статусы»',!/жду статусы/.test(u.status),{status:u.status,radar:u.radar});await V.seq([[0,'auto']]);X.ok('явный старт живой',await X.until(V.live,3000));return}
 await X.at(h,1);await(src==='R'?relR:relS)(X,V);X.fact('сразу',(await V.ui()).status);await X.at(h,10);const u=await V.ui();X.fact('радар',u.radar);const d=dl(u.status);X.ok('Доп.: прошедший срок не закрывает другую причину',!(typeof d==='number'&&d<wall()),u.status.slice(0,100));await V.seq([[0,'refresh']]);await sleep(300);X.fact('«Обновить»: JS GET, статус',[(await gets(V,h)).length,(await V.ui()).status])});
add('EX-store',async X=>{const V=await X.open(),h=await R(X,V,{ra:'2',k:'200'});await fault(V,'quota');X.G.go();await fault(V,'setget');await V.seq([[0,'refresh']]);await X.at(h,4);const u=await V.ui();const d=dl(u.status);X.fact('экран',{status:u.status,radar:u.radar,warn:await V.js(WARN)});X.ok('Доп.: прошедший срок не закрывает отказ хранилища',!(typeof d==='number'&&d<wall()))});
add('RG-own503',async X=>{const V=await X.open();let n=0;X.S.plan=g=>isKl(g)&&!n++?{...ref(503,'2'),delay:100}:null;await V.seq([[0,'refresh']]);await sleep(300);const z=(await V.P()).find(x=>x.js===503).end,u=await V.ui();X.ok('свой 503: цены нет, причина своя, автообновление ждёт',!u.price&&!u.open&&/HTTP 503/.test(u.status)&&u.auto==='Пауза',[u.status,u.feed]);await X.at(z,19.5);X.ok('0 GET до 20 с',!(await gets(V,z)).length);await X.at(z,22);X.ok('сам вернулся, статус пуст',await V.live()&&!(await V.ui()).status,(await gets(V,z))[0])});
// Добавлено после первого прогона: «Включить рынок» при локальных 20 с и выбор другой монеты во время запрета.
add('AD-auto',async X=>{const V=await X.open(),h=await S14(X,V,'429',ref(503,'5'),'cur');await X.at(h,1);const L=await relS(X,V),w=until('429',L.head);await V.seq([[0,'auto']]);await sleep(80);const u=await V.ui();X.ok('«Включить рынок» показывает T2, а не «повтор через»',same(dl(u.status),w)&&!/повтор через/.test(u.feed),{status:u.status,feed:u.feed,auto:u.auto});await X.at(h,23);const v=await V.ui();X.fact('через 23 с',{status:v.status,feed:v.feed,auto:v.auto});X.ok('0 GET',!(await gets(V,h)).length&&!srv(X,h))});
add('AD-eth',async X=>{const V=await X.open(),h=await R(X,V,{k:'429'});await X.at(h,1);await relR(X,V);await V.seq([[0,'type=ETH'],[20,'enter']]);await sleep(80);const u=await V.ui();X.fact('ETH во время запрета',{head:u.head,feed:u.feed,status:u.status});X.ok('0 GET',!(await gets(V,h)).length&&!srv(X,h))});
```
