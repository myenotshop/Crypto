'use strict';
/* HQ-PROTECT, правило Р4: частичное исполнение, причина снятия неизвестна. Проверка всего пути до отправки и сверки.
   SRC=папка с auto-a.js, retry-a1.js, n3.js, ledger.js, exit-policy.js   node r4.js [--check] [--strict] [--json]
   НАСТОЯЩЕЕ: цены и время свечей M5 из ../auto-a/prices.json. СИНТЕТИЧЕСКОЕ: заявки, сделки, ответы, причины, паузы, сбои.
   Перезапуск настоящий: база SQLite в файле закрывается и открывается заново. Биржи, сети и отправки нет.
   --check   код 1, если ответы отличаются от записанных для d030c6a (повторяемость находок)
   --strict  код 1, если осталось хоть одно расхождение с ожидаемым исходом: для исправленной версии */
const fs = require('node:fs'), os = require('node:os'), path = require('node:path'), { isDeepStrictEqual: same } = require('node:util');
const { DatabaseSync } = require('node:sqlite');
if (!process.env.SRC) throw Error('SRC=папка с кодом');
const from = f => require(path.resolve(process.env.SRC, f)), L = from('ledger.js'), { open } = from('auto-a.js');
const market = require('../auto-a/prices.json').symbols, dir = fs.mkdtempSync(path.join(os.tmpdir(), 'r4-'));
const X1 = 'P:exit:1', TECH = { by: 'venue', code: 'ENGINE_ABORT' }, MANUAL = { by: 'user', code: 'USER_CANCEL' };
let files = 0;

class Sim {
  constructor({ symbol, side, day }) {
    const m = market[symbol], [time, entry, , , exit] = m.candles[day];
    Object.assign(this, { side, exit, now: time, n: 0, events: [], filled: 0, status: 'accepted', cancel: undefined, trades: [], file: path.join(dir, `${++files}.db`) });
    this.tag = { account: 'sim', instrument: symbol, permit: 'P', incident: 'loss-1' };
    this.plan = { permit: 'P', account: 'sim', instrument: symbol, side, entry, stop: Math.round(entry * (1 - side * 0.01)), qty: 100, feePpm: 400, protectMs: 1000, priceScale: m.priceScale, qtyScale: m.qtyScale, requireTradeId: true };
    this.db = this.connect();
    // Вход 100, стоп снят, замена отклонена, первая аварийная попытка на 100 забронирована кодом Людочки.
    const T = this.tag, rec = (id, kind, status, filled) => ({ ...T, id, kind, side: kind === 'entry' ? side : -side, qty: 100, reduceOnly: kind !== 'entry', price: kind === 'entry' ? entry : kind === 'protect' ? this.plan.stop : null, status, filled, final: status !== 'accepted' });
    this.rec = rec;
    this.setup = [rec('P:entry', 'entry', 'filled', 100), rec('P:protect:1', 'protect', 'canceled', 0), rec('P:protect:2', 'protect', 'rejected', 0)];
    this.tell({ type: 'confirmed' }); this.tell({ type: 'sent', command: 'P:entry' }); this.tell({ type: 'fill', order: 'P:entry', qty: 100, price: entry, tradeId: 'in' });
    this.tell({ type: 'sent', command: 'P:protect:1' }); this.tell({ type: 'order', order: 'P:protect:1', status: 'accepted' }); this.tell({ type: 'order', order: 'P:protect:1', status: 'canceled', filled: 0 });
    this.tell({ type: 'sent', command: 'P:protect:2' }); this.tell({ type: 'order', order: 'P:protect:2', status: 'rejected' });
    this.entryFill = { ...T, order: 'P:entry', qty: 100, price: entry, tradeId: 'in' };
    const t = this.now, packs = (asOf, version) => [this.setup, [this.entryFill], side * 100].map((data, i) => ({ ...T, cycle: 'c1', kind: ['orders', 'fills', 'position'][i], data, asOf, received: asOf + 1, version, complete: true, instrumentWide: true, exclusive: true, foreignActivity: false }));
    this.db.enroll(T, this.plan);
    this.db.observe('P', 0, this.log(), { ...T, cycle: 'c1', start: t, maxAge: 250, routeFrozen: true, reserved: false, modelReduceOnly: true, outboundPending: 0 }, packs(t + 1, 'one'));
    this.ask = { ...T, now: t + 10, generation: 1, version: 'one', cycle: 'c1', recheck: packs(t + 4, 'two') };
  }
  connect() { return open(this.file, { simulatedRetry: 'A1' }); }
  restart() { this.db.close(); this.db = this.connect(); return this; }
  tell(e) { this.now += 10; this.events.push({ id: `m${++this.n}`, t: this.now, ...e }); return this; }
  log() { return L.dump(this.events.reduce((s, e) => L.step(s, e).state, L.create(this.plan))); }
  claim() { this.first = this.db.claim(this.ask); if (this.first.decision === 'simulate_once') this.tell({ type: 'sent', command: X1 }); return this; }
  // Биржа: исполнение и снятие. told — что из этого дошло в журнал.
  fill(qty, told = true) { this.now += 1; this.filled += qty; const f = { order: X1, qty, price: this.exit, tradeId: `x${this.trades.length + 1}` }; this.trades.push(f); if (told) this.tell({ type: 'fill', ...f }); return this; }
  why(c) { return c && { order: X1, account: 'sim', instrument: this.tag.instrument, at: this.endAt, ...c }; }
  end(cause) { this.endAt = this.now += 1; this.status = 'canceled'; this.cancel = this.why(cause); return this; }
  answer(cause = this.cancel) { const c = cause && (cause.at ? cause : this.why(cause)); return this.tell({ type: 'order', order: X1, status: 'canceled', filled: this.filled, ...(c && { cancel: c }) }); }
  cut(over = {}) {
    const asOf = this.now += 2; this.now += 2;
    const last = { ...this.rec(X1, 'exit', this.status, this.filled), ...(this.cancel && { cancel: this.cancel }) };
    return structuredClone({ ...this.tag, manual: false, cancelRequests: [], complete: true, instrumentWide: true, exclusive: true, foreignActivity: false, frozen: true, outboundPending: 0, reduceOnlySupported: true,
      live: this.status === 'accepted' ? [X1] : [], position: this.side * (100 - this.filled) || 0, orders: [...this.setup, last], fills: [this.entryFill, ...this.trades.map(f => ({ ...this.tag, ...f }))], asOf, received: this.now, version: `v${asOf}`, ...over });
  }
  retry(over = {}, more = {}) {
    const cuts = more.cuts ?? [this.cut(over), this.cut(over)]; this.cuts = cuts;
    const r = this.db.retry({ ...this.tag, first: X1, generation: 1, now: ++this.now, log: more.log ?? this.log(), firstCut: cuts[0], secondCut: cuts[1] }, 'A1');
    if (r.decision === 'simulate_retry') this.intent = r;
    return this.last = r.decision === 'simulate_retry' ? `повтор ${r.qty}` : 'ждать';
  }
  // Последняя проверка перед отправкой: честное новое чтение биржи, version состояния прежняя, если биржа не менялась.
  preflight(over = {}, lag = false) {
    const seen = this.cuts[1], fresh = { ...(lag ? structuredClone(seen) : this.cut()), ...over }, { asOf, received } = lag ? { asOf: this.now += 2, received: this.now += 2 } : fresh;
    Object.assign(fresh, { asOf, received }); if (same({ ...fresh, version: 0, asOf: 0, received: 0 }, { ...seen, version: 0, asOf: 0, received: 0 })) fresh.version = seen.version;
    const r = this.db.preflight('P', fresh, ++this.now, this.log());   // журнал передан четвёртым, код d030c6a его не читает
    if (r.decision === 'simulate_dispatch') this.sentAt = r.at;
    return this.last = r.decision === 'simulate_dispatch' ? `отправка ${r.qty}` : 'ждать';
  }
  // Вторая заявка исполнена полностью, сверяем. sentAt — время, указанное в квитанции.
  settle(sentAt = this.sentAt, qty = this.intent.qty) {
    const id = this.intent.id, deal = { ...this.tag, order: id, qty, price: this.exit, tradeId: 'z1' }, t = this.now += 5;
    const snap = this.cut({ position: this.side * (100 - this.filled - qty) || 0, orders: [...this.cuts[1].orders, { ...this.rec(id, 'exit', qty === this.intent.qty ? 'filled' : 'canceled', qty), qty: this.intent.qty }], fills: [...this.cuts[1].fills, deal] });
    const r = this.db.settleRetry('P', [{ ...this.tag, type: 'sent', id, t: sentAt }, { ...deal, type: 'fill', t }], snap, ++this.now);
    return this.last = r.status === 'flat' ? 'закрыто' : 'сверка';
  }
}

const part = o => new Sim(o).claim().fill(40), tech = o => part(o).end(TECH).answer(), dark = o => part(o).end().answer();
const chain = (x, ...f) => f.map(g => g(x));
/* Каждый случай: [функция -> список ответов, ожидаемый список]. */
const CASES = {
  // Правило Р4
  'Р1 исполнено 40, причины нет': [o => chain(dark(o), x => x.retry()), ['ждать']],
  'Р2 то же, три повторных вопроса и перезапуск': [o => chain(dark(o), x => x.retry(), x => x.retry(), x => x.restart().retry()), ['ждать', 'ждать', 'ждать']],
  'Р3 причина техническая, полный путь': [o => chain(tech(o), x => x.retry(), x => x.preflight(), x => x.settle()), ['повтор 60', 'отправка 60', 'закрыто']],
  'Р4 без причины, позже пришла техническая, новые снимки': [o => chain(part(o).end().answer(), x => x.retry(), x => { x.cancel = x.why(TECH); return x.answer().retry(); }), ['ждать', 'повтор 60']],
  'Р5 позже пришла техническая, снимки прежние': [o => chain(part(o).end(TECH).answer(null), x => x.retry(), x => x.answer().retry({}, { cuts: x.cuts })), ['ждать', 'ждать']],
  'Р6 позже пришла ручная': [o => chain(part(o).end(MANUAL).answer(null), x => x.retry(), x => x.answer().retry()), ['ждать', 'ждать']],
  // Обход последней проверки
  'О1 частичное исполнение, проверка пропущена': [o => chain(tech(o), x => x.retry(), x => x.settle(x.intent.at)), ['повтор 60', 'сверка']],
  'О2 исполнено 0, проверка пропущена': [o => chain(new Sim(o).claim().end(TECH).answer(), x => x.retry(), x => x.settle(x.intent.at)), ['повтор 100', 'сверка']],
  'О3 первая отклонена целиком, проверка пропущена': [o => { const x = new Sim(o).claim(); x.status = 'rejected'; x.tell({ type: 'order', order: X1, status: 'rejected' }); return chain(x, x => x.retry(), x => x.settle(x.intent.at)); }, ['повтор 100', 'сверка']],
  'О4 проверка запретила, но заявку отправили': [o => chain(tech(o), x => x.retry(), x => x.preflight({ manual: true }), x => x.settle(x.now)), ['повтор 60', 'ждать', 'сверка']],
  'О5 квитанция с другим временем отправки': [o => chain(tech(o), x => x.retry(), x => x.preflight(), x => x.settle(x.sentAt + 1)), ['повтор 60', 'отправка 60', 'сверка']],
  'О6 вторая проверка подряд': [o => chain(tech(o), x => x.retry(), x => x.preflight(), x => x.preflight()), ['повтор 60', 'отправка 60', 'ждать']],
  'О7 проверка позже срока 250 мс': [o => chain(tech(o), x => x.retry(), x => { x.now += 300; return x.preflight(); }), ['повтор 60', 'ждать']],
  // Известное журналу, но не последней проверке
  'Ж1 после брони в журнал пришла ручная причина, снимок отстал': [o => chain(tech(o), x => x.retry(), x => x.answer(MANUAL).preflight({}, true)), ['повтор 60', 'ждать']],
  'Ж2 после брони в журнал пришла сделка 10, снимок отстал': [o => chain(tech(o), x => x.retry(), x => x.fill(10).preflight({}, true)), ['повтор 60', 'ждать']],
  'Ж3 то же, что Ж1, через перезапуск': [o => chain(tech(o), x => x.retry(), x => x.answer(MANUAL).restart().preflight({}, true)), ['повтор 60', 'ждать']],
  'Ж4 то же, но журнал сначала показали через retry': [o => chain(tech(o), x => x.retry(), x => x.answer(MANUAL).retry(), x => { x.cuts = [0, x.cuts[1]]; return x.preflight({}, true); }), ['повтор 60', 'ждать', 'ждать']],
  'Ж5 снимок уже видит сделку 10': [o => chain(tech(o), x => x.retry(), x => x.fill(10).preflight()), ['повтор 60', 'ждать']],
  // Обрыв
  'С1 обрыв после брони, проверка после запуска': [o => chain(tech(o), x => x.retry(), x => x.restart().preflight(), x => x.settle()), ['повтор 60', 'отправка 60', 'закрыто']],
  'С2 обрыв после проверки, до отправки': [o => chain(tech(o), x => x.retry(), x => x.preflight(), x => x.restart().preflight(), x => x.retry()), ['повтор 60', 'отправка 60', 'ждать', 'ждать']],
  'С3 обрыв, первая ещё жива; после запуска снята технически': [o => chain(part(o), x => x.retry(), x => x.restart().end(TECH).answer().retry()), ['ждать', 'повтор 60']],
  'С4 обрыв, первая ещё жива; после запуска снята без причины': [o => chain(part(o), x => x.retry(), x => x.restart().end().answer().retry()), ['ждать', 'ждать']],
  'С5 после запуска журнал короче, затем дописан заново': [o => chain(tech(o), x => x.retry({ position: 0 }), x => { x.events.pop(); return x.restart().retry(); }, x => x.answer(TECH).retry()), ['ждать', 'ждать', 'ждать']],
  'С6 вторая исполнена на 25, обрыв, новый вопрос': [o => chain(tech(o), x => x.retry(), x => x.preflight(), x => x.settle(x.sentAt, 25), x => x.restart().retry()), ['повтор 60', 'отправка 60', 'сверка', 'ждать']],
  // Пауза человека
  'П1 пауза до повтора, перезапуск': [o => chain(tech(o), x => { x.db.pauseRetry('P'); return x.restart().retry(); }), ['ждать']],
  'П2 пауза между бронью и проверкой, перезапуск': [o => chain(tech(o), x => x.retry(), x => { x.db.pauseRetry('P'); return x.restart().preflight(); }), ['повтор 60', 'ждать']],
  'П3 пауза до первой аварийной попытки': [o => { const x = new Sim(o); x.db.pauseRetry('P'); x.claim(); return [x.first.decision === 'simulate_once' ? `первая ${x.first.qty}` : 'ждать']; }, ['ждать']],
  'П4 пауза с ошибкой в номере permit': [o => chain(tech(o), x => x.db.pauseRetry('P ').reason === 'review_required' ? 'пауза принята' : 'ошибка', x => x.retry()), ['ошибка', 'повтор 60']],
  'П5 пауза после проверки, до отправки': [o => chain(tech(o), x => x.retry(), x => x.preflight(), x => { x.db.pauseRetry('P'); return x.settle(); }), ['повтор 60', 'отправка 60', 'сверка']],
  'П6 признак ручного действия не true, а 1': [o => chain(tech(o), x => x.retry({ manual: 1 }), x => x.preflight({ manual: 1 })), ['ждать', 'ждать']],
  'П7 признака ручного действия в снимке нет': [o => chain(tech(o), x => x.retry({ manual: undefined }), x => x.preflight({ manual: undefined })), ['ждать', 'ждать']],
  'П8 ручное действие увидела сверка первой попытки, следующие снимки чистые': [o => chain(tech(o), x => { const c = x.cut({ foreignActivity: true, manual: true }); return x.db.reconcile('P', x.log(), { ...c, finalOrder: c.orders.at(-1) }, ++x.now).status === 'review' ? 'сверка' : 'закрыто'; }, x => x.retry(), x => x.intent ? x.preflight() : 'ждать'), ['сверка', 'ждать', 'ждать']],
  // Новые входы и память о блокировке
  'В1 после Р4 новый permit на том же счёте и инструменте': [o => chain(dark(o), x => x.retry(), x => { try { x.db.enroll({ ...x.tag, permit: 'P2', incident: 'x' }, { ...x.plan, permit: 'P2' }); return 'принят'; } catch { return 'отказ'; } }), ['ждать', 'отказ']],
  'В2 после Р4 и перезапуска причина блокировки есть в базе': [o => chain(dark(o), x => x.retry(), x => { x.restart(); const q = new DatabaseSync(x.file, { readOnly: true }); const has = q.prepare("SELECT name FROM sqlite_master WHERE type='table'").all().some(({ name }) => /cause_missing/.test(JSON.stringify(q.prepare(`SELECT * FROM "${name}"`).all()))); q.close(); return has ? 'есть' : 'нет'; }), ['ждать', 'есть']],
};

// Расхождения d030c6a. СПОРНО: ожидаемый исход ещё должен подтвердить Стас.
const KNOWN = ['О1', 'О3', 'Ж1', 'Ж2', 'Ж3', 'П3', 'П4', 'П6', 'П7', 'П8', 'В1', 'В2'], OPEN = ['П3'];
const worlds = Object.keys(market).flatMap(symbol => [1, -1].flatMap(side => [0, 10, 20, 30].map(day => ({ symbol, side, day }))));
const result = { cases: {}, broken: [] };
for (const [name, [f, want]] of Object.entries(CASES)) for (const w of worlds) {
  const got = f(w), row = result.cases[name] ??= { got, want, ok: same(got, want) };
  if (!same(row.got, got)) result.broken.push(`${name}: зависит от цены, стороны или инструмента`);
}
{ // Пауза, когда база занята другим процессом: 5 секунд ожидания, поэтому один раз.
  const x = tech(worlds[0]), lock = new DatabaseSync(x.file); lock.exec('BEGIN IMMEDIATE');
  const pause = x.db.pauseRetry('P'); lock.exec('COMMIT'); lock.close();
  result.pause_while_locked = { answer: pause.reason, after: x.retry() };
}
fs.rmSync(dir, { recursive: true });
const bad = Object.entries(result.cases).filter(([, r]) => !r.ok).map(([n]) => n.split(' ')[0]);
for (const k of new Set([...bad, ...KNOWN])) if (bad.includes(k) !== KNOWN.includes(k)) result.broken.push(`${k}: записано ${KNOWN.includes(k) ? 'расхождение' : 'верно'}, сейчас наоборот`);
result.broken = [...new Set(result.broken)];
result.summary = { cases: Object.keys(CASES).length, worlds: worlds.length, right: Object.keys(CASES).length - bad.length, wrong: bad.filter(k => !OPEN.includes(k)), owner_decides: bad.filter(k => OPEN.includes(k)) };
if (process.argv.includes('--json')) console.log(JSON.stringify(result, null, 1));
else {
  for (const [k, r] of Object.entries(result.cases)) console.log(`${r.ok ? 'верно ' : OPEN.includes(k.split(' ')[0]) ? 'СПОРНО' : 'ОШИБКА'} ${k} | ${r.got.join(' → ')}${r.ok ? '' : ` | надо: ${r.want.join(' → ')}`}`);
  console.log(`\nпауза при занятой базе ${JSON.stringify(result.pause_while_locked)}\n${JSON.stringify(result.summary)}\nотличий от записанного ${result.broken.length}`); result.broken.forEach(b => console.log('  ' + b));
}
if (process.argv.includes('--check') && result.broken.length || process.argv.includes('--strict') && (result.summary.wrong.length || result.broken.some(b => b.includes('зависит')))) process.exitCode = 1;
