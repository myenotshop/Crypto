# HQ-PILOT-M-LATE-OVERLAP-QA · ответ

ID: HQ-PILOT-M-LATE-OVERLAP-QA · состояние: **answered** · 29.12.2026 · Светочка · [запрос №1230](https://github.com/myenotshop/Crypto/pull/1230)

Для Стаса — если сервер дал сбой как раз во время обновления, график больше не выключается: он ждёт 20 секунд и сам возвращается с последним выбранным интервалом. Остановленный вручную график и архив сами не включаются. Осталась неверная надпись в одном редком случае. Если сервер не ответил вовсе или связь оборвалась, график по-прежнему закрывается до перезагрузки страницы. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `3af495f7d628963d3c5daa8dd64f3a2716f3774a` |
| Кандидат M | `7fd8db87f1cb08c58537b72a7d75bbc45e5337d1`, 116/116 файлов `screener/radar` совпали с Git blobs |
| HTML M | две сборки `chart-fixture1160.cjs`, обе SHA256 `fbddf88346f9bf355b8444bbe286577679bf7b68d80e04f2ea85984fbb210941`, совпал с заданным |
| Контроль L | `e3d01233719feccb911a966fe76ebe4ad9b12b16`, 115/115, HTML `23dd74ff390b3c1d69d077ad0c7005a0fe712eaa9597cd03e19e1de39544cc9e` |
| Разница L → M | только `chart-first.cjs` и новый `chart-late-overlap1223.cjs` |
| Браузер | Chrome for Testing 159, `--headless=new`, Node 22.24.0, Linux, `file://`, HTTPS loopback |

## Вывод

Строки 1 и 2 QA K на M не повторились ни в одном порядке ответов. Раннего запроса и оживления остановленного графика не нашла. Единственный FAIL — надпись после общего срока. Это та же причина, что в строке 4 QA L, которую исправляет Людочка, но с новым поводом. Решение о приёмке за ней.

| Прогон | Случаев | PASS | FAIL |
|---|---|---|---|
| M, HTTP/2, новая матрица | 184 | 1010 | 14 в 6 случаях, все строка 1 |
| M, HTTP/2, повтор с чистым профилем | 123 | 752 | 0 |
| M, HTTP/2, повтор строки 1 | 6 | 27 | 14 в 6 случаях |
| M, HTTP/2, другие коды, добавлено позже | 6 | 30 | 0 |
| M, HTTP/2, прежние случаи QA K вокруг её строк 1–3 | 13 | 41 | 0 |
| M, HTTP/1.1, решающие случаи | 20 | 115 | 0 |
| L, HTTP/2, контроль | 18 | 75 | 27 в 12 случаях |
| L, HTTP/2, повтор решающих | 7 | 23 | 17 в 7 случаях |

**1. «Общая пауза завершена · график требует явного запуска» остаётся внутри нового срока.** FAIL 12 из 12, на L так же, 1 из 1. Вес малый, лишних запросов нет.

- Соседняя вкладка дала срок 4 с, он закончился, надпись верная. Затем в этой же вкладке радар получает поздний отказ: 500, 503 без срока, 503 `0`, 503 `4`, 403 или одну 500 из 14.
- Через 1,3 с надпись всё ещё разрешает запуск. При временном отказе она не меняется все 20 с.
- После собственной «Локальная пауза завершена» те же шесть отказов показаны верно, 12 из 12.
- Причина: последняя ветка `reconcileGraphNotice` стирает владельца надписи, а новая проверка в `radarLateTemporary` требует `graphLocalNotice!==null`.
- Предложение, не проверено: сохранять владельца и для этой надписи. По коду это закрыло бы и поздний отказ радара, и новый срок соседа.

## Проверки M, HTTP/2

Время от заголовка последнего отказа в странице. «0» — ни вызова `fetch`, ни GET на сервере по этим вызовам.

| Сценарий | Границы | Получено | Итог |
|---|---|---|---|
| Поздние 500, 503 без срока, 503 `0`: все 9 пар, радар раньше и график раньше | второй отказ через 0,5–0,7 с | включён, 0 до 20 с от последнего отказа, один цикл последнего интервала | PASS, 18 случаев × 2 |
| Отказ графика между двумя отказами радара; одновременно; одна 500 из 14 в обоих порядках; отказ только у графика | 13 статусов ждут до 1,5 с | то же | PASS, 10 × 2 |
| Отказ в `/time` при радаре | 500 и 503 `0`, оба порядка | то же | PASS, 4 × 2 |
| Смена интервала без радара, поздний отказ старого `klines` или `/time` | новый интервал уже живой или ещё ждёт | то же | PASS, 12 × 2 |
| Два отменённых запроса графика, третий интервал ждёт | отказы через 2,2 с, оба порядка | срок от второго отказа, загружен третий | PASS, 6 × 2 |
| «Обновить», интервал, скрытие, «Пауза» → «Включить», вперемешку | 97–273 нажатия за срок | выключений 0, возврат через 2,4–5,3 мс после срока | PASS, 10 |
| Скрытая вкладка: возврат внутри срока и после | 6 и 24 с | 0 в скрытой, затем один цикл | PASS, 2 × 2 |
| «Пауза» → «Включить» до позднего отказа | 1,15 с | намерение сохранено | PASS, 1 × 2 |
| Радар запущен внутри срока графика, ответил уже после его конца | 21,7 с | 500 — ещё 20 с; 200 — сразу один цикл | PASS, 2 × 2 |
| Другие коды старого запроса | 501, 502, 504, 599 / 400, 404 | возврат / закрыт | PASS, 6 |
| Все ответы 500 со случайными задержками 80–400 мс | 30 повторов, своя 500 позже радара в 25 | включён 30 из 30 | PASS; на L выключен 5 из 5 |
| Случайные серии по 18 действий, ответы 200, 500, 503 | 30 серий, от 0 до 6 отказов в серии | включённость равна последнему нажатию, нет запроса ближе 20 с к отказу | PASS, 30 |

После отказа возврат на M начинался через 0,3–5,3 мс после срока, 124 замера. Цены до нового ответа не было.

### Не оживает

| Сценарий | Получено | Итог |
|---|---|---|
| Пауза, архив, ввод монеты, ползунок, сохранённый снимок — до, между и после поздних отказов | 0 ещё 4,5 с после срока, свечи и надписи прежние | PASS, 18 × 2 |
| Разовый снимок, отказ с радаром и без | назван невыполненным, остаток верный, сам не повторился, нажатие даёт один снимок | PASS, 2 × 2 |
| 503 `2`, 503 `30`, 429, 418, 403, обрыв, 429 со скрытым сроком, испорченный срок, тайм-аут 7 с — после отказа радара, графика и без радара | выключен с причиной, 0 после всех сроков; явный запуск работает только после 503 с известным сроком | PASS, 27 × 2 |
| Срок соседней вкладки 6 и 30 с, до и между отказами | выключен, 0 до большего срока, затем нужен явный запуск | PASS, 4 × 2 |
| Старый запрос был связан с прошедшим сроком соседа | 0, пока он ждёт; после его 500 новый местный срок | PASS, 1 × 2 |
| Однократный сбой чтения, записи, пустая и искажённая запись | закрыт, предупреждение видно | PASS, 8 × 2 |
| Архив и снимок открыты после завершённой местной паузы, затем поздние отказы радара | вид, статус и свечи прежние | PASS, 2 |

## HTTP/1.1

Смена интервала без радара, два отменённых запроса, оба порядка с радаром, 429, 403, надпись, пауза, архив и ввод монеты — PASS. Возврат через 0,5–4 мс после срока. После первого позднего отказа новых вызовов нет, но сервер принял ещё 8–9 GET, вызванных раньше. Это очередь браузера из 6 соединений, по HTTP/2 таких нет.

## Замечания без оценки

- **Тайм-аут или обрыв.** Если отменённый запрос графика не ответил 7 с или оборвался, график закрыт до перезагрузки страницы. Радар при этом не нужен. По ASK это сохранённое ограничение, но при настоящем сбое такое соседство с 500 вероятно. Стоит отдельно решить, нужна ли здесь перезагрузка.
- **Живой график гаснет от старого отказа.** Новый интервал уже показывал цену, затем старый запрос ответил 500 — цены нет 20 с, 12 из 12. Срок соблюдён, на L график выключался совсем.
- **Нет ступеней.** Сбой 105 с, интервал меняется при каждом запросе в пути: запросы идут парами примерно раз в 22 с. Ступени 40 и 80 с и остановка после четырёх ошибок не наступают, потому что поздние отказы их не увеличивают. Правило 20 с соблюдено.
- **Свой 503 `2` и одна поздняя 500 радара.** На M график выключен, как на L, 2 из 2. Это часть, которую ведёт Людочка.
- У включённого графика «не менее 20 с» не убывает до нажатия, как на K.
- Повторный поздний отказ *графика* после завершённой местной надписи получить нельзя: начало запроса стирает надпись. Проверен отказ радара.

## Как проверяла

- [Критерии](#критерии-до-чтения-кода) записаны в 05:03:24 UTC, до чтения кода M, SHA256 `bb76b59f3c30d2b5c1c915b4e4507ac07da43c5290acf5bfa11ab89b44b39b0e`. Заранее знала ASK, свои ответы №1213, №1218, №1223, №1228, итоги K и L, замысел M и счёт 92/92.
- [Гипотезы](#гипотезы-после-чтения-до-запуска) записаны в 05:06:57 UTC, до первого запуска, SHA256 `ffe3b0d624b3fa9c0f6183a12728fff643a2f29daf9b81fedcc1e36d464657aa`. Подтвердились все, кроме HM9: вторая вкладка уже знала больший срок и запись не создала, график остался включён.
- `chart-late-overlap1223.cjs` открыла в 05:21 UTC, после записи своей позиции. Затем запустила: M 92/92 на обеих сборках, L 60/92, как у автора. Это прогон в имитации страницы, в таблицу выше не входит.
- Исправила ошибки своего стенда: не задан отказ `s6`; лишний удержанный запрос; вместо нового запроса показывался сохранённый 15m; радар стартовал после 32-й секунды минуты и ждал её закрытия. Две части повтора остановил мой лимит времени, недостающие случаи догнаны. В таблицу вошёл первый исправный прогон.
- По одному разу на M выполнены нажатия, серии, случайные задержки, долгий сбой, другие коды и архив в последней строке. HTTP/1.1 — один раз, оба порядка с радаром по два.
- Прогоны 05:07–05:21 UTC 29.12.2026, до 27 браузеров одновременно, процессор свободен более чем на 80%. Часы не подменялись, скрытие вкладки настоящее.

## NOT RUN

- Полная матрица K и L на M, одинаковая запись соседа, перевод часов.
- По HTTP/1.1 — запрос графика, отправленный после 14 запросов радара: он не выходит из очереди соединений. Срок соседа и сбои хранилища по HTTP/1.1.
- Предложенное исправление строки 1. Кандидат N.
- Живой Binance, 451, К4 между процессами, частота H2, потеря хранилища с перезагрузкой, Windows, телефон, архив владельца, Л1, сон компьютера, `Retry-After` в виде даты. Расход подписки из запуска не виден.

Инструкцию ниже проверила отдельным прогоном четырёх случаев, итоги те же.

PASS здесь не означает готовность продукта.

## Стенд и воспроизведение

Сеть только `lo`, `fapi.binance.com` направлен на `127.0.0.1`. `lib.cjs`, `cdp.cjs`, `qa.cjs` взять из блоков [ответа №1213](https://github.com/myenotshop/Crypto/blob/5a318d3ded3daa895c25a344cccbf77347c0592e/обсуждения/обмен/HQ-PILOT-I-RADAR-WAIT-QA-ответ.md), `j.js` — из [ответа №1218](https://github.com/myenotshop/Crypto/blob/de822e3740ffe531b5eac4b47fcdc43fd4f99bc9/обсуждения/обмен/HQ-PILOT-J-EFFECTIVE-GUARD-QA-ответ.md), `m.js` ниже. Всё в одну папку. Нужны Linux, `unshare`, Python 3, `openssl`, Chrome в `/opt/pw-browsers/chromium`.

```sh
git worktree add --detach M 7fd8db87f1cb08c58537b72a7d75bbc45e5337d1
node M/screener/radar/chart-fixture1160.cjs M/screener/radar "$PWD/fixM"
openssl req -x509 -newkey rsa:2048 -nodes -keyout k.pem -out c.pem -days 30 -subj /CN=fapi.binance.com -addext subjectAltName=DNS:fapi.binance.com
{ sed '/^(async()=>{$/,$d' qa.cjs | sed "s#'file://'+HTML)#'file://'+HTML,X.extra||'')#"; cat j.js m.js; sed -n '/^(async()=>{$/,$p' qa.cjs | sed 's/sleep(220000)/sleep(520000)/; s/full-4|again/outage|shared|chain/g'; } > qam.cjs
q(){ unshare -rn python3 -c 'import socket,fcntl,struct,os,sys
s=socket.socket();fcntl.ioctl(s,0x8914,struct.pack("16sH14x",b"lo",65));s.close();os.execvp(sys.argv[1],sys.argv[1:])' node qam.cjs "$PWD/fixM/Enot-SYNTHETIC.html" "$1" "$2" "$3.json" "$4"; }
q h2 6 s1 '^MD-shared-'                                                # строка 1
q h2 6 a '^MA-'                                                        # порядок ответов
q h1 6 h1 '^(MH-|MT-(klines|time)-500|MT-two-500-500-01|MX-plain|MD-own-500$)'  # HTTP/1.1
q h2 7 all '^M[A-Z]-'                                                  # вся матрица
```

Имена: `MA` радар и график, `MT` смена интервала, `MC` другие коды, `MB` нажатия, `MV` скрытая вкладка, `MX` остановки и разовый, `MN` отрицательные, `MD` надпись, `ME` отказ после срока, `MO` долгий сбой, `MR` случайные задержки, `MZ` случайные серии, `MH` запрос раньше радара. `rg` — радар ответил раньше графика, `gr` — наоборот.

### Критерии до чтения кода

```text
2026-12-29T05:03:24Z
Критерии по тексту ASK №1230, до чтения кода M, его diff и chart-late-overlap1223.cjs. Известны заранее: свои ответы №1213/№1218/№1223/№1228, итоги K и L, точка продолжения K (в ней счёт теста автора 92/92 и краткий замысел M).
h_i = заголовок каждого позднего временного отказа (графика или радара) в странице; T = 20 с местной ступени (или больше по ступени); E = max(h_i+T, действующий срок сервера, приход последнего статуса). dispatch = вызов fetch(); GET на сервере отдельно.
A. Перекрытие, график включён, внешнего срока нет: поздняя 500/503 без срока/503 "0" графика и радара
A1 порядок график→радар, радар→график, график между двумя радарными, одновременно; одна ошибка из 14; смена интервала без радара; отказ в /time и в klines; случайные задержки: график остаётся включён.
A2 0 dispatch и GET до E; срок считается от ПОСЛЕДНЕГО отказа; пока хоть один статус ждёт — 0.
A3 после E сам, один цикл, последний выбранный интервал/монета, живой. До нового ответа цена не показана как живая.
A4 серия «Обновить», скрытие/возврат, «Пауза»→«Включить» внутри срока не теряют намерение и не дают раннего запроса.
B. Не оживает: ручная пауза, архив, ввод монеты, ползунок, сохранённый снимок, разовый запрос — действие до, между и после поздних отказов. Вид и надписи архива/снимка не переписаны.
C. Отрицательные: поздний ответ графика 503 с RA>0, 429, 418, 403, обрыв, тайм-аут 7 с, скрытый RA при 429; срок соседа до/после; запрос, связанный с внешним сроком, пришедший после его окончания; сбой чтения/записи хранилища: выключен с причиной, не оживает ≥ 4 с после всех сроков; 0 dispatch внутри срока. Не хуже L.
D. Надписи: после окончания местного срока и надписи «завершена» новый поздний временный отказ снова показывает срок; остаток не меньше действующего и не завышен >1,5 с; по окончании надпись заменена; явный запуск внутри нового срока не отправляет, после — работает. Архив/снимок независимы.
E. Свой 503 RA и поздний отказ (строки 1–2 QA L): на M ожидается прежнее выключение радарного случая (Людочка ведёт отдельно) — только один контрольный случай, не матрица.
F. H1: решающие случаи, dispatch и GET из очереди раздельно. L: решающие случаи как контроль, должны падать в A1.
Повторяемость: FAIL ≥ 2 с чистым профилем; решающие PASS ≥ 2.
```

### Гипотезы после чтения, до запуска

```text
2026-12-29T05:06:57Z
Гипотезы после чтения diff L→M chart-first.cjs и собранного кода M, до первого запуска. chart-late-overlap1223.cjs не открыт (видны имя, размер, 92/92 из точки продолжения).
HM1 Поздняя 500/503 без срока/503 "0" графика при включённом графике теперь продлевает retryAt и сохраняет намерение; порядок с радаром не важен; срок от последнего отказа.
HM2 Старый отменённый запрос, ответивший 500 уже ПОСЛЕ живого 200 нового интервала, гасит живой график на 20 с (на L выключает совсем). Не нарушение, но заметно.
HM3 Два отменённых запроса графика в пути: оба поздних 500 дают срок от второго, третий выбранный интервал возвращается.
HM4 После поздней 500 отменённый ею запрос графика, не ответивший 7 с или оборванный, закрывает график до перезагрузки (unresolvedGraphAccess), хотя сам отказ временный. Как на L.
HM5 Поздний 503 с RA>0 графика останавливает (не «свой», запрос уже отменён). Как на L.
HM6 Повторный поздний отказ после «Локальная пауза завершена» возвращает отсчёт; после «Общая пауза завершена · требует явного запуска» — НЕТ: владелец надписи стёрт, новый местный срок не показан.
HM7 Поздний 403 радара после «Локальная пауза завершена» надпись заменяет.
HM8 Поздние отказы не увеличивают ступень failures: при долгом сбое с перекрытиями запрос раз в ~20 с, ступени 40/80 и остановки после четырёх нет.
HM9 503 "0" пишет запись срока и через storage снимает у соседней вкладки её собственную аренду: сосед, ждущий свой 503, выключается, хотя RA0 ничего не запрещает (как на L).
HM10 У включённого графика числа в надписи не убывают (HK4 прежняя).
HM11 Архив, снимок, пауза, ввод монеты, ползунок не оживают ни при каком порядке; разовый не повторяется.
HM12 Радар, запущенный внутри местного срока графика и отказавший после его конца, сдвигает срок ещё на 20 с, запросов между ними нет.
```

### m.js

```js
// ---------- M: перекрытие поздних отказов графика и радара
{
const till=t=>sleep(Math.max(0,t-wall())),T5=s=>Number.isInteger(s)&&s>=500&&s<=599,LOC=20000;
// удержание запросов графика по условию; X.gh — очередь удержанных
K.s6=R(503,6);
const holdG=(X,pred=g=>g.p==='klines',n=1e9)=>{X.gh=[];let c=0;X.S.gp=g=>{if(g.radar||c>=n||!pred(g))return null;c++;const d=defer(),e={g,go:k=>d.go(K[k])};X.gh.push(e);return {gate:d}}};
const got=(X,n=1)=>X.until(async()=>X.gh.length>=n).then(v=>{if(!v)throw Error('нет удержанного запроса графика '+n)});
const hd=(X,V,e)=>X.until(async()=>(await V.log()).f.find(x=>x.id===e.g.id)?.h,9500,8).then(h=>{if(!h)throw Error('нет заголовков');return h});
const fire=async(X,V,i,k)=>{const e=X.gh[i];e.go(k);return hd(X,V,e)};
const lateR=async(X,V,k,n)=>{const t=wall();await X.rel(k,0,n);const h=await X.until(async()=>{const f=(await V.log()).f.filter(x=>x.who==='radar'&&x.h>=t);return f.length?Math.max(...f.map(x=>x.h)):null},9000,8);if(!h)throw Error('нет ответа радара');await sleep(60);return h};
const slide=V=>V.js("(()=>{const r=document.querySelector('#swRange');r.value=r.max-3;r.dispatchEvent(new Event('input',{bubbles:true}))})()");
const refusals=async(V,from)=>(await V.log()).f.filter(x=>x.h>=from&&T5(x.s)).map(x=>x.h).sort((a,b)=>a-b);
const quietChk=async(X,V,from,E,name='0 dispatch и GET графика от первого отказа до срока')=>{const g=await V.g(from),ids=new Set(g.map(x=>x.id));return X.ok(name,!g.some(x=>x.t<E)&&!X.S.log.some(z=>ids.has(z.id)&&z.t<E),g.map(x=>[x.p,r1(x.t-E)]))};
// возврат: E = последний отказ + 20 с (или больше)
const rec=async(X,V,from,{tf='1m',sym='BTCUSDT',E0=0,lim=900,cyc=false}={})=>{const r=await refusals(V,from);if(!r.length)throw Error('нет отказов');const E=Math.max(r.at(-1)+LOC,E0);X.fact('отказы, мс от первого',r.length>6?[r.length,r1(r.at(-1)-r[0])]:r.map(x=>r1(x-r[0])));
 const u0=await ex(X,'после отказов',V);X.ok('намерение сохранено',u0.on,[u0.feed,u0.status]);await till(E+2600);await quietChk(X,V,r[0],E);const k=(await V.g(r[0])).filter(x=>x.p==='klines'),g0=(await V.g(r[0]))[0],u=await V.ui();X.fact('первый dispatch, мс от срока',g0&&r1(g0.t-E));
 X.ok('сам вернулся: один цикл, последний выбор, живой',k.length===1&&k[0].t-E<lim&&k[0].tf===tf&&k[0].sym===sym&&u.on&&u.price.startsWith(sym)&&u.open&&u.head.startsWith(sym),{k:k.map(x=>[x.sym,x.tf,r1(x.t-E)]),on:u.on,feed:u.feed,status:u.status});
 const D=(await V.log()).d.filter(d=>d.t>r[0]+80&&d.t<(k[0]?.h||E));X.ok('нет цены до нового ответа',!D.some(d=>d.price),D.find(d=>d.price)?.price);
 if(cyc){await till(E+11800);const c=(await V.g(r[0])).filter(x=>x.p==='klines');X.ok('дальше обычный цикл 10 с',c.length===2&&c[1].t-c[0].t>9900&&c[1].t-c[0].t<11300,c.map(x=>r1(x.t-E)))}X.err(await V.log());return E};
// выключен и не оживает
const WAITW=/жду статусы|жду последний|Жду завершения|Загружаю|Проверяю/;
const dead=async(X,V,from,E,{start=true,same=null,why=true}={})=>{const u=await ex(X,'после',V);X.ok('выключен, цены нет',!u.on&&!u.price,u);if(why)X.ok('причина названа',/HTTP|Пауза до|неизвест|недоступ|завершена|не менее|жду статусы/.test(u.status),u.status);await till(E+4500);await X.zero(V,from,wall()-from,'0 dispatch, сам не ожил');const c=await ex(X,'после сроков',V);X.ok('нет вечного ожидания',!WAITW.test(c.feed+c.status),[c.feed,c.status]);if(same)X.ok('вид прежний',same.feed===c.feed&&same.status===c.status&&same.head===c.head&&same.meta===c.meta,[same,c]);if(start)await X.start(V);X.err(await V.log())};
// ---- A: радар + графика. own: запрос текущий на момент остановки радара; late: до этого сменён интервал (уже отменён)
const setup=async(X,V,{late=false,p='klines'}={})=>{await X.radar(V);holdG(X,g=>g.p===p,1);await V.act('ref');await got(X);V.t0=await V.act('run');await sleep(80);if(late){await V.act('tf:15m');await sleep(120)}};
for(const a of ['500','503n','503z'])for(const b of ['500','503n','503z']){
 add('MA-rg-'+b+'-'+a,async X=>{const V=await X.open();await setup(X,V);const f=await lateR(X,V,b);await X.done(V);await sleep(500);await fire(X,V,0,a);await sleep(150);await rec(X,V,V.t0)});
 add('MA-gr-'+a+'-'+b,async X=>{const V=await X.open();await setup(X,V,{late:true});await fire(X,V,0,a);await sleep(700);const u=await V.ui();X.ok('после отказа графика, радар ждёт: включён',u.on,u);await lateR(X,V,b);await X.done(V);await sleep(150);await rec(X,V,V.t0,{tf:'15m'})})}
for(const i of [1,2]){
 add('MA-mid-'+i,async X=>{const V=await X.open();await setup(X,V);await lateR(X,V,'500',1);await sleep(700);await fire(X,V,0,'500');await sleep(900);await lateR(X,V,'200',12);await sleep(600);await lateR(X,V,'503n');await X.done(V);await rec(X,V,V.t0,{cyc:i===1})});
 add('MA-same-'+i,async X=>{const V=await X.open();await setup(X,V);X.gh[0].go('500');await X.rel('500');await X.done(V);await hd(X,V,X.gh[0]);await sleep(150);await rec(X,V,V.t0)});
 add('MA-one14-rg-'+i,async X=>{const V=await X.open();await setup(X,V);await lateR(X,V,'500',1);await sleep(400);await fire(X,V,0,'500');await sleep(500);await X.rel('200',10);await X.done(V);await rec(X,V,V.t0)});
 add('MA-one14-gr-'+i,async X=>{const V=await X.open();await setup(X,V,{late:true});await fire(X,V,0,'500');await sleep(400);await X.rel('200',10,13);await sleep(300);await lateR(X,V,'500');await X.done(V);await rec(X,V,V.t0,{tf:'15m'})});
 add('MA-gonly-'+i,async X=>{const V=await X.open();await setup(X,V,{late:true});await fire(X,V,0,'500');await sleep(1500);await X.rel('200',10);await X.done(V);await rec(X,V,V.t0,{tf:'15m'})})}
for(const p of ['time'])for(const k of ['500','503z'])for(const o of ['rg','gr'])add('MA-'+p+'-'+o+'-'+k,async X=>{const V=await X.open();await setup(X,V,{p,late:o==='gr'});if(o==='rg'){await lateR(X,V,'500');await X.done(V);await sleep(400);await fire(X,V,0,k)}else{await fire(X,V,0,k);await sleep(500);await lateR(X,V,'500');await X.done(V)}await sleep(150);await rec(X,V,V.t0,{tf:o==='gr'?'15m':'1m'})});
// ---- T: без радара
const noradar=async(X,V,{p='klines',n=1}={})=>{await sleep(1100);holdG(X,g=>g.p===p,n);V.t0=await V.act('ref');await got(X);await sleep(1100)};
for(const p of ['klines','time'])for(const k of ['500','503n','503z']){
 add('MT-'+p+'-'+k+'-live',async X=>{const V=await X.open();await noradar(X,V,{p});await V.act('tf:15m');if(!await X.until(async()=>(await V.ui()).price,3000))throw Error('новый интервал не ожил');await sleep(300);const h=await fire(X,V,0,k);await sleep(150);X.fact('живой график погашен старым отказом',!(await V.ui()).price);await rec(X,V,h-1,{tf:'15m'})});
 add('MT-'+p+'-'+k+'-pend',async X=>{const V=await X.open();await noradar(X,V,{p,n:2});await V.act('tf:15m');await got(X,2);const h=await fire(X,V,0,k);await sleep(600);const u=await V.ui();X.ok('включён, новый запрос отменён',u.on,u);await fire(X,V,1,'200');await sleep(200);await rec(X,V,h-1,{tf:'15m'})})}
for(const [n,q] of [['500-500',['500','500']],['503z-500',['503z','500']],['500-503n',['500','503n']]])for(const ord of ['01','10'])add('MT-two-'+n+'-'+ord,async X=>{const V=await X.open();await noradar(X,V,{n:2});await V.act('tf:15m');await got(X,2);await sleep(1100);await V.act('tf:1h');await sleep(500);X.fact('третий ждёт',(await V.ui()).status);const h=await fire(X,V,+ord[0],q[0]);await sleep(2200);await V.act('ref');await fire(X,V,+ord[1],q[1]);await sleep(150);await rec(X,V,h-1,{tf:'1h'})});
// ---- B: нажатия внутри срока после перекрытия
for(const [n,f,o] of [['ref',async V=>{await V.act('ref')},{}],['tf',async(V,c)=>{await V.act('tf:'+['5m','15m','1h'][c%3])},{}],['vis',async V=>{await V.p.hide();await sleep(60);await V.p.show();await sleep(60)},{}],['auto',async V=>{await V.act('auto');await sleep(40);await V.act('auto')},{}],['mix',async(V,c)=>{const i=c%4;if(i===0)await V.act('ref');else if(i===1)await V.act('tf:'+['5m','15m','1h'][c%3]);else if(i===2){await V.act('auto');await V.act('auto')}else{await V.p.hide();await sleep(40);await V.p.show()}},{}]])for(const s of ['radar','plain'])add('MB-'+n+'-'+s,async X=>{const V=await X.open();let h;if(s==='radar'){await setup(X,V);h=await lateR(X,V,'500');await X.done(V);await sleep(300);h=await fire(X,V,0,'500')}else{await noradar(X,V,{n:2});await V.act('tf:15m');await got(X,2);await fire(X,V,0,'500');await sleep(300);h=await fire(X,V,1,'503n')}
 const E=h+LOC;let c=0,off=null;while(wall()<E-250&&!off){await f(V,c++);const u=await V.ui();if(!u.on)off=[c,u.feed,u.status];await sleep(70)}X.fact('нажатий',c);X.ok('ни разу не выключился',!off,off);const tf=await V.js("(()=>{const a=__L.a.filter(x=>x[1].startsWith('tf:'));return a.length?a.at(-1)[1].slice(3):'1m'})()");const r=await refusals(V,V.t0);await till(E+(n==='vis'||n==='mix'||n==='auto'?3600:2600));await quietChk(X,V,r[0],E);const k=(await V.g(r[0])).filter(x=>x.p==='klines'),u=await V.ui();X.fact('первый klines, мс от срока',k[0]&&r1(k[0].t-E));X.ok('один цикл последнего интервала, живой',k.length===1&&k[0].tf===tf&&u.on&&!!u.price,{tf,k:k.map(x=>[x.tf,r1(x.t-E)]),feed:u.feed});X.err(await V.log())});
// ---- V: скрытая вкладка
for(const when of ['in','past'])add('MV-hidden-'+when,async X=>{const V=await X.open();await setup(X,V);await V.p.hide();await sleep(200);await fire(X,V,0,'500');await sleep(500);const h=await lateR(X,V,'500');await X.done(V);await till(h+(when==='in'?6000:24000));X.ok('скрыта: 0 dispatch',!(await V.g(V.t0)).length);const t=wall();await V.p.show();if(when==='in'){await sleep(200);await rec(X,V,V.t0)}else{await sleep(2000);const k=(await V.g(t)).filter(x=>x.p==='klines'),u=await V.ui();X.ok('возврат после срока: один цикл',k.length===1&&u.on&&!!u.price,u)}});
// ---- X: не оживает
const stops={pause:V=>V.act('auto'),arc:V=>V.act('arc'),sym:V=>V.act('sym:ETH'),range:slide,cache:async V=>{await V.act('auto');await V.act('tf:5m')}};
for(const n of Object.keys(stops))for(const w of ['before','between','after'])add('MX-'+n+'-'+w,async X=>{const V=await X.open();await sleep(300);await setup(X,V);const go=async()=>{await stops[n](V);await sleep(120);return V.ui()};let a,c0;const cv=()=>V.js("document.querySelector('#swCanvas').innerHTML");if(w==='before'){a=await go();c0=await cv()}await lateR(X,V,'500',1);await sleep(500);if(w==='between'){a=await go();c0=await cv()}await fire(X,V,0,'500');await sleep(400);await lateR(X,V,'503z');await X.done(V);await sleep(200);if(w==='after'){a=await go();c0=await cv()}const r=await refusals(V,V.t0);await dead(X,V,V.t0,r.at(-1)+LOC,{same:a,why:false,start:false});X.ok('свечи те же',c0===await cv());await X.start(V)});
for(const n of ['pause','arc','sym'])add('MX-plain-'+n,async X=>{const V=await X.open();await noradar(X,V,{n:2});await V.act('tf:15m');await got(X,2);await stops[n](V);await sleep(120);const a=await V.ui();await fire(X,V,0,'500');await sleep(900);const h=await fire(X,V,1,'500');await dead(X,V,V.t0+1200,h+LOC,{same:a,why:false})});
for(const s of ['radar','plain'])add('MX-oneshot-'+s,async X=>{const V=await X.open();await V.act('auto');await sleep(1150);let h;holdG(X,g=>g.p==='klines',s==='radar'?1:2);if(s==='radar'){await X.radar(V);await V.act('ref');await got(X);V.t0=await V.act('run');await sleep(100);await lateR(X,V,'500');await X.done(V);await sleep(700);h=await fire(X,V,0,'500')}else{V.t0=await V.act('ref');await got(X);await sleep(1100);await V.act('tf:1h');await got(X,2);await fire(X,V,0,'500');await sleep(900);h=await fire(X,V,1,'500')}const t=wall();await sleep(200);const u=await ex(X,'разовый',V);X.ok('назван невыполненным, виден срок',/не выполнен/.test(u.feed)&&/не менее \d+ с/.test(u.status),u);await watch(X,V,'остаток',h+LOC,h+LOC-1300);await till(h+LOC+4500);await X.zero(V,t,0,'0 dispatch, не повторился');const c=await V.ui();X.ok('окончание названо',/завершена · график требует явного запуска/.test(c.status),c.status);const q=await V.act('ref');await sleep(1500);const k=(await V.g(q)).filter(x=>x.p==='klines');X.ok('нажатие: ровно один снимок',k.length===1&&/Разовый снимок Binance/.test((await V.ui()).feed),[k,(await V.ui()).status])});
add('MX-restart',async X=>{const V=await X.open();await noradar(X,V);await V.act('auto');await sleep(1150);await V.act('auto');await X.until(async()=>(await V.ui()).price,3000);const h=await fire(X,V,0,'500');await sleep(150);await rec(X,V,h-1)});
// ---- N: отрицательные
const NEG={s2:2,s30:30,'429':130,'418':130,'403':0,net:0,'429u':0,'503u2':0,never:0};K['503u2']={status:503,h:{'retry-after':'junk'}};
for(const k of Object.keys(NEG))for(const o of ['rg','gr','plain'])add('MN-'+o+'-'+k,async X=>{const V=await X.open();let e;
 if(o==='plain'){await noradar(X,V,{n:2});await V.act('tf:15m');await got(X,2);await fire(X,V,1,'500');await sleep(500);X.fact('после своей 500 включён',(await V.ui()).on);if(k==='never'){await till(V.t0+7600);e=wall()}else e=await fire(X,V,0,k)}
 else if(o==='rg'){await setup(X,V);await lateR(X,V,'500');await X.done(V);await sleep(500);X.ok('после 500 радара включён',(await V.ui()).on);if(k==='never'){await sleep(7600);e=wall()}else e=await fire(X,V,0,k)}
 else{await setup(X,V,{late:true});await fire(X,V,0,'500');await sleep(500);X.ok('после 500 графика включён',(await V.ui()).on);if(k==='never'){await sleep(7600);e=wall()}else{await X.rel(k);await X.done(V);e=wall()}}
 await sleep(250);const E=Math.max(e+LOC,e+Math.min(30,NEG[k])*1000);const u=await V.ui();X.ok('закрыт отказом',!u.on,u);await dead(X,V,e,E,{start:['s2','s30'].includes(k)});if(!['s2','s30'].includes(k)){const t=wall();await V.act('auto');await sleep(700);X.ok('явное нажатие закрыто',!(await V.g(t)).length,(await V.ui()).status)}});
for(const w of ['before','after'])for(const p of ['s6','s30'])add('MN-peer-'+w+'-'+p,async X=>{const V=await X.open(),W=await X.open('b',[]);await sleep(300);await setup(X,V);const gp=X.S.gp;let s;const pe=async()=>{s=await peer(X,W,p);X.S.gp=gp;await sleep(200)};if(w==='before')await pe();await lateR(X,V,'500');await X.done(V);await sleep(400);const h=await fire(X,V,0,'500');if(w==='after'){await sleep(700);X.ok('до соседа включён',(await V.ui()).on);await pe()}await dead(X,V,Math.max(s,h),Math.max(h+LOC,s+ +p.slice(1)*1000))});
add('MN-bound-expired',async X=>{const V=await X.open(),W=await X.open('b',[]);await sleep(300);await noradar(X,V);const gp=X.S.gp;const s=await peer(X,W,'s2');X.S.gp=gp;X.ok('остановлен',!(await V.ui()).on);await till(s+2600);const t=wall();await V.seq([[0,'auto'],[200,'ref']]);X.ok('срок прошёл, старый запрос ждёт: 0',!(await V.g(t)).length,(await V.ui()).status);const h=await fire(X,V,0,'500');await sleep(1200);await dead(X,V,t,h+LOC)});
for(const [n,m,k] of [['get','get','500'],['set','set','503z'],['noop','noop','503z'],['mismatch','mismatch','503z']])for(const o of ['rg','gr'])add('MN-fault-'+n+'-'+o,async X=>{const V=await X.open();await setup(X,V,{late:o==='gr'});if(o==='rg'){await lateR(X,V,'500');await X.done(V)}else await sleep(300);await V.js('window.__fault='+JSON.stringify({m:[m],once:true}));const e=await fire(X,V,0,k);await sleep(400);if(o==='gr'){await X.rel('500');await X.done(V)}X.fact('сбоев',(await V.log()).st.length);const u=await V.ui();X.ok('закрыт, предупреждение',!u.on&&!!u.warn,u);await dead(X,V,e,wall()+LOC,{start:false})});
add('MN-own503-one500',async X=>{const V=await X.open();await X.radar(V);own(X,'s2');await V.act('ref');const h=await hAt(X,V,503);await sleep(500);await X.rel('500',0,1);await sleep(100);await X.rel('200');await X.done(V);await sleep(300);const u=await ex(X,'после',V);X.fact('включён (на L выключен)',u.on);await till(h+23500);X.ok('0 dispatch до срока',!(await V.g(h)).some(x=>x.t<h+LOC));await ex(X,'в конце',V)});
add('MN-peer-ra0',async X=>{const V=await X.open(),W=await X.open('b',[]);let n=0;const d=defer();X.S.gp=g=>g.p!=='klines'||g.radar?null:g.id[0]==='a'&&!n++?K.s30:g.id[0]==='b'&&!X.w1?(X.w1=1,{gate:d}):null;await sleep(900);await W.act('ref');await X.until(async()=>X.w1);await sleep(1100);await W.act('tf:15m');await V.act('ref');const h=await hAt(X,V,503);await sleep(400);X.fact('ждёт свой срок, включён',(await V.ui()).on);d.go(K['503z']);await sleep(700);const u=await ex(X,'сосед получил 503 "0"',V);X.fact('остался включён',u.on);await till(h+30000+3000);X.ok('0 dispatch до своего срока',!(await V.g(h)).some(x=>x.t<h+30000));await ex(X,'в конце',V)});
// ---- D: надпись после завершённой местной
for(const k of ['500','503n','503z','one','s4','403'])for(const base of ['own','shared'])add('MD-'+base+'-'+k,async X=>{const V=await X.open();let W;if(base==='shared')W=await X.open('b',[]);let h1;if(base==='own'){await V.act('auto');await sleep(1150);own(X,'500');await V.act('ref');h1=await hAt(X,V,500);X.S.gp=()=>null;await till(h1+LOC+1500)}else{await sleep(200);h1=await peer(X,W,'s4');X.S.gp=()=>null;await till(h1+5600)}
 const a=await ex(X,'первый срок окончен',V);X.ok('окончание названо',/завершена · график требует явного запуска/.test(a.status),a.status);{const q=(Date.now()+X.S.off)%6e4;if(q>27000)await sleep(6e4-q+2000)}await X.radar(V);V.t0=await V.act('run');await sleep(300);if(k==='one'){await X.rel('200',5,13);await X.rel('500')}else await X.rel(k);await X.done(V);const f=(await V.log()).f.filter(x=>x.who==='radar'&&x.h>V.t0&&x.s!==200),h=Math.max(...f.map(x=>x.h));await sleep(1300);const b=await ex(X,'новый поздний отказ',V);
 X.ok('надпись не обещает запуск внутри нового срока',!/завершена/.test(b.status),b.status);const t=wall();if(k==='403'){await V.act('ref');await sleep(300);X.ok('нажатие закрыто',!(await V.g(t)).length);return}
 const E=h+(k==='s4'?4000:LOC);if(k!=='s4'){X.ok('остаток верен ±1,5 с',Math.abs(shown(b.status,b.t)-E)<1500,[b.status,r1(E-b.t)]);await watch(X,V,'остаток',E,E-1300)}await till(E+1600);const c=await ex(X,'второй срок окончен',V);X.ok('снова названо окончание',/завершена · график требует явного запуска/.test(c.status),c.status);await X.zero(V,V.t0,0,'0 dispatch: сам не запустился');const q=await V.act('ref');await sleep(1500);X.ok('нажатие: один снимок',(await V.g(q)).filter(x=>x.p==='klines').length===1&&/Разовый снимок Binance/.test((await V.ui()).feed),(await V.ui()).status);X.err(await V.log())});
for(const v of ['arc','cache'])add('MD-view-'+v,async X=>{const V=await X.open();await V.act('auto');await sleep(1150);own(X,'500');await V.act('ref');const h=await hAt(X,V,500);X.S.gp=()=>null;await till(h+LOC+1500);await V.act(v==='arc'?'arc':'tf:5m');await sleep(150);const a=await V.ui(),cv=()=>V.js("document.querySelector('#swCanvas').innerHTML"),c0=await cv();await X.radar(V);V.t0=await V.act('run');await sleep(200);await X.rel('500',5,7);await X.rel('503z');await X.done(V);await sleep(1300);const b=await V.ui();X.ok('вид сразу прежний',a.feed===b.feed&&a.status===b.status&&a.head===b.head,[a,b]);await X.zero(V,V.t0,LOC+3000,'0 dispatch');const c=await V.ui();X.ok('вид в конце прежний',a.feed===c.feed&&a.status===c.status&&a.meta===c.meta&&c0===await cv(),[a,c])});
// ---- C: другие коды позднего ответа графика (добавлено после первого прогона)
for(const c of [501,502,504,599])add('MC-'+c,async X=>{K['c'+c]={status:c};const V=await X.open();await noradar(X,V);await V.act('tf:15m');const h=await fire(X,V,0,'c'+c);await sleep(150);await rec(X,V,h-1,{tf:'15m'})});
for(const c of [400,404])add('MC-'+c,async X=>{K['c'+c]={status:c};const V=await X.open();await noradar(X,V);await V.act('tf:15m');const h=await fire(X,V,0,'c'+c);await sleep(250);await dead(X,V,h,h+LOC,{start:false})});
// ---- E: отказ после конца местного срока
for(const k of ['500','200'])add('ME-chain-'+k,async X=>{const V=await X.open();await noradar(X,V);await V.act('tf:15m');const h=await fire(X,V,0,'500');await till(h+15000);await X.radar(V);await till(h+19200);V.t0=await V.act('run');await till(h+21700);const u=await ex(X,'местный срок прошёл, радар ждёт',V);X.ok('0 dispatch, включён',!(await V.g(h)).length&&u.on,u);if(k==='500'){await lateR(X,V,'500');await X.done(V);await rec(X,V,h-1,{tf:'15m'})}else{await X.rel('200');const e=await X.done(V);await sleep(2500);const z=(await V.g(h)).filter(x=>x.p==='klines'),v=await V.ui();X.ok('один цикл после последнего статуса',z.length===1&&z[0].t>=e&&z[0].tf==='15m'&&v.on&&!!v.price,z.map(x=>r1(x.t-e)))}});
// ---- O: долгий сбой, интервал меняется при каждом запросе в пути
add('MO-outage',async X=>{const V=await X.open();await sleep(900);const t=wall();X.S.gp=g=>g.radar?null:{status:500,delay:1500};let i=0;await V.act('ref');const seen=new Set();while(wall()<t+105000){const g=(await V.g(t)).at(-1);if(g&&!seen.has(g.id)&&!g.h){seen.add(g.id);await sleep(300);await V.act('tf:'+['5m','15m','1h'][i++%3])}await sleep(100)}const f=await V.g(t);X.fact('dispatch, с от начала',f.map(x=>r1((x.t-t)/1000)));let bad=[];for(const a of f)if(T5(a.s))for(const b of f)if(b.t>a.h&&b.t<a.h+LOC)bad.push([r1(b.t-a.h)]);X.ok('нет запроса ближе 20 с к любому отказу',!bad.length,bad);X.ok('включён всё время',(await V.ui()).on,(await V.ui()).feed);X.S.gp=()=>null;const l=Math.max(...(await V.g(t)).map(x=>x.h||0));await sleep(27000);const u=await V.ui();X.ok('сервер исправен — график вернулся',u.on&&!!u.price,u)});
// ---- H: запрос графика раньше радара, годится для HTTP/1.1
const early1=async(X,V)=>{holdG(X,g=>g.p==='klines',1);await sleep(300);await V.act('ref');await got(X);await X.radar(V);V.t0=await V.act('run');await sleep(150)};
for(const o of ['rg','gr'])for(const i of [1,2])add('MH-'+o+'-'+i,async X=>{const V=await X.open();await early1(X,V);if(o==='rg'){await X.rel('500',5);await X.done(V);await sleep(200);await fire(X,V,0,'500')}else{await V.act('tf:15m');await sleep(100);await fire(X,V,0,'500');await sleep(300);await X.rel('500',5);await X.done(V)}await sleep(200);await X.queued(V,(await refusals(V,V.t0))[0]);await rec(X,V,V.t0,{tf:o==='gr'?'15m':'1m'})});
for(const k of ['429','403'])add('MH-neg-'+k,async X=>{const V=await X.open();await early1(X,V);await X.rel('500',5);await X.done(V);await sleep(200);const e=await fire(X,V,0,k);await sleep(200);await X.queued(V,e);await dead(X,V,e,e+LOC,{start:false})});
// ---- случайные задержки: сервер отвечает 500 всем
for(let i=1;i<=6;i++)add('MR-outage'+i,async X=>{const V=await X.open();const r=[],ord=[];const plan=X.S.plan;for(let q=0;q<5;q++){X.S.plan=plan;X.S.held=[];X.S.rk=null;await V.js('localStorage.clear()');await V.p.send('Page.reload');await sleep(300);if(!await V.live())throw Error('нет живого');await sleep(1100);await X.radar(V);const lat=()=>80+Math.random()*320;X.S.plan=()=>({status:500,delay:lat()});await V.act('ref');await sleep(20);V.t0=await V.act('run');for(const h of X.S.held)setTimeout(()=>h.go('500'),lat());await X.done(V);await sleep(700);const u=await V.ui(),F=(await V.log()).f,rs=Math.min(...F.filter(x=>x.who==='radar'&&x.s===500).map(x=>x.h)),gs=F.filter(x=>x.who==='graph'&&x.s===500).map(x=>x.h)[0];r.push(u.on?'вкл':'выкл');ord.push(gs>rs?'позже':'раньше')}X.fact('порядок своей 500',ord.join(' '));X.fact('итог',r.join(' '));X.ok('ни разу не выключился',!r.includes('выкл'),r.join(' '))});
// ---- Z: случайные серии. Только 200/500/503 без срока/503 "0"
const rnd=s=>()=>(s=Math.imul(s^s>>>15,2246822519)+0x6D2B79F5|0,((s^s>>>13)>>>0)/4294967296);
for(let sd=1;sd<=30;sd++)add('MZ-'+sd,async X=>{const V=await X.open(),R1=rnd(sd*6151+11),pick=a=>a[Math.floor(R1()*a.length)];for(let i=0;i<5;i++)R1();const srv=rnd(sd*977+3);for(let i=0;i<5;i++)srv();const rad=sd%2;if(rad)await X.radar(V);X.S.gp=g=>g.radar?null:{...K[['500','500','503n','503z','200'][Math.floor(srv()*5)]],delay:100+srv()*2400};const t=wall();V.t0=rad?await V.act('run'):t;await V.act('ref');let vis=true,on=true,req='1m',sym='BTC',hist=false;const s=[];
 for(let i=0;i<18;i++){let a=pick(['ref','ref','tf:5m','tf:15m','tf:1h','tf:4h','auto','hide','show','arc','sym:ETH','sym:BTC','auto','rad','rad']);if(a==='hide'&&!vis||a==='show'&&vis||a==='rad'&&!X.S.held.length)a='ref';await sleep(60+R1()*330);
  if(a==='rad'){await X.rel(pick(['500','503z','200']),0,2);s.push(a);continue}
  if(a==='hide'){await V.p.hide();vis=false}else if(a==='show'){await V.p.show();vis=true}else await V.act(a);s.push(a)}
 if(!vis){await V.p.show();vis=true}if(sd>10&&!(await V.ui()).on)await V.act('auto');await sleep(60);if(sd>10){await V.act('tf:15m')}
 const last=await V.ui();on=last.on;X.S.gp=()=>null;await X.rel('200');await sleep(2700);const F=(await V.log()).f,A=(await V.log()).a;X.fact('последовательность',s.join(', '));
 // модель намерения по нажатиям: auto переключает, arc/sym выключают; известные временные отказы намерения не меняют
 let m=true;for(const [q,a] of A.filter(x=>x[0]>=t)){if(a==='auto')m=!m;else if(a==='arc'||a.startsWith('sym:'))m=false}const u1=await V.ui();X.ok('включённость равна последнему нажатию',u1.on===m,{m,on:u1.on,feed:u1.feed,status:u1.status});
 const ref=F.filter(x=>T5(x.s)&&x.h>t&&(x.who==='graph'||x.h>V.t0)).map(x=>x.h),E=ref.length?Math.max(...ref)+LOC:0;X.fact('отказов / dispatch графика',[ref.length,F.filter(x=>x.who==='graph'&&x.t>t).length]);await till(E+3300);const G=await V.g(t);const bad=[];for(const h of ref)for(const g of G)if(g.t>h+2&&g.t<h+LOC-1)bad.push([g.p,r1(g.t-h)]);X.ok('ни одного запроса ближе 20 с после любого отказа',!bad.length,bad.slice(0,5));
 const u=await V.ui();if(m&&E){const k=G.filter(x=>x.p==='klines'&&x.t>=E-1);X.ok('вернулся последним выбором, один цикл',u.on&&!!u.price&&k.length===1&&(sd<=10||k[0].tf==='15m'),{k:k.map(x=>[x.sym,x.tf,r1(x.t-E)]),u})}else if(!m){const k=G.filter(x=>x.t>=E-1&&E);X.ok('выключенный сам не запросил',!k.length&&!u.on,k.map(x=>[x.p,r1(x.t-E)]))}
 X.ok('нет вечного ожидания',!WAITW.test(u.feed+u.status),[u.feed,u.status]);X.err(await V.log())});
}
```
