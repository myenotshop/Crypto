'use strict';
/* HQ-PROTECT, две кнопки симулятора: «Пауза» (pause) и «Беру управление» (takeover).
   SRC=папка с auto-a.js и остальными модулями   node p3.js [--json]     код 0 только если всё как ожидается, 1 есть ошибки, 2 нет db.control, 3 набор не завершился
   НАСТОЯЩЕЕ: цены и время свечей M5 из ../auto-a/prices.json, процессы и файл SQLite в проверке гонок.
   СИНТЕТИЧЕСКОЕ: заявки, сделки, причины отмены, нажатия кнопок, сбои. Биржи, сети и отправки нет.
   Ожидания записаны вручную до появления кода. [a, b] в ожидании: допустим любой из ответов. */
const fs = require('node:fs'), os = require('node:os'), path = require('node:path'), { isDeepStrictEqual: same } = require('node:util');
const { fork } = require('node:child_process'), { once } = require('node:events'), { DatabaseSync } = require('node:sqlite');
if (!process.env.SRC) throw Error('SRC=папка с кодом');
const from = f => require(path.resolve(process.env.SRC, f)), L = from('ledger.js'), { open } = from('auto-a.js');
const connect = file => open(file, { simulatedRetry: 'A1' }), clock = () => Number(process.hrtime.bigint() / 1000n);       // мкс, часы общие для процессов

// ---- дочерний процесс для гонок: ждёт, выполняет одно действие, возвращает ответ и время начала и конца
if (process.argv[2] === 'child') {
  let job, db, raw, look;
  process.on('message', m => {
    if (typeof m === 'object') { job = m; db = connect(m.file); if (m.probe) { raw = new DatabaseSync(m.file, { readOnly: true, timeout: 5000 }); look = raw.prepare(m.probe); } return process.send('готов'); }
    while (clock() < m + job.spin);
    const start = clock(); let r; try { r = db[job.call](...job.args) ?? 'принят'; } catch (e) { r = `отказ: ${e.message}`; }
    const end = clock(), seen = look?.get().n; db.close(); raw?.close(); raw = look = undefined; process.send({ r, seen, start, end });
  });
  return;
}

const market = require('../auto-a/prices.json').symbols, dir = fs.mkdtempSync(path.join(os.tmpdir(), 'p3-'));
const TECH = { by: 'venue', code: 'ENGINE_ABORT' }, MANUAL = { by: 'user', code: 'USER_CANCEL' };
let files = 0; const newFile = () => path.join(dir, `${++files}.db`);

/* Одна позиция 100 без стопа. host — общая база для нескольких позиций. Основа — Sim из ../r4/r4.js. */
class Sim {
  constructor({ symbol, side, day }, { host, account = 'sim', permit = 'P' } = {}) {
    const m = market[symbol], [time, entry, , , exit] = m.candles[day], file = newFile();
    this.host = host ?? { file, db: connect(file) };
    Object.assign(this, { opt: { symbol, side, day }, side, exit, now: time, n: 0, events: [], filled: 0, status: 'accepted', cancel: undefined, trades: [], X: `${permit}:exit:1`, permit, account });
    this.tag = { account, instrument: symbol, permit, incident: `${permit}-loss` };
    this.plan = { permit, account, instrument: symbol, side, entry, stop: Math.round(entry * (1 - side * 0.01)), qty: 100, feePpm: 400, protectMs: 1000, priceScale: m.priceScale, qtyScale: m.qtyScale, requireTradeId: true };
    const p = permit, T = this.tag;
    this.rec = (id, kind, status, filled) => ({ ...T, id, kind, side: kind === 'entry' ? side : -side, qty: 100, reduceOnly: kind !== 'entry', price: kind === 'entry' ? entry : kind === 'protect' ? this.plan.stop : null, status, filled, final: status !== 'accepted' });
    this.setup = [this.rec(`${p}:entry`, 'entry', 'filled', 100), this.rec(`${p}:protect:1`, 'protect', 'canceled', 0), this.rec(`${p}:protect:2`, 'protect', 'rejected', 0)];
    this.entryFill = { ...T, order: `${p}:entry`, qty: 100, price: entry, tradeId: `${p}-in` };
    this.tell({ type: 'confirmed' }); this.tell({ type: 'sent', command: `${p}:entry` }); this.tell({ type: 'fill', order: `${p}:entry`, qty: 100, price: entry, tradeId: `${p}-in` });
    this.tell({ type: 'sent', command: `${p}:protect:1` }); this.tell({ type: 'order', order: `${p}:protect:1`, status: 'accepted' }); this.tell({ type: 'order', order: `${p}:protect:1`, status: 'canceled', filled: 0 });
    this.tell({ type: 'sent', command: `${p}:protect:2` }); this.tell({ type: 'order', order: `${p}:protect:2`, status: 'rejected' });
    this.db.enroll(T, this.plan); this.seen = this.watch();
  }
  get db() { return this.host.db; }
  restart() { this.host.db.close(); this.host.db = connect(this.host.file); return this; }
  // Свежий снимок до первой попытки. Возвращает, приняла ли его программа.
  watch() {
    const g = this.gen ?? 0, t = this.now, T = this.tag, packs = (asOf, version) => [this.setup, [this.entryFill], this.side * 100].map((data, i) => ({ ...T, cycle: 'c1', kind: ['orders', 'fills', 'position'][i], data, asOf, received: asOf + 1, version, complete: true, instrumentWide: true, exclusive: true, foreignActivity: false }));
    const ok = this.db.observe(this.permit, g, this.log(), { ...T, cycle: 'c1', start: t, maxAge: 250, routeFrozen: true, reserved: false, modelReduceOnly: true, outboundPending: 0 }, packs(t + 1, `a${g}`));
    this.gen = g + 1; this.ask = { ...T, now: t + 10, generation: this.gen, version: `a${g}`, cycle: 'c1', recheck: packs(t + 4, `b${g}`) }; this.now = t + 12;
    return ok;
  }
  tell(e) { this.now += 10; this.events.push({ id: `m${++this.n}`, t: this.now, ...e }); return this; }
  log() { return L.dump(this.events.reduce((s, e) => L.step(s, e).state, L.create(this.plan))); }
  sent() { this.events.push({ id: `m${++this.n}`, t: this.ask.now, type: 'sent', command: this.X }); }
  claim() { const r = this.db.claim(this.ask); if (r.decision === 'simulate_once') { this.first = r; this.sent(); } return r.decision === 'simulate_once' ? `первая ${r.qty}` : 'ждать'; }
  ending(qty, cause) {                                        // первая исполнена на qty и снята
    if (qty) { this.now += 1; this.filled += qty; const f = { order: this.X, qty, price: this.exit, tradeId: `${this.permit}-x1` }; this.trades.push(f); this.tell({ type: 'fill', ...f }); }
    if (qty < 100) { this.now += 1; this.status = 'canceled'; this.cancel = cause && { order: this.X, account: this.account, instrument: this.tag.instrument, at: this.now, ...cause }; this.tell({ type: 'order', order: this.X, status: 'canceled', filled: qty, ...(cause && { cancel: this.cancel }) }); } else this.status = 'filled';
    return this;
  }
  cut(over = {}) {
    const asOf = this.now += 2; this.now += 2;
    return structuredClone({ ...this.tag, manual: false, cancelRequests: [], complete: true, instrumentWide: true, exclusive: true, foreignActivity: false, frozen: true, outboundPending: 0, reduceOnlySupported: true, live: this.status === 'accepted' ? [this.X] : [],
      position: this.side * (100 - this.filled) || 0, orders: [...this.setup, { ...this.rec(this.X, 'exit', this.status, this.filled), ...(this.cancel && { cancel: this.cancel }) }], fills: [this.entryFill, ...this.trades.map(f => ({ ...this.tag, ...f }))], asOf, received: this.now, version: `v${asOf}`, ...over });
  }
  question() { this.cuts = [this.cut(), this.cut()]; return { ...this.tag, first: this.X, generation: this.gen, now: ++this.now, log: this.log(), firstCut: this.cuts[0], secondCut: this.cuts[1] }; }
  retry() { const r = this.db.retry(this.question(), 'A1'); if (r.decision === 'simulate_retry') this.intent = r; return r.decision === 'simulate_retry' ? `повтор ${r.qty}` : 'ждать'; }
  last() { const { asOf, received } = this.cut(); return [this.permit, { ...structuredClone(this.cuts[1]), asOf, received }, ++this.now, this.log()]; }
  preflight() { const r = this.db.preflight(...this.last()); if (r.decision === 'simulate_dispatch') this.sentAt = r.at; return r.decision === 'simulate_dispatch' ? `отправка ${r.qty}` : 'ждать'; }
  settle() {                                                  // вторая заявка исполнена полностью
    const { id, qty } = this.intent, deal = { ...this.tag, order: id, qty, price: this.exit, tradeId: `${this.permit}-z` }, t = this.now += 5;
    const snap = this.cut({ position: 0, orders: [...this.cuts[1].orders, { ...this.rec(id, 'exit', 'filled', qty), qty }], fills: [...this.cuts[1].fills, deal] });
    return this.db.settleRetry(this.permit, [{ ...this.tag, type: 'sent', id, t: this.sentAt }, { ...deal, type: 'fill', t }], snap, ++this.now).status === 'flat' ? 'закрыто' : 'сверка';
  }
  reconcile() { const c = this.cut(); return this.db.reconcile(this.permit, this.log(), { ...c, finalOrder: c.orders.at(-1) }, ++this.now).status === 'flat' ? 'закрыто' : 'сверка'; }
  press(mode, ...to) { const account = to.length ? to[0] : this.account; let r; try { r = this.db.control(account, mode); } catch (e) { return 'исключение'; } return r?.saved === true ? `сохранено ${r.mode}` : r?.saved === false ? 'не сохранено' : 'непонятный ответ'; }
  state(account = this.account) { const s = this.db.controlState(account); return `${s?.mode}/${s?.blockNew === true ? 'вход закрыт' : s?.blockNew === false ? 'вход открыт' : '?'}`; }
  // Новый вход: заводим новый permit. Имя каждый раз новое, иначе отказ означал бы дубль.
  entry(account = this.account, symbol = this.tag.instrument) {
    const permit = `new${++files}`, tag = { account, instrument: symbol, permit, incident: `${permit}-i` };
    try { this.db.enroll(tag, { ...this.plan, permit, account, instrument: symbol }); return 'вход принят'; } catch { return 'вход отклонён'; }
  }
  alarm() { const a = this.db.alertStatus(this.permit); return a?.blockNew === true ? 'тревога есть' : 'тревоги нет'; }
  unread() { return this.db.pendingAlerts().some(a => a.permit === this.permit) ? 'не прочитана' : 'прочитана'; }
  read() { const a = this.db.alertStatus(this.permit); this.db.alertReceipt(a, 'channel'); this.db.alertReceipt(a, 'owner'); return this.unread(); }
}
const run = (x, ...f) => f.map(g => g(x));
const P = x => x.press('pause'), T = x => x.press('takeover'), C = x => x.claim(), R = x => x.retry(), F = x => x.preflight(), Z = x => x.settle(), S = x => x.state(), N = x => x.entry(), G = x => x.restart().state();
const tech = x => (x.ending(40, TECH), 'снята 40'), dark = x => (x.ending(40), 'снята 40'), OTHER = { BTCUSDT: 'ETHUSDT', ETHUSDT: 'BTCUSDT' };
const Ps = 'сохранено pause', Ts = 'сохранено takeover', No = 'не сохранено', P1 = 'pause/вход закрыт', T1 = 'takeover/вход закрыт', A0 = 'active/вход открыт', H = 'ждать', IN = 'вход принят', OUT = 'вход отклонён', DONE = ['закрыто', 'сверка'];

const CASES = {
  // Исходное состояние
  'А1 кнопок не нажимали, весь путь работает': [o => run(new Sim(o), S, N, C, tech, R, F, Z), [A0, IN, 'первая 100', 'снята 40', 'повтор 60', 'отправка 60', 'закрыто']],
  // Пауза: новые входы закрыты, защита работает
  'П1 вход закрыт на обоих инструментах счёта': [o => run(new Sim(o), P, S, N, x => x.entry('sim', OTHER[o.symbol])), [Ps, P1, OUT, OUT]],
  'П2 весь аварийный путь под паузой': [o => run(new Sim(o), P, C, tech, R, F, Z, S), [Ps, 'первая 100', 'снята 40', 'повтор 60', 'отправка 60', 'закрыто', P1]],
  'П3 пауза между первой попыткой и повтором': [o => run(new Sim(o), C, tech, P, R, F), ['первая 100', 'снята 40', Ps, 'повтор 60', 'отправка 60']],
  'П4 пауза между бронью и последней проверкой': [o => run(new Sim(o), C, tech, R, P, F, Z), ['первая 100', 'снята 40', 'повтор 60', Ps, 'отправка 60', 'закрыто']],
  'П5 перезапуск под паузой': [o => run(new Sim(o), P, G, N, C, tech, R, x => x.restart().preflight()), [Ps, P1, OUT, 'первая 100', 'снята 40', 'повтор 60', 'отправка 60']],
  'П6 пауза не ослабляет Р4: причины нет': [o => run(new Sim(o), P, C, dark, R, x => x.alarm()), [Ps, 'первая 100', 'снята 40', H, 'тревога есть']],
  'П7 пауза не ослабляет Р4: сняли вручную': [o => run(new Sim(o), P, C, x => (x.ending(40, MANUAL), 'снята 40'), R), [Ps, 'первая 100', 'снята 40', H]],
  'П8 пауза дважды': [o => run(new Sim(o), P, P, S, C), [Ps, Ps, P1, 'первая 100']],
  'П9 позиция закрыта, пауза не снимается сама': [o => run(new Sim(o), P, C, tech, R, F, Z, x => (x.now += 864e5, x.restart().state()), N), [Ps, 'первая 100', 'снята 40', 'повтор 60', 'отправка 60', 'закрыто', P1, OUT]],
  // Беру управление: автоматических попыток нет
  'Т1 до первой попытки, затем перезапуск': [o => run(new Sim(o), T, S, C, x => x.restart().claim(), N, S), [Ts, T1, H, H, OUT, T1]],
  'Т2 между первой попыткой и повтором': [o => run(new Sim(o), C, tech, T, R, x => x.restart().retry()), ['первая 100', 'снята 40', Ts, H, H]],
  'Т3 между бронью и последней проверкой': [o => run(new Sim(o), C, tech, R, T, F), ['первая 100', 'снята 40', 'повтор 60', Ts, H]],
  'Т4 то же через перезапуск': [o => run(new Sim(o), C, tech, R, T, x => x.restart().preflight()), ['первая 100', 'снята 40', 'повтор 60', Ts, H]],
  'Т5 после проверки: отправленное не отзываем, сверка работает': [o => run(new Sim(o), C, tech, R, F, T, Z, S), ['первая 100', 'снята 40', 'повтор 60', 'отправка 60', Ts, DONE, T1]],
  'Т6 первая уже отправлена и исполнилась целиком': [o => run(new Sim(o), C, T, x => (x.ending(100), 'исполнена'), x => x.reconcile(), R, S), ['первая 100', Ts, 'исполнена', DONE, H, T1]],
  'Т7 наблюдение продолжается: новый снимок принят': [o => run(new Sim(o), T, x => x.watch(), C, S), [Ts, true, H, T1]],
  'Т8 кнопка не выдаёт команд': [o => { const x = new Sim(o); C(x); return [Object.keys(x.db.control('sim', 'takeover')).filter(k => /cancel|send|decision|order|id/i.test(k)).join() || 'команд нет']; }, ['команд нет']],
  'Т9 позиция закрыта, прошли сутки, режим держится': [o => run(new Sim(o), C, T, x => (x.ending(100), 'исполнена'), x => (x.now += 864e5, x.restart().state()), N), ['первая 100', Ts, 'исполнена', T1, OUT]],
  // Удержание режима
  'У1 пауза, затем управление': [o => run(new Sim(o), P, T, S, C), [Ps, Ts, T1, H]],
  'У2 управление, затем пауза: не ослаблять': [o => run(new Sim(o), T, x => { P(x); return S(x); }, C, x => x.restart().state(), C), [Ts, T1, H, T1, H]],
  'У3 ответ на паузу поверх управления не врёт': [o => run(new Sim(o), T, P), [Ts, [Ts, No]]],
  'У4 control(active) не возвращает автоматику': [o => run(new Sim(o), T, x => x.press('active'), S, C), [Ts, No, T1, H]],
  'У5 control(active) не снимает паузу': [o => run(new Sim(o), P, x => x.press('active'), S, N), [Ps, No, P1, OUT]],
  'У6 прочитанная тревога режим не снимает': [o => run(new Sim(o), C, dark, R, T, x => x.read(), S, x => x.restart().retry()), ['первая 100', 'снята 40', H, Ts, 'прочитана', T1, H]],
  'У7 после управления пришла техническая причина': [o => run(new Sim(o), C, T, tech, R, x => (x.now += 5000, x.retry())), ['первая 100', Ts, 'снята 40', H, H]],
  // Тревоги
  'Н1 прежняя непрочитанная тревога остаётся': [o => run(new Sim(o), C, dark, R, T, x => x.alarm(), x => x.restart().unread()), ['первая 100', 'снята 40', H, Ts, 'тревога есть', 'не прочитана']],
  'Н2 новая беда после управления поднимает тревогу': [o => run(new Sim(o), C, T, dark, R, x => x.alarm(), x => x.unread()), ['первая 100', Ts, 'снята 40', H, 'тревога есть', 'не прочитана']],
  'Н3 управление до первой попытки: остаток без стопа даёт тревогу': [o => run(new Sim(o), T, C, x => x.alarm(), x => x.unread()), [Ts, H, 'тревога есть', 'не прочитана']],
  // Счета и опечатки
  'С1 управление действует на обе позиции счёта': [o => { const x = new Sim(o), y = new Sim({ ...o, symbol: OTHER[o.symbol] }, { host: x.host, permit: 'Q' }); return [T(x), C(x), C(y)]; }, [Ts, H, H]],
  'С2 другой счёт не затронут': [o => { const x = new Sim(o), y = new Sim(o, { host: x.host, account: 'sim2', permit: 'Q' }); return [T(x), S(y), N(y), C(y), C(x)]; }, [Ts, A0, IN, 'первая 100', H]],
  'С3 пауза на одном счёте, управление на другом': [o => { const x = new Sim(o), y = new Sim(o, { host: x.host, account: 'sim2', permit: 'Q' }); return [P(x), T(y), C(x), C(y), S(x), S(y)]; }, [Ps, Ts, 'первая 100', H, P1, T1]],
  'О1 опечатки в счёте: не сохранено, настоящий счёт не изменился': [o => { const x = new Sim(o); return [['sim ', ' sim', 'Sim', 'sm', '', null, undefined, 1, {}, 'P'].map(a => x.press('takeover', a)).filter(r => r !== No).join() || 'все отклонены', S(x), C(x)]; }, ['все отклонены', A0, 'первая 100']],
  'О2 после опечатки верная команда срабатывает': [o => run(new Sim(o), x => x.press('takeover', 'sim '), T, C), [No, Ts, H]],
  'О3 опечатки в режиме': [o => { const x = new Sim(o); return [['Pause', 'takeover ', 'stop', 'resume', '', null, undefined, 1, 'constructor', '__proto__'].map(m => x.press(m)).filter(r => r !== No).join() || 'все отклонены', S(x)]; }, ['все отклонены', A0]],
  'О4 опечатка в режиме не снимает управление': [o => run(new Sim(o), T, x => x.press('Pause'), x => x.press(undefined), S, C), [Ts, No, No, T1, H]],
  // Два подключения к одной базе
  'Д1 управление нажато в другом подключении': [o => { const x = new Sim(o), b = connect(x.host.file); const r = [b.control('sim', 'takeover').saved, S(x), C(x), N(x)]; b.close(); return r; }, [true, T1, H, OUT]],
  'Д2 нажато в другом подключении между бронью и проверкой': [o => { const x = new Sim(o); C(x); tech(x); R(x); const b = connect(x.host.file); b.control('sim', 'takeover'); b.close(); return [F(x)]; }, [H]],
  'Д3 база открыта без режима А1: управление и пауза действуют': [o => { const x = new Sim(o), y = new Sim(o, { host: x.host, account: 'sim2', permit: 'Q' }); T(x); P(y); x.host.db.close(); x.host.db = open(x.host.file); return [C(x), N(x), C(y), N(y)]; }, [H, OUT, 'первая 100', OUT]],
  // Блокировка Р4 без кнопок
  'Б1 Р4 закрыла входы: blockNew говорит правду': [o => run(new Sim(o), C, dark, R, N, S), ['первая 100', 'снята 40', H, OUT, 'active/вход закрыт']],
};

// ---- База занята другим процессом: кнопка не сохранилась. Ждёт 5 секунд, поэтому по одному разу и в отдельных процессах.
if (process.argv[2] === 'busy') {
  const mode = process.argv[3], kind = process.argv[4], x = new Sim({ symbol: 'BTCUSDT', side: 1, day: 0 }), lock = new DatabaseSync(x.host.file);
  lock.exec(`BEGIN ${kind}`); const press = x.press(mode); lock.exec('ROLLBACK'); lock.close();
  const entry = N(x), claim = C(x), again = x.press(mode); process.send([press, entry, claim, again, S(x)]); x.db.close(); fs.rmSync(dir, { recursive: true }); return;
}
// IMMEDIATE: другой процесс готовит запись, читать можно. EXCLUSIVE: записывает прямо сейчас, нельзя и читать.
const BUSY = { pause: [No, OUT, 'первая 100', Ps, P1], takeover: [No, OUT, H, Ts, T1] };

/* ---- Гонки: настоящие процессы на одном файле. Как только кнопка ответила «сохранено», её процесс считает уже записанные попытки
   (probe, таблицы 790a39f). К концу круга их не должно стать больше: иначе попытка появилась после ответа владельцу.
   Ответ «не сохранено» не ошибка, а отдельный счётчик: владелец предупреждён. Но начатое после него запрещено, вход закрыт, второе нажатие сохраняет. */
const RACES = {
  'Г1 семь первых попыток против управления': x => ({ file: x.host.file, press: 'takeover', rivals: Array(7).fill(['claim', [x.ask]]), ok: r => r.decision === 'simulate_once', limit: 1, end: T1, probe: 'SELECT count(*) AS n FROM permits WHERE reservation IS NOT NULL' }),
  'Г2 семь повторов против управления': x => { C(x); tech(x); const q = x.question(); return { file: x.host.file, press: 'takeover', rivals: Array(7).fill(['retry', [q, 'A1']]), ok: r => r.decision === 'simulate_retry', limit: 1, end: T1, probe: 'SELECT count(*) AS n FROM retry_a1' }; },
  'Г3 семь последних проверок против управления': x => { C(x); tech(x); R(x); const q = x.last(); return { file: x.host.file, press: 'takeover', rivals: Array(7).fill(['preflight', q]), ok: r => r.decision === 'simulate_dispatch', limit: 1, end: T1, probe: "SELECT count(*) AS n FROM n3_checked WHERE result<>'review'" }; },
  'Г4 семь новых входов против паузы': x => ({ file: x.host.file, press: 'pause', rivals: Array.from({ length: 7 }, (_, i) => { const tag = { ...x.tag, permit: `g${i}`, incident: `g${i}` }; return ['enroll', [tag, { ...x.plan, permit: `g${i}` }]]; }), ok: r => r === 'принят', limit: 7, end: P1, probe: 'SELECT count(*) AS n FROM permits' }),
  'Г5 управление против семи пауз': x => ({ file: x.host.file, press: 'takeover', rivals: Array(7).fill(['control', ['sim', 'pause']]), ok: () => false, limit: 7, end: T1 }),
  'Г6 первая попытка против паузы: пауза не мешает': x => ({ file: x.host.file, press: 'pause', rivals: Array(7).fill(['claim', [x.ask]]), ok: r => r.decision === 'simulate_once', limit: 1, exact: 1, end: P1 }),
};
async function races(rounds) {
  const kids = Array.from({ length: 8 }, () => fork(__filename, ['child'])), out = {};
  kids.forEach(k => k.on('exit', c => { if (c) { console.log('процесс гонки упал, набор не завершён'); process.exit(3); } }));
  for (const [name, make] of Object.entries(RACES)) {
    const row = out[name] = { rounds, allowed: 0, blocked: 0, unsaved: 0, faults: [] };
    for (let i = 0; i < rounds; i++) {
      const x = new Sim({ symbol: i % 2 ? 'ETHUSDT' : 'BTCUSDT', side: i % 4 < 2 ? 1 : -1, day: i % 31 }), g = make(x); x.db.close();
      const jobs = [['control', ['sim', g.press]], ...g.rivals];
      await Promise.all(kids.map((k, j) => { const m = once(k, 'message'); k.send({ file: g.file, call: jobs[j][0], args: jobs[j][1], probe: j ? undefined : g.probe, spin: j ? 600 + (j * 397 * (i + 1)) % 6000 : (i * 211) % 1600 }); return m; }));
      const at = clock() + 3000, answers = kids.map(k => once(k, 'message').then(([m]) => m)); kids.forEach(k => k.send(at));
      const [button, ...rest] = await Promise.all(answers), won = rest.filter(a => g.ok(a.r)), saved = button.r?.saved === true;
      row.allowed += won.length; row.blocked += rest.length - won.length; row.unsaved += !saved;
      if (won.length > g.limit) row.faults.push(`разрешений ${won.length}`);
      if (g.exact !== undefined && won.length !== g.exact) row.faults.push(`разрешений ${won.length}, надо ${g.exact}`);
      // Началось после любого ответа кнопки, даже «не сохранено»: разрешать нельзя
      if (g.exact === undefined && won.some(a => a.start > button.end)) row.faults.push('разрешено начатое после ответа кнопки');
      if (saved && g.probe) { const raw = new DatabaseSync(g.file, { readOnly: true, timeout: 5000 }), total = raw.prepare(g.probe).get().n; raw.close(); if (total !== button.seen) row.faults.push('попытка записана после «сохранено»'); }
      const db = connect(g.file); if (!db.controlState('sim').blockNew) row.faults.push('в конце вход открыт');
      if (!saved && db.control('sim', g.press).saved !== true) row.faults.push('повторное нажатие не сохранилось');
      const s = db.controlState('sim'); db.close(); if (`${s.mode}/${s.blockNew ? 'вход закрыт' : 'вход открыт'}` !== g.end) row.faults.push(`в конце ${s.mode}`);
    }
    row.faults = [...new Set(row.faults)];
  }
  kids.forEach(k => k.disconnect()); return out;
}

async function main() {
  process.exitCode = 3;                                       // останется, если набор оборвётся на полпути
  { const db = connect(':memory:'), ready = typeof db.control === 'function' && typeof db.controlState === 'function'; db.close(); if (!ready) { console.log('db.control или db.controlState нет: проверять пока нечего'); process.exitCode = 2; return; } }
  const fits = (got, want) => got.length === want.length && got.every((g, i) => Array.isArray(want[i]) ? want[i].includes(g) : g === want[i]);
  const worlds = Object.keys(market).flatMap(symbol => [1, -1].flatMap(side => [0, 15, 30].map(day => ({ symbol, side, day })))), result = { cases: {}, busy: {}, races: {}, wrong: [] };
  const busy = Promise.all(Object.keys(BUSY).flatMap(m => ['IMMEDIATE', 'EXCLUSIVE'].map(async kind => { const [got] = await once(fork(__filename, ['busy', m, kind]), 'message'); result.busy[`${m} ${kind}`] = { got, want: BUSY[m], ok: fits(got, BUSY[m]) }; })));
  for (const [name, [f, want]] of Object.entries(CASES)) for (const w of worlds) {
    let got; try { got = f(w); } catch (e) { got = [`исключение: ${e.message}`]; }
    const row = result.cases[name] ??= { got, want, ok: true };
    if (!same(row.got, got) || !fits(got, want)) row.ok = false;
  }
  result.races = await races(Number(process.env.ROUNDS ?? 25)); await busy; fs.rmSync(dir, { recursive: true });
  result.wrong = [...Object.entries(result.cases).filter(([, r]) => !r.ok).map(([k]) => k.split(' ')[0]), ...Object.entries(result.busy).filter(([, r]) => !r.ok).map(([k]) => `занято:${k}`), ...Object.entries(result.races).filter(([, r]) => r.faults.length).map(([k]) => k.split(' ')[0])];
  result.summary = { cases: Object.keys(CASES).length, worlds: worlds.length, races: Object.keys(RACES).length, wrong: result.wrong.length };
  const list = w => w.map(x => Array.isArray(x) ? x.join(' или ') : x).join(' → ');
  if (process.argv.includes('--json')) console.log(JSON.stringify(result, null, 1));
  else {
    for (const [k, r] of [...Object.entries(result.cases), ...Object.entries(result.busy).map(([k, r]) => [`база занята, ${k}: нажатие, вход, первая, ещё раз, итог`, r])]) console.log(`${r.ok ? 'верно ' : 'ОШИБКА'} ${k} | ${list(r.got)}${r.ok ? '' : ` | надо: ${list(r.want)}`}`);
    for (const [k, r] of Object.entries(result.races)) console.log(`${r.faults.length ? 'ОШИБКА' : 'верно '} ${k} | кругов ${r.rounds}, разрешено ${r.allowed}, запрещено ${r.blocked}, «не сохранено» с первого раза ${r.unsaved}${r.faults.length ? ` | ${r.faults.join(', ')}` : ''}`);
    console.log(`\n${JSON.stringify(result.summary)}`);
  }
  process.exitCode = result.wrong.length ? 1 : 0;
}
main();
