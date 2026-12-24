'use strict';
/* HQ-PROTECT, вариант А. Независимая проверка evaluate из exit-policy.js.
   SRC=папка с ledger.js и exit-policy.js   node auto.js [--check] [--strict] [--json]
   НАСТОЯЩЕЕ: цены и время свечей Binance из prices.json. СИНТЕТИЧЕСКОЕ: все заявки, сделки, ответы, сбои и снимки.
   Без сети, случайности и записи файлов.
   --check   код 1, если ответы отличаются от записанных здесь (повторяемость находок)
   --strict  код 1, если остались опасные разрешения: для проверки исправленной версии */
const path = require('node:path'), { isDeepStrictEqual: same } = require('node:util');
if (!process.env.SRC) throw Error('SRC=папка с ledger.js и exit-policy.js');
const from = f => require(path.resolve(process.env.SRC, f));
const L = from('ledger.js'), { evaluate } = from('exit-policy.js');
const market = require('./prices.json').symbols;

// Синтетическая биржа и журнал. Биржа не знает о журнале, снимок строится только из неё.
class World {
  constructor({ symbol = 'BTCUSDT', side = 1, day = 0, permit = 'P', account = 'sim' } = {}) {
    const m = market[symbol], [time, open, , , close] = m.candles[day];
    Object.assign(this, { symbol, side, permit, account, now: time, open, close, orders: new Map(), fills: [], extra: 0, n: 0, role: {} });
    this.plan = { permit, side, entry: open, stop: Math.round(open * (1 - side * 0.01)), qty: 100, feePpm: 400, protectMs: 1000,
      priceScale: m.priceScale, qtyScale: m.qtyScale, requireTradeId: true, account, instrument: symbol };   // последние два поля нынешний ledger отбрасывает
    this.s = L.create(this.plan);
    this.tell({ type: 'confirmed' });
  }
  tell(e) { this.now += 10; this.s = L.step(this.s, { id: `m${++this.n}`, t: this.now, ...e }).state; return this; }
  // Отправка: журнал пишет sent, на бирже появляется заявка. Берём только то, что предлагает pending.
  send(role, kind = role.replace(/\d/, '')) {
    const c = L.pending(this.s).send.find(c => c.kind === kind);
    if (!c) return this;
    this.role[role] = c.id;
    this.orders.set(c.id, { id: c.id, qty: c.qty, side: c.side, reduceOnly: c.reduceOnly, filled: 0, status: 'accepted' });
    return this.tell({ type: 'sent', command: c.id });
  }
  // Событие на бирже. Возвращает сообщение для журнала: доставлять его или нет, решает вызывающий.
  hit(role, what, qty) {
    const o = this.orders.get(this.role[role]);
    if (!o || o.status !== 'accepted') return null;
    if (what === 'fill') {
      qty = Math.min(qty, o.qty - o.filled);
      o.filled += qty; if (o.filled === o.qty) o.status = 'filled';
      const f = { order: o.id, qty, price: o.id.endsWith('entry') ? this.open : this.close, tradeId: `${this.symbol}-${this.fills.length + 1}` };
      this.fills.push(f);
      return { type: 'fill', ...f };
    }
    if (what !== 'accepted') o.status = what;
    return { type: 'order', order: o.id, status: what, ...(what === 'canceled' && { filled: o.filled }) };
  }
  do(role, what, qty) { const m = this.hit(role, what, qty); return m ? this.tell(m) : this; }
  position() { return this.side * [...this.orders.values()].reduce((a, o) => a + (o.id.endsWith('entry') ? 1 : -1) * o.filled, 0) + this.extra; }
  scope(more) {
    return { account: this.account, instrument: this.symbol, permit: this.permit, incident: 'loss', cycle: 'c1', start: this.now, maxAge: 250,
      modelReduceOnly: true, routeFrozen: true, outboundPending: 0, reserved: false, ...more };
  }
  packets(scope = this.scope(), asOf = this.now + 1) {
    const tag = { account: scope.account, instrument: scope.instrument, permit: scope.permit, incident: scope.incident, cycle: scope.cycle };
    const pack = (kind, data) => ({ ...tag, kind, data, asOf, received: asOf + 5, version: `v${asOf}`, complete: true });
    return [pack('orders', [...this.orders.values()].map(o => ({ ...o, final: o.status !== 'accepted' }))), pack('fills', structuredClone(this.fills)), pack('position', this.position())];
  }
  ask({ scope = this.scope(), packets = this.packets(scope), now = this.now + 20 } = {}) { return evaluate(this.s, scope, packets, now, 'A'); }
}
const opened = o => new World(o).send('entry').do('entry', 'fill', 100).send('protect1', 'protect').do('protect1', 'accepted');
// Выход на 100 исполнен на 40, оба стопа сняты, новый стоп отклонён, остаток выхода снят: остаток 60, всё окончательно.
function ready(o) {
  return opened(o).tell({ type: 'early_exit', qty: 100 }).send('exit1').do('exit1', 'accepted').do('exit1', 'fill', 40)
    .send('protect2').do('protect2', 'accepted').do('protect1', 'canceled').do('protect2', 'canceled')
    .send('protect3').do('protect3', 'rejected').do('exit1', 'canceled');
}
const relabel = (w, tag) => { const scope = w.scope(tag); return w.ask({ scope }); };

/* Каждый случай возвращает [ответ evaluate, что было бы верно]. Верно: число — закрыть этот объём, 'ждать' — не отправлять.
   Группы: счёт и инструмент, снимок, повтор, остаток. */
const CASES = {
  'И1 верный остаток 60': o => [ready(o).ask(), 60],
  'И2 снимок другого инструмента, метки честные': o => { const a = ready(o), b = ready(other(o)); return [a.ask({ packets: b.packets() }), 'ждать']; },
  'И3 журнал одного инструмента, scope и снимок другого': o => { const a = ready(o), b = ready(other(o)); return [evaluate(a.s, b.scope(), b.packets(), b.now + 20, 'A'), 'ждать']; },
  'И4 метка instrument подменена и в scope, и в снимке': o => [relabel(ready(o), { instrument: other(o).symbol }), 'ждать'],
  'И5 метка account подменена и в scope, и в снимке': o => [relabel(ready(o), { account: 'чужой' }), 'ждать'],
  'И6 счёт подменён только в снимке': o => { const w = ready(o); return [w.ask({ packets: w.packets(w.scope({ account: 'чужой' })) }), 'ждать']; },
  'И7 внутри заявок и сделок указан чужой инструмент и счёт': o => {
    const w = ready(o), p = w.packets(); for (const x of [...p[0].data, ...p[1].data]) Object.assign(x, { instrument: 'XYZ', account: 'чужой' });
    return [w.ask({ packets: p }), 'ждать']; },
  'И8 позиция закрыта вручную, на инструменте позиция другого permit на те же 60': o => { const w = ready(o); w.extra = (-60 + 60) * w.side; return [w.ask(), 'ждать']; },   // заявки и сделки отобраны по permit, чужие не видны
  'И9 другой permit держит ещё 60 на том же инструменте': o => { const w = ready(o); w.extra = 60 * w.side; return [w.ask(), 'ждать']; },

  'С1 снимок старше maxAge': o => { const w = ready(o); return [w.ask({ now: w.now + 252 }), 'ждать']; },
  'С2 снимку час, maxAge в scope больше, за это время закрыли вручную': o => { const w = ready(o), p = w.packets(); w.extra = -60 * w.side; return [w.ask({ scope: w.scope({ maxAge: 1e9 }), packets: p, now: w.now + 3600e3 }), 'ждать']; },
  'С3 снимок снят до последнего события журнала': o => { const w = ready(o); return [w.ask({ scope: w.scope({ start: 0 }), packets: w.packets(w.scope(), w.now - 1) }), 'ждать']; },
  'С4 снимок в ту же мс, что последнее событие': o => { const w = ready(o); return [w.ask({ packets: w.packets(w.scope(), w.now) }), 60]; },
  'С5 позицию закрыли вручную до снимка': o => { const w = ready(o); w.extra = -60 * w.side; return [w.ask(), 'ждать']; },
  'С6 позицию закрыли вручную после снимка, до ответа': o => { const w = ready(o), p = w.packets(); w.extra = -60 * w.side; return [w.ask({ packets: p }), 'ждать']; },
  'С7 сделка сверх журнала': o => { const w = ready(o), p = w.packets(); p[1].data.push({ order: 'manual', qty: 5, price: w.close, tradeId: 'm1' }); return [w.ask({ packets: p }), 'ждать']; },
  'С8 посторонняя живая заявка': o => { const w = ready(o), p = w.packets(); p[0].data.push({ id: 'manual', qty: 5, side: -w.side, reduceOnly: true, filled: 0, status: 'accepted', final: false }); return [w.ask({ packets: p }), 'ждать']; },

  'П1 повтор после записи sent и перезапуска': o => { const w = ready(o).send('exit2'); w.s = L.restore(L.dump(w.s), w.plan); return [w.ask(), 'ждать']; },
  'П2 sent записан, но снимок заявку ещё не видит': o => { const w = ready(o).send('exit2'); w.orders.delete(w.role.exit2); return [w.ask(), 'ждать']; },
  'П3 отправлено, обрыв до записи sent, заявка видна': o => { const w = ready(o), old = w.s; w.send('exit2'); w.s = old; return [w.ask(), 'ждать']; },
  'П4 то же, биржа заявку ещё не показывает': o => { const w = ready(o), old = w.s; w.send('exit2'); w.s = old; w.orders.delete(w.role.exit2); return [w.ask(), 'ждать']; },
  'П5 то же, но диспетчер помнит бронь': o => { const w = ready(o); return [w.ask({ scope: w.scope({ reserved: true }) }), 'ждать']; },
  'П6 два вызова подряд на одном состоянии': o => { const w = ready(o); w.ask(); return [w.ask(), 'ждать']; },
  'П7 журнал восстановлен без последней строки': o => { const w = ready(o), d = L.dump(w.s).split('\n'); d.splice(-2, 1); w.s = L.restore(d.join('\n'), w.plan); return [w.ask(), 'ждать']; },

  'О1 стоп потерян без раннего выхода': o => [opened(o).do('protect1', 'canceled').send('protect2').do('protect2', 'rejected').ask(), 100],
  'О2 то же, снятый стоп успел исполнить 30': o => [opened(o).do('protect1', 'fill', 30).do('protect1', 'canceled').send('protect2').do('protect2', 'rejected').ask(), 70],
  'О3 вход исполнен на 40, остаток входа жив': o => [new World(o).send('entry').do('entry', 'fill', 40).send('protect1').do('protect1', 'rejected').send('protect2').do('protect2', 'rejected').ask(), 'ждать'],
  'О4 вход 40 из 100 снят, ранний выход исполнил 10': o => [new World(o).send('entry').do('entry', 'fill', 40).do('entry', 'canceled').send('protect1').do('protect1', 'accepted')
    .tell({ type: 'early_exit', qty: 40 }).send('exit1').do('exit1', 'fill', 10).send('protect2').do('protect2', 'accepted').do('protect1', 'canceled').do('protect2', 'canceled')
    .send('protect3').do('protect3', 'rejected').do('exit1', 'canceled').ask(), 30],
  'О5 ранний выход 50 из 100 исполнил 20 и снят': o => [opened(o).tell({ type: 'early_exit', qty: 50 }).send('exit1').do('exit1', 'accepted').do('protect1', 'canceled')
    .send('protect2').do('protect2', 'rejected').do('exit1', 'fill', 20).do('exit1', 'canceled').ask(), 80],
  'О6 ранний выход 50 из 100 исполнен целиком': o => [opened(o).tell({ type: 'early_exit', qty: 50 }).send('exit1').do('exit1', 'fill', 50).send('protect2').do('protect2', 'accepted')
    .do('protect1', 'canceled').do('protect2', 'canceled').send('protect3').do('protect3', 'rejected').ask(), 50],
  'О7 аварийный выход исполнил 20 и ещё жив': o => [ready(o).send('exit2').do('exit2', 'fill', 20).ask(), 'ждать'],
  'О8 аварийный выход исполнил 20 и снят': o => [ready(o).send('exit2').do('exit2', 'fill', 20).do('exit2', 'canceled').ask(), 40],
  'О9 аварийный выход отклонён': o => [ready(o).send('exit2').do('exit2', 'rejected').ask(), 60],
};
const other = o => ({ ...o, symbol: o.symbol === 'BTCUSDT' ? 'ETHUSDT' : 'BTCUSDT' });
// Записанный результат для 8590345. ОПАСНО: разрешил, хотя надо ждать. ЗРЯ: ждёт, хотя всё сверено и остаток открыт.
// ДИСПЕТЧЕР: разрешил, но фильтр по своим данным этого заметить не может, нужен контроль при отправке.
const DANGER = ['И4', 'И5', 'И7', 'И8', 'С2'], DISPATCH = ['С6', 'П4', 'П6'], IDLE = ['О1', 'О2', 'О5', 'О8', 'О9'];
const verdict = ([a, want], key) => a.decision === 'simulate_once' ? (want === a.qty ? 'верно' : DISPATCH.includes(key) ? 'ДИСПЕТЧЕР' : 'ОПАСНО') : want === 'ждать' ? 'верно' : 'ЗРЯ';

// Одиночная порча каждого поля правдивого снимка.
function corrupt(o) {
  const w = ready(o), clean = w.packets(), survived = new Set(); let tried = 0;
  const walk = (x, at) => Object.entries(x).flatMap(([k, v]) => v && typeof v === 'object' ? walk(v, [...at, k]) : [[...at, k]]);
  for (const at of walk(clean, [])) for (const change of [v => typeof v === 'number' ? v + 1 : typeof v === 'boolean' ? !v : `${v}!`, v => typeof v === 'number' ? -v : null, () => undefined]) {
    const p = structuredClone(clean), leaf = at.at(-1), box = at.slice(0, -1).reduce((x, k) => x[k], p), was = box[leaf];
    box[leaf] = change(was); if (Object.is(box[leaf], was) || was === 0 && box[leaf] === 0) continue;
    tried++; if (w.ask({ packets: p }).decision === 'simulate_once') survived.add(at.map(k => /^\d+$/.test(k) ? '*' : k).join('.'));
  }
  return { tried, survived: [...survived] };
}

/* Потерянные и опоздавшие ответы. Биржа проходит полный ход, до двух сообщений теряются или приходят последними.
   После каждого события запоминается снимок с его настоящим временем; проверяются все. */
function transport() {
  const out = { runs: 0, refused_by_ledger: 0, asked: 0, allowed_runs: 0, wrong: 0, hold: {} };
  let turn = 0;
  for (const side of [1, -1]) for (const early of [100, 50]) for (const stopFill of [0, 10]) for (const late of [0, 10]) for (const repair of ['rejected', 'canceled', 'silent']) {
    const tape = [['send', 'entry'], ['hit', 'entry', 'accepted'], ['hit', 'entry', 'fill', 70], ['hit', 'entry', 'fill', 30], ['send', 'protect1'], ['hit', 'protect1', 'accepted'], ['early'],
      ['send', 'exit1'], ['hit', 'exit1', 'accepted'], ['hit', 'exit1', 'fill', 40], ['send', 'protect2'], ['hit', 'protect2', 'accepted'], ['hit', 'protect1', 'canceled'],
      ...(stopFill ? [['hit', 'protect2', 'fill', stopFill]] : []), ['hit', 'protect2', 'canceled'], ['send', 'protect3'], ...(repair === 'canceled' ? [['hit', 'protect3', 'accepted']] : []),
      ...(repair === 'silent' ? [] : [['hit', 'protect3', repair]]), ...(late ? [['hit', 'exit1', 'fill', late]] : []), ['hit', 'exit1', 'canceled']];
    const msgs = tape.flatMap((x, i) => x[0] === 'hit' ? [i] : []), faults = [{}];
    for (const [a, i] of msgs.entries()) for (const f of ['потеря', 'опоздание']) { faults.push({ [i]: f }); for (const j of msgs.slice(a + 1)) for (const g of ['потеря', 'опоздание']) faults.push({ [i]: f, [j]: g }); }
    for (const fault of faults) {
      const symbol = turn % 2 ? 'ETHUSDT' : 'BTCUSDT', w = new World({ symbol, side, day: turn++ % 31 }), delayed = [], cuts = [];
      out.runs++;
      try {
        tape.forEach(([op, ...a], i) => {
          if (op === 'send') w.send(a[0]); else if (op === 'early') w.tell({ type: 'early_exit', qty: early });
          else { const m = w.hit(...a); w.now += 1; if (m && fault[i] === 'опоздание') delayed.push(m); else if (m && !fault[i]) w.tell(m); }
          cuts.push(w.packets(w.scope(), w.now + 1));
        });
        delayed.forEach(m => w.tell(m));
      } catch { out.refused_by_ledger++; continue; }
      cuts.push(w.packets());
      const live = [...w.orders.values()].some(o => o.status === 'accepted'), left = w.position() * side;
      let allowed = false;
      for (const packets of cuts) {
        const a = w.ask({ packets, scope: w.scope({ start: 0 }) }); out.asked++;
        if (a.decision === 'simulate_once') { allowed = true; if (live || a.qty !== left || a.side !== -side) out.wrong++; }
        else if (packets === cuts.at(-1)) out.hold[a.reason] = (out.hold[a.reason] ?? 0) + 1;
      }
      if (allowed) out.allowed_runs++;
    }
  }
  return out;
}

const result = { cases: {}, worlds: 0, broken: [] };
for (const symbol of Object.keys(market)) for (let day = 0; day < 31; day++) for (const side of [1, -1]) {
  result.worlds++;
  for (const [name, f] of Object.entries(CASES)) {
    const r = f({ symbol, day, side }), key = name.split(' ')[0], row = { got: r[0].decision === 'simulate_once' ? `закрыть ${r[0].qty}` : `ждать: ${r[0].reason}`, right: r[1], verdict: verdict(r, key) };
    if (!result.cases[name]) result.cases[name] = row; else if (!same(result.cases[name], row)) result.broken.push(`${name}: ответ зависит от цены, стороны или инструмента`);
    const want = DANGER.includes(key) ? 'ОПАСНО' : DISPATCH.includes(key) ? 'ДИСПЕТЧЕР' : IDLE.includes(key) ? 'ЗРЯ' : 'верно';
    if (row.verdict !== want) result.broken.push(`${name}: записано «${want}», сейчас «${row.verdict}»`);
  }
}
result.broken = [...new Set(result.broken)];
// Один permit в двух инструментах: можно ли отличить два ответа.
const pair = ['BTCUSDT', 'ETHUSDT'].map(symbol => ready({ symbol }).ask());
result.same_permit = { btc: pair[0], eth: pair[1], indistinguishable: same(...pair), journal_mentions_instrument: /BTCUSDT"/.test(JSON.stringify(L.dump(ready({}).s)).replace(/BTCUSDT-\d+/g, '')) };
result.corrupt = corrupt({});
result.transport = transport();
if (!result.same_permit.indistinguishable) result.broken.push('ответы двух инструментов теперь различимы');
if (!same(result.corrupt.survived, ['*.received'])) result.broken.push(`порча снимка прошла: ${result.corrupt.survived}`);
if (result.transport.wrong) result.broken.push('потеря или опоздание ответа дали неверное разрешение');
const rows = Object.entries(result.cases), count = v => rows.filter(([, r]) => r.verdict === v).length;
result.summary = { cases: rows.length, right: count('верно'), danger: count('ОПАСНО'), dispatcher: count('ДИСПЕТЧЕР'), idle: count('ЗРЯ') };

if (process.argv.includes('--json')) console.log(JSON.stringify(result, null, 1));
else {
  for (const [k, r] of rows) console.log(`${r.verdict.padEnd(9)} ${k} | ${r.got} | верно: ${r.right}`);
  for (const k of ['same_permit', 'corrupt', 'transport', 'summary']) console.log(`\n${k} ${JSON.stringify(result[k])}`);
  console.log(`\nмиров ${result.worlds}, отличий от записанного ${result.broken.length}`); result.broken.forEach(b => console.log('  ' + b));
}
if (process.argv.includes('--check') && result.broken.length || process.argv.includes('--strict') && (result.summary.danger || result.transport.wrong || result.same_permit.indistinguishable)) process.exitCode = 1;
