'use strict';
/* HQ-PROTECT, вариант А1: ровно одна дополнительная аварийная попытка. Последовательности и ожидаемые решения.
   BASE=папка с ledger.js   node retry.js [--check] [--json | --fixtures]
   НАСТОЯЩЕЕ: цены и время свечей из ../auto-a/prices.json. СИНТЕТИЧЕСКОЕ: заявки, сделки, ответы, сбои, снимки.
   Ожидания записаны вручную. decide() — независимый образец правил, не код Людочки. Ничего не отправляет.
   --fixtures печатает все вопросы (журнал, брони, два снимка, время, ожидание) для проверки другой реализации. */
const path = require('node:path'), { isDeepStrictEqual: same } = require('node:util');
const market = require('../auto-a/prices.json').symbols, MAX_AGE = 250, HOLD = 'ждать';

/* Образец А1. На входе только то, что знает программа. skip выключает правило: так проверяется, что его ловят примеры. */
function decide({ journal, reserved, incident, snaps: [a, b], now, plan }, skip) {
  const orders = new Map(), trades = new Map(); let clash = false;
  for (const e of journal) {
    if (e.type === 'sent') { if (orders.has(e.command)) clash = true; orders.set(e.command, { ...e.terms, filled: 0, total: null, status: 'sent' }); continue; }
    const o = orders.get(e.order); if (!o) { if (e.order) clash = true; continue; }
    if (e.type === 'fill') {
      if (o.status === 'rejected' || o.total !== null && o.filled + e.qty > o.total) clash = true;
      o.filled += e.qty; trades.set(e.tradeId, e);
    } else if (e.status === 'rejected') { if (o.filled || o.status === 'canceled') clash = true; o.status = 'rejected'; o.total = 0; }
    else if (e.status === 'canceled') { if (o.status === 'rejected' || o.total !== null && e.filled !== o.total || e.filled < o.filled) clash = true; o.status = 'canceled'; o.total = e.filled ?? o.total; }
    else if (o.status === 'rejected') clash = true; else if (o.status !== 'canceled') o.status = e.status;
  }
  for (const o of orders.values()) if (o.filled === o.qty) { o.status = 'filled'; o.total = o.qty; }
  const all = [...orders.values()], left = all.reduce((n, o) => n + (o.kind === 'entry' ? 1 : -1) * o.filled, 0), last = journal.at(-1).t;
  const mine = skip === 'лимит по permit' ? reserved.filter(r => r.incident === incident) : reserved;
  const rules = {
    'лимит': mine.length >= 2,
    'первая попытка была': !reserved.length,
    'первая отправлена': reserved.some(r => !orders.has(r.id)),
    'всё окончательно': all.some(o => o.total === null),
    'противоречие': clash,
    'сделки полны': all.some(o => o.total !== null && o.filled !== o.total),
    'свежесть': [a, b].some(s => s.asOf <= last || s.received < s.asOf || s.received > now || now - s.asOf > MAX_AGE),
    'второй снимок': b.asOf <= a.received || !same([a.orders, a.fills, a.position], [b.orders, b.fills, b.position]),
    'живые заявки': b.orders.some(o => ['accepted', 'unknown'].includes(o.status)),
    'заявки совпали': b.orders.length !== orders.size || b.orders.some(o => { const j = orders.get(o.id); return !j || j.status !== o.status || j.filled !== o.filled || j.qty !== o.qty; }),
    'сделки совпали': b.fills.length !== trades.size || b.fills.some(f => { const j = trades.get(f.tradeId); return !j || j.qty !== f.qty || j.order !== f.order || j.price !== f.price; }),
    'чужая активность': b.foreign,
    'позиция совпала': b.position !== plan.side * left,
    'остаток есть': left <= 0,
  };
  const why = Object.keys(rules).find(k => rules[k] && k !== skip);
  return why ? { hold: why } : { close: skip === 'новый объём' ? reserved.at(-1).qty : left };
}
const RULES = ['лимит', 'лимит по permit', 'первая попытка была', 'первая отправлена', 'всё окончательно', 'противоречие', 'сделки полны', 'свежесть', 'второй снимок', 'живые заявки', 'заявки совпали', 'сделки совпали', 'чужая активность', 'позиция совпала', 'остаток есть', 'новый объём'];

// Биржа и журнал раздельно. Знак «?» в шаге: на бирже произошло, программа не узнала.
class World {
  constructor({ symbol, side, day }) {
    const m = market[symbol], [time, open, , , close] = m.candles[day];
    Object.assign(this, { side, open, close, now: time, orders: new Map(), fills: [], journal: [], delayed: [], reserved: [], ext: 0, foreign: false, incident: 'loss-1', n: 0 });
    this.plan = { permit: 'P', account: 'sim', instrument: symbol, side, entry: open, stop: Math.round(open * (1 - side * 0.01)), qty: 100, feePpm: 400, protectMs: 1000, priceScale: m.priceScale, qtyScale: m.qtyScale, requireTradeId: true };
    this.tell({ type: 'confirmed' });
    // Вход 100, стоп снят, замена отклонена. Дальше первая аварийная попытка на 100.
    this.post('P:entry', 'entry', 100); this.step(['fill', 'P:entry', 100]);
    this.post('P:protect:1', 'protect', 100); this.step(['accepted', 'P:protect:1']); this.step(['canceled', 'P:protect:1']);
    this.post('P:protect:2', 'protect', 100); this.step(['rejected', 'P:protect:2']);
    this.reserve(100); this.post('P:exit:1', 'exit', 100);
  }
  tell(e) { this.now += 10; this.journal.push({ id: `m${++this.n}`, t: this.now, ...e }); }
  reserve(qty) { this.reserved.push({ id: `P:exit:${this.reserved.length + 1}`, qty, permit: 'P', incident: this.incident }); }
  post(id, kind, qty, journaled = true) {
    const terms = { kind, qty, side: kind === 'entry' ? this.side : -this.side, reduceOnly: kind !== 'entry' };
    this.orders.set(id, { id, ...terms, filled: 0, status: 'accepted' });
    if (journaled) this.tell({ type: 'sent', command: id, terms });
  }
  step([op, id, qty]) {
    const lost = op.endsWith('?'), what = lost ? op.slice(0, -1) : op;
    if (what === 'пришло') { this.delayed.splice(0).forEach(m => this.tell(m)); return; }
    if (what === 'вручную') { this.ext += id * this.side; if (qty) this.foreign = true; this.now += 1; return; }
    if (what === 'сообщение') return this.tell(id);                           // ложный или противоречивый ответ, биржа не менялась
    id = { X1: 'P:exit:1', X2: 'P:exit:2' }[id] ?? id;
    const o = this.orders.get(id); let m;
    if (what === 'fill') {
      o.filled += qty; if (o.filled === o.qty) o.status = 'filled';
      m = { order: id, qty, price: o.kind === 'entry' ? this.open : this.close, tradeId: `${this.plan.instrument}-${this.fills.length + 1}` };
      this.fills.push(m); m = { type: 'fill', ...m };
    } else {
      if (what !== 'accepted') o.status = what;
      m = { type: 'order', order: id, status: what, ...(what === 'canceled' && !lost && { filled: o.filled }) };
      if (what === 'canceled' && lost) m.filled = o.filled;
    }
    if (lost) { this.now += 1; this.delayed.push(m); } else this.tell(m);
  }
  position() { return this.side * [...this.orders.values()].reduce((n, o) => n + (o.kind === 'entry' ? 1 : -1) * o.filled, 0) + this.ext || 0; }   // || 0 убирает минус ноль
  snap() { const asOf = this.now += 1; this.now += 5; return structuredClone({ asOf, received: this.now, orders: [...this.orders.values()], fills: this.fills, position: this.position(), foreign: this.foreign }); }
}

/* Шаги после первой аварийной попытки X1 на 100. ['?', ожидание, {между, после, снимки}]: вопрос программе.
   between: на бирже между двумя снимками; after: на бирже после второго снимка (программа узнать не может);
   edit: искажение снимков; ['X2']: исполнить разрешение, бронь пишется до отправки. */
const part = [['accepted', 'X1'], ['fill', 'X1', 40]], ended = [...part, ['canceled', 'X1']], retry = [...ended, ['?', 60], ['X2', 60]];
const lag = f => ({ edit: s => s.forEach(f) }), silent = { type: 'order', order: 'P:exit:1', status: 'unknown' };
const CASES = {
  // Обычный ход
  'Н1 первая отклонена целиком': [['rejected', 'X1'], ['?', 100]],
  'Н2 исполнено 40, снята с filled 40': [...ended, ['?', 60]],
  'Н3 снята с filled 0': [['accepted', 'X1'], ['canceled', 'X1'], ['?', 100]],
  'Н4 исполнено 40, остаток ещё жив': [...part, ['?', HOLD]],
  'Н5 первая исполнена целиком': [['fill', 'X1', 100], ['?', HOLD]],
  // Позднее исполнение
  'П1 сделка 40 до отмены, пришла после неё': [['accepted', 'X1'], ['fill?', 'X1', 40], ['canceled', 'X1'], ['?', HOLD], ['пришло'], ['?', 60]],
  'П2 отмена без filled, сделка в пути': [['accepted', 'X1'], ['fill?', 'X1', 40], ['сообщение', { type: 'order', order: 'P:exit:1', status: 'canceled' }], ['?', HOLD], ['canceled', 'X1'], ['?', HOLD], ['пришло'], ['?', 60]],
  'П3 сделка сверх окончательного filled 40': [...ended, ['fill', 'X1', 10], ['?', HOLD]],
  'П4 сделка после отказа': [['rejected', 'X1'], ['fill', 'X1', 40], ['?', HOLD]],
  'П5 сделка 10 между двумя снимками': [...ended, ['?', HOLD, { between: [['fill?', 'X1', 10]] }], ['пришло'], ['?', HOLD]],
  'П6 позиция в снимке уже 60, сделка в списке отстала': [...ended, ['?', HOLD, lag(s => s.fills.pop())], ['?', 60]],
  'П7 сделка в списке есть, позиция отстала': [...ended, ['?', HOLD, lag(s => { s.position = Math.sign(s.position) * 100; })], ['?', 60]],
  'П8 РИСК: сделка 10 после второго снимка': [...ended, ['?', 60, { after: [['fill?', 'X1', 10]] }]],
  'П9 сделка первой попытки 10 пришла после отправки второй': [...retry, ['fill', 'X1', 10], ['?', HOLD], ['fill', 'X2', 50], ['?', HOLD]],
  // Потерянный ответ
  'О1 ответа нет, заявка жива': [['?', HOLD]],
  'О2 ответ unknown': [['сообщение', silent], ['?', HOLD]],
  'О3 ответа нет, на бирже снята; потом ответ пришёл': [['fill?', 'X1', 40], ['canceled?', 'X1'], ['?', HOLD], ['пришло'], ['?', 60]],
  'О4 биржа не находит заявку': [['?', HOLD, lag(s => s.orders.splice(s.orders.findIndex(o => o.id === 'P:exit:1'), 1))]],
  'О5 пришёл отказ, но заявка жива': [['сообщение', { ...silent, status: 'rejected' }], ['?', HOLD]],
  'О6 пришёл отказ, но заявка исполнена на 40': [['fill?', 'X1', 40], ['canceled?', 'X1'], ['сообщение', { ...silent, status: 'rejected' }], ['?', HOLD]],
  'О7 отказ, затем accepted': [['rejected', 'X1'], ['сообщение', { ...silent, status: 'accepted' }], ['?', HOLD]],
  'О8 пришла отмена, но заявка жива': [...part, ['сообщение', { ...silent, status: 'canceled', filled: 40 }], ['?', HOLD]],
  // Смена позиции
  'С1 закрыта вручную': [...ended, ['вручную', -60, true], ['?', HOLD]],
  'С2 уменьшена вручную до 40': [...ended, ['вручную', -20, true], ['?', HOLD]],
  'С3 увеличена вручную до 80': [...ended, ['вручную', 20, true], ['?', HOLD]],
  'С4 перевёрнута': [...ended, ['вручную', -120, true], ['?', HOLD]],
  'С5 закрыта и открыта чужая на те же 60': [...ended, ['вручную', -60, true], ['вручную', 60, true], ['?', HOLD]],
  'С6 закрыта вручную, признака чужих действий нет': [...ended, ['вручную', -60], ['?', HOLD]],
  'С7 закрыта между снимками': [...ended, ['?', HOLD, { between: [['вручную', -60, true]] }]],
  'С8 РИСК: закрыта после второго снимка': [...ended, ['?', 60, { after: [['вручную', -60, true]] }]],
  'С9 снимки старше 250 мс': [...ended, ['?', HOLD, { wait: 251 }], ['?', 60]],
  'С10 снимки сделаны до последнего ответа': [...part, ['снимки'], ['canceled', 'X1'], ['?', HOLD, { old: true }], ['?', 60]],
  'С11 второй снимок — копия первого': [...ended, ['?', HOLD, { edit: s => { s[1] = structuredClone(s[0]); } }]],
  // Сбой после второй попытки
  'В1 вторая исполнена целиком': [...retry, ['fill', 'X2', 60], ['?', HOLD]],
  'В2 вторая исполнена на 25 и снята': [...retry, ['fill', 'X2', 25], ['canceled', 'X2'], ['?', HOLD]],
  'В3 вторая отклонена': [...retry, ['rejected', 'X2'], ['?', HOLD]],
  'В4 на вторую нет ответа': [...retry, ['?', HOLD]],
  'В5 обрыв после брони, до отправки': [...ended, ['?', 60], ['X2', 60, 'не отправлена'], ['?', HOLD]],
  'В6 отправлена, обрыв до записи sent': [...ended, ['?', 60], ['X2', 60, 'нет sent'], ['?', HOLD]],
  'В7 то же, отклонена, программа не узнала': [...ended, ['?', 60], ['X2', 60, 'нет sent'], ['rejected?', 'X2'], ['?', HOLD]],
  'В8 вторая отклонена, потеря переименована': [...retry, ['rejected', 'X2'], ['случай', 'loss-2'], ['?', HOLD]],
  'В9 обрыв после брони первой, до её отправки': [['забыть X1'], ['?', HOLD]],
};

function play(steps, opt, skip, sink) {
  const w = new World(opt), out = []; let old;
  for (const s of steps) {
    if (s[0] === 'X2') { w.reserve(s[1]); if (s[2] !== 'не отправлена') w.post('P:exit:2', 'exit', s[1], s[2] !== 'нет sent'); continue; }
    if (s[0] === 'случай') { w.incident = s[1]; continue; }
    if (s[0] === 'снимки') { old = [w.snap(), w.snap()]; continue; }
    if (s[0] === 'забыть X1') { w.orders.delete('P:exit:1'); w.journal.pop(); continue; }
    if (s[0] !== '?') { w.step(s); continue; }
    const [, want, o = {}] = s, first = w.snap(); (o.between ?? []).forEach(x => w.step(x));
    const snaps = o.old ? old : [first, w.snap()]; o.edit?.(snaps);
    const input = { journal: w.journal, reserved: w.reserved, incident: w.incident, snaps, now: w.now += (o.wait ?? 1), plan: w.plan };
    sink?.({ ...structuredClone(input), want });
    const a = decide(input, skip); (o.after ?? []).forEach(x => w.step(x));
    // Правда биржи в момент отправки, программе она не видна.
    const live = [...w.orders.values()].some(x => x.status === 'accepted'), real = w.position() * w.side || 0;
    out.push({ want, got: a.close ?? HOLD, why: a.hold ?? null, unsafe: a.close !== undefined && (live || real !== a.close || w.reserved.length >= 2), real });
  }
  return { out, w };
}

const worlds = Object.keys(market).flatMap(symbol => [1, -1].flatMap(side => market[symbol].candles.map((_, day) => ({ symbol, side, day }))));
const result = { cases: {}, rules: {}, base: {}, broken: [] };
for (const [name, steps] of Object.entries(CASES)) {
  for (const opt of worlds) {
    const { out } = play(steps, opt);
    if (!result.cases[name]) result.cases[name] = out; else if (!same(result.cases[name], out)) result.broken.push(`${name}: зависит от цены, стороны или инструмента`);
  }
  for (const r of result.cases[name]) {
    if (r.got !== r.want) result.broken.push(`${name}: ожидалось ${r.want}, получено ${r.got}`);
    if (r.unsafe !== name.includes('РИСК')) result.broken.push(`${name}: безопасность не та`);
  }
}
// Какие примеры ловят отсутствие каждого правила.
for (const rule of RULES) result.rules[rule] = Object.entries(CASES).filter(([, steps]) => play(steps, worlds[0], rule).out.some(r => r.got !== r.want)).map(([n]) => n.split(' ')[0]);
// Нынешний журнал 59f4f02 на тех же событиях до второй попытки: что он сам считает открытым и сверенным.
if (process.env.BASE) {
  const L = require(path.resolve(process.env.BASE, 'ledger.js'));
  for (const [name, steps] of Object.entries(CASES)) {
    const cut = steps.findIndex(s => ['X2', 'забыть X1'].includes(s[0])), { w } = play(cut < 0 ? steps : steps.slice(0, cut), worlds[0]);
    let s = L.create(w.plan); for (const { terms, ...e } of w.journal) s = L.step(s, e).state;
    const r = L.report(s), q = L.pending(s);
    result.base[name] = { status: r.status, position: r.position === null ? null : Math.round(r.position * w.plan.qtyScale), send: q.send.map(c => c.id), query: q.query.length };
    if (q.send.length) result.broken.push(`${name}: база предлагает повтор`);
  }
}
result.broken = [...new Set(result.broken)];
const asks = Object.values(result.cases).flat();
result.summary = { cases: Object.keys(CASES).length, worlds: worlds.length, questions: asks.length, allow: asks.filter(r => r.got !== HOLD).length, hold: asks.filter(r => r.got === HOLD).length, residual_risk: asks.filter(r => r.unsafe).length };

if (process.argv.includes('--fixtures')) {
  const rows = []; for (const side of [1, -1]) for (const [name, steps] of Object.entries(CASES)) play(steps, { symbol: 'BTCUSDT', side, day: 0 }, undefined, x => rows.push({ name, ...x }));
  console.log(JSON.stringify(rows));
} else if (process.argv.includes('--json')) console.log(JSON.stringify(result, null, 1));
else {
  for (const [k, v] of Object.entries(result.cases)) console.log(`${k} | ${v.map(r => `${r.got}${r.why ? ` (${r.why})` : ''}${r.unsafe ? ` ОПАСНО, на бирже ${r.real}` : ''}`).join(' → ')}`);
  console.log('\nБез правила ошибаются примеры:'); for (const [k, v] of Object.entries(result.rules)) console.log(`  ${k}: ${v.join(', ') || 'нет'}`);
  if (process.env.BASE) { console.log('\nЖурнал базы:'); for (const [k, v] of Object.entries(result.base)) console.log(`  ${k.split(' ')[0]} ${JSON.stringify(v)}`); }
  console.log(`\n${JSON.stringify(result.summary)}\nотличий ${result.broken.length}`); result.broken.forEach(b => console.log('  ' + b));
}
if (process.argv.includes('--check') && result.broken.length) process.exitCode = 1;
module.exports = { decide };
