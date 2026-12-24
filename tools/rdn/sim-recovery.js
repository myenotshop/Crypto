'use strict';
/* HQ-PROTECT. Случайные прогоны ledger.js против условной биржи, у которой своя правда.
   node tools/rdn/sim-recovery.js РЕЖИМ(0..6) ЧИСЛО_ПРОГОНОВ     печатает JSON. Без сети и записи файлов.
   На основе стенда Светочки 41104f1, дополнен проверкой только в конце потока.
   Seed прогона i = i*7919 + РЕЖИМ, результат полностью повторяем. */
const L = require('./ledger');
const { inspectRecovery } = require('./recovery');
// Доли: loss сообщение биржи потеряно; lostReq запрос не дошёл; crash перезапуск около отправки;
// reject отказ стопа или выхода; kill биржа сама сняла стоп (за мс); stopHit исполнение стопа (за мс).
// delay: задержка сообщения 1..delay мс. recon: раз в 25 мс полная сверка всех сделок и заявок.
const base = { loss: 0, delay: 12, reject: 0, crash: 0, lostReq: 0, stopHit: 0.02, kill: 0 };
const MODES = [
  ['перестановки и повторы', base],
  ['+ перезапуски', { ...base, crash: 0.1 }],
  ['+ потеря запросов', { ...base, crash: 0.1, lostReq: 0.15 }],
  ['+ отказ и снятие стопа', { ...base, crash: 0.1, lostReq: 0.15, reject: 0.1, kill: 0.002 }],
  ['потеря 10% сообщений, перезапуски', { ...base, crash: 0.1, loss: 0.1 }],
  ['потеря 10%, перезапуски, снятие стопа', { ...base, crash: 0.1, loss: 0.1, kill: 0.002 }],
  ['режим 5 + потеря запросов + полная сверка', { ...base, crash: 0.1, loss: 0.1, kill: 0.002, lostReq: 0.15, recon: true }],
];

function rng(a) {                                        // mulberry32
  return () => {
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

function one(seed, m) {
  const R = rng(seed), I = (a, b) => a + Math.floor(R() * (b - a + 1));
  const side = R() < 0.5 ? 1 : -1;
  const plan = { permit: 'X', side, entry: 100, stop: 100 - 10 * side, qty: I(1, 9) * 10, feePpm: 0, protectMs: 50, priceScale: 1, qtyScale: 1 };
  const ex = {}, queue = [], fills = [];                 // ex: заявки, какими их видит биржа
  let s = L.create(plan), pos = 0, t = 1, trade = 0, note = 0, duplicates = 0, restarts = 0;

  const later = x => queue.push({ at: t + I(1, m.delay), ...x });
  const publish = e => { if (R() < m.loss) return; later({ e }); if (R() < 0.2) later({ e }); };
  const order = (id, status, more) => ({ type: 'order', id: `o${++note}`, order: id, status, ...more });
  const kill = o => { if (o.live) { o.live = false; publish(order(o.id, 'canceled', { filled: o.done })); } };
  const orders = kind => Object.values(ex).filter(o => o.kind === kind);

  function reach(c) {                                    // запрос дошёл до биржи
    if (c.kind === 'cancel') { if (ex[c.order]) kill(ex[c.order]); return; }
    if (ex[c.id]) { duplicates++; return; }              // биржа помнит номер заявки
    const o = ex[c.id] = { id: c.id, kind: c.kind, qty: c.qty, price:c.price, side:c.side, reduceOnly:c.reduceOnly, done: 0, live: true };
    if (c.kind !== 'entry' && R() < m.reject) { o.live = false; publish(order(o.id, 'rejected')); return; }
    if (c.kind === 'protect') for (const p of orders('protect')) if (p !== o) kill(p);   // замена без разрыва
    publish(order(o.id, 'accepted'));
  }
  function hit(o, n) {
    n = Math.min(n, o.qty - o.done, o.kind === 'entry' ? Infinity : pos);
    if (!o.live || n <= 0) return;
    o.done += n;
    pos += o.kind === 'entry' ? n : -n;
    if (o.done === o.qty) o.live = false;
    const e = { type: 'fill', id: `f${++trade}`, order: o.id, qty: n, price: o.kind === 'entry' ? 100 : plan.stop };
    fills.push(e);
    publish(e);
  }
  const restart = () => { restarts++; s = L.restore(L.dump(s), plan); };
  function pump() {                                      // записать sent, потом отправить
    for (let guard = 0; guard < 20; guard++) {
      const c = L.pending(s).send[0];
      if (!c) return;
      if (R() < m.crash) { restart(); continue; }
      s = L.step(s, { type: 'sent', id: `s${++note}`, t, command: c.id }).state;
      if (R() < m.crash) { restart(); if (R() < 0.5) continue; }       // упали до или после отправки
      if (R() >= m.lostReq) later({ req: c });
    }
  }
  const feed = e => { s = L.step(s, { ...e, t }).state; pump(); };
  const truth = o => order(o.id, o.live ? 'accepted' : 'canceled', o.live ? {} : { filled: o.done });
  function ask() {                                       // достоверный ответ на pending.query
    for (const id of L.pending(s).query) {
      if (ex[id]) queue.push({ at: t + 1, e: truth(ex[id]) });
      else if (!queue.some(x => x.req?.id === id)) queue.push({ at: t + 1, e: order(id, 'rejected') });
    }
  }
  function compare() {
    const live = Math.min(pos, orders('protect').filter(o => o.live).reduce((a, o) => a + o.qty - o.done, 0));
    return { r: L.report(s), live, asked: s.orders.some(o => o.kind === 'protect') };
  }

  let wrongByModule = 0, wrongByCommand = 0, steps = 0;
  feed({ type: 'confirmed', id: 'c' });
  for (t = 1; t < 400; t++) {                            // 0..199 торговля, дальше тишина и доставка
    if (t < 200) {
      for (const o of Object.values(ex)) {
        if (o.kind === 'entry' && R() < 0.05) hit(o, I(1, 9) * 5);
        if (o.kind === 'protect' && t > 120 && R() < m.stopHit) hit(o, I(1, 9) * 5);
        if (o.kind === 'protect' && R() < m.kill) kill(o);
        if (o.kind === 'exit' && R() < 0.2) hit(o, Infinity);
      }
      if (t === 90) feed({ type: 'expire', id: 'x' });
      if (R() < m.crash / 3) restart();
    }
    if (t % 25 === 0 || t >= 200 && t % 5 === 0) ask();
    if (m.recon && t % 25 === 0) {
      for (const e of fills) queue.push({ at: t + 1, e });
      for (const o of Object.values(ex)) queue.push({ at: t + 2, e: truth(o) });
    }
    queue.sort((a, b) => a.at - b.at);
    while (queue.length && queue[0].at <= t) { const x = queue.shift(); if (x.req) reach(x.req); else feed(x.e); }
    if (t % 10 === 0) feed({ type: 'time', id: `t${t}` });
    const { r, live, asked } = compare();
    steps++;
    if (r.protected > live) wrongByModule++;
    if (asked && Math.abs(r.position) > live) wrongByCommand++;
  }
  const { r, live } = compare(), known = Math.abs(r.position);
  const quiet = !r.alarms.length && r.status !== 'unreconciled';
  const falseProtected = r.protected > live, wrongPosition = known !== pos;
  const bare = pos > live && known <= r.protected;       // настоящий остаток открыт, а модуль считает всё закрытым стопом
  // Exact end snapshot from the simulator. Never infer it from the local ledger.
  const scope={cut:'end-'+seed,account:'sim',symbol:'ABC',host:'exchange',trigger:'last'};
  const openOrders=Object.values(ex).filter(o=>o.live).map(o=>({
    ...o, remaining:o.qty-o.done, status:'active'
  }));
  const snapshot={...scope,permit:plan.permit,complete:queue.length===0,
    position:pos*side,fills,openOrders};
  const check=inspectRecovery(L.dump(s),plan,scope,snapshot);
  const held=check.status==='unverified';
  const wrongAfterCheck=check.protected>live ||
    (!held && (check.position!==side*pos || check.protected!==pos));
  if(check.send.length || wrongAfterCheck) throw Error('bad recovery seed '+seed);
  return { held,verified:check.status==='verified_at_cut', flat:check.status==='flat',
    caught:falseProtected && held,wrongAfterCheck, steps, wrongByModule, wrongByCommand, falseProtected, falseProtectedQuiet: falseProtected && quiet,
    wrongPosition, wrongPositionQuiet: wrongPosition && quiet, bare, bareQuiet: bare && quiet,
    duplicates, flip: pos < 0, conflict: s.conflict, restarts, undelivered: queue.length };
}

function batch(mode, n) {
  const [name, m] = MODES[mode], sum = {}, first = {};
  for (let i = 1; i <= n; i++) {
    const seed = i * 7919 + mode, x = one(seed, m);
    for (const k in x) { sum[k] = (sum[k] ?? 0) + Number(x[k]); if (x[k] === true) first[k] ??= seed; }
  }
  return { mode, name, runs: n, ...sum, first_seed: first };
}

module.exports = { MODES, one, batch };
if (require.main === module) {
  const [mode, n] = process.argv.slice(2).map(Number);
  if (!MODES[mode] || !Number.isSafeInteger(n) || n < 1) throw Error('node tools/rdn/sim-recovery.js РЕЖИМ(0..6) ЧИСЛО_ПРОГОНОВ');
  console.log(JSON.stringify(batch(mode, n)));
}
