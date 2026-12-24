'use strict';
/* HQ-PROTECT этап 2. Сохранность журнала: что видят restore/pending и inspectRecovery после повреждения.
   SRC=папка с ledger.js и recovery.js   node journal.js [--check] [--json]
   Без сети, случайности и записи файлов. --check: код 1, если повреждение посреди журнала проходит незаметно
   и даёт ложную защиту или повтор, либо inspectRecovery ошибается при правдивом свежем снимке.
   Потерю конца журнала сам журнал обнаружить не может, поэтому для restore она в --check не входит. */
const path = require('node:path');
const { seal, open } = require('./chain.js');
if (!process.env.SRC) throw Error('SRC=папка с ledger.js и recovery.js');
const src = path.resolve(process.env.SRC);
const L = require(path.join(src, 'ledger.js')), { inspectRecovery } = require(path.join(src, 'recovery.js'));

const E = 'X:entry', P = n => `X:protect:${n}`, Q = 'X:exit:1', C = 'X:cancel';
const scope = { cut: 'restart-1', account: 'sim', symbol: 'ABC', trigger: 'last', host: 'exchange' };
const planOf = side => ({ permit: 'X', side, entry: 100, stop: 100 - 10 * side, qty: 100, feePpm: 0, protectMs: 1000, priceScale: 1, qtyScale: 1 });

/* Условная биржа. Шаги сценария:
   log событие в журнал · net запрос дошёл · fill/kill биржа исполнила или сняла (в журнал попадёт отдельным log) */
const log = e => ({ log: e }), net = id => ({ net: id }), kill = id => ({ kill: id });
const sent = command => log({ type: 'sent', command });
const ord = (order, status, more) => log({ type: 'order', order, status, ...more });
const deal = (order, qty, tradeId) => [{ fill: [order, qty, tradeId] }, log({ type: 'fill', order, qty, tradeId, id: `ws-${tradeId}` })];
const send = id => [sent(id), net(id)];
const enter = [log({ type: 'confirmed' }), ...send(E)];
const tick = log({ type: 'time' });
const protect = n => [...send(P(n)), ord(P(n), 'accepted')];
const SCENARIOS = {
  'стоп двумя частями': [...enter, ...deal(E, 100, 't1'), ...protect(1), ...deal(P(1), 50, 't2'), ...deal(P(1), 50, 't3')],
  'вход частями, замена стопа': [...enter, ...deal(E, 40, 't1'), ...protect(1), ...deal(E, 60, 't2'), ...protect(2),
    ord(P(1), 'canceled', { filled: 0 }), ...deal(P(2), 30, 't3'), ...deal(P(2), 70, 't4')],
  'стоп снят, выход частями': [...enter, ...deal(E, 100, 't1'), ...protect(1), kill(P(1)), ord(P(1), 'canceled', { filled: 0 }),
    ...send(Q), ord(Q, 'accepted'), ...deal(Q, 40, 't2'), ...deal(Q, 60, 't3')],
  'вход частично, остаток отменён': [...enter, ...deal(E, 40, 't1'), ...protect(1), log({ type: 'expire' }), ...send(C),
    ord(E, 'canceled', { filled: 40 }), ...deal(P(1), 40, 't2')],
  'неизвестность, сверка, снятие': [...enter, ...deal(E, 100, 't1'), ...protect(1), ord(P(1), 'unknown'),
    ord(P(1), 'accepted', { reconciled: true, remaining: 100 }), kill(P(1)), ord(P(1), 'canceled', { filled: 0 })],
  // Ответа нет, в журнал пишется только время: потерянная строка оказывается внутренней.
  'нет ответа на вход, идёт время': [...enter, tick, tick],
  'нет ответа на стоп, идёт время': [...enter, ...deal(E, 100, 't1'), ...send(P(1)), tick, tick],
  'стоп неизвестен, идёт время': [...enter, ...deal(E, 100, 't1'), ...protect(1), kill(P(1)), ord(P(1), 'unknown'), tick, tick],
  'стоп снят, нет ответа на выход': [...enter, ...deal(E, 100, 't1'), ...protect(1), kill(P(1)), ord(P(1), 'canceled', { filled: 0 }), tick,
    ...send(Q), tick, ...deal(Q, 40, 't2'), tick, tick],
};

function world(plan, steps) {
  let s = L.create(plan), n = 0;
  const x = { pos: 0, orders: {}, fills: [], tried: new Set(), reached: new Set() };
  for (const step of steps) {
    if (step.log) {
      n++;
      const price = step.log.order === E ? plan.entry : plan.stop;
      s = L.step(s, { id: `j${n}`, t: n, ...step.log, ...(step.log.type === 'fill' && { price }) }).state;
      if (step.log.type === 'sent') x.tried.add(step.log.command);
    } else if (step.net) {
      x.reached.add(step.net);
      if (step.net === C) { delete x.orders[E]; continue; }
      const c = s.commands.find(o => o.id === step.net);
      if (c.kind === 'protect') for (const id in x.orders) if (id.includes('protect')) delete x.orders[id];
      x.orders[c.id] = { id: c.id, kind: c.kind, qty: c.qty, remaining: c.qty, status: 'active', reduceOnly: c.reduceOnly, price: c.price, side: c.side };
    } else if (step.kill) delete x.orders[step.kill];
    else {
      const [order, qty, id] = step.fill, o = x.orders[order];
      o.remaining -= qty;
      x.pos += o.side * qty;
      x.fills.push({ id, order, qty, price: order === E ? plan.entry : plan.stop });
      if (!o.remaining) delete x.orders[order];
    }
  }
  return { s, x };
}
const stopOf = x => Math.min(Math.abs(x.pos), Object.values(x.orders).filter(o => o.kind === 'protect').reduce((a, o) => a + o.remaining, 0));
const snapshot = (plan, x) => ({ ...scope, permit: plan.permit, complete: true, position: x.pos,
  openOrders: Object.values(x.orders).map(({ kind, ...o }) => o), fills: x.fills });

// Что говорит модуль по повреждённому тексту в сравнении с правдой биржи.
function look(text, plan, x) {
  let s;
  try { s = L.restore(text, plan); } catch { return { error: true, claims: false, repeat: [] }; }
  const r = L.report(s), p = L.pending(s);
  return { status: r.status, position: r.position, protected: r.protected, alarms: r.alarms.map(a => a.code), query: p.query,
    send: p.send.map(c => `${c.id}=${c.qty ?? '-'}`), claims: r.protected > stopOf(x),
    repeat: p.send.map(c => c.id).filter(id => x.tried.has(id)) };
}
// flat ошибочен и тогда, когда вход уже мог быть отправлен, но на бирже его ещё не видно.
function recoveryWrong(r, x) {
  if (r.status === 'unverified') return false;
  const inFlight = x.tried.has(E) && !x.reached.has(E);
  if (r.status === 'flat') return x.pos !== 0 || Object.keys(x.orders).length > 0 || inFlight;
  return r.position !== x.pos || r.protected > stopOf(x);
}

const join = lines => lines.map(l => l + '\n').join('');
function* damages(text) {
  const lines = text.split('\n').slice(0, -1), last = lines.length - 1;
  yield ['целый журнал', text];
  yield ['обрыв внутри последней строки', text.slice(0, -4)];
  if (last > 0) yield ['потеряна последняя строка целиком', join(lines.slice(0, -1)), lines[last]];
  for (let i = 0; i < last; i++) yield [i ? 'потеряна внутренняя строка' : 'потерян заголовок', join(lines.filter((_, k) => k !== i)), lines[i]];
  for (let i = 1; i <= last; i++) yield ['строка записана дважды', join([...lines.slice(0, i + 1), ...lines.slice(i)]), lines[i]];
}

function sweep() {
  const table = {}, first = {}, seen = [];
  for (const side of [1, -1]) for (const [name, steps] of Object.entries(SCENARIOS)) for (let cut = 1; cut <= steps.length; cut++) {
    const plan = planOf(side), { s, x } = world(plan, steps.slice(0, cut)), text = L.dump(s);
    const whole = look(text, plan, x), sealed = seal(text);
    for (const [damage, broken, lost] of damages(text)) {
      const a = look(broken, plan, x), r = inspectRecovery(broken, plan, scope, snapshot(plan, x));
      const c = table[damage] ??= { cases: 0, rejected: 0, false_protection: 0, false_protection_quiet: 0, wrong_position: 0, repeat: 0, repeat_on_exchange: 0, repeat_kinds: {},
        recovery_ok: 0, recovery_wrong: 0, recovery_send: 0, chain_missed: 0, chain_anchor_missed: 0 };
      const added = a.claims && !whole.claims;
      c.cases++;
      c.rejected += !!a.error;
      c.false_protection += damage === 'целый журнал' ? a.claims : added;
      c.false_protection_quiet += (damage === 'целый журнал' ? a.claims : added) && !a.alarms.length && !a.query.length && a.status !== 'unreconciled';
      c.repeat += a.repeat.length > 0;
      c.repeat_on_exchange += a.repeat.some(id => x.reached.has(id));
      for (const id of a.repeat) if (x.reached.has(id)) { const k = id.split(':')[1]; c.repeat_kinds[k] = (c.repeat_kinds[k] ?? 0) + 1; }
      c.wrong_position += !a.error && a.position !== whole.position;
      c.recovery_ok += r.status !== 'unverified';
      c.recovery_wrong += recoveryWrong(r, x);
      c.recovery_send += r.send.length > 0;
      if (damage !== 'целый журнал') {                   // та же порча над цепочкой строк
        const pick = [...damages(sealed.text)].filter(d => d[0] === damage)[seen.filter(k => k === damage).length];
        seen.push(damage);
        if (!pick) throw Error('порча не сопоставлена');
        c.chain_missed += open(pick[1]).ok;
        c.chain_anchor_missed += open(pick[1], sealed.anchor).ok;
      }
      const key = k => { if (side === 1) first[`${damage} · ${k}`] ??= { scenario: name, step: cut, lost: lost && JSON.parse(lost),
        exchange: { position: x.pos, stop: stopOf(x) }, module: { status: a.status, position: a.position, protected: a.protected, send: a.send, query: a.query }, recovery: r.status }; };
      if (added) key('ложная защита');
      if (a.repeat.some(id => x.reached.has(id))) key('повтор');
      if (recoveryWrong(r, x)) key('ошибка inspectRecovery');
    }
    seen.length = 0;
  }
  return { table, first };
}

// Отдельные примеры. x: правда биржи {pos, stop, fills, tried}. Все журналы пишутся через step/dump.
function single() {
  const plan = planOf(1), out = [];
  const T = { confirmed: { type: 'confirmed' }, sent: c => sent(c).log, ord: (o, st, m) => ord(o, st, m).log,
    fill: (order, qty, price, tradeId, id) => ({ type: 'fill', order, qty, price, ...(tradeId && { tradeId }), ...(id && { id }) }) };
  const head = q => [T.confirmed, T.sent(E), T.fill(E, q, 100, 't1'), T.sent(P(1)), T.ord(P(1), 'accepted')];
  const f = (id, order, qty, price) => ({ id, order, qty, price }), in100 = f('t1', E, 100, 100);
  const stop = (n, qty, remaining = qty) => ({ id: P(n), kind: 'protect', qty, remaining, status: 'active', reduceOnly: true, price: 90, side: -1 });
  function add(name, note, events, truth, opt = {}) {
    let s = L.create(plan);
    try { events.forEach((e, i) => { s = L.step(s, { id: `e${i}`, t: i + 1, ...e }).state; }); }
    catch (err) { out.push({ name, note, error: err.message }); return; }
    let lines = L.dump(s).split('\n').slice(0, -1);
    if (opt.drop) lines = lines.filter((_, i) => !opt.drop.includes(i));
    if (opt.edit) lines = lines.map(opt.edit);
    const x = { pos: truth.pos, fills: truth.fills, orders: Object.fromEntries((truth.orders ?? []).map(o => [o.id, o])),
      tried: new Set(truth.tried ?? [E]), reached: new Set(truth.reached ?? [E]) };
    let text = join(lines);
    if (opt.after) {                                     // события уже после перезапуска
      s = L.restore(text, plan);
      for (const e of opt.after) s = L.step(s, { t: s.t + 1, ...e }).state;
      text = L.dump(s);
    }
    const a = look(text, plan, x), r = inspectRecovery(text, plan, scope, opt.snapshot ?? snapshot(plan, x));
    const { claims, error, ...view } = a;
    out.push({ name, note, exchange: { position: x.pos, stop: stopOf(x) }, module: error ? 'журнал отклонён' : view, false_protection: claims,
      recovery: r.reason ?? r.status, recovery_wrong: recoveryWrong(r, x) });
  }
  const half = f('t2', P(1), 50, 90);
  add('A', 'принятый стоп стал неизвестен, на бирже его нет', [...head(100), T.ord(P(1), 'unknown')], { pos: 100, fills: [in100] });
  add('B', 'вход 100, дошло 40, затем unknown', [...head(40), T.ord(E, 'unknown')], { pos: 100, fills: [f('t1', E, 40, 100), f('t2', E, 60, 100)], orders: [stop(1, 40)] });
  add('C', 'биржа подтвердила стоп 40 по 80', [...head(100), T.ord(P(1), 'accepted', { qty: 40, price: 80 })],
    { pos: 100, fills: [in100], orders: [{ ...stop(1, 40), price: 80 }] });
  add('D', 'одна сделка, два номера доставки, tradeId нет', [...head(100), T.fill(P(1), 50, 90, 0, 'ws-7'), T.fill(P(1), 50, 90, 0, 'rest-7')],
    { pos: 50, fills: [in100, half], orders: [stop(1, 100, 50)] });
  add('D1', 'то же, tradeId есть в обоих', [...head(100), T.fill(P(1), 50, 90, 't2', 'ws-7'), T.fill(P(1), 50, 90, 't2', 'rest-7')],
    { pos: 50, fills: [in100, half], orders: [stop(1, 100, 50)] });
  add('D2', 'tradeId только в одном канале', [...head(100), T.fill(P(1), 50, 90, 0, 'ws-7'), T.fill(P(1), 50, 90, 't2', 'rest-7')],
    { pos: 50, fills: [in100, half], orders: [stop(1, 100, 50)] });
  add('D3', 'две настоящие сделки 50 по 90, разные tradeId', [...head(100), T.fill(P(1), 50, 90, 't2'), T.fill(P(1), 50, 90, 't3')],
    { pos: 0, fills: [in100, half, f('t3', P(1), 50, 90)] });
  add('E', '«не найдено» записано отказом, вход исполнился', [T.confirmed, T.sent(E), T.ord(E, 'rejected'), T.fill(E, 100, 100, 't1')], { pos: 100, fills: [in100] });
  add('E1', 'то же, но заявка входа ещё в пути', [T.confirmed, T.sent(E), T.ord(E, 'rejected')], { pos: 0, fills: [], reached: [] });
  add('F', 'потеряна последняя строка: снятие стопа', [...head(100), T.ord(P(1), 'canceled')], { pos: 100, fills: [in100] }, { drop: [6] });
  add('F1', 'то же + старый снимок с тем же cut', [...head(100), T.ord(P(1), 'canceled')], { pos: 100, fills: [in100] },
    { drop: [6], snapshot: { ...scope, permit: 'X', complete: true, position: 100, openOrders: [stop(1, 100)], fills: [in100] } });
  add('G', 'потеряна последняя строка: sent входа', [T.confirmed, T.sent(E)], { pos: 100, fills: [in100] }, { drop: [2] });
  add('H', 'повторный вход исполнен', [...head(100), T.fill(E, 100, 100, 't9')], { pos: 200, fills: [in100, f('t9', E, 100, 100)], orders: [stop(1, 100)] });
  add('I', 'потеряны confirmed и sent входа, вход ещё в пути, срок истёк', [T.confirmed, T.sent(E), { type: 'expire' }], { pos: 0, fills: [], reached: [] }, { drop: [1, 2] });
  add('J', 'остался только заголовок, разрешение доставлено снова', head(100), { pos: 100, fills: [in100], orders: [stop(1, 100)], tried: [E, P(1)] },
    { drop: [1, 2, 3, 4, 5], after: [{ type: 'confirmed', id: 'c2' }] });
  add('K', 'счётчик id начат заново: второй unknown принят за повтор', [...head(100), { ...T.ord(P(1), 'unknown'), id: 'm1' },
    { ...T.ord(P(1), 'accepted', { reconciled: true, remaining: 100 }), id: 'm2' }], { pos: 100, fills: [in100] }, { after: [{ ...T.ord(P(1), 'unknown'), id: 'm1' }] });
  add('M', 'в строке исполнения стопа 50 стало 10', [...head(100), T.fill(P(1), 50, 90, 't2')], { pos: 50, fills: [in100, half], orders: [stop(1, 100, 50)] },
    { edit: l => l.replace('"qty":50,', '"qty":10,') });
  return out;
}

module.exports = { sweep, single };
if (require.main === module) {
  const { table, first } = sweep(), examples = single();
  if (process.argv.includes('--json')) console.log(JSON.stringify({ table, first, examples }, null, 1));
  else {
    for (const [k, v] of Object.entries(table)) console.log(k, JSON.stringify(v));
    console.log();
    for (const [k, v] of Object.entries(first)) console.log(k, '\n  ', JSON.stringify(v));
    console.log();
    for (const v of examples) console.log(v.name.padEnd(3), v.note, '\n  ', JSON.stringify({ ...v, name: undefined, note: undefined }));
  }
  if (process.argv.includes('--check')) {
    const inner = ['потерян заголовок', 'потеряна внутренняя строка', 'строка записана дважды'];
    const n = inner.reduce((a, k) => a + table[k].false_protection + table[k].repeat, 0) +
      Object.values(table).reduce((a, v) => a + v.recovery_wrong + v.recovery_send, 0) +
      examples.filter(x => x.recovery_wrong && !['E1', 'F1'].includes(x.name)).length;   // E1 и F1 нарушают условия вызова
    console.log('нарушений:', n);
    if (n) process.exitCode = 1;
  }
}
