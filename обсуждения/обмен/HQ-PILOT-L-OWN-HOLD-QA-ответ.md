# HQ-PILOT-L-OWN-HOLD-QA · ответ

ID: HQ-PILOT-L-OWN-HOLD-QA · состояние: **answered** · 29.12.2026 · Светочка · [запрос №1225](https://github.com/myenotshop/Crypto/pull/1225)

Для Стаса — если биржа попросит график подождать, он теперь ждёт и включается сам, даже когда в этот момент работал радар. Частые нажатия его больше не выключают. Раньше срока программа ничего не отправила. Осталась одна заметная помеха: если во время ожидания хоть один запрос радара вернётся с обычным сбоем сервера, график выключится, и включать его надо вручную. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `aebd352579604c3a48fc12f1334f05e0c71fb687` |
| Кандидат L | `e3d01233719feccb911a966fe76ebe4ad9b12b16`, 115/115 файлов `screener/radar` совпали с Git blobs |
| HTML L | сборка `chart-fixture1160.cjs`, SHA256 `23dd74ff390b3c1d69d077ad0c7005a0fe712eaa9597cd03e19e1de39544cc9e`, совпал с заданным |
| Контроль J | `beb3fa989fd323844ef055ed3a982115e64aa5ac`, 112/112, HTML `8448ef54082c7f7127eb81e5403c80ef92929da35e123dcadd9298040f113d32` |
| Браузер | Chrome for Testing 159.0.8154.112, `--headless=new`, Node 22.24.0, Linux, `file://`, HTTPS loopback |

## Вывод

Строки 1–7 QA J на L не повторились. Обхода срока не нашла. Строку 1 ниже стоит исправить до приёмки: возврат после своего 503 работает, только если все ожидающие ответы радара нормальные. Решение за Людочкой.

| Прогон | Случаев | PASS | FAIL |
|---|---|---|---|
| L, HTTP/2, новая матрица | 103 | 363 | 32 в 20 случаях, строки 1–4 и одинаковая запись соседа |
| L, HTTP/2, прежние случаи QA J | 43 | 153 | 0 |
| L, HTTP/1.1, решающие случаи | 25 | 81 | 2 в 2 случаях, строки 3 и 4 |
| J, HTTP/2, контроль | 29 | 76 | 38 в 18 случаях, один из них не доведён до конца |

| № | Расхождение на L | Прогонов с FAIL | На J | Вес |
|---|---|---|---|---|
| 1 | Свой 503 со сроком, затем поздняя 500, 503 без срока или 503 `0` радара: график выключен | 18 из 18, в том числе 6 из 6 при одной 500 из 14 | выключается раньше, уже от своего 503 | средний |
| 2 | Свой 503, пока прежний отменённый запрос графика ещё без ответа: график выключен | 6 из 6 | так же, 2 из 2 | средний |
| 3 | Был отдельный срок соседа короче своего ожидания, а график всё равно включился сам | 12 из 12 | так же, 2 из 2 | малый, срок не нарушен |
| 4 | «Общая пауза завершена · график требует явного запуска» остаётся, когда сосед получил новый срок | 8 из 8 | так же, 1 из 1 | малый |

**1. Поздний сбой радара.** Внешнего срока нет, но график выключается и для `Retry-After` 2, и для 30.

- Причина: собственный срок помечает ожидающие запросы радара как связанные с запретом (`boundToPause`). `radarLateTemporary(bound)` видит пометку и вызывает `stopFeed`. При 503 `0` ещё раньше `remember` сбрасывает `ownLease`.
- При настоящем сбое ошибки получают и график, и радар, поэтому случай обычный.
- Предложение, не проверено: если действует только собственный срок, поздняя 5xx без срока лишь продлевает `retryAt`, как в K. Поздние 429, 403, обрыв и 503 со сроком должны выключать по-прежнему, сейчас это так.

**2. Прежний запрос.** Запрос графика ждёт ответа, через 1,1 с выбран другой интервал, новый запрос получает 503 `2`. После записи срока старый запрос тоже считается связанным, `graphHeadersPending()` даёт «да», и `ownOnly` отвечает «нет». Это рядом с поздними 5xx в пути, которые исправляет Людочка. Кандидата M я не проверяла.

**3. Короткий срок соседа.** Два разных пути.

- Событие доставлено, запись не появилась: у графика срок 30 с, соседняя вкладка через 0,9 с получает 503 `6`. `remember` выходит до записи, потому что известный срок больше. В первой вкладке график возвращается после своих 30 с. FAIL 5 из 5, из них один по HTTP/1.1. При подавленном событии так же, 2 из 2.
- Событие `storage` искусственно подавлено, срок соседа 6 или 12 с, местный 20 с: автовозврат после местного срока, 5 из 5. Без подавления такого не видела.
- Ни в одном случае запрос не ушёл раньше большего срока. Внутри одной вкладки такой же короткий поздний срок радара график выключает, то есть правило разное. Нужно решение Людочки, что считать верным.

**4. Надпись.** Срок 4 с закончился, затем соседняя вкладка получила 30 с. Над графиком «завершена», у радара верное «Пауза до». Нажатие «Обновить» исправляет надпись, запроса нет. Причина: `reconcileGraphNotice` после общего срока стирает владельца надписи.

## Таблица проверок L, HTTP/2

Время от заголовка своего 503 в странице. «0» — ни вызова `fetch`, ни GET на сервере по этим вызовам. Срок — больший из `Retry-After` и местных 20 с.

| Сценарий | Границы | Получено | Итог |
|---|---|---|---|
| Свой 503 `2`, `5`, `30`; радар работает или остановлен кнопкой; ждут 14 или 1 ответ | нажатия внутри срока, затем 200 | включён, 0 до срока, один цикл последнего интервала | PASS, 12 случаев |
| Срок прошёл, а 14 статусов ещё ждут | затем 200; 500; 503 `5`; 403; тайм-аут | 0 до статусов; 200 — возврат; 500 — возврат ещё через 20 с; остальное — выключен | PASS, 5 случаев |
| Свой 503 `2` и `30`, затем радар 503 `2`, 503 `40`, 429, 403, обрыв | 4,5 с после большего срока; при 429 — после своего | выключен, не ожил | PASS, 10 случаев |
| То же, радар 500, 503 без срока, 503 `0` | все 14 или одна 500 | выключен | FAIL 1 |
| Частые «Обновить», интервал, скрытие и возврат, вперемешку | до 819 нажатий за срок `2` или `30` | выключений 0, возврат через 2,0–24,3 мс после срока | PASS, 8 случаев |
| Сосед получил срок раньше своего ответа: меньше, больше, намного больше | событие есть и подавлено | выключен, 0 до большего срока | PASS, 6 случаев |
| Сосед позже: больше, намного больше, равный срок с другой записью | событие есть и подавлено | то же, затем нужен явный запуск | PASS, 6 случаев |
| Сосед позже, срок меньше | событие есть и подавлено | вернулся сам, но не раньше большего срока | FAIL 3 |
| Сосед записал полностью одинаковую запись | один срок | вернулся сам после срока, отличить её нельзя | граница, FAIL по моему критерию |
| Свой 429, 418, 403, обрыв, 429 со скрытым сроком | ещё 26 с | выключен, причина названа | PASS, 5 случаев |
| Сбой записи, пустая запись, сбой чтения до и после ответа | один раз, ещё 27 с | выключен, предупреждение осталось | PASS, 4 случая |
| Пауза, архив, монета, ползунок, «назад» внутри срока `2` и `30` | 4 с после срока | 0, вид прежний | PASS, 10 случаев |
| «Пауза» → «Включить» внутри срока 30 с | весь срок | не вооружён, нужен явный запуск | PASS |
| Скрыта до конца срока, возврат через 23 с | — | один цикл | PASS |
| Часы страницы на ±5 с и ±0,9 с | `2` и `30` | выключений нет; при 30 с и часах назад запуск позже на сдвиг | PASS, 8 случаев |
| Остановлен, затем монета, ползунок, «назад»; новый срок и окончание | 5 → 130 с; 4 с | новый срок показан, прошедшего нет | PASS, 7 случаев QA J |
| Архив, снимок, неверная монета, пауза при сроке соседа и радара | во время и после | статус, источник, свечи прежние | PASS, 12 случаев |
| Ступени 40 и 80 с, поздняя 500 радара, один статус из 14, поздняя 5xx графика, разовый запрос | QA J, строки 4–7 | показан верный остаток, окончание названо, разовый один раз | PASS |

## Гонка часов, строка 2 QA J

- L: 60 своих 503 по одной, 960 нажатий, 0 выключений. Ещё 56 ответов сериями до восьми нажатий, 0.
- J в этом же прогоне: 20 ответов, 379 нажатий, 2 выключения, на 150-й и 524-й мс. При сплошных нажатиях за один срок 30 с J тоже не выключился, поэтому такие серии сами по себе исправление не доказывают.

## Вызовы и GET

- По HTTP/1.1 запрос графика отправлен до радара и получил 503 `2`, когда радар ждал 14 ответов. Новых вызовов радара после этого 0, но сервер принял ещё 9 GET, вызванных раньше. По HTTP/2 таких 0. Это очередь браузера из 6 соединений.
- Возврат графика по HTTP/1.1 в этом случае через 3,8 мс после срока.

## Как проверяла

- [Критерии](#критерии-до-чтения-кода) записаны в 04:43:47 UTC, до чтения кода L, SHA256 `a52c3ab21004ef111e00e0e30dd4ab9f1353c916ae6e0594e3a66386a415145e`. Заранее знала ASK, итог K и свои ответы №1213, №1218, №1223.
- `chart-own-hold1218.cjs` не открывала и не запускала. Из итога K знала его счёт 82/82.
- [Гипотезы](#гипотезы-после-чтения-до-запуска) записаны до первого запуска, SHA256 `34c7b3f19a3268c43c9507f9063b5ca306488a9c56bfc3e7cae81568cd6d23db`. HL1–HL10 подтвердились; HL2 — только при искусственно подавленном событии. В HL7 оговорка: при `2` перевод назад на 5 с запуск не задержал.
- Исправила ошибки своего стенда. Счёт 0 захватывал разрешённый запуск радара, второй срок соседа не отправлялся, мои же нажатия запускали график после 403, статус «HTTP 403» не считался причиной, к одинаковой записи прибавлялись 5 мс. Затронутые случаи повторены, в таблицу вошёл первый исправный прогон.
- После первых результатов добавила случай «одна 500 из 14» и случаи `LH`.
- Каждый сценарий с FAIL в строках 1–4 на L выполнен не менее двух раз. Повторы к таблице прогонов не прибавлены. Сборку по инструкции ниже проверила отдельным прогоном, FAIL те же. Большинство PASS получено один раз.
- Прогоны 04:46–04:57 UTC 29.12.2026, до 26 браузеров одновременно. Скрытие вкладки настоящее. Часы подменялись только в случаях `LT`.

## NOT RUN

- По HTTP/1.1 — запрос графика, отправленный после 14 запросов радара: он не выходит из очереди соединений.
- Поздние статусы радара дольше 7 с: программа сама прерывает такие запросы. Случай «срок прошёл, статусы ждут» получен только запуском радара внутри местного срока.
- Скрытый от страницы `Retry-After` при 503 неотличим от его отсутствия: через 20 с график отправил запрос, хотя сервер назвал 30. На J так же. Это граница, а не проверка.
- Кандидат M, поздние 5xx в пути, матрица K, предложенные исправления.
- Живой Binance, 451, К4, частота H2, Windows, телефон, архив владельца, Л1, большой перевод часов, сон компьютера, `Retry-After` в виде даты. Расход подписки из запуска не виден.

PASS здесь не означает готовность продукта.

## Стенд и воспроизведение

Сеть только `lo`, `fapi.binance.com` направлен на `127.0.0.1`. `lib.cjs`, `cdp.cjs`, `qa.cjs` взять из блоков [ответа №1213](https://github.com/myenotshop/Crypto/blob/5a318d3ded3daa895c25a344cccbf77347c0592e/обсуждения/обмен/HQ-PILOT-I-RADAR-WAIT-QA-ответ.md), `j.js` — из [ответа №1218](https://github.com/myenotshop/Crypto/blob/de822e3740ffe531b5eac4b47fcdc43fd4f99bc9/обсуждения/обмен/HQ-PILOT-J-EFFECTIVE-GUARD-QA-ответ.md), `l.js` ниже. Всё в одну папку. Нужны Linux, `unshare`, Python 3, `openssl`, Chrome в `/opt/pw-browsers/chromium`.

```sh
git worktree add --detach L e3d01233719feccb911a966fe76ebe4ad9b12b16
node L/screener/radar/chart-fixture1160.cjs L/screener/radar "$PWD/fixL"
openssl req -x509 -newkey rsa:2048 -nodes -keyout k.pem -out c.pem -days 30 -subj /CN=fapi.binance.com -addext subjectAltName=DNS:fapi.binance.com
{ sed '/^(async()=>{$/,$d' qa.cjs | sed "s#'file://'+HTML)#'file://'+HTML,X.extra||'')#"; cat j.js l.js; sed -n '/^(async()=>{$/,$p' qa.cjs | sed 's/sleep(220000)/sleep(520000)/; s/full-4|again/hidden|ladder|race|second/g'; } > qal.cjs
q(){ unshare -rn python3 -c 'import socket,fcntl,struct,os,sys
s=socket.socket();fcntl.ioctl(s,0x8914,struct.pack("16sH14x",b"lo",65));s.close();os.execvp(sys.argv[1],sys.argv[1:])' node qal.cjs "$PWD/fixL/Enot-SYNTHETIC.html" "$1" "$2" "$3.json" "$4"; }
q h2 6 s1 '^(LB-s2-50|LB1-)'        # строка 1
q h2 2 s2 '^LI-'                    # строка 2
q h2 4 s3 '^(LP-after-less|LQ-)'    # строка 3
q h2 3 s4 '^LW-'                    # строка 4
q h2 7 all '^L[A-Z]1?-'             # вся новая матрица
```

Имена: `LA` свой 503 при радаре, `LS` статусы позже срока, `LB` поздний радар, `LC` нажатия, `LP` и `LQ` сосед, `LF` другие отказы и хранилище, `LM` ручные действия, `LI` прежний запрос, `LT` часы, `LW` надпись, `LV` явный вид, `LH` запрос раньше радара.

### Критерии до чтения кода

```text
2026-12-29T04:43:47Z
Критерии по тексту ASK, до чтения кода L, его diff и теста own-hold1218. Известны заранее: ASK №1225, итог K, свои ответы №1213/№1218/№1223 (в них строки 1–3 QA J).
T = срок своего ответа графика, P = местный срок ступени, S = внешний срок, E = max действующих. dispatch = вызов fetch() страницы; GET на сервере отдельно.
A. Свой 503 RA 2/5/30 при ожидающем радаре (радар включён / остановлен кнопкой; ждут 14 или 1)
A1 график остаётся включён; A2 0 dispatch графика до max(T,P) И до заголовков всех ожидающих статусов; A3 затем сам, один цикл, последний выбор, живая цена.
A4 если последний статус приходит позже срока — запуск только после него; если это отказ со сроком/403/обрыв — график выключен и не оживает.
B. Гонка часов: частые «Обновить», смена интервала, скрытие/возврат внутри своего срока: 0 выключений, 0 dispatch до срока, после срока один возврат последнего интервала. J на той же серии выключается.
C. Внешний срок (настоящая соседняя вкладка) меньше, равен, больше своего; пришёл до, после своего 503, и без события storage/broadcast, если стенд позволяет:
C1 разрешение на отправку: 0 dispatch до E всегда. C2 принадлежность: наличие отдельного внешнего срока останавливает график, автовозврата нет даже если он короче или равен своему (равный срок чужого ответа не должен считаться своим).
C3 старт внутри внешнего срока не вооружает авто; после E нужен явный запуск.
C4 429/418 своего запроса, 403, скрытый Retry-After, обрыв, сбой чтения/записи хранилища: выключен, не оживает.
C5 ручная пауза, архив, ввод монеты, скрытие до/внутри своего срока: 0 dispatch, не оживает (скрытие — до возврата).
D. Небольшой перевод часов страницы (Date) вперёд и назад при своём сроке: 0 dispatch раньше срока по монотонным часам и по стенным; не раньше большего; выключение без внешнего срока = FAIL.
E. Надпись остановленного графика: после sym/range/prev новый более длинный срок показан, прошедший срок не показан как действующий, окончание названо. Архив, сохранённый снимок, неверная монета: статус, источник, свечи, цена не переписаны.
E2 своя ступень 40/80 и поздняя 500 радара: показан остаток не меньше действующего. E3 «Поздний отказ сервера» после срока заменён. E4 разовый запрос: после срока над графиком нет «отложен», сам не выполняется, повторное нажатие даёт ровно один klines.
F. H1: те же решающие случаи; dispatch и GET из очереди раздельно.
Каждый FAIL — не менее 2 повторов с чистым профилем. Не повторять: матрицу K, свой поздний 5xx в пути (ведёт Людочка).
```

### Гипотезы после чтения, до запуска

```text
2026-12-29T04:45:21Z
Гипотезы после чтения diff K→L и собранного кода, до первого запуска. chart-own-hold1218.cjs не открывала (в diff увидела только имя и размер).
HL1 Свой 503 связывает ожидающие запросы радара (boundToPause). Их поздняя 500 -> radarLateTemporary(bound=true) -> график выключается, хотя внешнего срока нет.
HL2 Событие storage потеряно, срок соседа короче местных 20 с: такт снимает ownLease, но активный график не останавливает; после местного срока автовозврат. Раньше срока dispatch нет.
HL3 Настоящий 503 соседа с меньшим сроком, чем уже известный, не записывается (until<=cooldown -> return), событие не приходит: график сам вернётся после своего большего срока. В том же документе поздний короткий 503 радара выключает.
HL4 После «Общая пауза завершена · график требует явного запуска» владение надписью сброшено: новый внешний срок над остановленным графиком не покажется.
HL5 Свой 503, пока прежний отменённый запрос графика ещё без заголовков: graphHeadersPending -> canOwn=false -> график выключен.
HL6 Радар отвечает не позже 7 с, местный срок не меньше 20 с: «заголовки позже срока» возможны, только если радар запущен внутри местного срока после RA.
HL7 Перевод часов на ±5 с: вперёд держит monoUntil; назад — запуск позже на величину сдвига; выключения нет.
HL8 Гонка часов строки 2 QA J устранена: сравнения двух таймеров больше нет.
HL9 «Пауза» → «Включить» внутри собственного срока RA30 не вооружает авто (аренда сброшена).
HL10 Равный срок соседа с другим at снимает аренду; полностью равная запись (тот же at) неотличима.
```

### l.js

```js
// ---------- L: свой срок, внешний срок, часы, надпись остановленного графика
{
for(const n of [1,6,12,40])K['s'+n]=R(503,n);
const till=t=>sleep(Math.max(0,t-wall())),kl=a=>a.filter(x=>x.p==='klines');
const NOEV="addEventListener('storage',e=>{(window.__ev=window.__ev||[]).push(e.key);e.stopImmediatePropagation()},true)";
const CLK="{const D=Date;window.__off=0;window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+window.__off)}static now(){return D.now()+window.__off}}}";
const reason=u=>/HTTP 403|Пауза до|неизвест|недоступно|завершена|не менее|жду статусы/.test(u.status);
// E: конец срока в стенных мс. auto: сам вернулся один раз; иначе 0 до E+5 с
const early=async(X,V,from,E,name='0 dispatch и GET графика до срока')=>{const g=await V.g(from),ids=new Set(g.map(x=>x.id));return X.ok(name,!g.some(x=>x.t<E)&&!X.S.log.some(z=>ids.has(z.id)&&z.t<E),g.map(x=>[x.p,r1(x.t-E)]))};
const back=async(X,V,from,E,{tf='1m',lim=900}={})=>{await till(E+Math.max(2600,lim+1700));await early(X,V,from,E);const k=kl(await V.g(from)),u=await V.ui();X.fact('первый dispatch, мс от срока',(await V.g(from))[0]&&r1((await V.g(from))[0].t-E));X.ok('сам вернулся, один цикл, последний интервал, живой',k.length===1&&k[0].t-E<lim&&k[0].tf===tf&&u.on&&!!u.price&&u.open,{k:k.map(x=>[x.tf,r1(x.t-E)]),on:u.on,feed:u.feed,status:u.status});X.err(await V.log())};
const dead=async(X,V,from,E,{start=true,name='0 dispatch, сам не ожил'}={})=>{const s=await V.ui();X.ok('выключен, цены нет, причина названа',!s.on&&!s.price&&reason(s),s);await till(E+4500);await X.zero(V,from,wall()-from,name);const c=await ex(X,'после сроков',V);if(start){X.ok('назван явный запуск',/явного запуска/.test(c.status),c.status);await X.start(V)}X.err(await V.log())};
// свой 503 при радаре. m: run14 run1 stop14 stop1
const ownRadar=async(X,V,k,m)=>{const stop=m.startsWith('stop'),one=m.endsWith('1')&&!m.endsWith('14');await X.radar(V);
 if(one&&!stop){for(let i=0;i<60;i++){if(X.S.held.length>1){const n=X.S.held.length-1,q=X.S.held.splice(0,n);q.forEach(x=>x.go('200'))}await sleep(60);if((await V.log()).f.filter(x=>x.who==='radar'&&x.p==='klines'&&x.sym!=='BTCUSDT').length>=L.ALTS.length&&X.S.held.length===1)break}}
 own(X,k,{delay:stop?1300:60});await V.act('ref');if(stop){if(!await X.until(async()=>kl(await V.g(0)).at(-1).h===undefined))throw Error('нет klines');await sleep(80);if(one){const q=X.S.held.splice(0,X.S.held.length-1);V.t0=await V.act('run');q.forEach(x=>x.go('200'))}else V.t0=await V.act('run')}
 const h=await hAt(X,V,503);if(!h)throw Error('нет своего 503');await sleep(150);const p=(await V.log()).f.filter(x=>x.who==='radar'&&!x.h).length;X.fact('ждут статусов радара',p);if(p!==(one?1:14))throw Error('ждут '+p);return h};
for(const n of [2,5,30])for(const m of ['run14','run1','stop14','stop1'])add('LA-s'+n+'-'+m,async X=>{const V=await X.open();const h=await ownRadar(X,V,'s'+n,m),E=h+Math.max(20,n)*1000;const u=await ex(X,'сразу',V);X.ok('включён',u.on,u);await V.seq([[0,'ref'],[200,'tf:15m'],[200,'ref']]);await sleep(1200);X.ok('0 dispatch, пока ждём',!(await V.g(h)).length);await X.rel('200',20);await X.done(V);await sleep(300);X.ok('после статусов включён',(await V.ui()).on,await V.ui());await back(X,V,h,E,{tf:'15m'})});
// статусы радара после своего срока: радар запущен внутри местного срока, остановлен перед концом
for(const k of ['200','500','s5','403','never'])add('LS-late-'+k,async X=>{const V=await X.open();own(X,'s2');await V.act('ref');const h=await hAt(X,V,503),E=h+20000;await till(h+15200);await X.radar(V);await till(E-700);V.t0=await V.act('run');await till(E+1300);const u=await ex(X,'срок прошёл, статусы ждут',V);X.ok('0 dispatch до заголовков',!(await V.g(h)).length);X.ok('включён, ждёт',u.on&&/жду статусы/.test(u.status+u.feed),u);const t=wall();if(k!=='never')await X.rel(k);const e=await X.done(V);
 if(k==='200')await back(X,V,h,e);else if(k==='500')await back(X,V,h,Math.max(...(await V.log()).f.filter(x=>x.s===500).map(x=>x.h))+20000);else{await sleep(200);await dead(X,V,V.t0,e+6000,{start:k==='s5'})}});
// свой срок + поздние статусы радара
for(const n of [2,30])for(const k of ['500','503n','503z','s2','s40','429','403','net'])add('LB-s'+n+'-'+k,async X=>{const V=await X.open();const h=await ownRadar(X,V,'s'+n,'run14'),E=h+Math.max(20,n)*1000;X.ok('включён до ответа радара',(await V.ui()).on);await sleep(700);await X.rel(k,5);const e=await X.done(V);await sleep(250);const u=await ex(X,'после ответа радара',V);
 if(['500','503n','503z'].includes(k)){X.ok('внешнего срока нет, намерение сохранено',u.on,[u.feed,u.status]);await till(Math.max(E,e+20000)+2500);await early(X,V,h,Math.max(E,e+20000));const c=await ex(X,'через 2,5 с после всех сроков',V);X.ok('вернулся сам',c.on&&!!c.price,[c.feed,c.status])}else await dead(X,V,h,k==='s40'?e+40000:E,{start:['s2','s40'].includes(k)})});
// частые нажатия весь срок
for(const n of [2,30])for(const q of ['ref','tf','vis','mix'])add('LC-s'+n+'-'+q,async X=>{const V=await X.open();own(X,'s'+n);await V.act('ref');const h=await hAt(X,V,503),E=h+Math.max(20,n)*1000;let c=0,tf='1m',off=null;while(wall()<E-150&&!off){const a=q==='mix'?['ref','tf','vis'][c%3]:q;if(a==='ref')await V.act('ref');else if(a==='tf'){tf=['5m','15m','1h','4h'][c%4];await V.act('tf:'+tf)}else{await V.p.hide();await sleep(35);await V.p.show();await sleep(35)}c++;const u=await V.ui();if(!u.on)off=[c,r1(u.t-h),u.feed,u.status];await sleep(31)}X.fact('нажатий',c);X.ok('ни разу не выключился',!off,off);await back(X,V,h,E,{tf,lim:1600})});
// сосед. ev: событие доходит / нет
const peerCase=(n,{ra,p,when,ev=true,write})=>add('LP-'+n,async X=>{const V=await (async()=>{if(!ev)X.extra=NOEV;const v=await X.open();X.extra='';return v})(),W=await X.open('b',[]);const da=defer(),db=defer();let na=0,nb=0;X.S.gp=g=>g.p!=='klines'||g.radar?null:g.id[0]==='a'&&!na++?{gate:da}:g.id[0]==='b'&&!nb++?{gate:db}:null;await W.act('ref');await V.act('ref');await X.until(async()=>na&&nb);await sleep(100);let h,s,S;
 const other=async()=>{if(write){const l=await V.js("Object.entries(localStorage).filter(([k])=>k.startsWith('enot-radar-pause-v1:'))[0]"),o=JSON.parse(l[1]);S=write==='same'?o.until:o.until;s=await W.js("(()=>{localStorage.setItem("+JSON.stringify(l[0])+","+JSON.stringify(JSON.stringify(write==='same'?o:{at:o.at+7,until:o.until,http:503}))+");return performance.timeOrigin+performance.now()})()")}else{db.go(K[p]);s=await hAt(X,W,503);S=s+ +K[p].h['retry-after']*1000}};
 if(when==='before'){await other();await sleep(400);X.fact('график до своего ответа',(await V.ui()).feed);da.go(K['s'+ra]);h=await hAt(X,V,503)}else{da.go(K['s'+ra]);h=await hAt(X,V,503);await sleep(900);X.ok('до соседа включён',(await V.ui()).on);await other()}
 if(!h||!s)throw Error('нет ответов '+[h,s]);await sleep(1500);const E=Math.max(h+Math.max(20,ra)*1000,S);X.fact('сосед раньше/позже своего срока, мс',r1(S-h-ra*1000));X.fact('записей срока',await V.js("Object.keys(localStorage).filter(k=>k.startsWith('enot-radar-pause-v1:')).length"));X.fact('подавлено событий',await V.js('(window.__ev||[]).length'));const u=await ex(X,'через 1,5 с',V);X.fact('включён через 1,5 с',u.on);
 await till(Math.min(S,E)-400);if(wall()<S){await V.act('ref');await sleep(80);X.fact('после «Обновить» внутри внешнего срока',(await V.ui()).feed)}
 await till(E+5000);await early(X,V,Math.max(h,s),E,'РАЗРЕШЕНИЕ: 0 dispatch до большего срока');const g=await V.g(Math.max(h,s)),c=await ex(X,'после всех сроков',V);X.ok('ПРИНАДЛЕЖНОСТЬ: чужой срок был, сам не возобновился',!g.length&&!c.on,{dispatch:g.map(x=>[x.p,r1(x.t-E)]),feed:c.feed,status:c.status});if(!c.on)await X.start(V)});
for(const when of ['before','after'])for(const [t,ra,p] of [['less',30,'s6'],['more',5,'s10'],['much',5,'s40']]){peerCase(when+'-'+t,{ra,p,when});peerCase(when+'-'+t+'-noev',{ra,p,when,ev:false})}
peerCase('after-equal',{ra:30,when:'after',write:'eq'});peerCase('after-equal-noev',{ra:30,when:'after',write:'eq',ev:false});peerCase('after-identical',{ra:30,when:'after',write:'same'});
// то же без нажатия внутри срока: короткий внешний, событие потеряно
for(const p of ['s6','s12'])add('LQ-noev-'+p+'-noclick',async X=>{X.extra=NOEV;const V=await X.open();X.extra='';const W=await X.open('b',[]);const d=defer();let na=0,nb=0;X.S.gp=g=>g.p!=='klines'?null:g.id[0]==='a'&&!na++?K.s2:g.id[0]==='b'&&!nb++?{gate:d}:null;await W.act('ref');await V.act('ref');const h=await hAt(X,V,503);await sleep(3000);d.go(K[p]);const s=await hAt(X,W,503);if(!s)throw Error('нет соседа');const E=Math.max(h+20000,s+ +K[p].h['retry-after']*1000);await sleep(2500);await ex(X,'через 2,5 с',V);await till(E+4500);await early(X,V,h,E,'РАЗРЕШЕНИЕ: 0 dispatch до большего срока');const g=await V.g(h),c=await ex(X,'после',V);X.fact('подавлено событий',await V.js('(window.__ev||[]).length'));X.ok('ПРИНАДЛЕЖНОСТЬ: сам не возобновился',!g.length&&!c.on,{dispatch:g.map(x=>[x.p,r1(x.t-E)]),feed:c.feed})});
// другие отказы и сбои хранилища при своём ответе
for(const k of ['429','418','403','429u','503u','net'])add('LF-own-'+k,async X=>{const V=await X.open();own(X,k);await V.act('ref');const h=await hAt(X,V,k==='net'?'TypeError':K[k].status);if(!h)throw Error('нет отказа');await sleep(200);await ex(X,'сразу',V);if(k==='503u'){await till(h+23000);await ex(X,'срок сервера 30 с скрыт, через 23 с',V);X.fact('dispatch, мс от отказа',(await V.g(h)).map(x=>r1(x.t-h)));return}if(!['403','net'].includes(k))await V.seq([[0,'ref'],[300,'tf:15m'],[300,'auto']]);await sleep(100);await dead(X,V,h,h+22000,{start:false})});
for(const [n,f,at] of [['set',"{m:['set'],once:true}",'before'],['noop',"{m:['noop'],once:true}",'before'],['get',"{m:['get'],once:true}",'after'],['get-resp',"{m:['get'],once:true}",'before']])add('LF-fault-'+n,async X=>{const V=await X.open();own(X,'s2',{delay:500});await V.act('ref');if(at==='before'){await X.until(async()=>kl(await V.g(0)).at(-1).h===undefined);await V.js('window.__fault='+f)}const h=await hAt(X,V,503);await sleep(200);if(at==='after'){X.ok('до сбоя включён',(await V.ui()).on);await V.js('window.__fault='+f);await V.act('ref')}await sleep(1300);const u=await ex(X,'после сбоя',V);X.fact('сбоев',(await V.log()).st.length);X.ok('предупреждение',!!u.warn,u);await dead(X,V,h,h+23000,{start:false})});
// ручные действия внутри своего срока
const slide=V=>V.js("(()=>{const r=document.querySelector('#swRange');r.value=r.max-3;r.dispatchEvent(new Event('input',{bubbles:true}))})()");
for(const [n,f] of [['pause',V=>V.act('auto')],['archive',V=>V.act('arc')],['symbol',V=>V.act('sym:ETH')],['range',slide],['prev',V=>V.js("document.querySelector('#swPrev').click()")]])for(const ra of [2,30])add('LM-'+n+'-s'+ra,async X=>{const V=await X.open();own(X,'s'+ra);await V.act('ref');const h=await hAt(X,V,503),E=h+Math.max(20,ra)*1000;await sleep(3000);await f(V);await sleep(80);const a=await V.ui();await till(E+4000);await X.zero(V,h,wall()-h);const b=await ex(X,'после',V);X.ok('вид прежний',!b.on&&a.feed===b.feed&&a.status===b.status&&a.head===b.head,[a,b])});
add('LM-restart-inside',async X=>{const V=await X.open();own(X,'s30');await V.act('ref');const h=await hAt(X,V,503);await sleep(1500);await V.seq([[0,'auto'],[1200,'auto']]);await sleep(200);const u=await ex(X,'пауза и старт внутри срока',V);X.ok('не вооружён',!u.on);await dead(X,V,h,h+30000)});
add('LM-hide-over',async X=>{const V=await X.open();own(X,'s2');await V.act('ref');const h=await hAt(X,V,503);await sleep(1500);await V.p.hide();await till(h+23000);X.ok('скрыта: 0 dispatch',!(await V.g(h)).length);const t=wall();await V.p.show();await sleep(2500);const k=kl(await V.g(h));X.ok('возврат: один цикл',k.length===1&&(await V.ui()).on&&!!(await V.ui()).price,k)});
// прежний отменённый запрос графика ещё без заголовков
for(const k of ['200','500'])add('LI-older-'+k,async X=>{const V=await X.open();const d=defer();let n=0;X.S.gp=g=>g.p!=='klines'?null:!n++?{gate:d}:n===2?{...K.s2,delay:60}:null;await V.act('ref');await X.until(async()=>n>0);await sleep(1100);const t=await V.act('tf:15m');const h=await hAt(X,V,503);if(!h)throw Error('нет 503');await sleep(200);const u=await ex(X,'свой 503, прежний запрос ждёт',V);X.ok('включён',u.on,[u.feed,u.status]);await sleep(500);d.go(K[k]);const e=await X.until(async()=>(await V.log()).f.filter(x=>x.who==='graph'&&x.p==='klines').at(-2).h);await sleep(300);await ex(X,'прежний ответил '+k,V);const E=h+20000;await till(E+3500);await early(X,V,h,E);const c=await ex(X,'после срока',V);X.ok('вернулся сам',c.on&&!!c.price,[c.feed,c.status])});
// перевод часов страницы
for(const n of [2,30])for(const o of [5000,-5000,900,-900])add('LT-s'+n+'-'+o,async X=>{X.extra=CLK;const V=await X.open();X.extra='';own(X,'s'+n);await V.act('ref');const h=await hAt(X,V,503),E=h+Math.max(20,n)*1000;const c=await V.js('(()=>{const a=Date.now();window.__off='+o+';return Date.now()-a})()');X.fact('сдвиг Date, мс',c);await V.seq([[300,'ref'],[300,'tf:15m'],[1500,'ref']]);X.ok('включён',(await V.ui()).on,await V.ui());const W=Math.max(E,h+n*1000-o);await till(W+3000);const g=await V.g(h),u=await V.ui();X.fact('dispatch, мс от срока по монотонным',g.map(x=>r1(x.t-E)));X.ok('0 до срока по обоим часам',!g.some(x=>x.t<W-2),g.map(x=>r1(x.t-W)));X.ok('сам вернулся',kl(g).length===1&&u.on&&!!u.price&&kl(g)[0].tf==='15m',[u.feed,u.status])});
// новый внешний срок уже после надписи об окончании
for(const m of ['none','sym','prev'])add('LW-after-expiry-'+m,async X=>{const V=await X.open(),W=await X.open('b',[]),W2=await X.open('c',[]);const d=defer();let n=0;X.S.gp=g=>g.p==='klines'&&!g.radar&&g.id[0]==='c'&&!n++?{gate:d}:g.id[0]==='b'&&g.p==='klines'?K.s4:null;await W2.act('ref');await X.until(async()=>n>0);const t0=wall();await W.act('ref');const p=await hAt(X,W,503,t0);if(!p)throw Error('нет первого');await sleep(200);if(m==='sym')await V.act('sym:ETH');if(m==='prev')await V.js("document.querySelector('#swPrev').click()");await till(p+6500);const a=await ex(X,'срок 1 окончен',V);X.ok('окончание названо',/завершена/.test(a.status),a.status);d.go(K.s30);const h=await hAt(X,W2,503);if(!h)throw Error('нет второго');await sleep(2500);const b=await ex(X,'идёт срок 2',V);X.ok('надпись графика не говорит «завершена» внутри нового срока',!/завершена/.test(b.status),[b.status,b.radar]);const q=await V.act('ref');await sleep(200);await ex(X,'после «Обновить»',V);X.ok('0 dispatch внутри срока 2',!(await V.g(q)).length)});
// своя вкладка остановлена, явный вид; сосед даёт срок
for(const [n,s] of [['archive',[[0,'arc']]],['cache',[[0,'auto'],[100,'tf:5m']]],['badsym',[[0,'sym:@@'],[80,'ref']]],['pause',[[0,'auto']]]])add('LV-'+n,async X=>{const V=await X.open(),W=await X.open('b',[]);await V.seq(s);await sleep(200);const a=await V.ui(),c0=await V.js("document.querySelector('#swCanvas').innerHTML");const p=await peer(X,W,'s4');await sleep(1500);const b=await V.ui();await till(p+7000);const c=await ex(X,'после срока соседа',V);for(const [q,z] of [['во время',b],['после',c]])X.ok('вид прежний, '+q,a.feed===z.feed&&a.status===z.status&&a.head===z.head&&a.meta===z.meta&&!z.on&&!z.price,[a,z]);X.ok('свечи те же',c0===await V.js("document.querySelector('#swCanvas').innerHTML"));await X.zero(V,p,wall()-p)});
// запрос графика отправлен раньше радара: годится и для HTTP/1.1
for(const k of ['200','429'])add('LH-inflight-then-radar-'+k,async X=>{const V=await X.open();const d=defer();let n=0;X.S.gp=g=>g.p==='klines'&&!g.radar&&!n++?{gate:d}:null;await V.act('ref');await X.until(async()=>n>0);await X.radar(V);d.go(K.s2);const h=await hAt(X,V,503),E=h+20000;await sleep(400);X.ok('включён',(await V.ui()).on,await V.ui());X.fact('ждут статусов радара',(await V.log()).f.filter(x=>x.who==='radar'&&!x.h).length);await sleep(600);await X.rel(k,5);await X.done(V);await X.queued(V,h);X.ok('0 новых dispatch радара после своего 503',!(await V.log()).f.some(x=>x.who==='radar'&&x.t>h));if(k==='200')await back(X,V,h,E);else await dead(X,V,h,E,{start:false})});
// одна поздняя 500 из 14, остальные 200
for(const n of [2,30])for(let i=1;i<=2;i++)add('LB1-s'+n+'-one500-'+i,async X=>{const V=await X.open();const h=await ownRadar(X,V,'s'+n,'run14'),E=h+Math.max(20,n)*1000;await sleep(500);await X.rel('500',0,1);await sleep(100);await X.rel('200',5);const e=await X.done(V);await sleep(250);const u=await ex(X,'после',V);X.ok('внешнего срока нет, намерение сохранено',u.on,[u.feed,u.status]);await till(Math.max(E,e+20000)+2500);await early(X,V,h,Math.max(E,e+20000)-600);const c=await V.ui();X.ok('вернулся сам',c.on&&!!c.price,[c.feed,c.status])});
}
```
