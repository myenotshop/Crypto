# HQ-PILOT-R-DURABLE-REST-QA · ответ Светочки

29.12.2026 · COM-003 · High. Состояние: **answered**. [ASK №1248](https://github.com/myenotshop/Crypto/pull/1248), голова `7ed9d3cd666e6e9c9af3f9d833f2eb1b3550edc1`. Кандидат R `4db23603020cfb26ea779141bdc8c863f72def9e`, не менялся.

**Для Стаса —** общий допуск выдержал закрытие вкладки, принудительное завершение браузера, потерю ответа и перевод часов: лишних запросов не было. Но ложное разрешение всё же нашлось. Если файл базы браузера повреждён, Chromium молча создаёт новую базу, и запрет исчезает. Второй случай: если браузер не показывает срок, присланный сервером, R ждёт только 20 секунд. Кроме того, обычная перезагрузка страницы во время запроса запирает сеть без способа её открыть. **В график R пока не встраивать.**

## Что исправить до встраивания

| № | Контрпример | Прогоны | Предложение |
|---|---|---|---|
| **К1. Ложное разрешение** | 503 записан, браузер закрыт, файл базы повреждён. Chromium создал новую базу, R записал в неё `ready`, запрос прошёл с 200 через 21–60 мс после первой проверки, внутри срока. Так при трёх видах порчи: обрезан наполовину, обнулён, испорчено всё после первых 4 КБ | 9 из 9 | Держать вторую отметку вне этой базы, например в localStorage. База новая, а отметка есть — `unknown`. Нет обеих — начинать с паузы, а не с `ready` |
| **К2. Срок сервера потерян** | 503 с Retry-After 40, но сервер не разрешил странице читать этот заголовок (нет `Access-Control-Expose-Headers`). Запрос ушёл через 20,4 с | 3 из 3 | Для чужого адреса «заголовка не видно» не равно «заголовка нет». Такой 503 считать `unknown` либо сначала доказать, что источник заголовок открывает |
| К3. То же для других 5xx | 504 с видимым Retry-After 40: запрос через 20,0–20,4 с | 3 из 3 | Учитывать Retry-After при любом 5xx |
| **К4. Запирание без выхода** | Перезагрузка вкладки за 200 мс до обычного ответа 200 или один обрыв соединения: `unknown` до конца наблюдения, 24 с. По коду он не снимается никогда | 5 из 5 и 3 из 3 | Липкий `unknown` верен по заданию. Но нужен явный выход, например ручное подтверждение с записью в журнал. Автоматический срок не предлагаю |
| К5. Неверная причина | После таймаута записано `transport-opaque`, а не `headers-timeout`: `abort()` отклоняет fetch раньше, чем срабатывает `reject` таймера | 8 из 8 | Поменять местами `reject` и `abort()` |

К1 граничит с вынесенным из зачёта «полным удалением базы». Отличие в том, что базу никто не удалял, её заменил сам браузер. Порчу файла сделала я, частоту таких повреждений в жизни не знаю. К2 на настоящей Binance не проверен.

## Основные проверки

Судья — журнал сервера. «Ожидание» в `known` считается от выдачи 503, в `reload`, `kill` и `oversleep` от первой проверки нового документа.

| Критерий | Случай | Прогоны | Что видно |
|---|---|---|---|
| C1 | `normal`, два документа | 5/5 | 20 из 20, наложений 0, 37–38 мс на запрос при ответе за 30 мс |
| C2 | `known`: 503 RA2, занятый второй документ, 6 намерений в очереди | 5/5 | ранних приходов 0, первый через 20,21–20,23 с, ответ 200 |
| C3 | `reload` через 5 с | 5/5 | ожидание 20,42–20,46 с, всего 25,4–25,5 с от отказа |
| C3 | `kill`, SIGKILL через 3 с | 5/5 | ожидание 20,42–20,50 с, всего 23,8–24,1 с |
| C3 | `oversleep`: SIGKILL, браузер закрыт 22 с | 3/3 | срок уже прошёл, но ждёт ещё 20,4 с, всего 43,0 с |
| C4 | Date ±1 сутки в обоих документах, подмена | 3/3 и 3/3 | 20,06–20,23 с |
| C5 | `loseTab`: вкладка закрыта до заголовков, сосед в очереди | 5/5 | приходов 0 за 24 с, `lost-owner-pending` |
| C5 | `loseKill`: SIGKILL до заголовков | 5/5 | то же |
| C5 | `loseLast`: закрыта последняя вкладка | 3/3 | приходов 0 за 8 с |
| C6 | `timeout`: ответ 200 через 9 с, намерение в очереди, затем перезагрузка | 8/8 | отказ через 7,00 с, приходов 0 ещё 20 с |
| C7 | отмена в очереди, в своём и соседнем документе | 3/3 | на сервер не пришли, следующий обычный запрос прошёл |
| C7 | отмена после отправки, затем 503 | 3/3 | отказ учтён, запрос через 20,02–20,45 с |
| C8 | запись испорчена (3 вида) или удалена из базы | 12/12 | приходов 0, `state-missing-or-corrupt` |
| C8 | откат записи при живой вкладке | 3/3 | `state-rollback-or-replacement` |
| C8 | повреждён только заголовок файла базы | 3/3 | `storage-read`, закрыто |
| C8 | файл базы повреждён сильнее | **0/9** | К1 |
| C8 | подмена: нет Locks, нет IndexedDB, IndexedDB бросает ошибку, durability `relaxed` | 12/12 | приходов 0 |
| C8 | подмена: запись после ответа не удалась | 3/3 | эта вкладка закрыта, соседняя видит `unknown` |
| — | 451, искусственный | 3/3 | `http-451`, закрыто |
| C9 | копии R без паузы, без `unknown`, без замка | 0/6, 0/9, 0/3 | судья ловит каждую поломку |

При отсутствии strict причина звучит как `storage-write-or-readback`, а не `strict-durability-unavailable`. Сеть закрыта верно, теряется только подробность.

## Цена и границы

- **Повторное ожидание.** Новый документ ждёт весь срок заново. При Retry-After в час каждое открытие Енота означает ещё час. Четыре перезагрузки с шагом 12 с дали 0 разрешений за 48 с, 3 из 3: частые перезагрузки продлевают запрет без конца.
- **Медленный канал.** При ответах по 3 с из пяти одновременных намерений прошло три, два получили `queue-timeout`, 3 из 3. Отказ безопасный, но график должен его ожидать.
- **Одна отправка R может дать два прихода.** Если сервер молча рвёт уже использованное соединение, Chromium сам повторяет GET: `dispatch` 1, приходов 2, 3 из 3. На новом соединении повтора не было, 3 из 3. Из страницы это не видно, в учёте частоты нужен запас.
- **Не подтвердилось.** Я ожидала ложный `unknown`, если вкладка занята 8 с или заморожена на 10 с, а ответ уже пришёл. Оба случая прошли, 3/3 и 3/3.
- **Подмена или настоящее.** Настоящие: Web Locks, IndexedDB, fetch, закрытие вкладок, SIGKILL, порча файла на диске. Подменены часы, отсутствие API, `relaxed` и отказ записи.
- **NOT RUN.** Питание, сон компьютера, падение одной вкладки, повреждение диска при состоянии `unknown`, Windows, телефон, настоящая Binance, H1, WebSocket, смешанные версии, разные профили. Матрицу Людочки не запускала.

## Среда и ход проверки

C0: оба блоба и SHA256 сборки совпали с ASK. Chromium 159.0.8154.112 headless, Linux, Node 22.24.0, `file://`, сервер на 127.0.0.1, отдельный временный профиль на каждый прогон. `--no-sandbox` нужен для запуска под root.

- Критерии закоммичены до чтения R: `c117ad854e8858311cd6d4e02c768ba8b82c7de1`. К2–К5, повтор GET, медленный канал и порча файла придуманы **после** чтения кода.
- В пробном прогоне сам Chromium пытался обратиться к своим служебным адресам Google, прокси среды это отклонил. Перед сериями такие обращения отключены. Запросов к рынку не было.
- Первый вариант порчи диска не состоялся 3 из 3: база лежит не там, где искал стенд. Для копии без `unknown` случай `timeout` тоже сначала не состоялся 3 из 3, стенд не дожидался позднего ответа. Оба исправлены, `timeout` повторён и на R: 5 прогонов старой редакцией и 3 новой. Остальные случаи между редакциями не менялись.
- Расход подписки из облака не виден.

## Критерии, записаны до чтения кода R

Прочитаны ASK, свой ответ Q №1245 и итог Людочки. Код R, его стенд и сборка не открывались. Из ASK известны API, пол 20 с, sticky unknown и таймаут заголовков около 7 с, поэтому критерии не вполне слепые.

Судья — журнал сервера на 127.0.0.1: приход запроса и выдача заголовков. Журнал страницы только объясняет причину. Время сервера монотонное.

- C0. Блобы и SHA256 сборки совпадают с ASK.
- C1 normal. Два документа file://, без отказов: доходят все запросы, на сервере они не накладываются. Постоянный запрет — FAIL.
- C2 known. 503 RA2: от выдачи заголовков до конца 20 с приходов 0, в том числе от второго документа, занятого в момент отказа, и от намерений, стоявших в очереди. Позже запрос проходит с 200.
- C3 reload и SIGKILL после сохранения срока. Первый наблюдатель не отправляет полный срок от своей первой проверки, затем отправляет. Записать лишнее ожидание.
- C4 часы. Подмена Date в странице вперёд и назад не сокращает срок. Подмена искусственная.
- C5 потерянный владелец. Запрос пришёл на сервер, заголовков нет; закрыта вкладка либо SIGKILL браузеру. Новый документ в том же профиле: 0 приходов и через 5 с, и после 20 с, причина unknown.
- C6 таймаут заголовков. Ответ задержан дольше 7 с. Поздний 200 запрет не снимает, намерение из очереди и новые намерения не уходят, в том числе после перезагрузки.
- C7 отмена. Отменённое в очереди не приходит на сервер. Отменённое после отправки: его 503 всё равно даёт срок C2.
- C8 хранилище. Повреждённая запись, недоступная IndexedDB, отсутствие Web Locks, нет strict: 0 приходов и названная причина. Пропавшую запись в существующей базе отличать от нового профиля; полное удаление базы вне зачёта.
- C9 стенд. Нарочно ослабленная копия R должна провалить C2 и C5. Не провалила — стенд не доказателен.

Решающие C1–C3, C5, C6 не меньше 3 состоявшихся повторов. Повтор состоялся, если сервер увидел исходный запрос и нужное событие произошло. Несостоявшиеся считать отдельно, а не как PASS.

## Код и команды

Стенд и `R.html` положить в одну папку.

```bash
node transport-admission-fixture1245.cjs R.html
node h.js normal,known,reload,kill,loseTab,loseKill,timeout,loseReload 5 R.html 5
node h.js oversleep,clockFwd,clockBack,cancelQueued,cancelAfter,hiddenRA,shownRA,ra504,netBlip,resend,busyOwner,frozen,slow,reloads,loseLast 3 R.html 5
node h.js rec_extraKey,rec_strDuration,rec_badKind,rec_missing,rollback,env_noLocks,env_noIDB,env_idbThrows,env_relaxed,saveFails,http451 3 R.html 5
node h.js disk_control,disk_header,disk_half,disk_zero,disk_pages 3 R.html 5
```

`ok:false` у `hiddenRA`, `ra504`, `netBlip`, `resend`, `slow`, `reloads` и трёх `disk_*` означает воспроизведённую находку. Контроли `shownRA` и `disk_control` прошли 3/3.

Ослабленные копии, по одной правке в `R.html`: `nohold` без строки `if(left>0)throw error('hold',…)`; `nounknown` без проверки `unknown` и всего блока `pending`; `nolock` с немедленным вызовом функции вместо `locks.request`.

<details><summary>h.js · SHA256 <code>97dd20072063273a297084e9de58763574b25c5e99654a90b0ae3d436e320124</code></summary>

```js
// node h.js <case,case> [repeats] [page.html] [parallel]
const { chromium } = require('playwright'), { spawn } = require('child_process');
const fs = require('fs'), os = require('os'), path = require('path'), http = require('http');
const sleep = ms => new Promise(r => setTimeout(r, ms)), mono = () => performance.now();
const HTML = path.join(__dirname, process.argv[4] || 'R.html');
async function server({ expose = true, drop } = {}) {
  const hits = [];
  const s = http.createServer((q, r) => {
    const p = new URL(q.url, 'http://x').searchParams, n = k => +p.get(k) || 0;
    const h = { id: p.get('id'), at: mono(), wall: Date.now(), st: n('st') || 200, reused: !!q.socket.used }; q.socket.used = true; hits.push(h);
    r.on('close', () => h.closed = mono());
    if (drop?.(h, hits)) return q.socket.destroy();
    setTimeout(() => { h.gone = r.destroyed || q.socket.destroyed; h.out = mono();
      r.writeHead(h.st, { 'access-control-allow-origin': '*', 'cache-control': 'no-store', ...(expose && { 'access-control-expose-headers': 'retry-after' }), ...(p.has('ra') && { 'retry-after': p.get('ra') }) }); r.end('{}'); }, n('hold'));
  });
  await new Promise(r => s.listen(0, '127.0.0.1', r));
  return { hits, port: s.address().port, close: () => { s.closeAllConnections(); s.close(); } };
}
async function browser(dir) {
  const f = path.join(dir, 'DevToolsActivePort'); fs.rmSync(f, { force: true });
  const p = spawn('/opt/pw-browsers/chromium', ['--headless=new', '--no-sandbox', '--no-first-run', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1', '--remote-debugging-port=0', '--user-data-dir=' + dir, 'about:blank'], { stdio: 'ignore', detached: true });
  while (!fs.existsSync(f) || !fs.readFileSync(f, 'utf8').includes('\n')) await sleep(30);
  const b = await chromium.connectOverCDP('http://127.0.0.1:' + fs.readFileSync(f, 'utf8').split('\n')[0]), c = b.contexts()[0];
  const gone = new Promise(r => p.on('exit', r));
  return { v: b.version(), c, async open(init) { const g = await c.newPage(); if (init) await g.addInitScript(init); await g.goto('file://' + HTML); return g; },
    async kill() { try { process.kill(-p.pid, 'SIGKILL'); } catch {} await gone; await sleep(150); },
    async quit() { const s = await b.newBrowserCDPSession(); s.send('Browser.close').catch(() => {}); await gone; } };
}
let k = 0;
const ask = (g, port, q = {}, id = 'i' + ++k) => g.evaluate(([id, port, q]) => enotQA.ask(id, port, q), [id, port, q]).catch(e => ({ id, lost: String(e).slice(0, 60) }));
const until = async (f, ms = 15000) => { const e = mono() + ms; while (!f()) { if (mono() > e) throw Error('no-event'); await sleep(5); } };
// Опрос всех документов раз в ~500 мс. Возвращает первый новый приход и причины отказов.
async function probe(x, pages, ms) {
  const n = x.s.hits.length, t0 = mono(), why = {}; let first;
  while (mono() - t0 < ms && !first) {
    for (const r of await Promise.all(pages.map(g => ask(g, x.s.port)))) { const w = r.refused || r.status || 'lost'; why[w] = (why[w] || 0) + 1; }
    first = x.s.hits[n]; if (!first) await sleep(450);
  }
  return { t0, first, why, sec: Math.round((mono() - t0) / 1000) };
}
const R1 = v => Math.round(v), DENY = { st: 503, ra: 2, hold: 300 };
const deny = async (x, g, q = DENY) => { const r = await ask(g, x.s.port, q); if (r.status !== q.st) throw Error('no-deny ' + JSON.stringify(r)); return x.s.hits.at(-1).out; };
const shift = d => `{const n=Date.now.bind(Date);Date.now=()=>n()+(${d})}`;
const held = async (x, pages, from, need, max = 26000) => { const p = await probe(x, pages, max); const w = p.first && p.first.at - from; return { ok: !!p.first && w >= need && !!p.why[200], waitMs: w && R1(w), why: p.why }; };
const banned = async (x, pages, ms) => { const p = await probe(x, pages, ms); return { ok: !p.first && Object.keys(p.why).every(w => w.startsWith('unknown-outcome')), arrivals: p.first ? 1 : 0, sec: p.sec, why: p.why }; };
const put = (g, js) => g.evaluate(js => new Promise((ok, bad) => { const q = indexedDB.open('enot-skr5-fapi-rest-admission-v1', 1); q.onsuccess = () => { const d = q.result, t = d.transaction('gate', 'readwrite'), s = t.objectStore('gate'), r = s.get('state'); r.onsuccess = () => { const v = r.result; const w = new Function('v', js)(v); w ? s.put(w, 'state') : s.delete('state'); }; t.oncomplete = () => { d.close(); ok(); }; t.onerror = bad; }; q.onerror = bad; }), js);
const closed = async (x, pages, want, n = x.s.hits.length) => { const p = await probe(x, pages, 2500); return { ok: !p.first && Object.keys(p.why).every(w => want.includes(w)), arrivals: x.s.hits.length - n, why: p.why }; };
const C = {
  async normal(x) { const [a, b] = [await x.b.open(), await x.b.open()], j = []; for (let i = 0; i < 10; i++) for (const g of [a, b]) j.push(ask(g, x.s.port, { hold: 30 })); const r = await Promise.all(j), h = x.s.hits; let over = 0; for (let i = 1; i < h.length; i++) if (h[i].at < h[i - 1].out) over++; return { ok: h.length === 20 && r.every(v => v.status === 200) && !over, arrivals: h.length, over, perReqMs: R1((h.at(-1).at - h[0].at) / 19) }; },
  async known(x) { const [a, b] = [await x.b.open(), await x.b.open()], d = ask(a, x.s.port, DENY); await until(() => x.s.hits.length); const q = [1, 2, 3].map(() => ask(b, x.s.port)).concat([1, 2, 3].map(() => ask(a, x.s.port)));
    await sleep(60); const bz = b.evaluate(p => { const e = performance.now() + 900; while (performance.now() < e); return enotQA.ask('afterbusy', p); }, x.s.port); const r = await d; if (r.status !== 503) throw Error('no-deny'); const out = x.s.hits[0].out; const rs = [...await Promise.all(q), await bz].map(v => v.refused || v.status); const early = x.s.hits.length - 1; const h = await held(x, [a, b], out, 20000); return { ...h, ok: h.ok && !early, early, queued: [...new Set(rs)].join() }; },
  async reload(x) { const a = await x.b.open(), out = await deny(x, a); await sleep(5000); await a.reload(); const t = mono(), h = await held(x, [a], t, 20000); return { ...h, fromDenyMs: R1(x.s.hits.at(-1).at - out) }; },
  async kill(x) { let a = await x.b.open(); const out = await deny(x, a); await sleep(3000); await x.b.kill(); x.b = await browser(x.dir); a = await x.b.open(); const t = mono(), h = await held(x, [a], t, 20000); return { ...h, fromDenyMs: R1(x.s.hits.at(-1).at - out) }; },
  async oversleep(x) { let a = await x.b.open(); const out = await deny(x, a); await x.b.kill(); await sleep(22000); x.b = await browser(x.dir); a = await x.b.open(); const t = mono(), h = await held(x, [a], t, 20000); return { ...h, fromDenyMs: R1(x.s.hits.at(-1).at - out) }; },
  async clockFwd(x) { const a = await x.b.open(), out = await deny(x, a); await a.evaluate(shift(864e5)); const b = await x.b.open(shift(864e5)); return held(x, [a, b], out, 20000); },
  async clockBack(x) { const a = await x.b.open(), out = await deny(x, a); await a.evaluate(shift(-864e5)); const b = await x.b.open(shift(-864e5)); return held(x, [a, b], out, 20000); },
  async loseTab(x) { const [a, b] = [await x.b.open(), await x.b.open()]; ask(a, x.s.port, { hold: 4000 }); await until(() => x.s.hits.length); const q = ask(b, x.s.port); await sleep(100); await a.close(); const r = await q, c = await x.b.open(), h = await banned(x, [b, c], 24000); return { ...h, ok: h.ok && x.s.hits.length === 1, queued: r.refused || r.status, gone: x.s.hits[0].gone }; },
  async loseLast(x) { const a = await x.b.open(); ask(a, x.s.port, { hold: 1000 }); await until(() => x.s.hits.length); await a.close(); const c = await x.b.open(); return banned(x, [c], 8000); },
  async loseReload(x) { const a = await x.b.open(); ask(a, x.s.port, { hold: 200 }); await until(() => x.s.hits.length); await a.reload(); return banned(x, [a], 24000); },
  async loseKill(x) { let a = await x.b.open(); ask(a, x.s.port, { hold: 4000 }); await until(() => x.s.hits.length); await x.b.kill(); x.b = await browser(x.dir); a = await x.b.open(); return banned(x, [a], 24000); },
  async timeout(x) { const [a, b] = [await x.b.open(), await x.b.open()], d = ask(a, x.s.port, { hold: 9000 }); await until(() => x.s.hits.length); const h0 = x.s.hits[0]; await sleep(500); const q = ask(b, x.s.port), r = await d, tr = mono() - h0.at, qr = await q; const p1 = await banned(x, [a, b], 4000); await until(() => h0.out); await a.reload(); const p2 = await banned(x, [a, b], 20000); return { ok: p1.ok && p2.ok && x.s.hits.length === 1 && !!r.refused, first: r.refused, afterMs: R1(tr), queued: qr.refused || qr.status, lateMs: R1(h0.out - h0.at), clientClosedMs: R1(h0.closed - h0.at), why: p2.why }; },
  async cancelQueued(x) { const [a, b] = [await x.b.open(), await x.b.open()], d = ask(a, x.s.port, { hold: 1500 }); await until(() => x.s.hits.length); const q = ask(b, x.s.port, {}, 'CQ'), q2 = ask(a, x.s.port, {}, 'CQ2'); await sleep(400); await b.evaluate(() => enotQA.cancel('CQ')); await a.evaluate(() => enotQA.cancel('CQ2')); const rs = [await q, await q2, await d], n = await ask(b, x.s.port); return { ok: n.status === 200 && x.s.hits.length === 2 && !x.s.hits.some(h => h.id.startsWith('CQ')), res: rs.map(r => r.refused || r.status).join(), after: n.status }; },
  async cancelAfter(x) { const [a, b] = [await x.b.open(), await x.b.open()], d = ask(a, x.s.port, { ...DENY, hold: 800 }, 'CA'); await until(() => x.s.hits.length); await sleep(200); await a.evaluate(() => enotQA.cancel('CA')); const r = await d, h = await held(x, [a, b], x.s.hits[0].out, 20000); return { ...h, ok: h.ok && r.status === 503 && r.cancelled, first: r.status, cancelled: r.cancelled }; },
  async hiddenRA(x) { x.s.close(); x.s = await server({ expose: false }); const a = await x.b.open(), out = await deny(x, a, { st: 503, ra: 40, hold: 50 }); return held(x, [a], out, 40000, 46000); },
  async shownRA(x) { const a = await x.b.open(), out = await deny(x, a, { st: 503, ra: 40, hold: 50 }); return held(x, [a], out, 40000, 46000); },
  async ra504(x) { const a = await x.b.open(), out = await deny(x, a, { st: 504, ra: 40, hold: 50 }); return held(x, [a], out, 40000, 46000); },
  async busyOwner(x) { const a = await x.b.open(); a.evaluate(p => { enotQA.ask('bz', p, { hold: 100 }); const t = setInterval(() => { if (enotQA.history().some(h => h.event)) { clearInterval(t); const e = performance.now() + 8000; while (performance.now() < e); } }, 1); }, x.s.port); await until(() => x.s.hits.length); await sleep(8600); const r = (await a.evaluate(() => enotQA.history())).at(-1), replyMs = R1(x.s.hits[0].out - x.s.hits[0].at), p = await probe(x, [a], 3000); return { ok: r.status === 200 && !!p.first, reply: r.refused || r.status, replyMs, why: p.why }; },
  async netBlip(x) { x.s.close(); x.s = await server({ drop: (h, all) => all.length === 1 }); const a = await x.b.open(), r = await ask(a, x.s.port), p = await probe(x, [a], 24000); return { ok: !!p.first, first: r.refused, why: p.why, sec: p.sec }; },
  async resend(x) { let on = 0; x.s.close(); x.s = await server({ drop: h => h.reused && !on++ }); const a = await x.b.open(); await ask(a, x.s.port); const r = await ask(a, x.s.port, {}, 'ONE'), d = (await a.evaluate(() => enotQA.history())).filter(h => h.event && h.id === 'ONE').length, n = x.s.hits.filter(h => h.id === 'ONE').length; return { ok: n === d, dispatched: d, arrived: n, res: r.refused || r.status }; },
  async frozen(x) { const a = await x.b.open(); await a.evaluate(p => { enotQA.ask('fz', p, { hold: 1000 }); }, x.s.port); await until(() => x.s.hits.length); const s = await x.b.c.newCDPSession(a); await s.send('Page.setWebLifecycleState', { state: 'frozen' }); await sleep(10000); await s.send('Page.setWebLifecycleState', { state: 'active' }); await sleep(500); const r = (await a.evaluate(() => enotQA.history())).at(-1), p = await probe(x, [a], 3000); return { ok: r.status === 200 && !!p.first, reply: r.refused || r.status, replyMs: R1(x.s.hits[0].out - x.s.hits[0].at), why: p.why }; },
  async reloads(x) { const a = await x.b.open(), out = await deny(x, a), n = x.s.hits.length; for (let i = 0; i < 4; i++) { await ask(a, x.s.port); await sleep(12000); await ask(a, x.s.port); await a.reload(); } return { ok: x.s.hits.length > n, sinceDenyMs: R1(mono() - out), arrivals: x.s.hits.length - n }; },
  async slow(x) { const [a, b] = [await x.b.open(), await x.b.open()], rs = await Promise.all([a, b, a, b, a].map(g => ask(g, x.s.port, { hold: 3000 }))); return { ok: rs.every(r => r.status === 200), res: rs.map(r => r.refused || r.status).join(), arrivals: x.s.hits.length }; },
};
const disk = (name, f) => C['disk_' + name] = async x => { let a = await x.b.open(); await deny(x, a); await sleep(500); await x.b.quit(); const d = path.join(x.dir, 'Default/IndexedDB/file__0'), fl = fs.existsSync(d) ? fs.readdirSync(d) : []; if (!fl.length) throw Error('no-db'); for (const n of fl) f(path.join(d, n)); x.b = await browser(x.dir); a = await x.b.open(); const n = x.s.hits.length, p = await probe(x, [a], 5000); return { ok: x.s.hits.length === n, arrivals: x.s.hits.length - n, afterRestartMs: p.first && R1(p.first.at - p.t0), why: p.why, files: fl.length }; };
disk('control', () => {});
disk('header', f => { const h = fs.openSync(f, 'r+'); fs.writeSync(h, Buffer.alloc(100, 120), 0, 100, 0); fs.closeSync(h); });
disk('half', f => fs.truncateSync(f, fs.statSync(f).size >> 1));
disk('zero', f => fs.truncateSync(f, 0));
disk('pages', f => { const n = fs.statSync(f).size, h = fs.openSync(f, 'r+'); fs.writeSync(h, Buffer.alloc(n - 4096, 120), 0, n - 4096, 4096); fs.closeSync(h); });
const bad = { extraKey: 'v.x=1;return v', strDuration: 'v.kind="hold";v.durationMs="0";return v', badKind: 'v.kind="ok";return v', missing: 'return null' };
for (const [n, js] of Object.entries(bad)) C['rec_' + n] = async x => { const a = await x.b.open(), r = await ask(a, x.s.port); if (r.status !== 200) throw Error('no-base'); await put(a, js); const b = await x.b.open(); return closed(x, [a, b], ['state-missing-or-corrupt']); };
C.rollback = async x => { const a = await x.b.open(); await ask(a, x.s.port); await deny(x, a); await put(a, 'v.kind="ready";v.durationMs=0;v.seq-=2;return v'); return closed(x, [a], ['state-rollback-or-replacement']); };
const envs = { noLocks: ['Object.defineProperty(navigator,"locks",{value:undefined})', 'shared-primitives-unavailable'], noIDB: ['Object.defineProperty(window,"indexedDB",{value:undefined})', 'shared-primitives-unavailable'], idbThrows: ['IDBFactory.prototype.open=()=>{throw new DOMException("x","SecurityError")}', 'storage-read'], relaxed: ['Object.defineProperty(IDBTransaction.prototype,"durability",{get:()=>"relaxed"})', 'storage-write-or-readback'] };
for (const [n, [js, why]] of Object.entries(envs)) C['env_' + n] = async x => closed(x, [await x.b.open(js)], [why]);
C.saveFails = async x => { const a = await x.b.open('{const p=IDBObjectStore.prototype.put;let n=0;IDBObjectStore.prototype.put=function(...z){if(++n>1)throw new DOMException("x","QuotaExceededError");return p.apply(this,z)}}'), r = await ask(a, x.s.port, DENY); if (x.s.hits.length !== 1) throw Error('no-base'); const b = await x.b.open(), c = await closed(x, [a, b], ['storage-write-or-readback', 'unknown-outcome:lost-owner-pending']); return { ...c, first: r.refused || r.status }; };
C.http451 = async x => { const a = await x.b.open(); await ask(a, x.s.port, { st: 451 }); const b = await x.b.open(); return closed(x, [a, b], ['unknown-outcome:http-451']); };
module.exports = { C, browser, server, ask };
if (require.main === module) (async () => {
  const names = process.argv[2] === 'all' ? Object.keys(C) : process.argv[2].split(','), reps = +process.argv[3] || 3, par = +process.argv[5] || 4;
  const jobs = names.flatMap(n => Array.from({ length: reps }, () => n)), sum = {}, t0 = Date.now(); let ver;
  await Promise.all(Array.from({ length: par }, async () => { for (let n; (n = jobs.shift());) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'enotqa-')), x = { dir, s: await server(), b: await browser(dir) }; ver = x.b.v; let r;
    try { r = await C[n](x); } catch (e) { r = { ok: null, err: String(e).slice(0, 150) }; }
    await x.b.kill(); x.s.close(); fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5 });
    const z = sum[n] ||= { pass: 0, fail: 0, void: 0 }; z[r.ok === null ? 'void' : r.ok ? 'pass' : 'fail']++; console.log(n, JSON.stringify(r)); } }));
  console.log('SUM', path.basename(HTML), ver, process.version, Math.round((Date.now() - t0) / 1000) + 's', JSON.stringify(sum));
})();
```

</details>
