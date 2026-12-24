'use strict';
/* HQ-PROTECT, случай Н3: первая аварийная заявка снята. Когда причины достаточно для единственного повтора А1.
   node n3.js [--check] [--json | --fixtures]
   НАСТОЯЩЕЕ: цены и время свечей из ../auto-a/prices.json. СИНТЕТИЧЕСКОЕ: заявки, ответы, причины и их коды, сбои, снимки.
   Ожидания записаны вручную. decide() — независимый образец правил, не код Людочки. */
const { isDeepStrictEqual: same } = require('node:util');
const market = require('../auto-a/prices.json').symbols, HOLD = 'ждать', MAX_AGE = 250, Q = 100;
const TECHNICAL = ['ENGINE_ABORT', 'MATCHING_RESTART'];        // условный список: настоящих кодов площадки здесь нет

const complete = c => ['order', 'account', 'instrument', 'by', 'code'].every(k => typeof c?.[k] === 'string' && c[k]) && Number.isSafeInteger(c.at);
/* На входе только то, что знает программа: журнал, все ранее виденные причины (seen), запросы отмены, два снимка. */
function decide({ journal, seen, requests, reserved, snaps: [a, b], now, plan, first }, skip) {
  const mine = journal.filter(e => e.order === first), ends = mine.filter(e => ['canceled', 'rejected'].includes(e.status)), sentAt = journal.find(e => e.command === first)?.t;
  const totals = new Set(ends.filter(e => e.filled !== undefined).map(e => e.filled)), total = [...totals][0];
  const trades = mine.filter(e => e.type === 'fill'), got = trades.reduce((n, e) => n + e.qty, 0), left = Q - total;
  const told = [...ends.map(e => e.cancel), ...seen, a.first.cancel, b.first.cancel].filter(c => c !== undefined), known = told.filter(complete);
  const reason = {
    'причина в журнале': !ends.some(e => complete(e.cancel)),
    'причина в обоих снимках': !complete(a.first.cancel) || !complete(b.first.cancel),
    'инициатор площадка': told.some(c => c.by !== undefined && c.by !== 'venue'),
    'код технический': told.some(c => c.code !== undefined && !TECHNICAL.includes(c.code)),
    'причины совпали': known.some(c => c.code !== known[0].code || c.by !== known[0].by || c.at !== known[0].at),
    'причина этой заявки': known.some(c => c.order !== first || c.account !== plan.account || c.instrument !== plan.instrument),
    'время причины': known.some(c => c.at <= sentAt || c.at > a.asOf),
    'отмену не просили': requests.length > 0,
  };
  const facts = {
    'лимит': reserved !== 1,
    'снята окончательно': !ends.some(e => e.status === 'canceled') || ends.some(e => e.status !== 'canceled') || totals.size !== 1,
    'сделки полны': got !== total,
    'снимки': [a, b].some(s => s.asOf <= journal.at(-1).t || s.received > now || now - s.asOf > MAX_AGE) || b.asOf <= a.received || !same({ ...a, asOf: 0, received: 0 }, { ...b, asOf: 0, received: 0 }),
    'биржа согласна': b.first.status !== 'canceled' || b.first.filled !== total || b.position !== plan.side * left || b.fills.length !== trades.length + 1,
    'чужая активность': b.foreign,
    'остаток есть': !(left > 0),
  };
  const rules = { ...facts, ...reason }, why = Object.keys(rules).find(k => rules[k] && k !== skip);
  return why ? { hold: why } : { close: left };
}
const RULES = ['лимит', 'снята окончательно', 'сделки полны', 'снимки', 'биржа согласна', 'чужая активность', 'остаток есть', 'причина в журнале', 'причина в обоих снимках', 'инициатор площадка', 'код технический', 'причины совпали', 'причина этой заявки', 'время причины', 'отмену не просили'];

class World {
  constructor({ symbol, side, day }) {
    const m = market[symbol], [time, open, , , close] = m.candles[day];
    Object.assign(this, { side, open, close, now: time, journal: [], seen: [], requests: [], reserved: 1, first: 'P:exit:1', foreign: false, manual: 0, n: 0, live: { status: 'accepted', filled: 0 } });
    this.plan = { permit: 'P', account: 'sim', instrument: symbol, side, entry: open, stop: Math.round(open * (1 - side * 0.01)), qty: Q, feePpm: 400, protectMs: 1000, priceScale: m.priceScale, qtyScale: m.qtyScale, requireTradeId: true };
    const order = (id, status, filled) => this.tell({ type: 'order', order: id, status, ...(filled !== undefined && { filled }) });
    this.tell({ type: 'confirmed' }); this.tell({ type: 'sent', command: 'P:entry' });
    this.tell(this.entry = { type: 'fill', order: 'P:entry', qty: Q, price: open, tradeId: `${symbol}-1` });
    this.tell({ type: 'sent', command: 'P:protect:1' }); order('P:protect:1', 'accepted'); order('P:protect:1', 'canceled', 0);
    this.tell({ type: 'sent', command: 'P:protect:2' }); order('P:protect:2', 'rejected');
    this.prefix = this.journal.length;                              // здесь бронируется первая аварийная попытка
    this.tell({ type: 'sent', command: this.first });
  }
  tell(e) { this.now += 10; this.journal.push({ id: `m${++this.n}`, t: this.now, ...e }); }
  why(c) { return c ? { order: this.first, account: this.plan.account, instrument: this.plan.instrument, at: this.at, ...c } : undefined; }
  step([op, x = {}, y]) {
    if (op === 'снята') { this.at = this.now += 1; Object.assign(this.live, { status: 'canceled', cancel: this.why(x) }); }        // событие на бирже
    else if (op === 'исполнено') { this.live.filled += x; this.trade = { type: 'fill', order: this.first, qty: x, price: this.close, tradeId: `${this.plan.instrument}-${this.live.filled + 1}` }; }
    else if (op === 'сделка') this.tell(this.trade);
    else if (op === 'ответ') this.tell({ type: 'order', order: this.first, status: 'canceled', filled: this.live.filled, ...(this.live.cancel && { cancel: { ...this.live.cancel } }), ...x, ...(x.cancel && { cancel: this.why(x.cancel) }) });
    else if (op === 'просили отмену') this.requests.push({ order: this.first, by: x, at: this.now += 1 });
    else if (op === 'вручную') { this.manual += x * this.side; this.foreign = y !== 'без признака'; }
    else if (op === 'биржа сменила причину') this.live.cancel = this.why(x);
    else if (op === 'вторая') this.reserved = 2;
  }
  snap(over = {}) {
    const asOf = this.now += 1; this.now += 5;
    const s = structuredClone({ asOf, received: this.now, first: { ...this.live }, position: this.side * (Q - this.live.filled) + this.manual || 0, foreign: this.foreign, fills: [this.entry, ...(this.live.filled ? [this.trade] : [])] });
    if ('cancel' in over) { if (over.cancel) s.first.cancel = this.why(over.cancel); else delete s.first.cancel; }
    return s;
  }
}

/* Вопрос: ['?', ожидание, {оба: искажение обоих снимков, a, b: одного}]. Искажение {cancel: null} убирает причину из снимка.
   'перезапуск': программа закрылась и открылась снова, постоянные данные на месте. */
const T = { by: 'venue', code: 'ENGINE_ABORT' }, M = { by: 'user', code: 'USER_CANCEL' }, W = { by: 'venue', code: 'MATCHING_RESTART' }, clean = [['снята', T], ['ответ']];
const none = { cancel: undefined }, blind = { оба: { cancel: null } }, half = [['исполнено', 40], ['сделка']], manual = [['снята', M], ['ответ']];
const CASES = {
  'Т1 техническая, причина в журнале и обоих снимках': [...clean, ['?', 100]],
  'Т2 тот же ответ пришёл дважды': [...clean, ['ответ'], ['?', 100]],
  // Причина неясна
  'П1 причины нет нигде': [['снята', null], ['ответ'], ['?', HOLD]],
  'П2 причина только в журнале': [...clean, ['?', HOLD, blind]],
  'П3 причина только в снимках': [['снята', T], ['ответ', none], ['?', HOLD]],
  'П4 причина в одном из двух снимков': [...clean, ['?', HOLD, { b: { cancel: null } }]],
  'П5 инициатор площадка, кода нет': [['снята', { by: 'venue' }], ['ответ'], ['?', HOLD]],
  'П6 код технический, инициатора нет': [['снята', { code: 'ENGINE_ABORT' }], ['ответ'], ['?', HOLD]],
  'П7 код площадки незнаком': [['снята', { by: 'venue', code: 'X-999' }], ['ответ'], ['?', HOLD]],
  'П8 площадка сняла из-за ликвидации': [['снята', { by: 'venue', code: 'LIQUIDATION' }], ['ответ'], ['?', HOLD]],
  'П9 сняла наша же программа': [['снята', { by: 'program', code: 'API_CANCEL' }], ['ответ'], ['?', HOLD]],
  // Опоздавшая причина
  'О1 сначала без причины, затем техническая': [['снята', T], ['ответ', none], ['?', HOLD, blind], ['ответ'], ['?', 100]],
  'О2 сначала без причины, затем ручная': [['снята', M], ['ответ', none], ['?', HOLD, blind], ['ответ'], ['?', HOLD]],
  'О3 причина есть, объём пришёл позже': [['снята', T], ['ответ', { filled: undefined }], ['?', HOLD], ['ответ'], ['?', 100]],
  'О4 причина старая: раньше отправки заявки': [['снята', T], ['ответ', { cancel: { ...T, at: 1 } }], ['?', HOLD, { оба: { cancel: { ...T, at: 1 } } }]],
  'О5 причина от другой заявки': [['снята', T], ['ответ', { cancel: { ...T, order: 'P:protect:1' } }], ['?', HOLD, { оба: { cancel: { ...T, order: 'P:protect:1' } } }]],
  'О6 причина от другого счёта': [['снята', T], ['ответ', { cancel: { ...T, account: 'чужой' } }], ['?', HOLD, { оба: { cancel: { ...T, account: 'чужой' } } }]],
  // Причины расходятся
  'К1 журнал техническая, снимки ручная': [...clean, ['?', HOLD, { оба: { cancel: M } }]],
  'К2 журнал ручная, снимки техническая': [['снята', T], ['ответ', { cancel: M }], ['?', HOLD]],
  'К3 техническая, затем ручная': [...clean, ['ответ', { cancel: M }], ['?', HOLD]],
  'К4 ручная, затем всё исправлено на техническую': [...manual, ['?', HOLD], ['биржа сменила причину', T], ['ответ'], ['?', HOLD]],
  'К5 ручная мелькнула только в снимке, потом везде техническая': [...clean, ['?', HOLD, { b: { cancel: M } }], ['?', HOLD]],
  'К6 два разных технических кода': [...clean, ['ответ', { cancel: W }], ['?', HOLD]],
  'К7 причина техническая, но отмену просил человек': [['просили отмену', 'user'], ...clean, ['?', HOLD]],
  'К8 причина техническая, но отмену просила программа': [['просили отмену', 'program'], ...clean, ['?', HOLD]],
  'К9 инициатор человек, код технический': [['снята', { ...T, by: 'user' }], ['ответ'], ['?', HOLD]],
  // Ручное вмешательство
  'Р1 снята вручную, исполнено 0': [...manual, ['?', HOLD]],
  'Р2 исполнено 40, остаток снят вручную': [...half, ...manual, ['?', HOLD]],
  'Р3 исполнено 40, остаток снят площадкой, техническая': [...half, ...clean, ['?', 60]],
  'Р4 исполнено 40, причины нет': [...half, ['снята', null], ['ответ'], ['?', HOLD]],
  'Р5 техническая, затем позицию уменьшили вручную': [...clean, ['вручную', -20], ['?', HOLD]],
  'Р6 техническая, затем позицию закрыли вручную, признака нет': [...clean, ['вручную', -100, 'без признака'], ['?', HOLD]],
  'Р7 исполнено 40, вторая причина ручная пришла позже': [...half, ...clean, ['ответ', { cancel: M }], ['?', HOLD]],
  // Нулевое исполнение не подтвердилось
  'Ф1 filled 0, на бирже исполнено 40': [['исполнено', 40], ['снята', T], ['ответ', { filled: 0 }], ['?', HOLD]],
  'Ф2 filled 0, затем пришла сделка 40': [...clean, ['исполнено', 40], ['сделка'], ['?', HOLD]],
  'Ф3 техническая, но заявка на бирже ещё жива': [['ответ', { cancel: { ...T, at: 'sent' } }], ['?', HOLD]],
  // Обрыв и повтор
  'С1 обрыв до записи причины, после запуска её нет': [['снята', T], ['ответ', none], ['перезапуск'], ['?', HOLD, blind]],
  'С2 обрыв до записи, после запуска причина получена заново': [['снята', T], ['ответ', none], ['перезапуск'], ['ответ'], ['?', 100]],
  'С3 ручная увидена, обрыв, потом везде техническая': [...clean, ['?', HOLD, { b: { cancel: M } }], ['перезапуск'], ['?', HOLD]],
  'С4 разрешено, обрыв после брони, повторный вопрос': [...clean, ['?', 100], ['вторая'], ['перезапуск'], ['?', HOLD]],
  'С5 разрешено, повторный вопрос сразу': [...clean, ['?', 100], ['вторая'], ['?', HOLD]],
  'С6 разрешено, потом пришла ручная причина': [...clean, ['?', 100], ['вторая'], ['ответ', { cancel: M }], ['?', HOLD]],
};

function play(steps, opt, skip, sink) {
  const w = new World(opt), out = []; let restarted = false;
  for (const s of steps) {
    if (s[0] === 'перезапуск') { restarted = true; continue; }
    if (s[0] !== '?') { if (s[1]?.cancel?.at === 'sent') { w.at = w.now += 1; w.step([s[0], { ...s[1], cancel: { ...s[1].cancel, at: w.at } }]); } else w.step(s); continue; }
    const [, want, o = {}] = s, snaps = [w.snap(o.a ?? o.оба), w.snap(o.b ?? o.оба)];
    const input = { journal: w.journal, prefix: w.prefix, seen: w.seen, requests: w.requests, reserved: w.reserved, snaps, now: w.now += 1, plan: w.plan, first: w.first, restarted };
    restarted = false; sink?.(structuredClone({ ...input, want }));
    const a = decide(input, skip); w.seen.push(...snaps.map(x => x.first.cancel).filter(Boolean)); w.now += 1;
    out.push({ want, got: a.close ?? HOLD, why: a.hold ?? null, wrong_size: a.close !== undefined && (w.live.status !== 'canceled' || w.snap().position !== w.side * a.close) });
  }
  return out;
}

const worlds = Object.keys(market).flatMap(symbol => [1, -1].flatMap(side => market[symbol].candles.map((_, day) => ({ symbol, side, day }))));
const result = { cases: {}, rules: {}, broken: [] };
for (const [name, steps] of Object.entries(CASES)) {
  for (const opt of worlds) { const r = play(steps, opt); if (!same(result.cases[name] ??= r, r)) result.broken.push(`${name}: зависит от цены, стороны или инструмента`); }
  for (const r of result.cases[name]) if (r.got !== r.want || r.wrong_size) result.broken.push(`${name}: ожидалось ${r.want}, получено ${r.got}`);
}
for (const rule of RULES) result.rules[rule] = Object.entries(CASES).filter(([, s]) => play(s, worlds[0], rule).some(r => r.got !== r.want)).map(([n]) => n.split(' ')[0]);
result.broken = [...new Set(result.broken)];
const asks = Object.values(result.cases).flat();
result.summary = { cases: Object.keys(CASES).length, worlds: worlds.length, questions: asks.length, allow: asks.filter(r => r.want !== HOLD).length, hold: asks.filter(r => r.want === HOLD).length };

if (process.argv.includes('--fixtures')) {
  const rows = []; for (const symbol of Object.keys(market)) for (const side of [1, -1]) for (const [name, steps] of Object.entries(CASES)) play(steps, { symbol, side, day: 0 }, undefined, x => rows.push({ name, ...x }));
  console.log(JSON.stringify(rows));
} else if (process.argv.includes('--json')) console.log(JSON.stringify(result, null, 1));
else {
  for (const [k, v] of Object.entries(result.cases)) console.log(`${k} | ${v.map(r => `${r.got}${r.why ? ` (${r.why})` : ''}`).join(' → ')}`);
  console.log('\nБез правила ошибаются примеры:'); for (const [k, v] of Object.entries(result.rules)) console.log(`  ${k}: ${v.join(', ') || 'нет'}`);
  console.log(`\n${JSON.stringify(result.summary)}\nотличий ${result.broken.length}`); result.broken.forEach(b => console.log('  ' + b));
}
if (process.argv.includes('--check') && result.broken.length) process.exitCode = 1;
