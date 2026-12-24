'use strict';
// Adapted from SCR-005, 4e8d5bba57614e3afcb84f3caa9acd0e9f313c80 tools/rdn/qa-journal/auto-a/auto.js.
// Differences: bound records, explicit lack of instrument-wide history for И8,
// persisted reservation before sent and a second simulated poll at +10ms.
// О8/О9 remain under manual review per the single-attempt rule. И3 directly tests evaluate.
const L=require('./ledger'),{evaluate}=require('./exit-policy'),{open}=require('./auto-a');
const assert=require('node:assert/strict'),market=require('./prices-a.json').symbols;
const active=[];
class World {
  constructor({ symbol = 'BTCUSDT', side = 1, day = 0, permit = 'P', account = 'sim' } = {}) {
    const m = market[symbol], [time, open, , , close] = m.candles[day];
    Object.assign(this, { symbol, side, permit, account, now: time, open, close, orders: new Map(), fills: [], extra: 0, n: 0, role: {} });
    this.plan = { permit, side, entry: open, stop: Math.round(open * (1 - side * 0.01)), qty: 100, feePpm: 400, protectMs: 1000,
      priceScale: m.priceScale, qtyScale: m.qtyScale, requireTradeId: true, account, instrument: symbol };
    this.s = L.create(this.plan);
    this.binding={account,instrument:symbol,permit,incident:'loss'};
    this.claimed=false;
    this.tell({ type: 'confirmed' });
  }
  tell(e) { this.now += 10; this.s = L.step(this.s, { id: `m${++this.n}`, t: this.now, ...e }).state; return this; }
  // Отправка: журнал пишет sent, на бирже появляется заявка. Берём только то, что предлагает pending.
  send(role, kind = role.replace(/\d/, '')) {
    const c = L.pending(this.s).send.find(c => c.kind === kind);
    if (!c) return this;
    if(kind==='exit' && !this.s.orders.find(r=>r.id===c.id).early){
      // crash between the local commit and recording sent: persist the reservation first.
      this.ask();
    }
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
    const pack = (kind, data) => ({ ...tag, kind, data, asOf, received: asOf + 5, version: `v${asOf}`, complete: true, instrumentWide:!this.filtered,exclusive:!this.filtered,foreignActivity:false });
    return [pack('orders', [...this.orders.values()].map(o => ({ ...this.binding,...o,kind:o.id.split(':')[1],price:o.id.endsWith('entry')?this.open:o.id.includes(':protect:')?this.plan.stop:null,final: o.status !== 'accepted' }))), pack('fills', this.fills.map(f=>({...this.binding,...f}))), pack('position', this.position())];
  }
  ask({ scope = this.scope(), packets = this.packets(scope), now = this.now + 20 } = {}) { if(!this.db){
      this.db=open(':memory:'); active.push(this.db); this.db.enroll(this.binding,this.plan);
      this.db.observe(this.permit,0,L.dump(this.s),scope,packets);
    }
    return this.db.claim({...this.binding,generation:1,version:packets[0].version,cycle:scope.cycle,now,
      recheck:this.packets(scope,this.now+10)}); }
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
  'И8 позиция закрыта вручную, на инструменте позиция другого permit на те же 60': o => { const w = ready(o); w.filtered=true; w.extra = (-60 + 60) * w.side; return [w.ask(), 'ждать']; },   // заявки и сделки отобраны по permit, чужие не видны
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
if(require.main!==module)module.exports={World};
else {
const report={source:'4e8d5bba57614e3afcb84f3caa9acd0e9f313c80',real:'Binance USD-M BTC ETH M5 first bar per UTC day 2025-01',simulated:'all order events, instrument coverage, clocks and status responses',worlds:0,checks:0,mismatches:0,cases:{}};
for(const symbol of Object.keys(market))for(let day=0;day<31;day++)for(const side of [1,-1]){
  report.worlds++;
  for(const [name,f] of Object.entries(CASES)){
    const [a,wanted]=f({symbol,day,side}),key=name.split(' ')[0];
    const expected=['О8','О9'].includes(key)?'ждать':wanted;
    const actual=a.decision==='simulate_once'?a.qty:'ждать';
    const ok=actual===expected&&(actual==='ждать'||(a.side===-side&&a.instrument===symbol&&a.reduceOnly===true));
    const row=report.cases[name]??={expected,actual,checks:0,failed:0,reasons:{}};
    assert.equal(actual,row.actual);
    row.checks++;report.checks++;
    const reason=a.reason||'simulate_once';
    row.reasons[reason]=(row.reasons[reason]||0)+1;
    if(!ok){report.mismatches++;row.failed++;}
    while(active.length)active.pop().close();
  }
}
console.log(JSON.stringify(report,null,1));
assert.equal(report.checks,4092);assert.equal(report.mismatches,0);
}
