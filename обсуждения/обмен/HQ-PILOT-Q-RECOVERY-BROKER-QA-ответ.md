# HQ-PILOT-Q-RECOVERY-BROKER-QA · ответ Светочки

29.12.2026 · COM-003 · High. Состояние: **answered**. [ASK №1243](https://github.com/myenotshop/Crypto/pull/1243), голова `f62eb2652c6498171c57b5a582d086d3ef7e68ed`.

**Для Стаса —** да, разрыв между вкладками можно убрать, если запросы разрешает один общий механизм, а не каждая вкладка сама. Проверено на искусственных отказах в настоящем Chromium. Когда Енот открыт просто как файл, общий фоновый диспетчер (SharedWorker) не работает: у каждой вкладки появляется свой. Но для файла нашёлся другой способ, общий замок браузера, и он прошёл те же основные проверки. В график ничего не встроено.

## Итог

| Способ | Локальный HTTPS | file:// |
|---|---|---|
| SharedWorker, один исполнитель запросов | **PASS**, 56 из 56 прогонов | **FAIL способа**: общего экземпляра нет |
| Web Lock + IndexedDB, «проверка, запрос, запись» под одним замком | NOT RUN | **PASS**, 35 из 35 прогонов |
| Контроль: localStorage и свой fetch у каждой вкладки | лишний запрос 6 из 6 | NOT RUN |

- **Рекомендация.** Для поставки файлом брать замок с IndexedDB, локальный сервер ради этого не нужен. Таймеры дальше не подбирать: опоздание таймера больше ничего не решает.
- **Осторожно с `data:`-воркером.** В file:// он создаётся без ошибки и умеет выходить в сеть, но у каждой вкладки он свой. Проверка «SharedWorker создался» дала бы ложное чувство защиты.
- **Цена замка.** Одновременно идёт только один запрос на все вкладки. Зависший ответ задержит всех, поэтому нужен предел ожидания. В стенде его нет.

## SharedWorker на HTTPS

Нарушение — отправка после обработки отказа и до срока. Считается по журналу диспетчера и отдельно по приходам на сервер. Во всех строках нарушений 0, а после срока запрос прошёл с кодом 200.

| Случай | Прогоны | Что видно |
|---|---|---|
| `busy` | 6/6 | второй документ занят 900 мс; намерение сразу после блокировки и из опоздавшего таймера отклонены |
| `burst` | 6/6 | около 350 намерений подряд вокруг отказа; до его обработки ушло 99–102, после 0 |
| `hidden` | 3/3 | вкладка действительно `hidden`, намерение через 493–533 мс после отказа отклонено |
| `rearm` | 5/5 | три повторных включения подряд отклонены |
| `reloadPeer` | 3/3 | перезагрузка при живом соседе, экземпляр тот же |
| `reloadSole` | 5/5 | перезагрузка единственной вкладки: экземпляр каждый раз **новый**, срок взят с диска |
| `closeAsker` | 5/5 | вкладка закрыта до ответа 503, диспетчер всё равно его обработал |
| `lateReplies` | 5/5 | поздний 200 и поздний 503 с RA1 срок не сдвинули |
| `normal` | 5/5 | без отказа 20 из 20 запросов, 11–14 мс на пару; прямой fetch страницы закрыт через CSP |
| `restart` | 5/5 | закрыты все вкладки, новый экземпляр держит прежний срок |
| `restartPending` | 5/5 | диспетчер погиб до ответа: пауза 5 с по отметке «исход неизвестен» |
| `otherVersion` | 3/3 | второй экземпляр с другим адресом скрипта не отправлял, пока жив первый |

**Что остаётся до обработки отказа.** Воркер разрешает параллельные запросы. От выдачи 503 сервером до обработки прошло 0–4 мс. В решающих прогонах в этот промежуток ничего не ушло, но в прогоне сломанного варианта туда попал 1 запрос. Значит, промежуток настоящий. Он исчезает только при одном запросе одновременно, как в варианте с замком.

## file://

Полный Chromium, headless. Ключей, меняющих политику файлов, нет. `--no-sandbox` нужен для запуска под root.

| Попытка | Результат |
|---|---|
| SharedWorker из соседнего файла | `SecurityError: Script at 'file:///…/worker.js' cannot be accessed from origin 'null'` |
| из `blob:` | событие `error` без текста |
| из `data:` | создаётся, но на три вкладки три разных ID; IndexedDB и Locks внутри дают `SecurityError`; fetch работает |
| тот же диспетчер из `data:` | 3/3 безопасный отказ: без замка он не открывает сеть, запросов 0 |
| Web Locks и IndexedDB самой страницы | 3/3 общие для двух вкладок; `hidden` прошёл с копией файла в другой папке |

Вариант с замком. Судья здесь только сервер: после выдачи 503 и до срока новых приходов быть не должно.

| Случай | Прогоны | Что видно |
|---|---|---|
| `busy` | 6/6 | оба намерения занятой вкладки отклонены |
| `burst` | 6/6 | 70 намерений, запросы ни разу не наложились, после выдачи 503 приходов 0 |
| `hidden` | 3/3 | намерение скрытой вкладки отклонено |
| `reload` | 5/5 | отклонено после перезагрузки |
| `closeWaiting` | 5/5 | вкладка закрыта, пока ждала ответа: замок освободился, сосед получил паузу |
| `normal` | 5/5 | 20 из 20, 11–15 мс на пару |
| `killBrowser` | 5/5 | SIGKILL всему браузеру, тот же профиль: оставалось 7,3–7,5 с, запрос отклонён, после срока прошёл |

## Критерий → результат

| Критерий | Результат |
|---|---|
| B1, B2, B3, B4 | PASS |
| B5 | PASS для закрытия всех вкладок и гибели до ответа. SIGKILL проверен только в варианте с замком |
| B6 | PASS, лишний запрос через 693–699 мс после отказа, 6/6 |
| file://, SharedWorker | FAIL способа |
| file://, замок | PASS. Этот вариант добавлен **после** критериев, когда воркер не подошёл |

Проверка судей: диспетчер с отключённой паузой дал 0/12. В варианте без замка `burst` прошёл 2 из 6: в двух прогонах замечены наложения запросов, в двух сам отказ не был получен. Срок `busy` там не нарушил, потому что IndexedDB читается свежей.

**Поправки стенда.** Первый прогон `normal` дал 0/5: воркер не принял самоподписанный сертификат и закрыл сеть. Добавлено доверие только этому сертификату. Первый контроль дал 0/6: опоздавший таймер успевал увидеть запись. Добавлено намерение сразу после блокировки, в обоих вариантах. Первый `hidden` через Playwright дал 0/3, вкладка не скрывалась; переделан на прямой CDP. Правила допуска при этом не менялись.

## Не доказано

- Память сама срок не хранит. Его переносит запись на диск. Отключение питания, очистка данных сайта и режим инкогнито не проверены.
- Перевод системных часов вперёд между запусками сократит сохранённый срок. Не проверено.
- Старые версии Енота про замок не знают и пойдут мимо него. `otherVersion` проверяет только версии с тем же замком.
- Разные профили, браузеры и адреса (файл и HTTPS) общего замка не имеют. В file:// имя замка и база видны другим локальным HTML, нужны уникальные имена.
- Если отказ касается всего IP, другие программы на компьютере этим не управляются.
- Пауза в стенде равна Retry-After, 2–8 с. Местный минимум P в 20 с не воспроизводился. Пауза 5 с при неизвестном исходе — условное число стенда.
- Заморозка вкладки, сон компьютера, зависший ответ, Windows, телефон, Firefox, Safari, настоящая Binance, H1, K4 и rate — NOT RUN.
- Серии доказывают поведение в этих случаях. Гарантия порядка следует из устройства: один цикл событий или один замок.

Среда: Chromium 159.0.8154.112 headless, Linux, Node 22.24.0, сервер на 127.0.0.1. Запросов к рынку не было. Код Q открыт после стенда и только поиском по хранилищу и fetch; его матрица не запускалась, её ведёт Людочка. Расход подписки из облака не виден.

## Критерии, записаны до запуска стенда и до просмотра кода Q

Прочитаны ASK, ответ и приёмка P. Код Q, его тесты и отчёт не открывались.

**Механизм.** SharedWorker — единственный исполнитель fetch. Срок запрета лежит в его памяти. Последняя проверка срока и вызов fetch стоят в одном синхронном куске кода одного цикла событий, между ними нет await. Обработка отказа меняет ту же переменную в том же цикле. Поэтому порядок «отказ, затем допуск» один на все вкладки. В схеме с localStorage каждая вкладка сама читает свою копию и сама отправляет, а событие и новое значение доходят до неё с задержкой. Таймер вкладки ничего не разрешает: он только присылает намерение.

Память исчезает вместе с процессом, поэтому нужна запись на диск. До fetch сохраняется отметка «запрос начат», после ответа срок. Новый экземпляр сначала читает запись. Нет записи о завершении — исход неизвестен, действует пауза. Хранилище недоступно — сеть закрыта.

**PASS для loopback, все пункты:**

- B1. После записи «отказ обработан» в журнале диспетчера нет ни одной отправки до срока. Сервер независимо видит только запросы, отправленные раньше. Отдельно считать запросы, ушедшие после выдачи 503 сервером, но до его обработки диспетчером.
- B2. То же для занятого второго документа, скрытого, для паузы с повторным включением, перезагрузки и закрытия документа, получившего отказ.
- B3. Поздний 200 и отказ с меньшим сроком не сокращают запрет.
- B4. После срока запрос проходит. Без отказа проходят все. Постоянный запрет — FAIL.
- B5. Закрыты все клиенты или убит браузер: новый экземпляр внутри срока не отправляет, после срока отправляет. Смерть до получения ответа даёт паузу.
- B6. Контроль стенда: схема с localStorage и прямым fetch при той же блокировке должна дать лишний запрос. Не дала — стенд не доказателен.

Решающие случаи не меньше 5 раз, вспомогательные не меньше 3.

**file://.** Обычный Chromium без послаблений. Проверить файл-воркер, blob: и data:. Для каждого: создаётся ли, один ли экземпляр на две вкладки, доступно ли хранилище. Общий экземпляр подтверждать его ID и общим счётчиком. Нет общего экземпляра — FAIL способа, и страница не должна выходить в сеть.

## Код и команды

Файлы положить в одну папку.

```bash
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout key.pem -out cert.pem -days 2 -subj /CN=localhost -addext subjectAltName=IP:127.0.0.1
node https.js busy,CONTROL; node https.js normal
node https.js burst,rearm,reloadPeer,reloadSole,closeAsker,lateReplies,restart,restartPending,otherVersion
node file.js; node hidden.js https; node hidden.js file
# сломанные варианты, в копиях папки
sed -i 's/paused = () => mono() < until/paused = () => false/' dispatcher.js          # затем node https.js burst,busy
sed -i "s/navigator.locks.request('net', async/((_, f) => f())('net', async/" file.html  # затем node file.js burst,busy
```

Случай `hidden` внутри `https.js` негоден, вместо него `hidden.js`.

<details><summary>dispatcher.js · SHA256 <code>120960ab3c0e16729e283f8c88da0e5e1eaa6d9f9852f647fb3061144f23cd10</code></summary>

```js
const UNKNOWN = 5000, inst = crypto.randomUUID().slice(0, 8), log = [];
let until = 0, pending = 0, ready = false, seq = 0, db;
const mono = () => performance.now(), paused = () => mono() < until;
const note = (ev, x) => log.push({ seq: ++seq, t: Date.now(), ev, ...x });
const tx = (mode, f) => new Promise((ok, bad) => {
  const t = db.transaction('s', mode, { durability: 'strict' }), q = f(t.objectStore('s'));
  t.oncomplete = () => ok(q.result); t.onerror = t.onabort = () => bad(t.error);
});
const save = () => tx('readwrite', s => s.put({ until: Date.now() + Math.max(0, until - mono()), setAt: Date.now(), pending }, 'k'));
const deny = (ms, why) => { until = Math.max(until, mono() + ms); note('deny', { why, until: Date.now() + until - mono() }); };
const boot = navigator.locks.request('net-dispatcher', async () => {   // второй экземпляр ждёт смерти первого
  db = await new Promise((ok, bad) => { const q = indexedDB.open('gate', 1);
    q.onupgradeneeded = () => q.result.createObjectStore('s'); q.onsuccess = () => ok(q.result); q.onerror = () => bad(q.error); });
  const r = await tx('readonly', s => s.get('k')), now = Date.now();
  if (r) { const left = now < r.setAt ? r.until - r.setAt : r.until - now;
    if (left > 0) deny(left, 'stored'); if (r.pending) deny(UNKNOWN, 'unknown-outcome'); }
  await save(); ready = true; await new Promise(() => {});
}).catch(e => { ready = false; note('closed', { why: String(e) }); });
async function ask(port, { id, url }) {
  const no = why => { note('refused', { id, why }); port.postMessage({ id, inst, refused: why }); };
  if (!ready) return no('not-ready');
  if (paused()) return no('pause');
  pending++;
  try { await save(); } catch { ready = false; return no('storage'); }
  if (paused()) { pending--; save().catch(() => ready = false); return no('pause'); }
  note('sent', { id }); const p = fetch(url, { cache: 'no-store' });     // проверка и fetch без await между ними
  let status = 0;
  try { const r = await p; status = r.status;
    if ([418, 429, 503].includes(status)) deny((Number(r.headers.get('retry-after')) || 20) * 1000, 'http' + status);
  } catch { deny(20000, 'network'); }
  note('done', { id, status }); pending--;
  try { await save(); } catch { ready = false; }
  port.postMessage({ id, inst, status });
}
onconnect = e => { const p = e.ports[0]; p.onmessage = m => m.data === 'log' ? p.postMessage({ inst, log }) : ask(p, m.data); };
```

</details>

<details><summary>page.html · SHA256 <code>719ac222834b3f1ec0146b37179ee380f379936f839ee90ee040ae6244e30b8f</code></summary>

```html
<!doctype html><meta charset=utf-8><script>
let port, wait = new Map(), n = 0; const out = [];
function connect(u = '/dispatcher.js' + location.search) { port = new SharedWorker(u, 'net').port; port.onmessage = m => { const d = m.data;
  const k = d.log ? 'log' : d.id; if (!d.log) out.push(d); wait.get(k)?.(d); wait.delete(k); }; }
const send = (id, url) => new Promise(r => { wait.set(id, r); port.postMessage({ id, url }); });
async function ask(id, url) { for (let i = 0; ; i++) { const r = await send(id, url); if (r.refused !== 'not-ready' || i > 20) return r; await new Promise(r => setTimeout(r, 50)); } }
const getLog = () => new Promise(r => { wait.set('log', r); port.postMessage('log'); });
const busy = ms => { const e = performance.now() + ms; while (performance.now() < e); };
connect();
</script>
```

</details>

<details><summary>control.html · SHA256 <code>5ab316aebfbeea80706d5c980b26b6b822a5f41b264cd58e1c00b5079e7a556c</code></summary>

```html
<!doctype html><meta charset=utf-8><script>
const busy = ms => { const e = performance.now() + ms; while (performance.now() < e); };
async function ask(id, url) { if (Date.now() < +(localStorage.until || 0)) return { refused: 'pause' };
  const r = await fetch(url); if (r.status === 503) localStorage.until = Date.now() + 1000 * r.headers.get('retry-after'); return { status: r.status }; }
localStorage.getItem('until');
</script>
```

</details>

<details><summary>file.html · SHA256 <code>6f48757b6180c2cad56e590ff62b1fa9da4d1a2eee4e76fd1daeefd35cb2ee29</code></summary>

```html
<!doctype html><meta charset=utf-8><script>
const UNKNOWN = 5000, wait = ms => new Promise(r => setTimeout(r, ms));
const busy = ms => { const e = performance.now() + ms; while (performance.now() < e); };
const open = new Promise((ok, bad) => { const q = indexedDB.open('gate', 1);
  q.onupgradeneeded = () => q.result.createObjectStore('s'); q.onsuccess = () => ok(q.result); q.onerror = () => bad(q.error); });
const tx = async (mode, f) => { const db = await open; return new Promise((ok, bad) => {
  const t = db.transaction('s', mode, { durability: 'strict' }), q = f(t.objectStore('s'));
  t.oncomplete = () => ok(q.result); t.onerror = t.onabort = () => bad(t.error); }); };
const save = r => tx('readwrite', s => s.put({ ...r, setAt: Date.now() }, 'k'));
const ask = (id, url) => navigator.locks.request('net', async () => {      // весь цикл «проверка, запрос, запись» под одним замком
  const r = await tx('readonly', s => s.get('k')) || { until: 0, setAt: 0, pending: 0 }; let now = Date.now();
  if (now < r.setAt && r.until > r.setAt) r.until = now + r.until - r.setAt;
  if (r.pending) { r.until = Math.max(r.until, now + UNKNOWN); r.pending = 0; await save(r); }
  if (Date.now() < r.until) return { id, refused: 'pause', until: r.until };
  await save({ ...r, pending: 1 });
  let status = 0, ms = 0;
  try { const h = await fetch(url, { cache: 'no-store' }); status = h.status;
    if ([418, 429, 503].includes(status)) ms = (Number(h.headers.get('retry-after')) || 20) * 1000; } catch { ms = 20000; }
  const until = Math.max(r.until, ms && Date.now() + ms); await save({ until, pending: 0 });
  return { id, status, until };
}).catch(e => ({ id, refused: 'closed', why: String(e) }));
</script>
```

</details>

<details><summary>lib.js · SHA256 <code>008a8c87d5039bce8cbccc65e607cdba2e50c49b8915179b8149622fe9500a7c</code></summary>

```js
const { chromium } = require('playwright'), { spawn } = require('child_process'), fs = require('fs'), https = require('https'), http = require('http');
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function server(tls) {
  const hits = [];
  const h = (q, s) => { const u = new URL(q.url, 'http://x');
    if (u.pathname === '/api') { const x = { run: u.searchParams.get('run'), id: u.searchParams.get('id'), at: Date.now() }; hits.push(x);
      return setTimeout(() => { x.out = Date.now(); s.writeHead(+u.searchParams.get('st') || 200, { 'access-control-allow-origin': '*', 'access-control-expose-headers': 'retry-after', ...(u.searchParams.get('ra') && { 'retry-after': u.searchParams.get('ra') }) }); s.end('{}'); }, +u.searchParams.get('hold') || 0); }
    const f = u.pathname.slice(1); if (!['page.html', 'control.html', 'dispatcher.js'].includes(f)) { s.writeHead(404); return s.end(); }
    s.writeHead(200, { 'content-type': f.endsWith('js') ? 'text/javascript' : 'text/html', 'cache-control': 'no-store', ...(f === 'page.html' && { 'content-security-policy': "connect-src 'none'" }) }); s.end(fs.readFileSync(__dirname + '/' + f)); };
  const s = tls ? https.createServer({ key: fs.readFileSync(__dirname + '/key.pem'), cert: fs.readFileSync(__dirname + '/cert.pem') }, h) : http.createServer(h);
  await new Promise(r => s.listen(0, '127.0.0.1', r));
  const base = `${tls ? 'https' : 'http'}://127.0.0.1:${s.address().port}`;
  return { hits, base, close: () => { s.closeAllConnections(); s.close(); }, api: (run, id, o = {}) => `${base}/api?` + new URLSearchParams({ run, id, ...o }) };
}
async function chrome(dir) {
  const c = spawn('/opt/pw-browsers/chromium', ['--headless=new', '--no-sandbox', '--remote-debugging-port=0', '--user-data-dir=' + dir, 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'], detached: true });
  const ws = await new Promise((r, j) => { let b = ''; c.stderr.on('data', d => { b += d; const m = b.match(/ws:\/\/\S+/); if (m) r(m[0]); }); c.on('exit', x => j(Error('chrome exit ' + x))); setTimeout(() => j(Error('chrome start timeout')), 15000).unref(); });
  const b = await chromium.connectOverCDP(ws);
  return { b, cx: b.contexts()[0], kill: () => { try { process.kill(-c.pid, 'SIGKILL'); } catch {} } };
}
async function pool(jobs, n) { const res = []; await Promise.all(Array.from({ length: n }, async () => { while (jobs.length) { const j = jobs.shift(); let r; try { r = await Promise.race([j.f(), sleep(15000).then(() => { throw Error('timeout'); })]); } catch (e) { r = { pass: false, err: String(e).slice(0, 200) }; } res.push({ name: j.name, ...r }); } })); return res; }
module.exports = { chromium, fs, sleep, server, chrome, pool };
```

</details>

<details><summary>https.js · SHA256 <code>d49e101dc10742bbe22a9357d63d1c06380a3de58101ea09b9c484093480aad6</code></summary>

```js
const { chromium, fs, sleep, server, pool } = require('./lib');
(async () => {
  const S = await server(true), c = require('crypto'),
    spki = c.createHash('sha256').update(new c.X509Certificate(fs.readFileSync(__dirname + '/cert.pem')).publicKey.export({ type: 'spki', format: 'der' })).digest('base64'),
    B = await chromium.launch({ args: ['--ignore-certificate-errors-spki-list=' + spki] }); let k = 0;   // доверие только тестовому сертификату
  const run = async f => { const cx = await B.newContext(), run = 'r' + ++k;
    const keep = await cx.newPage(), api = (id, o) => S.api(run, id, o), tab = async (u = '/page.html') => { const p = await cx.newPage(); await p.goto(S.base + u); return p; };
    const ask = (p, id, o) => p.evaluate(([i, u]) => ask(i, u), [id, api(id, o)]), hits = () => S.hits.filter(h => h.run === run);
    try { return await f({ cx, tab, ask, api, hits, run }); } finally { await cx.close(); } };
  const D = { st: 503, ra: 2, hold: 200 };
  // Проверка по двум журналам: диспетчера и сервера.
  const judge = async (p, hits) => { const { log, inst } = await p.evaluate(() => getLog()), d = log.find(x => x.ev === 'deny');
    const last = Math.max(...log.filter(x => x.ev === 'deny').map(x => x.until)), sent = log.filter(x => x.ev === 'sent');
    const bad = d ? sent.filter(x => x.seq > d.seq && x.t < last).length : 0;
    const before = new Set(sent.filter(x => !d || x.seq < d.seq).map(x => x.id));
    const badSrv = d ? hits.filter(h => h.at > d.t && h.at < last && !before.has(h.id)).length : 0;
    const foreign = hits.filter(h => !sent.some(x => x.id === h.id)).length;
    const h503 = hits.find(h => h.id === 'a1'); const window = d && h503 ? sent.filter(x => x.seq < d.seq && x.t > h503.out).length : 0;
    return { ok: !bad && !badSrv && !foreign, bad, badSrv, foreign, window, lag: d && h503 ? d.t - h503.out : null, until: last, d, inst, log }; };
  const fin = (j, extra, pass) => ({ pass: j.ok && pass, bad: j.bad, badSrv: j.badSrv, window: j.window, lag: j.lag, ...extra });
  const after = async (until, ask, p) => { await sleep(Math.max(0, until - Date.now()) + 60); return (await ask(p, 'z' + Math.random())).status; };
  const BUSY = u => new Promise(r => { const late = new Promise(q => setTimeout(() => q(ask('b2', u.replace('id=b1', 'id=b2'))), 50));
    setTimeout(async () => { busy(900); const x = ask('b1', u); r([await x, await late]); }, 0); });
  const T = {
    busy: [6, async ({ tab, ask, api, hits }) => { const a = await tab(), b = await tab(); const pa = ask(a, 'a1', D);
      const pb = b.evaluate(BUSY, api('b1'));
      const ra = await pa, rb = await pb, ra2 = await ask(a, 'a2'); const j = await judge(b, hits()); const z = await after(j.until, ask, b);
      return fin(j, { b1: rb[0].refused, b2: rb[1].refused, a2: ra2.refused, after: z }, ra.status === 503 && rb.every(x => x.refused === 'pause') && ra2.refused === 'pause' && z === 200); }],
    burst: [6, async ({ tab, ask, api, hits }) => { const a = await tab(), b = await tab(); const u = api('B');
      const pb = b.evaluate(u => new Promise(r => { let n = 0; const e = performance.now() + 700, i = setInterval(() => { for (let q = 0; q < 2; q++) { n++; port.postMessage({ id: 'b' + n, url: u.replace('id=B', 'id=b' + n) }); } if (performance.now() > e) { clearInterval(i); setTimeout(() => r(n), 200); } }, 4); }), u);
      await ask(a, 'a1', D); const n = await pb; const j = await judge(b, hits()); const s = j.log.filter(x => x.ev === 'sent').length, z = await after(j.until, ask, b);
      return fin(j, { intents: n, sentBefore: s - 1, after: z }, s > 5 && n > s && z === 200); }],
    hidden: [3, async ({ cx, tab, ask, api, hits }) => { const a = await tab(), b = await tab(); const c = await cx.newCDPSession(b);
      await c.send('Emulation.setFocusEmulationEnabled', { enabled: false }); await a.bringToFront(); await sleep(200);
      const vis = await b.evaluate(() => document.visibilityState); await ask(a, 'a1', D);
      const rb = await b.evaluate(u => new Promise(r => setTimeout(async () => r({ v: document.visibilityState, ...await ask('b1', u) }), 300)), api('b1'));
      const j = await judge(b, hits()), z = await after(j.until, ask, b); return fin(j, { vis: rb.v, b: rb.refused, after: z }, vis === 'hidden' && rb.v === 'hidden' && rb.refused === 'pause' && z === 200); }],
    rearm: [5, async ({ tab, ask, hits }) => { const a = await tab(); await ask(a, 'a1', D); const r = [];
      for (let i = 0; i < 3; i++) { await a.evaluate(() => { port.close(); connect(); }); r.push((await ask(a, 'p' + i)).refused); await sleep(200); }
      const j = await judge(a, hits()), z = await after(j.until, ask, a); return fin(j, { refused: r.join(), after: z }, r.every(x => x === 'pause') && z === 200); }],
    reloadPeer: [3, async ({ tab, ask, hits }) => { const a = await tab(); const b = await tab(); const r1 = await ask(a, 'a1', D); await a.reload(); const r = await ask(a, 'a2');
      const j = await judge(b, hits()), z = await after(j.until, ask, a); return fin(j, { sameInst: r.inst === r1.inst, r: r.refused, after: z }, r.refused === 'pause' && z === 200); }],
    reloadSole: [5, async ({ tab, ask, hits }) => { const a = await tab(); const r1 = await ask(a, 'a1', D), t = Date.now(); await a.reload(); const r = await ask(a, 'a2'); const n = hits().length;
      const z = await after(t + 2000, ask, a); return { pass: r.refused === 'pause' && n === 1 && z === 200, sameInst: r.inst === r1.inst, r: r.refused, hitsInPause: n - 1, after: z }; }],
    closeAsker: [5, async ({ tab, ask, api, hits }) => { const a = await tab(), b = await tab(); await a.evaluate(u => { ask('a1', u); }, api('a1', D)); while (!hits().length) await sleep(5); await a.close(); await sleep(350);
      const r = await ask(b, 'b1'); const j = await judge(b, hits()), z = await after(j.until, ask, b); return fin(j, { b: r.refused, after: z }, !!j.d && r.refused === 'pause' && z === 200); }],
    lateReplies: [5, async ({ tab, ask, hits }) => { const a = await tab(), b = await tab(); const p2 = ask(b, 'b200', { hold: 900 }), p3 = ask(b, 'b503', { st: 503, ra: 1, hold: 500 }); await sleep(60);
      await ask(a, 'a1', D); const u0 = (await judge(a, hits())).until; const [x, y] = await Promise.all([p2, p3]); const r = await ask(b, 'b3'); const j = await judge(b, hits()), z = await after(j.until, ask, b);
      return fin(j, { late: x.status + '/' + y.status, shift: Math.round(j.until - u0), b3: r.refused, after: z }, x.status === 200 && y.status === 503 && j.until >= u0 - 2 && r.refused === 'pause' && z === 200); }],
    normal: [5, async ({ tab, ask, hits }) => { const a = await tab(), b = await tab(); const r = [], t0 = Date.now(); for (let i = 0; i < 10; i++) r.push(...await Promise.all([ask(a, 'a' + i), ask(b, 'b' + i)])); const ms = (Date.now() - t0) / 10;
      const j = await judge(a, hits()); const csp = await a.evaluate(u => fetch(u).then(() => 'прошёл', e => e.name), S.api('csp', 'x')); return fin(j, { ok: r.filter(x => x.status === 200).length, msPerPair: ms, insts: new Set(r.map(x => x.inst)).size, directFetch: csp }, r.every(x => x.status === 200) && !j.d && csp === 'TypeError' && !S.hits.some(h => h.run === 'csp')); }],
    restart: [5, async ({ tab, ask, hits }) => { const a = await tab(), b = await tab(); const r1 = await ask(a, 'a1', D), t = Date.now(); await a.close(); await b.close(); await sleep(300); const c = await tab(); const r = await ask(c, 'c1'), n = hits().length; const z = await after(t + 2000, ask, c);
      return { pass: r.inst !== r1.inst && r.refused === 'pause' && n === 1 && z === 200, newInst: r.inst !== r1.inst, r: r.refused, hitsInPause: n - 1, after: z }; }],
    restartPending: [5, async ({ tab, ask, api, hits }) => { const a = await tab(); await a.evaluate(u => { ask('a1', u); }, api('a1', { ...D, hold: 1500 })); while (!hits().length) await sleep(5); await a.close(); await sleep(200); const c = await tab(), t = Date.now(); const r = await ask(c, 'c1'); const j = await judge(c, []); await sleep(2500); const r2 = await ask(c, 'c2'), n = hits().length; const z = await after(j.until, ask, c);
      return { pass: r.refused === 'pause' && r2.refused === 'pause' && j.d.why === 'unknown-outcome' && n === 1 && z === 200, why: j.d.why, hitsInPause: n - 1, after: z }; }],
    otherVersion: [3, async ({ tab, ask, hits }) => { const a = await tab(); const r1 = await ask(a, 'a0'); const b = await tab('/page.html?v=2'); const r = await ask(b, 'b1'), n1 = hits().length; await ask(a, 'a1', D); const t = Date.now(); await a.close(); await sleep(300); const r2 = await ask(b, 'b2'), n = hits().length; const z = await after(t + 2000, ask, b);
      return { pass: r.refused === 'not-ready' && n1 === 1 && r2.refused === 'pause' && n === 2 && z === 200, twoInst: r.inst !== r1.inst, whileV1: r.refused, afterV1: r2.refused, after: z }; }],
    CONTROL: [6, async ({ tab, ask, api, hits }) => { const a = await tab('/control.html'), b = await tab('/control.html'); const pa = ask(a, 'a1', D).then(() => Date.now());
      const rb = b.evaluate(BUSY, api('b1')), t = await pa, x = await rb, extra = hits().filter(h => h.id !== 'a1' && h.at > t && h.at < t + 2000);
      return { pass: extra.length > 0, extraRequests: extra.map(h => h.id + '+' + (h.at - t) + 'мс').join(), b1: x[0].refused || x[0].status, b2: x[1].refused || x[1].status }; }],
  };
  const only = process.argv[2]?.split(','), jobs = []; const max = Math.max(...Object.values(T).map(x => x[0]));
  for (let i = 0; i < max; i++) for (const [name, [n, f]] of Object.entries(T)) if (i < n && (!only || only.includes(name))) jobs.push({ name, f: () => run(f) });
  const t0 = Date.now(), res = await pool(jobs, 3); console.log('Chromium', B.version(), 'сек', (Date.now() - t0) / 1000); await B.close(); S.close();
  fs.writeFileSync(__dirname + '/https-' + (process.argv[2] || 'all').slice(0, 5) + '.json', JSON.stringify(res));
  for (const n of Object.keys(T)) { const r = res.filter(x => x.name === n); if (r.length) { console.log(`${n} ${r.filter(x => x.pass).length}/${r.length}`); for (const { name, ...x } of r) console.log('   ', JSON.stringify(x)); } }
  process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
```

</details>

<details><summary>file.js · SHA256 <code>411e7808daca3725e1fa4258b0614a7041a2b27dc40b26932a0467edcfabd4a6</code></summary>

```js
const { fs, sleep, server, chrome, pool } = require('./lib');
(async () => {
  const S = await server(false); let k = 0; const D = { st: 503, ra: 2, hold: 200 }, W = fs.readFileSync(__dirname + '/dispatcher.js', 'utf8');
  const run = async f => { const run = 'f' + ++k, dir = fs.mkdtempSync(__dirname + '/ud-'); let C = await chrome(dir); const url = 'file://' + __dirname + '/file.html';
    const E = { api: (id, o) => S.api(run, id, o), hits: () => S.hits.filter(h => h.run === run), tab: async () => { const p = await C.cx.newPage(); await p.goto(url); return p; },
      ask: (p, id, o) => p.evaluate(([i, u]) => ask(i, u), [id, S.api(run, id, o)]), relaunch: async () => { C.kill(); await sleep(300); for (const x of ['SingletonLock', 'SingletonCookie', 'SingletonSocket']) fs.rmSync(dir + '/' + x, { force: true }); C = await chrome(dir); } };
    try { return await f(E); } finally { await C.b.close().catch(() => {}); C.kill(); await sleep(100); fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5 }); } };
  // Сервер — единственный судья: после выдачи 503 и до срока новых приходов быть не должно.
  const judge = (hits, ra = 2000) => { const d = hits.find(h => h.id === 'a1'); return { bad: hits.filter(h => h !== d && h.at >= d.out && h.at < d.out + ra).length, overlap: hits.filter(h => hits.some(g => g !== h && g.at < h.at && (g.out ?? Infinity) > h.at)).length, end: d.out + ra }; };
  const after = async (end, ask, p) => { await sleep(Math.max(0, end - Date.now()) + 100); return (await ask(p, 'z')).status; };
  const T = {
    sharedPrimitives: [3, async ({ tab }) => { const a = await tab(), b = await tab(); await a.evaluate(() => { navigator.locks.request('t', () => new Promise(() => {})); return wait(100); });
      const lock = await b.evaluate(() => navigator.locks.request('t', { ifAvailable: true }, l => l ? 'свободен' : 'занят')); await a.evaluate(() => tx('readwrite', s => s.put(42, 'q'))); const idb = await b.evaluate(() => tx('readonly', s => s.get('q'))); return { pass: lock === 'занят' && idb === 42, lock, idb }; }],
    dataWorkerRefuses: [3, async ({ tab, api, hits }) => { const ps = [await tab(), await tab()], r = []; for (const p of ps) r.push(await p.evaluate(([w, u]) => new Promise(r => { const q = new SharedWorker('data:text/javascript,' + encodeURIComponent(w), 'net').port, o = {}; q.onmessage = m => { if (m.data.log) { o.why = m.data.log.find(x => x.ev === 'closed')?.why; r(o); } else { o.inst = m.data.inst; o.refused = m.data.refused; q.postMessage('log'); } }; setTimeout(() => q.postMessage({ id: 'x', url: u }), 200); }), [W, api('x')]));
      return { pass: r.every(x => x.refused === 'not-ready') && !hits().length, twoInst: r[0].inst !== r[1].inst, refused: r[0].refused, why: r[0].why, hits: hits().length }; }],
    busy: [6, async ({ tab, ask, api, hits }) => { const a = await tab(), b = await tab(); const pa = ask(a, 'a1', D); const pb = b.evaluate(u => new Promise(r => { const late = new Promise(q => setTimeout(() => q(ask('b2', u.replace('id=b1', 'id=b2'))), 50)); setTimeout(async () => { busy(900); const x = ask('b1', u); r([await x, await late]); }, 0); }), api('b1')); const x = await pa, y = await pb; const j = judge(hits()), z = await after(x.until, ask, b); return { pass: x.status === 503 && y.every(q => q.refused === 'pause') && !j.bad && z === 200, b1: y[0].refused, b2: y[1].refused, bad: j.bad, after: z }; }],
    burst: [6, async ({ tab, ask, api, hits }) => { const a = await tab(), b = await tab(); const pb = b.evaluate(u => new Promise(r => { let n = 0; const all = [], e = performance.now() + 700, i = setInterval(() => { n++; all.push(ask('b' + n, u.replace('id=B', 'id=b' + n))); if (performance.now() > e) { clearInterval(i); Promise.all(all).then(x => r({ n, sent: x.filter(y => y.status).length })); } }, 10); }), api('B')); await sleep(80); const x = await ask(a, 'a1', D), y = await pb; const j = judge(hits()), z = await after(x.until, ask, b); return { pass: y.sent > 0 && !j.bad && !j.overlap && z === 200, intents: y.n, sent: y.sent, bad: j.bad, overlap: j.overlap, after: z }; }],
    reload: [5, async ({ tab, ask, hits }) => { const a = await tab(); const x = await ask(a, 'a1', D); await a.reload(); const r = await ask(a, 'a2'); const j = judge(hits()), z = await after(x.until, ask, a); return { pass: r.refused === 'pause' && !j.bad && z === 200, r: r.refused, bad: j.bad, after: z }; }],
    closeWaiting: [5, async ({ tab, ask, api, hits }) => { const a = await tab(), b = await tab(); await a.evaluate(u => { ask('a1', u); }, api('a1', { ...D, hold: 1200 })); while (!hits().length) await sleep(5); const pb = ask(b, 'b1'); await sleep(50); await a.close(); const r = await pb; const n = hits().length; const z = await after(r.until, ask, b); return { pass: r.refused === 'pause' && n === 1 && z === 200, b: r.refused, pauseMs: Math.round(r.until - Date.now() + 100), hitsInPause: n - 1, after: z }; }],
    normal: [5, async ({ tab, ask, hits }) => { const a = await tab(), b = await tab(); const r = [], t0 = Date.now(); for (let i = 0; i < 10; i++) r.push(...await Promise.all([ask(a, 'a' + i), ask(b, 'b' + i)])); return { pass: r.every(x => x.status === 200) && hits().length === 20, ok: r.filter(x => x.status === 200).length, msPerPair: (Date.now() - t0) / 10 }; }],
    killBrowser: [5, async ({ tab, ask, hits, relaunch }) => { let a = await tab(); const x = await ask(a, 'a1', { ...D, ra: 8 }); await relaunch(); a = await tab(); const left = x.until - Date.now(); const r = await ask(a, 'a2'); const j = judge(hits(), 8000), z = await after(x.until, ask, a); return { pass: left > 0 && r.refused === 'pause' && !j.bad && z === 200, leftMs: Math.round(left), r: r.refused, bad: j.bad, after: z }; }],
  };
  const only = process.argv[2]?.split(','), jobs = []; for (let i = 0; i < 6; i++) for (const [name, [n, f]] of Object.entries(T)) if (i < n && (!only || only.includes(name))) jobs.push({ name, f: () => run(f) });
  const t0 = Date.now(), res = await pool(jobs, 3); S.close(); console.log('file:// сек', (Date.now() - t0) / 1000); fs.writeFileSync(__dirname + '/file.json', JSON.stringify(res));
  for (const n of Object.keys(T)) { const r = res.filter(x => x.name === n); if (r.length) { console.log(`${n} ${r.filter(x => x.pass).length}/${r.length}`); for (const { name, ...x } of r) console.log('   ', JSON.stringify(x)); } } process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
```

</details>

<details><summary>hidden.js · SHA256 <code>769649b519bceb1e4dba9a4bc4ebbc16013ba878269e283ae5a0c4f57766ca4b</code></summary>

```js
const { fs, sleep, server } = require('./lib'), { spawn } = require('child_process'), c = require('crypto');
// Сырой CDP без Playwright: он держит все вкладки «видимыми».
(async () => {
  const tls = process.argv[2] === 'https', S = await server(tls);
  const spki = c.createHash('sha256').update(new c.X509Certificate(fs.readFileSync(__dirname + '/cert.pem')).publicKey.export({ type: 'spki', format: 'der' })).digest('base64');
  for (let k = 0; k < 3; k++) {
    const dir = fs.mkdtempSync(__dirname + '/ud-'), P = spawn('/opt/pw-browsers/chromium', ['--headless=new', '--no-sandbox', '--remote-debugging-port=0', '--user-data-dir=' + dir, ...(tls ? ['--ignore-certificate-errors-spki-list=' + spki] : []), 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'], detached: true });
    const url = await new Promise(r => { let b = ''; P.stderr.on('data', d => { b += d; const m = b.match(/ws:\/\/\S+/); if (m) r(m[0]); }); });
    const ws = new WebSocket(url), w = new Map(); let n = 0; await new Promise(r => ws.onopen = r); ws.onmessage = m => { const d = JSON.parse(m.data); w.get(d.id)?.(d.result ?? d.error); };
    const cmd = (method, params = {}, sessionId) => new Promise(r => { w.set(++n, r); ws.send(JSON.stringify({ id: n, method, params, sessionId })); });
    const tab = async path => { const { targetId } = await cmd('Target.createTarget', { url: (tls ? S.base + '/page.html' : 'file://' + __dirname + '/' + path) }); const { sessionId } = await cmd('Target.attachToTarget', { targetId, flatten: true }); await sleep(500);
      return { targetId, ev: async e => (await cmd('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true }, sessionId)).result?.value }; };
    if (!tls) { fs.mkdirSync(__dirname + '/other', { recursive: true }); fs.copyFileSync(__dirname + '/file.html', __dirname + '/other/copy.html'); }
    const b = await tab('file.html'), a = await tab('other/copy.html'), u = (id, o) => JSON.stringify(S.api('h' + k, id, o)); await cmd('Target.activateTarget', { targetId: a.targetId }); await sleep(300);
    const pb = b.ev(`new Promise(r=>setTimeout(async()=>r({h:document.visibilityState,t:Date.now(),...await ask('b1',${u('b1')})}),600))`);
    const x = await a.ev(`ask('a1',${u('a1', { st: 503, ra: 4, hold: 200 })})`), t = Date.now(), rb = await pb, n1 = S.hits.filter(h => h.run === 'h' + k).length;
    await sleep(t + 4100 - Date.now()); const z = await b.ev(`ask('b2',${u('b2')})`), hz = await b.ev('document.visibilityState');
    console.log(process.argv[2], JSON.stringify({ pass: x.status === 503 && rb.h === 'hidden' && rb.refused === 'pause' && n1 === 1 && z.status === 200, vis: rb.h, askAfterDenyMs: rb.t - t, b1: rb.refused, hitsInPause: n1 - 1, after: z.status, visAfter: hz }));
    ws.close(); process.kill(-P.pid, 'SIGKILL'); await sleep(150); fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5 });
  }
  process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
```

</details>

Проба воркеров в file://, `page.html` скопировать рядом как `copy.html`:

<details><summary>probe/worker.js · SHA256 <code>b24726846e0ac8bcf5bb7ad688314bf2f95daf68188aa3aad5cec723e57e35eb</code></summary>

```js
const id=crypto.randomUUID().slice(0,8);let n=0;
onconnect=e=>{const p=e.ports[0];n++;p.onmessage=async m=>{const r={id,n,origin:self.origin,secure:isSecureContext};
try{r.idb=await new Promise((a,b)=>{const q=indexedDB.open('x');q.onsuccess=()=>a('ok');q.onerror=()=>b(q.error)})}catch(x){r.idb=x.name+': '+x.message}
try{r.locks=await navigator.locks.request('a',()=>'ok')}catch(x){r.locks=x.name+': '+x.message}
try{r.fetch=(await fetch(m.data)).status}catch(x){r.fetch=x.name+': '+x.message}
p.postMessage(r)}};
```

</details>

<details><summary>probe/page.html · SHA256 <code>4b3e2c80f0cdb31be3b843a920980db0256868d222f2dc49afa61b464efd8fd7</code></summary>

```html
<!doctype html><meta charset=utf-8><script>
function tryW(url,name='d'){return new Promise(r=>{try{const w=new SharedWorker(url,name);w.onerror=e=>r('onerror '+(e.message||'(без текста)'));w.port.onmessage=m=>r(m.data);w.port.postMessage(API);setTimeout(()=>r('timeout'),3000)}catch(x){r(x.name+': '+x.message)}})}
</script>
```

</details>

<details><summary>probe/probe.js · SHA256 <code>57ccac1e6a7692ad6ba49291d86290a50d5d06249fad6225992fb3efb6c1bbd4</code></summary>

```js
const {chromium}=require('playwright'),{spawn}=require('child_process'),fs=require('fs'),http=require('http');
(async()=>{
const srv=http.createServer((q,s)=>{s.writeHead(200,{'access-control-allow-origin':'*'});s.end('ok')}).listen(0,'127.0.0.1');await new Promise(r=>srv.on('listening',r));
const API=`http://127.0.0.1:${srv.address().port}/api`;
const dir=fs.mkdtempSync(__dirname+'/ud');
const args=['--headless=new','--no-sandbox','--remote-debugging-port=0','--user-data-dir='+dir,'about:blank'];
const c=spawn('/opt/pw-browsers/chromium',args,{stdio:['ignore','ignore','pipe']});
c.on('exit',x=>console.log('browser exit',x));const ws=await new Promise(r=>{let b='';c.stderr.on('data',d=>{b+=d;const m=b.match(/ws:\/\/\S+/);if(m)r(m[0])})});
const b=await chromium.connectOverCDP(ws);console.log(b.version(),args.slice(0,2));
const cx=b.contexts()[0];const W=fs.readFileSync(__dirname+'/worker.js','utf8');
const ps=[];for(const f of ['page.html','page.html','copy.html']){const p=await cx.newPage();p.on('console',m=>console.log('  console:',m.text()));await p.goto('file://'+__dirname+'/'+f);await p.evaluate(a=>{window.API=a},API);ps.push(p)}
console.log('page',await ps[0].evaluate(async()=>{const r={origin:self.origin,secure:isSecureContext};try{r.idb=await new Promise((a,b)=>{const q=indexedDB.open('x');q.onsuccess=()=>a('ok');q.onerror=()=>b(q.error)})}catch(x){r.idb=x+''}try{r.locks=await navigator.locks.request('a',()=>'ok')}catch(x){r.locks=x+''}try{localStorage.k=1;r.ls='ok'}catch(x){r.ls=x+''}return r}));
for(const [k,fn] of Object.entries({file:()=>tryW('worker.js'),blob:W=>tryW(URL.createObjectURL(new Blob([W],{type:'text/javascript'}))),data:W=>tryW('data:text/javascript,'+encodeURIComponent(W)),dataOther:W=>tryW('data:text/javascript,'+encodeURIComponent('/*v2*/'+W))}))
 for(const p of ps)console.log(k,JSON.stringify(await p.evaluate(fn,W)));
await b.close().catch(()=>{});c.kill();srv.close();
})().catch(e=>{console.error(e);process.exit(1)});
```

</details>
