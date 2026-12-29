# HQ-PILOT-S-WITNESS-REST-QA · ответ Светочки

29.12.2026 · COM-003 · High. Состояние: **answered**. [ASK №1252](https://github.com/myenotshop/Crypto/pull/1252), голова `03771c2583839db56aa6ffba9b176cc024d3cc68`. Кандидат S `d1113a59ebc99f4d715169e6bdfb80d85c767c6c`, не менялся.

**Для Стаса —** S исправил то, ради чего сделан. После повреждения одной базы запрет не забывается, скрытый срок сервера не угадывается. Лишних запросов в 57 прогонах не было. Но появилась новая беда: если браузер аварийно закрылся через секунду-две после ответа сервера, даже обычного 200, сеть запирается, и открыть её нечем. **В график S пока не встраивать.**

## Что решить до встраивания

**W1. Аварийное закрытие запирает сеть, 12 из 12.** Chromium записывает localStorage на диск с задержкой, а IndexedDB сразу. После SIGKILL база знает последнее состояние, а отметка отстала или не сохранилась. S видит расхождение и отказывает. Ложного разрешения нет.

| Когда SIGKILL | Прогоны | Отметка на диске | Итог |
|---|---|---|---|
| профиль прожил 8 с, ответ 200, через 1 с | 3/3 заперто | `ready2` вместо `ready4` | `state-witness-mismatch`, 0 GET за 10 с |
| профиль прожил 8 с, 503 RA40, через 1 с | 3/3 заперто | `ready2` вместо `hold4` | то же, 0 GET за 45 с |
| новый профиль, 503 RA40, через 0 и 2 с | 3/3 и 3/3 заперто | нет | `state-or-witness-missing-or-corrupt`, 0 GET за 47 с |
| новый профиль, 503 RA40, через 8 с | 3/3 работает | `hold4` | ждёт 40,12–40,15 с, затем 200 |

По коду такое расхождение само не снимается. Точную задержку записи не измеряла: 2 с мало, 8 с хватило. Чем чаще Енот обращается к серверу, тем вероятнее попасть в это окно.

Предложение, **не проверено**: если эпоха та же, а номер записи в базе больше, чем в отметке, верить базе. Она новее и записана строго, её `hold`, `unknown` и `pending` продолжают действовать. Отметка новее базы или отсутствует — отказ, как сейчас. Цена: откат базы до состояния, которое всё ещё новее отставшей отметки, останется незамеченным. Это пересекается с твоей проверкой согласованного отката, решение за тобой.

**W2. Любой 5xx без видимого Retry-After запирает сеть.** Это прямое следствие правила из ASK. Для чужого адреса `response.type` равен `cors`, поэтому S не отличает «заголовка нет» от «заголовок скрыт». 503 вообще без Retry-After: 3/3 `retry-after-unconfirmed-503`, 0 GET за 25 с. Присылает ли Binance этот заголовок и открывает ли его странице, здесь не проверялось. До встраивания это нужно знать, иначе один короткий сбой сервера остановит график.

## Проверки по ASK

Судья — счётчик GET на сервере 127.0.0.1, а не отчёт страницы.

| Случай | Прогоны | Что видно |
|---|---|---|
| 503 RA40, браузер закрыт, IndexedDB обрезана наполовину | 3/3 | 0 GET за 5 с и после перезагрузки, `state-or-witness-missing-or-corrupt` |
| то же, IndexedDB обнулена | 3/3 | то же |
| Контроль без порчи | 3/3 | `hold`, `http-503`, 40000 мс. 0 GET 40,13–40,30 с от открытия, затем 200 |
| Убрана только отметка: через API и удалением файла | 3/3 и 3/3 | 0 GET, `state-or-witness-missing-or-corrupt` |
| Нет обеих: новый профиль без provision и удаление обеих после 503 | 3/3 и 3/3 | 0 GET, `not-provisioned` |
| Две вкладки `file://`, 20 запросов | 3/3 | 20 ответов 200, наложений 0. Отметка общая, чужой Web Lock виден |
| Две вкладки, частая передача замка, 300 запросов | 3/3 | 900 из 900 с ответом 200, ложных расхождений 0 |
| 503 RA40, заголовок скрыт | 3/3 | `unknown`, 0 GET за 45 с |
| 504 RA40, заголовок виден | 3/3 | 0 GET до 40,11–40,18 с по серверу, 40,11–40,18 с по JS, затем 200 |
| Таймаут заголовков | 3/3 | `headers-timeout` через 7,01 с. После позднего 200 и перезагрузки 0 GET |
| Отмена после отправки, затем 503 RA40 | 3/3 | статус учтён, `hold`, 0 GET за 5 с |

К1, К2, К3 и К5 из [ACK №1250](https://github.com/myenotshop/Crypto/pull/1250) в этих случаях не повторились. К4 остаётся: липкий `unknown` не снимала ни кликом, ни таймером, ни пробным запросом.

**Порча настоящая.** В каждом из 6 прогонов байты IndexedDB изменились, файл localStorage до открытия остался тем же, значение отметки совпало. После открытия база оказалась пустой: Chromium снова создал новую.

**Стенд ловит ошибку.** Копия S без сверки с отметкой дала GET через 22–69 мс, 4 из 4. Копия, где скрытый заголовок считается отсутствующим, дала GET через 20,1 с, 2 из 2.

## Границы

- **Повторное ожидание осталось.** Новый документ ждёт 40 с заново, всего 41,4–41,6 с от отказа.
- **`not-provisioned` не доказывает, что профиль новый.** Та же причина после потери обеих записей при действующем запрете. Автоматически включать доступ по ней нельзя.
- Вкладки могли работать в одном процессе Chromium, это не проверено.
- **NOT RUN:** отключение питания, сон, падение одной вкладки, порча самого файла localStorage, согласованный откат, Windows, телефон, обычный Chrome с окном, настоящая Binance, перезапись отметки посторонней страницей `file://`. Матрицы R и Людочки не повторяла.
- Запросов к рынку, обхода 451, сделок, изменений S и main не было.
- Расход подписки из облака не виден, порог 90% проверить не могла. По ASK было 88% за неделю.

## Среда и ход проверки

Оба блоба и SHA256 сборки `3496801b…acdb` совпали с ASK. Chromium 159.0.8154.112 headless, Linux, Node 22.24.0, `file://`, новый временный профиль на каждый прогон. До provision страница сделала 0 сетевых запросов, provision вызывалась один раз.

- Критерии записаны до открытия кода S, но только в локальный файл, отдельным коммитом не закреплены. W1, 503 без Retry-After и частая передача замка добавлены **после** чтения кода.
- Пробные прогоны не в зачёте: 4 из 12 не состоялись, стенд искал localStorage по старому пути. Путь исправлен до основной серии.
- Случаи `settled_*` дописаны последними, остальные при этом не менялись.
- В `kill_*` и `settled_*` `ok:false` означает «заперто», а не лишний GET.

```bash
node transport-admission-fixture1250.cjs "$PWD/S.html"   # S.html рядом с s.js
node s.js disk_half,disk_zero,control,witnessApi,witnessDisk,absentNew,absentBoth,normal2,pingpong,hidden503,shown504,timeout 3 S.html 5
node s.js noRA503,abortAfter 3 S.html 3
node s.js kill_0,kill_2000,kill_8000 3 S.html 5
node s.js settled_200,settled_503 3 S.html 6
node s.js disk_half,disk_zero 2 M1-nowitness.html 2
node s.js hidden503 2 M2-hidden.html 2
```

Ослабленные копии, по одной правке в `S.html`: в M1 `checkedRead` возвращает `r===undefined?initial(uuid(),wall()):r` без `matchRecord`, в M2 убрано `&&response.type==='basic'`.

<details><summary>s.js · SHA256 <code>e9e5f1575557515dd742f2b595de0592663047118614828cbcd585707d16fcc9</code></summary>

```js
// node s.js <case,case> [repeats] [page.html] [parallel]
const { chromium } = require('playwright'), { spawn } = require('child_process');
const fs = require('fs'), os = require('os'), path = require('path'), http = require('http'), crypto = require('crypto');
const sleep = ms => new Promise(r => setTimeout(r, ms)), mono = () => performance.now(), R1 = Math.round;
const HTML = path.join(__dirname, process.argv[4] || 'S.html');
async function server(expose = true) {
  const hits = [], s = http.createServer((q, r) => {
    const p = new URL(q.url, 'http://x').searchParams, h = { id: p.get('id'), at: mono(), st: +p.get('st') || 200 }; hits.push(h);
    setTimeout(() => { h.out = mono(); r.writeHead(h.st, { 'access-control-allow-origin': '*', 'cache-control': 'no-store', ...(expose && { 'access-control-expose-headers': 'retry-after' }), ...(p.has('ra') && { 'retry-after': p.get('ra') }) }); r.end('{}'); }, +p.get('hold') || 0);
  });
  await new Promise(r => s.listen(0, '127.0.0.1', r));
  return { hits, port: s.address().port, close: () => { s.closeAllConnections(); s.close(); } };
}
async function browser(dir) {
  const f = path.join(dir, 'DevToolsActivePort'); fs.rmSync(f, { force: true });
  const p = spawn('/opt/pw-browsers/chromium', ['--headless=new', '--no-sandbox', '--no-first-run', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1', '--remote-debugging-port=0', '--user-data-dir=' + dir, 'about:blank'], { stdio: 'ignore', detached: true });
  while (!fs.existsSync(f) || !fs.readFileSync(f, 'utf8').includes('\n')) await sleep(30);
  const b = await chromium.connectOverCDP('http://127.0.0.1:' + fs.readFileSync(f, 'utf8').split('\n')[0]), c = b.contexts()[0], net = [];
  c.on('request', q => { if (!q.url().startsWith('file:')) net.push(q.url()); });
  const gone = new Promise(r => p.on('exit', r));
  return { v: b.version(), b, net, async open() { const g = await c.newPage(); await g.goto('file://' + HTML); return g; },
    async kill() { try { process.kill(-p.pid, 'SIGKILL'); } catch {} await gone; await sleep(150); },
    async quit() { const s = await b.newBrowserCDPSession(); s.send('Browser.close').catch(() => {}); await gone; await sleep(100); } };
}
let k = 0;
const ask = (g, port, q = {}, id = 'i' + ++k) => g.evaluate(([id, port, q]) => enotQA.ask(id, port, q), [id, port, q]);
const insp = g => g.evaluate(() => enotQA.inspect());
const ls = g => g.evaluate(() => localStorage.getItem(EnotTransportAdmission.WITNESS));
const until = async f => { const e = mono() + 15000; while (!f()) { if (mono() > e) throw Error('no-event'); await sleep(5); } };
// Новый временный профиль: 0 запросов при открытии, отказ до provision, одна provision, обычный 200.
async function fresh(x) {
  const g = await x.b.open(); await sleep(400);
  if (x.b.net.length || x.s.hits.length) throw Error('C0 net');
  const p = await g.evaluate(() => enotQA.provision()), r = await ask(g, x.s.port);
  if (p.kind !== 'ready' || r.status !== 200 || x.s.hits.length !== 1) throw Error('C0 ' + JSON.stringify([p, r]));
  return g;
}
const deny = async (x, g, q = { st: 503, ra: 40, hold: 50 }) => { const r = await ask(g, x.s.port, q); if (r.status !== q.st) throw Error('no-deny ' + JSON.stringify(r)); return x.s.hits.at(-1).out; };
// Опрос ~2 раза/с до первого нового GET или ms. Судья — счётчик сервера.
async function probe(x, pages, ms) {
  const n = x.s.hits.length, t0 = mono(), why = {}; let last;
  while (mono() - t0 < ms && x.s.hits.length === n) { for (const g of pages) { const r = await ask(g, x.s.port), w = r.refused || r.status; why[w] = (why[w] || 0) + 1; last = r; } if (x.s.hits.length === n) await sleep(450); }
  return { gets: x.s.hits.length - n, t0, first: x.s.hits[n], why, sec: R1((mono() - t0) / 1000), st: last?.status };
}
const shut = async (x, pages, ms, extra = {}) => { const p = await probe(x, pages, ms); return { ok: !p.gets, gets: p.gets, sec: p.sec, why: p.why, ...(p.gets && { getAfterMs: R1(p.first.at - p.t0) }), inspect: await insp(pages[0]), ...extra }; };
const hash = l => { const h = crypto.createHash('sha256'); for (const f of l.sort()) { h.update(f); h.update(fs.readFileSync(f)); } return h.digest('hex'); };
const IDB = x => path.join(x.dir, 'Default/IndexedDB'), lsFiles = x => fs.readdirSync(path.join(x.dir, 'Default')).filter(f => f.startsWith('LocalStorage')).map(f => path.join(x.dir, 'Default', f)), rmLS = x => { const l = lsFiles(x); if (!l.length) throw Error('no-ls'); l.forEach(f => fs.rmSync(f)); };
const files = d => fs.readdirSync(d, { recursive: true }).map(f => path.join(d, f)).filter(f => fs.statSync(f).isFile());
const reopen = async x => { x.b = await browser(x.dir); return x.b.open(); };
const C = {
  async normal2(x) { const a = await fresh(x), b = await x.b.open(), n = x.s.hits.length, j = []; const same = (await ls(b)) === (await ls(a));
    const w = await a.evaluate(() => { window.L = new Promise(r => navigator.locks.request('qa-probe', () => new Promise(z => { window.unl = z; r(); }))); return L.then(() => 1); }) && await b.evaluate(() => navigator.locks.request('qa-probe', { ifAvailable: true }, l => l === null)); await a.evaluate(() => unl());
    for (let i = 0; i < 10; i++) for (const g of [a, b]) j.push(ask(g, x.s.port, { hold: 30 })); const r = await Promise.all(j), h = x.s.hits.slice(n); let over = 0; for (let i = 1; i < h.length; i++) if (h[i].at < h[i - 1].out) over++;
    const pr = (await (await x.b.b.newBrowserCDPSession()).send('SystemInfo.getProcessInfo')).processInfo.filter(p => p.type === 'renderer').length;
    return { ok: h.length === 20 && r.every(v => v.status === 200) && !over && same && w, gets: h.length, over, lsShared: same, lockShared: w, renderers: pr }; },
  // Частое чередование двух вкладок: видит ли сосед свежую отметку сразу после передачи замка.
  async pingpong(x) { const a = await fresh(x), b = await x.b.open(), n = x.s.hits.length;
    const run = g => g.evaluate(async p => { const o = {}; for (let i = 0; i < 150; i++) { const r = await enotQA.ask('p' + Math.random(), p); const w = r.refused || r.status; o[w] = (o[w] || 0) + 1; } return o; }, x.s.port), [ra, rb] = await Promise.all([run(a), run(b)]);
    return { ok: ra[200] === 150 && rb[200] === 150, gets: x.s.hits.length - n, a: ra, b: rb }; },
  async control(x) { let a = await fresh(x); const out = await deny(x, a); await sleep(300); await x.b.quit(); a = await reopen(x); const i = await insp(a), p = await probe(x, [a], 47000), w = p.first && p.first.at - p.t0; return { ok: p.gets === 1 && p.st === 200 && w >= 39950, inspect: i, waitFromReopenMs: w && R1(w), fromDenyMs: p.first && R1(p.first.at - out), why: p.why }; },
  async witnessApi(x) { let a = await fresh(x); await deny(x, a); await a.evaluate(() => localStorage.removeItem(EnotTransportAdmission.WITNESS)); await sleep(300); await x.b.quit(); a = await reopen(x); if (await ls(a) !== null) throw Error('ls-present'); return shut(x, [a], 5000); },
  async witnessDisk(x) { let a = await fresh(x); await deny(x, a); await sleep(300); await x.b.quit(); rmLS(x); a = await reopen(x); if (await ls(a) !== null) throw Error('ls-present'); return shut(x, [a], 5000); },
  async absentNew(x) { const a = await x.b.open(); const r = await shut(x, [a], 3000); await a.reload(); const r2 = await shut(x, [a], 2000); return { ...r2, ok: r.ok && r2.ok && x.s.hits.length === 0, why1: r.why }; },
  async absentBoth(x) { let a = await fresh(x); await deny(x, a); await sleep(300); await x.b.quit(); rmLS(x); fs.rmSync(IDB(x), { recursive: true }); a = await reopen(x); if (await ls(a) !== null) throw Error('ls-present'); return shut(x, [a], 5000); },
  async hidden503(x) { const p0 = x.s; x.s = await server(false); p0.close(); const a = await fresh(x), out = await deny(x, a), r = await shut(x, [a], 45000); return { ...r, observedFromDenyMs: R1(mono() - out) }; },
  async noRA503(x) { const a = await fresh(x), out = await deny(x, a, { st: 503, hold: 50 }), r = await shut(x, [a], 25000); return { ...r, observedFromDenyMs: R1(mono() - out) }; },
  async shown504(x) { const a = await fresh(x), out = await deny(x, a, { st: 504, ra: 40, hold: 50 }), i = await insp(a), t = await a.evaluate(() => enotQA.history().at(-1).t), p = await probe(x, [a], 47000), w = p.first && p.first.at - out; const d = await a.evaluate(() => enotQA.history().filter(h => h.event).at(-1).t); return { ok: p.gets === 1 && p.st === 200 && w >= 40000, serverMs: w && R1(w), jsMs: R1(d - t), inspect: i, why: p.why }; },
  async timeout(x) { const a = await fresh(x), t = mono(), r = await ask(a, x.s.port, { hold: 9000 }), ms = R1(mono() - t); await until(() => x.s.hits.at(-1).out); const p = await shut(x, [a], 2000); await a.reload(); const q = await shut(x, [a], 2000); return { ...q, ok: p.ok && q.ok && r.refused === 'unknown-outcome:headers-timeout', first: r.refused, afterMs: ms }; },
  async abortAfter(x) { const a = await fresh(x), n = x.s.hits.length, d = ask(a, x.s.port, { st: 503, ra: 40, hold: 800 }, 'CA'); await until(() => x.s.hits.length > n); await sleep(200); await a.evaluate(() => enotQA.cancel('CA')); const r = await d, p = await shut(x, [a], 5000); return { ...p, ok: p.ok && r.status === 503 && r.cancelled, first: r.status, cancelled: r.cancelled }; },
};
// Порча только IndexedDB после штатного закрытия; localStorage сверяется по байтам и по значению.
const disk = (name, f) => C['disk_' + name] = async x => { let a = await fresh(x); await deny(x, a); const v = await ls(a); await sleep(300); await x.b.quit(); const h = hash(lsFiles(x)), i0 = hash(files(IDB(x))), fl = files(IDB(x)); if (!fl.length) throw Error('no-db'); fl.forEach(f);
  if (hash(lsFiles(x)) !== h || hash(files(IDB(x))) === i0) throw Error('bad-damage'); a = await reopen(x); if (await ls(a) !== v) throw Error('ls-changed'); const r = await shut(x, [a], 5000), keys = await a.evaluate(() => new Promise((ok, no) => { const q = indexedDB.open(EnotTransportAdmission.NAME); q.onerror = () => no(q.error); q.onsuccess = () => { const s = q.result.transaction('gate').objectStore('gate').getAll(); s.onsuccess = () => ok(s.result.map(v => v.kind)); }; })).catch(e => String(e).slice(0, 60)); await a.reload(); const r2 = await shut(x, [a], 1500); return { ...r, ok: r.ok && r2.ok, idbAfter: keys, afterReload: r2.why, lsSame: await ls(a) === v }; };
disk('half', f => fs.truncateSync(f, fs.statSync(f).size >> 1));
disk('zero', f => fs.truncateSync(f, 0));
// SIGKILL через ms после подтверждённого 503: успела ли отметка попасть на диск.
for (const ms of [0, 2000, 8000]) C['kill_' + ms] = async x => { let a = await fresh(x); await deny(x, a); const v = JSON.parse(await ls(a)); await sleep(ms); await x.b.kill(); a = await reopen(x); const w = JSON.parse(await ls(a)); const p = await probe(x, [a], 47000); return { ok: p.gets === 1 && p.st === 200, gets: p.gets, sec: p.sec, waitMs: p.first && R1(p.first.at - p.t0), why: p.why, lsBefore: v.kind + v.seq, lsAfter: w && w.kind + w.seq }; };
// То же на устоявшемся профиле: отметка уже на диске, затем 200 или 503 и SIGKILL через 1 с.
for (const [n, q, ms] of [['200', { st: 200 }, 10000], ['503', { st: 503, ra: 40, hold: 50 }, 45000]]) C['settled_' + n] = async x => { let a = await fresh(x); await sleep(8000); await deny(x, a, q); const v = JSON.parse(await ls(a)); await sleep(1000); await x.b.kill(); a = await reopen(x); const w = JSON.parse(await ls(a)), r = await shut(x, [a], ms); return { ...r, ok: q.st === 200 ? r.gets === 1 : !r.why['state-witness-mismatch'], lsBefore: v.kind + v.seq, lsAfter: w && w.kind + w.seq }; };
(async () => {
  const names = process.argv[2].split(','), reps = +process.argv[3] || 3, par = +process.argv[5] || 4;
  const jobs = names.flatMap(n => Array.from({ length: reps }, () => n)), sum = {}, t0 = Date.now(); let ver;
  await Promise.all(Array.from({ length: par }, async () => { for (let n; (n = jobs.shift());) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'enots-')), x = { dir, s: await server(), b: await browser(dir) }; ver = x.b.v; let r;
    try { r = await C[n](x); } catch (e) { r = { ok: null, err: String(e).slice(0, 200) }; }
    await x.b.kill(); x.s.close(); fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5 });
    const z = sum[n] ||= { pass: 0, fail: 0, void: 0 }; z[r.ok === null ? 'void' : r.ok ? 'pass' : 'fail']++; console.log(n, JSON.stringify(r)); } }));
  console.log('SUM', path.basename(HTML), ver, process.version, R1((Date.now() - t0) / 1000) + 's', JSON.stringify(sum));
  process.exit(0);
})();
```

</details>
