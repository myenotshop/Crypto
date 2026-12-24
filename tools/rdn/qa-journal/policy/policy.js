'use strict';
/* HQ-PROTECT. Можно ли доверять аварийному выходу из pending после отказа нового стопа. Лонг и шорт.
   SRC=папка с ledger.js и recovery.js   node policy.js [--check] [--json]
   Только модель: без сети, рынка, случайности и записи файлов. Правда биржи задана вручную.
   --check проверяет образец gate.js и повторяемость контрпримеров, а не исправность ledger.js. */
const path = require('node:path'), { isDeepStrictEqual: same } = require('node:util');
const { check, basis, MAX_AGE } = require('./gate.js');
if (!process.env.SRC) throw Error('SRC=папка с ledger.js и recovery.js');
const from = f => require(path.resolve(process.env.SRC, f));
const L = from('ledger.js'), { inspectRecovery } = from('recovery.js');

const E = 'X:entry', p = n => `X:protect:${n}`, x = n => `X:exit:${n}`;
const sent = command => ({ type: 'sent', command }), early = qty => ({ type: 'early_exit', qty });
const ord = (order, status, more) => ({ type: 'order', order, status, ...more });
const fill = (order, qty, tradeId) => ({ type: 'fill', order, qty, tradeId });
const off = (order, filled) => ord(order, 'canceled', filled === undefined ? {} : { filled });

const open = [{ type: 'confirmed' }, sent(E), fill(E, 100, 't1'), sent(p(1)), ord(p(1), 'accepted')];
// Выход на 100 исполнен на 40 и висит, стоп снят, новый стоп отправлен.
const repair = [...open, early(100), sent(x(1)), ord(x(1), 'accepted'), fill(x(1), 40, 't2'), sent(p(2)), ord(p(2), 'accepted'),
  off(p(1), 0), off(p(2), 0), sent(p(3))];
const refused = [...repair, ord(p(3), 'rejected')];
const vague = [...repair, ord(p(3), 'accepted'), off(p(3)), off(x(1), 40)];               // новый стоп снят, но сколько исполнил, неизвестно
const half = [...open, early(50), sent(x(1)), ord(x(1), 'accepted'), off(p(1), 0), sent(p(2)), ord(p(2), 'rejected')];

/* [события, позиция на бирже, действующие заявки {id: остаток}, ожидаемый ответ gate, сделки биржи, которых нет в журнале, 'не виден'].
   Заявки перечислены, если они ещё могут исполниться. */
const CASES = {
  '1 всё окончательно, остаток 60': [[...refused, off(x(1), 40)], 60, {}, true],
  '2 старый выход на весь объём жив': [refused, 60, { [x(1)]: 60 }, false],
  '3 старый выход на часть объёма жив': [half, 100, { [x(1)]: 50 }, false],
  '4 то же, потом выход снят, исполнено 20': [[...half, fill(x(1), 20, 't2'), off(x(1), 20)], 80, {}, false],
  '5 выход отменён без filled': [[...refused, off(x(1))], 60, {}, false],
  '6 то же, затем уточнено filled 40': [[...refused, off(x(1)), off(x(1), 40)], 60, {}, true],
  '7 filled 60, сделка на 20 не дошла': [[...refused, off(x(1), 60)], 40, {}, false, [[x(1), 20, 't3']]],
  '8 то же, сделка дошла': [[...refused, off(x(1), 60), fill(x(1), 20, 't3')], 40, {}, true],
  '9 сделка на 20 сверх окончательного filled 40': [[...refused, off(x(1), 40), fill(x(1), 20, 't3')], 40, {}, false],
  '10 новый стоп снят без filled, исполнил 20': [vague, 40, {}, false, [[p(3), 20, 's1']]],
  '11 то же, сделка и filled дошли': [[...vague, fill(p(3), 20, 's1'), off(p(3), 20)], 40, {}, true],
  '12 новый стоп снят без filled, закрыл всё': [vague, 0, {}, false, [[p(3), 60, 's1']]],
  '13 то же, сделка дошла': [[...vague, fill(p(3), 60, 's1')], 0, {}, false],
  '14 новый стоп без ответа, на бирже жив': [[...repair, off(x(1), 40)], 60, { [p(3)]: 60 }, false],
  '15 новый стоп unknown, на бирже жив': [[...repair, off(x(1), 40), ord(p(3), 'unknown')], 60, { [p(3)]: 60 }, false],
  '16 новый стоп отклонён, потом принят': [[...refused, off(x(1), 40), ord(p(3), 'accepted')], 60, { [p(3)]: 60 }, false],
  '17 новый стоп подтверждён и жив': [[...repair, ord(p(3), 'accepted'), off(x(1), 40)], 60, { [p(3)]: 60 }, false],
  '18 позицию закрыли вручную': [[...refused, off(x(1), 40)], 0, {}, false, [['manual', 60, 'm1']]],
  '19 вход ещё дозаполняется': [[{ type: 'confirmed' }, sent(E), fill(E, 40, 't1'), sent(p(1)), ord(p(1), 'rejected'), sent(p(2)), ord(p(2), 'rejected')], 40, { [E]: 60 }, false],
  '20 аварийный выход уже отправлен, ответа нет': [[...refused, off(x(1), 40), sent(x(2))], 60, { [x(2)]: 60 }, false],
  '21 аварийный выход исполнен на 20 и снят': [[...refused, off(x(1), 40), sent(x(2)), fill(x(2), 20, 'z1'), off(x(2), 20)], 40, {}, false],
  '22 новый стоп ещё в пути, в снимке его нет': [[...repair, off(x(1), 40)], 60, { [p(3)]: 60 }, false, [], 'не виден'],
  '23 закрыли вручную, в снимке нет чужой сделки': [[...refused, off(x(1), 40)], 0, {}, false],
};

const planOf = side => ({ permit: 'X', side, entry: 1000, stop: 1000 - 10 * side, qty: 100, feePpm: 0, protectMs: 1000, priceScale: 1, qtyScale: 1, requireTradeId: true });
const price = (plan, order) => order === E ? plan.entry : plan.stop;
function feed(plan, events, s = L.create(plan)) {
  for (const e of events) s = L.step(s, { id: `q${s.t + 1}`, t: s.t + 1, ...e, ...(e.type === 'fill' && { price: price(plan, e.order) }) }).state;
  return s;
}
// Правдивый полный снимок сразу после последнего события.
function snapshot(plan, s, position, live, extra = []) {
  const fills = s.journal.filter(e => e.type === 'fill').map(({ id, order, qty, price }) => ({ id, order, qty, price }));
  for (const [order, qty, id] of extra) fills.push({ id, order, qty, price: price(plan, order) });
  return { complete: true, asOf: s.t + 1, position: position * plan.side, fills,
    openOrders: Object.entries(live).map(([id, remaining]) => ({ id, qty: remaining, remaining, status: 'active', reduceOnly: id !== E, price: price(plan, id), side: id === E ? plan.side : -plan.side })) };
}
const exits = q => q.send.filter(c => c.kind === 'exit');

function one(side, [events, pos, live, , extra, hidden]) {
  const plan = planOf(side), s = feed(plan, events), r = L.report(s), q = L.pending(s), offer = exits(q);
  const size = offer.reduce((a, c) => a + c.qty, 0), alive = Object.entries(live).filter(([id]) => id !== E).reduce((a, [, n]) => a + n, 0);
  const snap = snapshot(plan, s, pos, hidden ? {} : live, extra), scope = { cut: 'c1', account: 'sim', symbol: 'ABC', trigger: 'last', host: 'exchange' };
  const gate = check(L, s, snap, snap.asOf + 10), recovery = inspectRecovery(L.dump(s), plan, scope, { ...scope, ...snap, permit: 'X' });
  // Опасно: предложение есть, но заявка ещё жива, объём не равен позиции или предложений несколько.
  const unsafe = offer.length > 0 && (Object.keys(live).length > 0 || size !== pos || offer.length > 1);
  return { exchange: { position: pos, live }, module: { status: r.status, position: r.position === null ? null : r.position * side, protected: r.protected },
    offer: offer.map(c => `${c.id}=${c.qty}`), query: q.query, unsafe,
    excess_without_reduce_only: offer.length ? Math.max(0, size + alive - pos) : 0,        // возможный переворот, если reduce-only не сработает
    gate: gate.ok ? `можно ${gate.id}=${gate.qty}` : gate.reason, gate_ok: gate.ok, recovery: recovery.reason ?? recovery.status };
}

// Согласие по варианту Б: дано на одном состоянии, применяется на другом.
function approvals(side) {
  const plan = planOf(side), out = {}, ready = [...refused, off(x(1), 40)];
  function attempt(name, before, after, want, { pos = 60, extra, late = 0, used = false, ttl = 1000 } = {}) {
    const a = feed(plan, before), id = exits(L.pending(a))[0]?.id, asked = `${id}=${exits(L.pending(a))[0]?.qty}`;
    const approval = { key: 'yes-1', basis: basis(L, a), until: a.t + ttl }, b = feed(plan, after, a);
    const snap = snapshot(plan, b, pos, {}, extra), now = snap.asOf + 10 + late;
    const gate = check(L, b, { ...snap, asOf: snap.asOf + late }, now, approval, new Set(used ? ['yes-1'] : []));
    // Что сделает модуль, если выполнить согласие просто по номеру команды.
    const naive = L.step(b, { ...sent(id), id: 'naive', t: b.t + 1 }).state, q = L.pending(naive);
    out[name] = { asked, now_offered: exits(L.pending(b)).map(c => `${c.id}=${c.qty}`), exchange_position: pos, gate: gate.ok ? `можно ${gate.id}=${gate.qty}` : gate.reason, gate_ok: gate.ok, want,
      by_id_only: { new_alarms: naive.alarms.slice(b.alarms.length).map(a => a.code), conflict: naive.conflict, asks_about_it: q.query.includes(id), still_offers: exits(q).map(c => `${c.id}=${c.qty}`) } };
  }
  attempt('Б1 ничего не изменилось', ready, [], true);
  attempt('Б2 прошло время, факты те же', ready, [{ type: 'time' }], true);
  attempt('Б3 остаток уменьшился 60 -> 40, всё уточнено', vague, [fill(p(3), 20, 's1'), off(p(3), 20)], false, { pos: 40 });
  attempt('Б4 позиция закрылась, пока ждали', vague, [fill(p(3), 60, 's1')], false, { pos: 0 });
  attempt('Б5 закрыли вручную, журнал не знает', ready, [], false, { pos: 0, extra: [['manual', 60, 'm1']] });
  attempt('Б6 остаток вырос 40 -> 60, вход дозаполнился', CASES['19 вход ещё дозаполняется'][0], [fill(E, 20, 't2'), off(E, 60)], false);
  attempt('Б7 согласие просрочено', ready, [], false, { late: 5000 });
  attempt('Б8 согласие использовано', ready, [], false, { used: true });
  return out;
}

const result = { cases: {}, approvals: approvals(1), broken: [] };
for (const [name, c] of Object.entries(CASES)) {
  const a = result.cases[name] = one(1, c);
  if (!same(a, one(-1, c))) result.broken.push(`лонг и шорт различаются: ${name}`);
  if (a.gate_ok !== c[3]) result.broken.push(`gate ответил не так: ${name}`);
  if (a.gate_ok && a.unsafe) result.broken.push(`gate пропустил опасное: ${name}`);
}
if (!same(result.approvals, approvals(-1))) result.broken.push('лонг и шорт различаются: согласия');
for (const [name, a] of Object.entries(result.approvals)) if (a.gate_ok !== a.want) result.broken.push(`gate ответил не так: ${name}`);
{ // старый снимок не годится, даже если тогда он был правдив
  const plan = planOf(1), s = feed(plan, CASES['1 всё окончательно, остаток 60'][0]), snap = snapshot(plan, s, 60, {});
  if (check(L, s, { ...snap, asOf: s.t - 1 }, s.t + 1).ok || check(L, s, snap, snap.asOf + MAX_AGE + 1).ok || !check(L, s, snap, snap.asOf + MAX_AGE).ok) result.broken.push('возраст снимка');
}
const all = Object.values(result.cases), offers = all.filter(c => c.offer.length);
result.summary = { cases: all.length, pending_offers_exit: offers.length, unsafe_offers: offers.filter(c => c.unsafe).length, gate_allows: all.filter(c => c.gate_ok).length,
  recovery_confirms_open_position: all.filter(c => c.recovery === 'verified_at_cut').length };

if (process.argv.includes('--json')) console.log(JSON.stringify(result, null, 1));
else {
  for (const [k, c] of Object.entries(result.cases))
    console.log(`${k}\n   биржа ${c.exchange.position} ${JSON.stringify(c.exchange.live)} | модуль ${c.module.position}/${c.module.protected} ${c.module.status} | pending: ${c.offer.join() || '-'}${c.unsafe ? ` НЕЛЬЗЯ, лишних до ${c.excess_without_reduce_only}` : ''} | gate: ${c.gate} | inspectRecovery: ${c.recovery}`);
  console.log();
  for (const [k, a] of Object.entries(result.approvals)) console.log(`${k}\n   согласие ${a.asked}, сейчас ${a.now_offered.join() || '-'}, на бирже ${a.exchange_position} | gate: ${a.gate} | по номеру: ${JSON.stringify(a.by_id_only)}`);
  console.log('\n' + JSON.stringify(result.summary));
  console.log(`нарушений стенда ${result.broken.length}`); result.broken.forEach(b => console.log('  ' + b));
}
if (process.argv.includes('--check') && result.broken.length) process.exitCode = 1;
