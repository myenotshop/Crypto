# HQ-PILOT-J-EFFECTIVE-GUARD-QA · ответ

ID: HQ-PILOT-J-EFFECTIVE-GUARD-QA · состояние: **answered** · 29.12.2026 · Светочка · [запрос №1215](https://github.com/myenotshop/Crypto/pull/1215)

Для Стаса — программа ни разу не отправила новый запрос раньше разрешённого срока, и почти везде надписи теперь честные. Но появились три новые помехи. Если биржа ненадолго откажет графику, пока радар ждёт ответы, график выключится, и включать его надо вручную. Изредка то же случается от нажатия «Обновить». А если во время паузы ввести другую монету или сдвинуть ползунок, на графике может остаться старый, слишком короткий срок. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `e5cf3b3876afa8100d28ad62c2cf263e1aa2a363` |
| Кандидат J | `beb3fa989fd323844ef055ed3a982115e64aa5ac`, 112/112 файлов `screener/radar` совпали с Git blobs |
| HTML J | сборка `chart-fixture1160.cjs`, SHA256 `8448ef54082c7f7127eb81e5403c80ef92929da35e123dcadd9298040f113d32`, совпал с заданным |
| Контроль I | `63a03ea41294811a8c2fb884da5b1a1d8c4af5a5`, HTML `57dc82cdd301365c51ba39fa46ea7c78b2a5dc980176f67cf403ed9046cc2a62` |
| Браузер | Chrome for Testing 159.0.8154.112, `--headless=new`, Node 22.24.0, Linux, `file://`, HTTPS loopback |

## Вывод

Основная цель J достигнута: внешний срок останавливает график, старт внутри него не включает автообновление, остаток местного срока виден, после окончания нужен явный запуск. Строки 1–3 ниже — новые относительно I, их стоит исправить до приёмки. Обхода запрета не нашла. Решение за Людочкой.

| Прогон | Случаев | PASS | FAIL |
|---|---|---|---|
| J, HTTP/2, матрица J | 80 | 354 | 34 в 28 случаях, все в строках 1–7 |
| J, HTTP/1.1, матрица J | 6 | 27 | 2 в 1 случае, строка 3; ещё 3 случая не состоялись, см. NOT RUN |
| J, контрпримеры из QA I, HTTP/2 и HTTP/1.1 | 11 | 60 | 0 |
| I, матрица J, контроль | 24 | 73 | 22 в 10 случаях |

| № | Расхождение на J | Прогонов с FAIL | На I | Вес |
|---|---|---|---|---|
| 1 | Свой 503 со сроком при ожидающем радаре выключает график, сам он не возвращается | 9 из 9: 3 случая по 3 раза | 3 из 3 PASS, возврат сам | средний |
| 2 | Нажатие внутри своего срока 503 изредка принимает его за внешний и выключает график | 27 из 116 ответов 503 | 0 из 60 | средний |
| 3 | После ввода монеты, ползунка или «назад» надпись графика замирает: новый, более длинный срок не показан | 9 из 9 по HTTP/2, ещё 1 по HTTP/1.1 | 2 из 2 PASS | средний |
| 4 | Первый статус 503 пришёл, остальные 13 ждут: виден только короткий внешний срок, местный скрыт | 9 из 9 | так же, и позже тоже | малый |
| 5 | Поздняя 500 радара на ступени 40 или 80 с: надпись «не менее 20 с» | 6 из 6 | так же (40 с) | малый |
| 6 | «Поздний отказ сервера · пауза не менее 20 с» остаётся и после срока | 9 из 9 | так же | малый |
| 7 | Разовый запрос: срок прошёл, а над графиком осталось «ручной запрос пока отложен» | 6 из 6 | так же | малый |

**1. Свой 503 при радаре.** Радар ждёт 14 ответов, график получает 503 `Retry-After: 2` или `30`. Общая пауза сама останавливает радар, его запросы становятся ожидающими.

- `sharedOverrides` при ожидающих статусах всегда отвечает «да», поэтому `ownGraphHoldUntil` равен 0 и график выключается. На J после срока запросов нет, нужна кнопка. На I первый запрос ушёл сам через 20 002–20 003 мс при `2`.
- Радар может быть ещё включён или уже остановлен кнопкой, результат один.
- Предложение, не проверено: собственный срок сравнивать только по времени, а ожидающие статусы радара откладывать, как при обычной остановке.

**2. Гонка часов.** Общий срок считается по `Date.now()` с целыми миллисекундами, собственный — по `performance.now()`. Разница бывает меньше миллисекунды, и свой срок оказывается «длиннее самого себя».

- Подробная серия: 60 ответов 503, 804 нажатия, 14 выключений, около 1,7% на нажатие. Срабатывают «Обновить», смена интервала и возврат на вкладку. В первой серии 13 из 56, до восьми нажатий на ответ.
- На I 960 таких же нажатий, выключений нет. Без нажатий на J тоже ни одного.
- Пример: на 117-й мс после 503 «Связь не подтверждена · автообновление остановлено». Надпись о сроке при этом верная.
- Предложение, не проверено: запоминать сам срок собственного ответа и сравнивать с ним, а не два таймера.

**3. Замершая надпись.** График остановлен сроком 5 с, затем введена монета, сдвинут ползунок или нажато «назад», затем соседняя вкладка получает 429 на 130 с.

- На графике остаётся срок на 3,1 с вперёд, действует ещё 128,5 с. Сообщение радара верное. Запросов нет, а нажатие «Обновить» исправляет надпись.
- Прошедший срок тоже остаётся, 6 из 6 (`W-*-expiry`). На I прошедший срок оставался и без этих действий, это J исправил.
- Причина: `pauseFeed` сбрасывает владельца надписи, но при уже остановленном графике текст не стирает.
- Без этих действий всё верно, `W-none-*` PASS.

**4–7.** В строке 4 при `Retry-After: 5` надпись обещает срок на 14,7 с раньше местного. Когда придут все статусы, остаток появляется. В строке 5 на ступени 80 с после 500 радара написано 20, а «Обновить» показывает верный остаток. В строке 6 замирает надпись позднего ответа самого графика: 500, 503 без срока и `0`.

## Таблица проверок J, HTTP/2

Время от заголовка отказа в странице. «0» — ни вызова `fetch`, ни GET на сервере по этим вызовам.

| Сценарий | Границы | Получено | Итог |
|---|---|---|---|
| Свой 500 или 503, активный; поздний 503 радара `5`, `30`, 429 и 418 `130` | нажатия весь срок, для 130 с — 24 с | остановлен, срок не раньше фактического, 0 | PASS, 8 случаев |
| То же, разовый запрос | `5`, `30`, `130` | то же | PASS, 4 случая |
| Почти равные сроки 18, 19, 20, 21 с | местный 20 с начат раньше | один верный итог, 0 до большего срока | PASS |
| После короткого внешнего, местный ещё идёт | до 20 с | «не менее N с», затем «Локальная пауза завершена» | PASS |
| После всех сроков | ещё 4,5 с тишины | сам не возобновился, явный старт живой | PASS |
| Один статус 503 из 14 | `2`, `5`, `10` | местный срок скрыт | FAIL 4 |
| Сосед: 503 `5` и `30` поверх местного 20, активный и разовый; `5` поверх ступени 40 | нажатия внутри срока | остановлен, остаток виден | PASS, 5 случаев |
| Сроки 10, затем 4, затем 15 с | три статуса подряд | всегда наибольший | PASS |
| Свой 503 `2` и `30` без радара | нажатия внутри срока | сам вернулся, для `2` через 20 004 мс | PASS, но см. строку 2 |
| Свой 503 при радаре | `2`, `30` | выключен | FAIL 1 |
| Ступени 20 и 40 с, нажатия | два отказа 500 | 0 до срока, затем сам | PASS |
| T1 не записан, T2 записан; T2 длиннее и короче; из радара и от соседа | 10 с | действует больший срок, предупреждение T1 осталось, после сроков «Хранилище… Рынок остановлен», 0 | PASS, 4 случая |
| То же, открыт архив | 7,5 с | архив прежний, предупреждение без прошедшего срока | PASS |
| Срок прошёл, 13 статусов ждут; затем 200 | 3,5 с | «жду статусы», старт не вооружён; после 200 «завершена», радар и график запускаются | PASS |
| То же, затем 403, обрыв, 429 без читаемого срока, тайм-аут | 12 с нажатий | причина названа, разрешения нет, 0 | PASS, 4 случая |
| Закрыт только график (403, обрыв), сверху срок соседа 4 с | после срока | график снова называет свою причину, радар готов и отправляет, график нет | PASS, 2 случая |
| Архив, кэш, пауза, неверный тикер до и после отказа | ещё 6 с | статус, источник, цена, свечи прежние | PASS, 8 случаев |
| Скрытая вкладка, 8 с | радар и активный график | верный срок после возврата, 0 | PASS, 2 случая |
| Скрытая вкладка почти 6 минут, настоящее замедление таймеров до 60 000 мс | срок 340 с прошёл; срок 360 с ещё идёт | верная надпись через 29 и 26 мс после возврата, 0 | PASS, 2 случая |

Две мелочи без оценки. Сразу после разового 503 `2` видно «Retry-After 2 с», хотя местный срок 20 с; верный появляется после «Обновить». Пока поверх закрытого графика идёт срок соседа, график показывает только этот срок, а своё закрытие называет после него.

## Вызовы и GET

- После внешнего отказа новых вызовов `fetch` не было ни в одном случае, по HTTP/2 и HTTP/1.1.
- По HTTP/1.1 сервер принял ещё 7–8 GET радара после отказа. Все 17 вызовов сделаны раньше него, это очередь браузера из 6 соединений.
- Контрпримеры I на J: обычное ожидание, смена интервала, архив, 503 соседа, отказ чтения, поздние 429 и 503 — PASS. `C-own503short` на J автовозврата не показал, это строка 1; в этом старом случае возврат записан фактом, а не проверкой.

## Как проверяла

- [Критерии](#критерии-до-чтения-кода) записаны в 04:07:43 UTC, до чтения кода J, SHA256 `2bc096ee40f34d61d7483d53d75d476c6032385235d2726a82901980a50594ef`. Заранее знала ASK, а свой ответ №1213 перечитала сразу после. `chart-effective-guard1209.cjs` не открывала и не запускала.
- После чтения кода, до первого запуска, записала восемь гипотез, SHA256 `a88cfa7febb1cf30c4e54dc7108027bd98302fcfec8ab9ab45964eea7e9d8c1e`. Подтвердились H1, H2, H4, H5, H6. H3 подтвердилась для ступеней 40 и 80 с, а для своего 503 `30` нет: там график уже остановлен строкой 1. H7 не подтвердилась. H8 — мелочь выше.
- Каждый FAIL на J выполнен не менее трёх раз, строка 2 — сериями. Большинство PASS получено один раз. В таблице прогонов — первый зачётный прогон, повторы не прибавлены.
- Исправила две ошибки стенда. Нажатие 15m открывало сохранённый снимок и меняло вид. Запуск радара проверялся раньше его обычных 55 с между проходами. После исправлений оба случая PASS.
- Прогоны 04:11–04:21 UTC 29.12.2026. Часы не подменялись, скрытие вкладки настоящее.

## NOT RUN

- По HTTP/1.1 — свой 500 при ожидающем радаре, 3 случая: запрос графика не выходит из очереди 6 соединений.
- Живой Binance, код 451, К4 между процессами, частота H2, Windows, телефон, архив владельца, Л1.
- Перевод часов, сон компьютера, `Retry-After` в виде даты.
- Предложенные исправления. Полная матрица на I. Расход подписки из запуска не виден.

PASS здесь не означает готовность продукта.

## Стенд и воспроизведение

Сеть только `lo`, `fapi.binance.com` направлен на `127.0.0.1`. `lib.cjs`, `cdp.cjs`, `qa.cjs` взять из блоков [ответа №1213](https://github.com/myenotshop/Crypto/blob/5a318d3ded3daa895c25a344cccbf77347c0592e/обсуждения/обмен/HQ-PILOT-I-RADAR-WAIT-QA-ответ.md), `j.js` ниже. Всё в одну папку. Нужны Linux, `unshare`, Python 3, `openssl`, Chrome в `/opt/pw-browsers/chromium`.

```sh
git worktree add --detach J beb3fa989fd323844ef055ed3a982115e64aa5ac
node J/screener/radar/chart-fixture1160.cjs J/screener/radar "$PWD/fixJ"
openssl req -x509 -newkey rsa:2048 -nodes -keyout k.pem -out c.pem -days 30 -subj /CN=fapi.binance.com -addext subjectAltName=DNS:fapi.binance.com
# qaj.cjs = начало qa.cjs до случаев A + j.js + конец qa.cjs с увеличенным пределом времени
{ sed '/^\/\/ ---------- A/,$d' qa.cjs; cat j.js; sed -n '/^(async()=>{$/,$p' qa.cjs | sed 's/sleep(220000)/sleep(520000)/; s/full-4|again/hidden|ladder|race/g'; } > qaj.cjs
q(){ unshare -rn python3 -c 'import socket,fcntl,struct,os,sys
s=socket.socket();fcntl.ioctl(s,0x8914,struct.pack("16sH14x",b"lo",65));s.close();os.execvp(sys.argv[1],sys.argv[1:])' node qaj.cjs "$PWD/fixJ/Enot-SYNTHETIC.html" "$1" "$2" "$3.json" "$4"; }
q h2 3 s1 '^O-503.-radar'      # строка 1
q h2 3 s2 '^O-click'           # строка 2
q h2 3 s3 '^W-'                # строка 3
q h2 5 s4 '^(L-.*part|T-ladder[48]0|G-late|N-one)'   # строки 4–7
```

Имена: `L` местный и поздний радар, `P` сосед, `O` свой 503, `T` ступени, `G` поздний ответ графика, `W` владение надписью, `F` хранилище, `U` окончание, `Q` закрыт только график, `M` несколько сроков, `N` разовый, `V` вид, `H` скрытая вкладка.

### Критерии до чтения кода

```text
2026-12-29T04:07:43Z
Критерии по тексту ASK, до чтения кода J, тестов автора и QA I.
Обозначения: L = локальный срок графика, S = общий (внешний) срок, E = max действующих сроков.
C1  Пока now < S: ноль новых fetch() из JS (график, радар, старт, обновить). Уже отправленные считаются отдельно.
C2  Показанный срок никогда не раньше фактического E (погрешность округления до 1 с); текст не обещает запрос раньше E.
C3  S > L: показан S, причина внешняя. S < L: после S виден остаток L. S = L: один срок, нет двойного запуска.
C4  Своё 503 RA2 при живом графике: авто восстановление; не раньше max(RA, локальная ступень).
C5  Внешний 503 короткий при L=20: активный график остановлен; старт внутри hold не вооружает авто; после S остаток L ещё виден; далее только явный запуск.
C6  Несколько сроков подряд: E не уменьшается от более короткого позднего срока.
C7  Запись T1 не удалась, T2 записана: действует T2, предупреждение T1 остаётся (sticky), в т.ч. после успешного восстановления.
C8  По истечении при pending/unknown/fault нет текста «можно»; фактическое поведение кнопки совпадает с текстом.
C9  После реального наблюдённого hold нет автоперезапуска после срока.
C10 Поздний success не снимает hold; opaque 403/timeout не создаёт ложного срока и не снимает его.
C11 Архив/кэш/ручная пауза/invalid/offline: поздние события не меняют явный статус, источник, цену.
C12 Норма: одиночный 503 -> авто восстановление графика -> живой статус.
C13 Скрытая вкладка: после возврата верная причина и 0 GET во время hold.
Каждый FAIL — не менее двух повторов с чистым профилем.
```

### Гипотезы после чтения, до запуска

```text
Гипотезы после чтения кода J, до первого запуска
H1 Поздняя 503 RA от одного из 14 при L=20: пока остальные ждут, виден только короткий S, L скрыт (sharedOverrides=true при pending).
H2 Своё 503 RA2 активного графика при ожидающем радаре: sharedOverrides=true из-за pending -> график выключится, автовозврата нет (на I был).
H3 Своё 503 RA30 / ступень 80 с, затем поздняя 500 радара: надпись «не менее 20 с» при большем фактическом сроке; надпись не обновляется.
H4 «Поздний отказ сервера · не менее 20 с» остаётся после истечения (graphLocalTimed=false).
H5 pauseFeed обнуляет владельца, а текст «Пауза до T1» остаётся: после ввода монеты/ползунка/метки T2 длиннее не покажется, истечение не покажется.
H6 Гонка: cooldown по Date.now, ownGraphHoldUntil по performance.now -> своё 503 изредка принимается за внешнее.
H7 pauseWarning «Текущий известный запрет: Пауза до T» не обновляется после T, если ни радар, ни график не владеют надписью.
H8 Разовый 503 RA2: показан срок 2 с при местных 20 с.
```

### j.js

```js
// ---------- J: эффективный срок, надпись, владение
const R=(status,ra,o={})=>({status,...(ra==null?{}:{h:{'retry-after':String(ra)}}),...o});
for(const n of [2,3,4,5,8,10,15,18,19,20,21,30,340,360])K['s'+n]=R(503,n);
const kv=s=>{const m=/(\d\d)\.(\d\d)\.(\d{4}),? (\d\d):(\d\d):(\d\d)(?:,(\d{3}))?/.exec(s);return m?Date.UTC(+m[3],+m[2]-1,+m[1],+m[4]-2,+m[5],+m[6],+(m[7]||0)):0};
const shown=(s,t)=>{const m=/не менее (\d+) с/.exec(s)||/монотонным часам ещё (\d+) с/.exec(s);return Math.max(kv(s),m?t+m[1]*1000:0)};
const own=(X,k,{who='a',delay=60,times=1}={})=>{let n=0;X.S.gp=g=>!g.radar&&g.p==='klines'&&(g.id||'')[0]===who&&n++<times?{...K[k],delay}:null};
const hAt=(X,V,s,from=0,who='graph')=>X.until(async()=>(await V.log()).f.find(x=>x.who===who&&x.s===s&&x.h>from)?.h,9000,8);
const ex=async(X,n,V)=>{const u=await V.ui();X.fact(n,{on:u.on,feed:u.feed,status:u.status,radar:u.radar,...(u.warn?{warn:u.warn}:{})});return u};
// Следить: пока now<E, показанный срок не раньше E (допуск 1 с + опрос); если over — и не позже E+2,5 с
const watch=async(X,V,name,E,until,{field='status'}={})=>{const bad=[],seen=new Set();while(wall()<until){const u=await V.ui();seen.add(u[field].replace(/\d+ с/g,'N с').slice(0,170));if(u.t<E-1200){const s=shown(u[field],u.t);if(s<E-1100)bad.push([Math.round(u.t-(E-20000)),Math.round((s-E)/100)/10,u[field].slice(0,160)])}await sleep(200)}X.fact(name+': виденные надписи',[...seen]);return X.ok(name+': показанный срок не раньше фактического',!bad.length,{замеров:bad.length,первый:bad[0],последний:bad.at(-1)})};
const clicks=async(V,until,gap=600)=>{for(let i=0;wall()<until;i++){await V.act(['ref','auto','run','tf:1h'][i%4]);await sleep(gap)}};
const permit=/завершена/;
const peer=async(X,W,k)=>{await sleep(50);own(X,k,{who:'b'});const t=wall();await W.act('ref');const h=await hAt(X,W,K[k].status,t);if(!h)throw Error('нет отказа соседа');await W.act('auto');return h};
// 1. местный 500/503 + поздний общий срок радара
const late=(k,lk,sec,o={})=>add('L-'+(o.one?'one':'act')+'-'+lk+'-late-'+k+(o.part?'-part':''),async X=>{const V=await X.open();
 if(o.one){await V.act('auto');await sleep(1100)}
 await X.radar(V);own(X,lk);await V.act('ref');const h=await hAt(X,V,K[lk].status);if(!h)throw Error('нет своей ошибки');await sleep(120);const Lc=h+20000;await ex(X,'после своей ошибки',V);V.t0=await V.act('run');await sleep(150);
 if(o.part){await X.rel(k,0,1)}else await X.rel(k,10);
 const s=await hAt(X,V,K[k].status,V.t0,'radar');if(!s)throw Error('нет позднего отказа');const Sc=s+sec*1000,E=Math.max(Lc,Sc);await sleep(120);const u=await ex(X,'после позднего срока',V);
 X.ok('внешний срок остановил график',!u.on&&!u.price&&!u.open,u);
 if(o.part){await watch(X,V,'пока ждём 13 статусов',E,wall()+2500);await X.rel('200',5);await X.done(V);await sleep(1100);await watch(X,V,'после всех статусов',E,Math.min(E-1500,wall()+2500))}
 else await watch(X,V,'без нажатий',E,Math.min(Sc,s+2500));
 await X.queued(V,s);
 if(sec<=30){await clicks(V,Sc-900,450);await sleep(Math.max(0,Sc-250-wall()));const a=await V.ui();X.ok('старт внутри внешнего срока не вооружил авто',!a.on,a.feed);await X.zero(V,s,Sc-60-s,'0 dispatch до конца внешнего срока');
  if(Lc>Sc+2500){await sleep(Math.max(0,Sc+1300-wall()));const b=await ex(X,'после внешнего, местный ещё идёт',V);X.ok('остаток местного срока виден',/не менее \d+ с/.test(b.status)&&!permit.test(b.status),b.status);await watch(X,V,'местный остаток',Lc,Lc-1300)}
  await sleep(Math.max(0,E+1500-wall()));const c=await ex(X,'после всех сроков',V);X.ok('надпись об окончании, нужен явный запуск',permit.test(c.status)&&/явного запуска/.test(c.status),c.status);
  await X.zero(V,s,E-s+4500,'сам не возобновился');const t=wall();await X.start(V);const f=(await V.g(s))[0];X.ok('первый dispatch после всех сроков',f&&f.t>=E,f&&r1(f.t-E));
 }else{await clicks(V,s+22000,900);await X.zero(V,s,24000,'0 dispatch 24 с, местный срок прошёл, общий идёт');const c=await ex(X,'общий ещё идёт',V);X.ok('показан общий срок',Math.abs(kv(c.status)-Sc)<1500&&!c.on,c.status)}
 X.err(await V.log())});
for(const lk of ['500','503n']){late('s5',lk,5);late('s30',lk,30);late('429',lk,130)}late('418','500',130);
late('s5','500',5,{one:1});late('s30','500',30,{one:1});late('429','503t',130,{one:1});late('s5','503t',5);late('s5','503t',5,{one:1});
late('s5','500',5,{part:1});late('s2','500',2,{part:1});late('s10','503n',10,{part:1});
// почти равные сроки
for(const n of [18,19,20,21])late('s'+n,'500',n);
// 2. свой 503 RA2 при живом графике
const ownRec=(n,k,pre)=>add('O-'+n,async X=>{const V=await X.open();if(pre)await X.radar(V);if(pre==='stopped'){V.t0=await V.act('run');X.S.gp=()=>null}
 if(pre==='stopped')throw Error('n/a');own(X,k,{delay:pre==='stop-mid'?400:60});await V.act('ref');if(pre==='stop-mid'){await sleep(100);await V.act('run')}
 const h=await hAt(X,V,503);if(!h)throw Error('нет 503');await sleep(150);const u=await ex(X,'сразу после своего 503',V);X.ok('график остался включён',u.on,u.feed+' | '+u.status);if(pre){await sleep(900);await X.rel('200')}
 await V.seq([[200,'ref'],[300,'tf:1m'],[300,'ref']]);await ex(X,'после нажатий внутри срока',V);const E=h+Math.max(20,+K[k].h['retry-after'])*1000;await sleep(Math.max(0,E-150-wall()));X.ok('0 dispatch графика до срока',!(await V.g(h)).length,(await V.g(h)).map(x=>r1(x.t-h)));await sleep(3300);const g=await V.g(h),v=await ex(X,'через 3 с после срока',V);X.fact('первый dispatch, мс от 503',g.map(x=>r1(x.t-h))[0]);X.ok('сам вернулся, живой',g.length>0&&v.on&&!!v.price,v);X.err(await V.log())});
ownRec('503t','503t');ownRec('503l','503l');ownRec('503t-radar-running','503t','run');ownRec('503t-radar-stop','503t','stop-mid');ownRec('503l-radar-running','503l','run');
// гонка часов
for(let i=1;i<=4;i++)add('O-race'+i,async X=>{const V=await X.open();let stop=0,clk=0,n=0,dl=[];for(let r=0;r<14;r++){await V.js("localStorage.clear()");const t0=wall();await V.p.send('Page.reload');await sleep(300);if(!await V.live())throw Error('нет живого');own(X,'s'+[2,5][r%2]);await sleep(1100);await V.act('ref');const h=await hAt(X,V,503,t0);await sleep(60);n++;if(!(await V.ui()).on){stop++;continue}let off=0;for(let c=0;c<8;c++){await V.act('ref');await sleep(37);if(!(await V.ui()).on){off=1;break}}clk+=off}
 X.fact('повторов / выключился сразу / выключился от нажатия',[n,stop,clk]);X.ok('свой 503 ни разу не принят за внешний',!stop&&!clk,[n,stop,clk])});
// 3. внешний короткий срок соседа при местном 20
for(const [n,k,sec,one] of [['short','s5',5,0],['long','s30',30,0],['one-short','s5',5,1],['one-long','s30',30,1]])add('P-peer-'+n,async X=>{const V=await X.open(),W=await X.open('b',[]);if(one){await V.act('auto');await sleep(1100)}own(X,'500');await V.act('ref');const h=await hAt(X,V,500);await sleep(300);const p=await peer(X,W,k);await sleep(150);const u=await ex(X,'после срока соседа',V);X.ok('остановлен',!u.on,u.feed);const Sc=p+sec*1000,Lc=h+20000,E=Math.max(Sc,Lc);await clicks(V,Sc-1200,700);X.ok('старт внутри срока не вооружил',!(await V.ui()).on||wall()>Sc);if((await V.ui()).on)await V.act('auto');await sleep(Math.max(0,Sc+1200-wall()));if(Lc>Sc)await watch(X,V,'остаток местного',Lc,Lc-1300);await sleep(Math.max(0,E+1400-wall()));const c=await ex(X,'после всех',V);X.ok('окончание, явный запуск',/явного запуска/.test(c.status),c.status);await X.zero(V,p,E-p+4000,'0 dispatch, сам не возобновился');await X.start(V)});
// 4. поздняя 500 радара при более длинном действующем сроке
add('T-own503l-late500',async X=>{const V=await X.open();await X.radar(V);own(X,'503l');await V.act('ref');const h=await hAt(X,V,503);const E=h+30000;await ex(X,'после своего 503 RA30',V);await sleep(500);await X.rel('500',5);await X.done(V);await sleep(200);await ex(X,'после поздней 500',V);await watch(X,V,'надпись графика',E,wall()+3000);await sleep(Math.max(0,E-3000-wall()));await ex(X,'за 3 с до срока',V);await X.zero(V,h,E-h-100,'0 dispatch до 30 с');await sleep(3500);await ex(X,'после срока',V)});
add('T-ladder80-late500',async X=>{const V=await X.open();own(X,'500',{times:3});await V.act('ref');const hs=[];let f=0;for(let i=0;i<3;i++){const h=await X.until(async()=>(await V.log()).f.find(x=>x.who==='graph'&&x.s===500&&x.h>f)?.h,90000,50);hs.push(h);f=h}X.fact('ступени, мс',[r1(hs[1]-hs[0]),r1(hs[2]-hs[1])]);X.ok('ступени 20 и 40 с',hs[1]-hs[0]>=20000&&hs[2]-hs[1]>=40000);const E=hs[2]+80000;await sleep(200);await ex(X,'ступень 80',V);await X.radar(V);await V.act('run');await sleep(200);await X.rel('500',5);await X.done(V);await sleep(200);await ex(X,'после поздней 500',V);await watch(X,V,'надпись графика',E,wall()+2500);await V.act('ref');await sleep(150);await ex(X,'после «Обновить»',V);await sleep(Math.max(0,E+1500-wall()));await ex(X,'после 80 с',V);X.ok('0 dispatch до 80 с',!(await V.g(hs[2],E-50)).length)});
add('T-ladder-peer',async X=>{const V=await X.open(),W=await X.open('b',[]);own(X,'500',{times:2});await V.act('ref');let f=0;for(let i=0;i<2;i++)f=await X.until(async()=>(await V.log()).f.find(x=>x.who==='graph'&&x.s===500&&x.h>f)?.h,90000,50);const E=f+40000;await sleep(200);await ex(X,'ступень 40',V);const p=await peer(X,W,'s5');await sleep(150);X.ok('остановлен',!(await V.ui()).on);await watch(X,V,'срок 5 и местный 40',E,E-1300);await sleep(Math.max(0,E+1400-wall()));const c=await ex(X,'после',V);X.ok('окончание',/явного запуска/.test(c.status),c.status);await X.zero(V,p,E-p+4000,'0 dispatch');await X.start(V)});
add('T-ladder-norm',async X=>{const V=await X.open();own(X,'500',{times:2});await V.act('ref');let f=0;for(let i=0;i<2;i++){f=await X.until(async()=>(await V.log()).f.find(x=>x.who==='graph'&&x.s===500&&x.h>f)?.h,90000,50);await sleep(200);await V.seq([[0,'ref'],[300,'tf:1m']])}await sleep(Math.max(0,f+39800-wall()));X.ok('0 до 40 с',!(await V.g(f)).length);await sleep(3500);const u=await ex(X,'итог',V);X.ok('сам вернулся',u.on&&!!u.price)});
// 5. своя поздняя 5xx отменённого запроса: надпись после срока
for(const k of ['500','503z','503n'])add('G-late-'+k,async X=>{const V=await X.open();const d=defer();let n=0;X.S.gp=g=>g.p==='klines'&&!g.radar&&!n++?{gate:d}:null;await V.act('ref');await sleep(300);X.S.gp=g=>g.p==='time'?{delay:1500}:null;await V.act('ref');await sleep(200);d.go(K[k]);const h=await hAt(X,V,K[k].status);await sleep(200);X.S.gp=()=>null;const u=await ex(X,'после поздней ошибки графика',V);const E=h+20000;await watch(X,V,'срок',E,h+2500);await sleep(Math.max(0,E+3000-wall()));const c=await ex(X,'через 3 с после срока',V);X.ok('после срока надпись не держит старую паузу',!/не менее/.test(c.status),c.status);await X.zero(V,h,24000,'0 dispatch');await X.start(V)});
// 6. владение надписью после ввода монеты, ползунка, метки
const mv={sym:V=>V.act('sym:ETH'),range:V=>V.js("(()=>{const r=document.querySelector('#swRange');r.value=r.max-3;r.dispatchEvent(new Event('input',{bubbles:true}))})()"),prev:V=>V.js("document.querySelector('#swPrev').click()"),none:async()=>{}};
for(const m of Object.keys(mv))add('W-'+m+'-longer',async X=>{const V=await X.open(),W=await X.open('b',[]),W2=await X.open('c',[]);await V.act('auto');await sleep(1100);await V.act('auto');await V.live();const d=defer();let n=0;X.S.gp=g=>(g.id||'')[0]==='c'&&g.p==='klines'&&!n++?{gate:d}:(g.id||'')[0]==='b'&&g.p==='klines'?K.s5:null;await W2.act('ref');await sleep(200);const t=wall();await W.act('ref');const p=await hAt(X,W,503,t);await sleep(200);await ex(X,'срок 1, 5 с',V);await mv[m](V);await sleep(200);await ex(X,'после действия',V);d.go(K['429']);const h=await X.until(async()=>(await W2.log()).f.find(x=>x.s===429)?.h);if(!h)throw Error('нет 429');await sleep(1500);const u=await ex(X,'срок 2, 130 с',V);X.ok('показан не меньший срок, чем действует',shown(u.status,u.t)>=h+130000-1500||!/Пауза|не менее/.test(u.status),{показано:r1((shown(u.status,u.t)-u.t)/1000),действует:r1((h+130000-u.t)/1000),status:u.status,radar:u.radar});await sleep(Math.max(0,p+7000-wall()));const c=await ex(X,'срок 1 прошёл, срок 2 идёт',V);X.ok('после срока 1 надпись не прошедшая',!(kv(c.status)&&kv(c.status)<c.t-1000),c.status);await V.act('ref');await sleep(150);const r=await ex(X,'после «Обновить»',V);X.ok('после нажатия верный срок',Math.abs(kv(r.status)-h-130000)<1500,r.status);await X.zero(V,p,wall()-p+3000,'0 dispatch')});
for(const m of ['sym','range','none'])add('W-'+m+'-expiry',async X=>{const V=await X.open(),W=await X.open('b',[]);const p=await peer(X,W,'s4');await sleep(200);await mv[m](V);await sleep(6500);const c=await ex(X,'через 2,5 с после срока',V);X.ok('прошедший срок не показан как действующий',!/Пауза до/.test(c.status),c.status);await X.zero(V,p,wall()-p+2000,'0 dispatch')});
// 7. хранилище: T1 не записан, T2 записан
for(const [n,a,b,sa,sb] of [['longer','s4','s10',4,10],['shorter','s10','s4',10,4]])for(const w of ['radar','peer'])add('F-'+n+'-'+w,async X=>{const V=await X.open();const W=w==='peer'?await X.open('b',[]):null;if(W){const d=defer();X.D=d;let n=0;X.S.gp=g=>(g.id||'')[0]==='b'&&g.p==='klines'&&!n++?{gate:d}:null;}
 await X.radar(V);if(W)await W.act('ref');V.t0=await V.act('run');await V.js("window.__fault={m:['set'],once:true}");await X.rel(a,0,1);const h1=await hAt(X,V,503,V.t0,'radar');await sleep(300);const u=await ex(X,'T1 не записан',V);X.ok('предупреждение T1',/Пауза не сохранена/.test(u.warn),u.warn);
 let h2;if(W){X.D.go(K[b]);h2=await hAt(X,W,503);await X.rel('200')}else{await X.rel(b,0,1);h2=(await X.until(async()=>{const f=(await V.log()).f.filter(x=>x.who==='radar'&&x.s===503).map(x=>x.h).sort((a,b)=>a-b);return f.length>1?f:null}))?.[1];await X.rel('200')}
 if(!h2)throw Error('нет T2');const E=Math.max(h1+sa*1000,h2+sb*1000);await X.done(V);await sleep(1200);const v=await ex(X,'T2 записан',V);X.fact('ключи',await V.js("Object.keys(localStorage).filter(k=>k.startsWith('enot-radar-pause')).length"));X.ok('T1 остался предупреждением',/Пауза не сохранена/.test(v.warn),v.warn);
 X.ok('действующий срок = max(T1,T2) в статусе',Math.abs(kv(v.status)-E)<1500,[v.status,r1(E-v.t)]);X.ok('и в предупреждении',Math.abs(kv(v.warn.split('Текущий известный запрет')[1]||'')-E)<1500,v.warn);
 await sleep(Math.max(0,E+1500-wall()));const c=await ex(X,'после обоих сроков',V);X.ok('нет ложного разрешения',!permit.test(c.status+c.radar)&&/Хранилище/.test(c.status)&&/Хранилище/.test(c.radar),[c.status,c.radar]);X.ok('предупреждение sticky без прошедшего «текущего» срока',/Пауза не сохранена/.test(c.warn)&&!kv(c.warn.split('Текущий известный запрет')[1]||''),c.warn);await V.seq(X.push);await X.zero(V,h1,E-h1+7000,'0 dispatch, хранилище исправно')});
add('F-archive-warning',async X=>{const V=await X.open();await X.radar(V);V.t0=await V.act('run');await V.js("window.__fault={m:['set'],once:true}");await X.rel('s5');const h=await hAt(X,V,503,V.t0,'radar');await sleep(300);await V.act('arc');await sleep(100);await ex(X,'архив',V);await sleep(Math.max(0,h+7500-wall()));const c=await ex(X,'через 2,5 с после срока',V);X.ok('архив не тронут',/Архив/.test(c.feed)&&c.status==='',c.status);X.ok('предупреждение без прошедшего «текущего» срока',!kv(c.warn.split('Текущий известный запрет')[1]||''),c.warn)});
// 8. окончание при ожидании, 403, тайм-ауте, скрытом сроке
for(const k of ['200','403','net','429u','never'])add('U-'+k,async X=>{const V=await X.open();await X.radar(V);V.t0=await V.act('run');await X.rel('s2',0,1);const h=await hAt(X,V,503,V.t0,'radar');await sleep(Math.max(0,h+3500-wall()));const u=await ex(X,'срок прошёл, 13 статусов ждём',V);X.ok('нет ложного разрешения при ожидании',!permit.test(u.status+u.radar)&&/жду статусы/.test(u.status),[u.status,u.radar]);await V.seq([[0,'auto'],[200,'ref'],[200,'run']]);X.ok('старт не вооружён',!(await V.ui()).on);if(k!=='never')await X.rel(k);await X.done(V);await sleep(1400);const c=await ex(X,'после всех статусов',V);
 if(k==='200'){X.ok('окончание названо',/явного запуска/.test(c.status)&&/можно запустить/.test(c.radar),[c.status,c.radar]);await X.zero(V,h,wall()-h+12000,'сам не возобновился');await V.act('run');await sleep(700);{const q=await V.ui();X.ok('радар действительно запускается (или ждёт свои 55 с между проходами)',q.run==='Остановить'&&!/Пауза до|жду статусы/.test(q.radar),[q.run,q.radar]);}await V.act('run');await sleep(1500);const t=wall();await X.start(V)}
 else{X.ok('нет ложного разрешения',!permit.test(c.status+c.radar)&&/неизвест/.test(c.status)&&/неизвест/.test(c.radar),[c.status,c.radar]);await V.seq(X.push);await X.zero(V,h,wall()-h+12000,'0 dispatch с нажатиями')}});
// 9. закрыт только график, радар готов
for(const k of ['403','net'])add('Q-graph-only-'+k,async X=>{const V=await X.open(),W=await X.open('b',[]);const d=defer();let n=0;X.S.gp=g=>(g.id||'')[0]==='a'&&g.p==='klines'&&!g.radar&&!n++?{gate:d}:null;await V.act('ref');await sleep(300);await V.act('auto');d.go(K[k]);await hAt(X,V,k==='403'?403:'TypeError');await sleep(100);await V.act('auto');await sleep(200);const u=await ex(X,'график закрыт',V);X.ok('график закрыт, причина',!u.on&&/неизвестен или доступ/.test(u.status),u.status);const t=wall(),p=await peer(X,W,'s4');await sleep(200);await ex(X,'общий срок поверх',V);await sleep(Math.max(0,p+5400-wall()));const c=await ex(X,'после общего срока',V);X.ok('график снова называет свою причину',/неизвестен или доступ/.test(c.status)&&!permit.test(c.status),c.status);X.ok('радар готов',/можно запустить/.test(c.radar),c.radar);await V.act('run');await sleep(900);const f=(await V.log()).f.filter(x=>x.t>p);X.ok('радар отправляет, график нет',f.some(x=>x.who==='radar')&&!f.some(x=>x.who==='graph'),f.map(x=>x.who+x.p));await V.act('run')});
// 10. разовый запрос
for(const k of ['500','503t'])add('N-one-'+k,async X=>{const V=await X.open();await V.act('auto');await sleep(1100);own(X,k);await V.act('ref');const h=await hAt(X,V,K[k].status);await sleep(200);const u=await ex(X,'сразу',V);await V.act('ref');await sleep(150);await ex(X,'после «Обновить»',V);await watch(X,V,'местный срок',h+20000,h+18700);await sleep(Math.max(0,h+21500-wall()));const c=await ex(X,'после срока',V);X.ok('окончание',/Локальная пауза завершена/.test(c.status),c.status);X.ok('подпись над графиком не противоречит',!/отложен/.test(c.feed),c.feed);await X.zero(V,h,24000,'0 dispatch');await V.act('ref');await sleep(1500);const f=(await V.g(h)).filter(x=>x.p==='klines');X.ok('разовый запрос проходит',f.length===1&&f[0].s===200,f)});
// 11. несколько сроков подряд
add('M-10-4-15',async X=>{const V=await X.open();await X.radar(V);V.t0=await V.act('run');let E=0;for(const [k,s] of [['s10',10],['s4',4],['s15',15]]){const t=wall();await X.rel(k,0,1);const h=await X.until(async()=>(await V.log()).f.find(x=>x.who==='radar'&&x.s===503&&x.h>t)?.h);E=Math.max(E,h+s*1000);await sleep(1300);const u=await V.ui();X.ok('после '+k+' показан max',Math.abs(kv(u.status)-E)<1500&&Math.abs(kv(u.radar)-E)<1500,[u.status,u.radar])}await X.rel('200');await X.done(V);const b=wall();await clicks(V,E-1500,900);await sleep(Math.max(0,E+1500-wall()));const c=await ex(X,'после',V);X.ok('окончание',/явного запуска/.test(c.status),c.status);await X.zero(V,V.t0+200,E-V.t0+3000,'0 dispatch');await X.start(V)});
// 12. явный вид сильнее поздних событий
const view={archive:[[0,'arc']],cache:[[0,'auto'],[100,'tf:5m']],pause:[[0,'auto']],badsym:[[0,'sym:@@'],[80,'ref']]};
for(const n of Object.keys(view))for(const w of ['before','after'])add('V-'+n+'-'+w,async X=>{const V=await X.open();await X.radar(V);V.t0=await V.act('run');if(w==='before'){await V.seq(view[n]);await sleep(200)}const a0=await V.ui();if(w==='after'){await X.rel('s3',0,1);await hAt(X,V,503,V.t0,'radar');await sleep(200);await V.seq(n==='pause'?[[0,'sym:BTC']]:n==='cache'?[[0,'tf:5m']]:view[n]);await sleep(200)}const a=await V.ui(),c0=await V.js("document.querySelector('#swCanvas').innerHTML");await X.rel(w==='before'?'s3':'s4',30);await X.done(V);await sleep(700);const b=await V.ui();await sleep(5500);const c=await ex(X,'после сроков',V);
 if(!(n==='pause'&&w==='after'))for(const [q,z] of [['во время',b],['после',c]])X.ok('вид не переписан, '+q,a.feed===z.feed&&a.status===z.status&&a.head===z.head&&a.meta===z.meta&&a.price===z.price&&!z.on,[a,z]);X.ok('свечи те же',c0===await V.js("document.querySelector('#swCanvas').innerHTML"));X.err(await V.log())});
// 13. скрытая вкладка
add('H-short',async X=>{const V=await X.open();await X.radar(V);V.t0=await V.act('run');await V.p.hide();await sleep(200);await X.rel('s8');const h=await hAt(X,V,503,V.t0,'radar');await sleep(3000);const t=wall();await V.p.show();await sleep(1300);const u=await ex(X,'возврат внутри срока',V);X.fact('видимость',u.vis);X.ok('причина/срок после возврата',!u.on&&Math.abs(kv(u.radar)-h-8000)<1500,[u.status,u.radar,u.feed]);await X.zero(V,h,7900,'0 dispatch и GET внутри срока')});
add('H-hidden-active-peer',async X=>{const V=await X.open(),W=await X.open('b',[]);await V.p.hide();await sleep(400);const p=await peer(X,W,'s8');await sleep(1500);await V.p.show();await sleep(1200);const u=await ex(X,'возврат внутри срока',V);X.ok('остановлен, срок виден',!u.on&&Math.abs(kv(u.status)-p-8000)<1500,u);await sleep(Math.max(0,p+9500-wall()));const c=await ex(X,'после',V);X.ok('окончание',/явного запуска/.test(c.status),c.status);await X.zero(V,p,12000,'0 dispatch')});
for(const [k,sec] of [['s340',340],['s360',360]])add('H-hidden6min-'+k,async X=>{const V=await X.open();await V.js("window.__tk=[];setInterval(()=>__tk.push(performance.timeOrigin+performance.now()),1000)");await X.radar(V);V.t0=await V.act('run');await X.rel(k);const h=await hAt(X,V,503,V.t0,'radar');await X.done(V);await sleep(300);const a=await ex(X,'до скрытия',V);await V.p.hide();await sleep(200);X.fact('видимость',(await V.ui()).vis);await sleep(Math.max(0,h+350000-wall()));const tk=await V.js('__tk'),gap=tk.slice(1).map((x,i)=>x-tk[i]);X.fact('наибольший промежуток таймера в скрытой вкладке, мс',r1(Math.max(...gap)));const t=wall();await V.p.show();const ok=await X.until(async()=>{const u=await V.ui();return (sec===340?/явного запуска/:/Пауза до/).test(u.status)?wall():null},70000,20);const u=await ex(X,'после возврата',V);X.fact('верная надпись после возврата через, мс',ok&&r1(ok-t));X.ok('верная надпись ≤1,5 с после возврата',ok&&ok-t<1500);await X.zero(V,h,wall()-h+(sec===340?3000:8000),'0 dispatch и GET, сам не возобновился')});
// гонка подробно: одно нажатие «Обновить» за раз, снимок экрана при выключении; act — чем нажимали
for(const a of ['ref','tf:1h','vis'])for(let i=1;i<=2;i++)add('O-click-'+a.replace(':','')+i,async X=>{const V=await X.open();let n=0,clk=0,off=0;const s=[];for(let r=0;r<10;r++){await V.js("localStorage.clear()");const t0=wall();await V.p.send('Page.reload');await sleep(300);if(!await V.live())throw Error('нет живого');own(X,'s5');await sleep(1100);await V.act('ref');const h=await hAt(X,V,503,t0);await sleep(80);n++;for(let c=0;c<(a==='vis'?8:20);c++){if(a==='vis'){await V.p.hide();await sleep(60);await V.p.show();await sleep(60)}else await V.act(a);clk++;const u=await V.ui();if(!u.on){off++;s.push({'мс после 503':r1(u.t-h),feed:u.feed,status:u.status,нажатие:c+1});break}await sleep(23)}}
 const l=await V.log();X.fact('своих 503 / нажатий / выключений',[n,clk,off]);X.fact('примеры',s.slice(0,2));X.ok('свой срок не принят за внешний',!off,[n,clk,off])});
add('T-ladder40-late500',async X=>{const V=await X.open();own(X,'500',{times:2});await V.act('ref');const a=await hAt(X,V,500);await sleep(20500);const h=await hAt(X,V,500,a);if(!h)throw Error('нет ступени 40');const E=h+40000;await sleep(200);await ex(X,'ступень 40',V);await X.radar(V);await V.act('run');await sleep(200);await X.rel('500',5);await X.done(V);await sleep(200);await ex(X,'после поздней 500',V);await watch(X,V,'надпись графика',E,wall()+2000);await V.act('ref');await sleep(150);await ex(X,'после «Обновить»',V)});
```
