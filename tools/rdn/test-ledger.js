'use strict';
// node --test tools/rdn/test-ledger.js   Только искусственные события.
const test = require('node:test'), assert = require('node:assert/strict');
const L = require('./ledger');

const plan = { permit: 'P1', side: 1, entry: 100, stop: 98, qty: 100, feePpm: 1000, protectMs: 1000, priceScale: 1, qtyScale: 1 };
const E = 'P1:entry', S1 = 'P1:protect:1', S2 = 'P1:protect:2', X1 = 'P1:exit:1';
const ev = (type, id, rest = {}) => ({ type, id, ...rest });
const order = (id, o, status, filled) => ev('order', id, { order: o, status, ...(filled === undefined ? {} : { filled }) });
const fill = (id, o, qty, price) => ev('fill', id, { order: o, qty, price });
const confirmed = ev('confirmed', 'c1');

// Пример: 40, отмена остатка, поздние 10, стоп на 50.
const story = [
  confirmed, ev('sent', 's1', { command: E }), order('a1', E, 'accepted'), fill('f1', E, 40, 100),
  ev('sent', 's2', { command: S1 }), order('a2', S1, 'accepted'), ev('expire', 'x1'), ev('sent', 's3', { command: 'P1:cancel' }),
  order('a3', E, 'canceled', 50), fill('f2', E, 10, 100),
  ev('sent', 's4', { command: S2 }), order('a4', S2, 'accepted'), fill('f3', S2, 50, 98),
];

// Проверяет запреты после каждого события, а не только в конце.
function feed(state, events, gap = 10) {
  const log = [];
  for (const e of events) {
    const old = JSON.stringify(state);
    const r = L.step(state, { t: state.t + gap, ...e });
    assert.equal(JSON.stringify(state), old, 'прежнее состояние изменилось');
    state = r.state; log.push(...r.commands);
    const rep = L.report(state), size = Math.abs(rep.position);
    assert(rep.position * state.plan.side >= 0, 'переворот');
    assert(rep.entries <= 1, 'второй вход');
    assert(rep.net === null || (rep.status === 'closed' && size === 0), 'итог без закрытия');
    for (const c of r.commands) if (['protect', 'exit'].includes(c.kind)) {
      assert.equal(c.reduceOnly, true); assert.equal(c.side, -state.plan.side);
      assert(c.qty * 1 <= size * state.plan.qtyScale, 'выход больше остатка');
    }
  }
  return { state, log, rep: L.report(state) };
}
const run = (events, p = plan, gap) => feed(L.create(p), events, gap);
const brief = log => log.map(c => [c.id, c.qty]);
const codes = rep => rep.alarms.map(a => a.code);

test('контрольный пример: 40 + 10, итог −109.90', () => {
  const { log, rep } = run(story);
  assert.deepEqual(brief(log), [[E, 100], [S1, 40], ['P1:cancel', undefined], [S2, 50]]);
  assert.deepEqual(rep, { status: 'closed', position: 0, protected: 0, entered: 50, exited: 50, fees: 9.9, gross: -100, net: -109.9, entries: 1, alarms: [] });
});

test('шорт и масштабы цены и объёма', () => {
  const p = { ...plan, side: -1, entry: 10000, stop: 10200, qty: 1000, priceScale: 100, qtyScale: 10 };
  const { rep } = run(story.map(e => e.type === 'fill' ? { ...e, qty: e.qty * 10, price: e.price === 100 ? 10000 : 10200 } :
    e.filled ? { ...e, filled: 500 } : e), p);
  assert.equal(rep.net, -110.1);                       // −100 − 5 − 5.1
  assert.equal(rep.exited, 50);
});

test('без подтверждения и после срока входа нет, второе подтверждение не даёт второго входа', () => {
  assert.equal(run([ev('time', '1')]).log.length, 0);
  assert.deepEqual([run([ev('expire', 'x'), confirmed]).log.length, run([ev('expire', 'x'), confirmed]).rep.status], [0, 'no_entry']);
  assert.equal(run([confirmed, ev('confirmed', 'c2')]).log.length, 1);
  assert.equal(run([...story, ev('confirmed', 'c2')]).log.filter(c => c.kind === 'entry').length, 1);
});

test('каждое событие дважды и весь поток повторно: итог и команды те же', () => {
  const base = run(story);
  const twice = run(story.flatMap(e => [e, e]));
  assert.deepEqual([twice.log, twice.rep], [base.log, base.rep]);
  const again = feed(base.state, story);
  assert.equal(again.log.length, 0);
  assert.equal(L.dump(again.state), L.dump(base.state));
});

test('отмена и позднее исполнение в любом порядке, защита от фактического остатка', () => {
  const swap = story.slice(); [swap[8], swap[9]] = [swap[9], swap[8]];
  const a = run(story), b = run(swap);
  assert.deepEqual([b.rep, brief(b.log)], [a.rep, brief(a.log)]);
  // Биржа назвала итог 50, сделки ещё нет: защита уже на 50, но результат не доказан.
  const early = run(story.slice(0, 9));
  assert.deepEqual([early.rep.status, early.rep.position, brief(early.log).at(-1)], ['unreconciled', 50, [S2, 50]]);
  // Поздняя сделка дошла только после стопа.
  const late = story.slice(); late.push(...late.splice(9, 1));
  assert.equal(run(late.slice(0, -1)).rep.net, null);
  assert.equal(run(late).rep.net, -109.9);
});

test('позднее исполнение после полного выхода снова открывает и защищает остаток', () => {
  const head = [confirmed, fill('f1', E, 40, 100), order('a', S1, 'accepted'), fill('f2', S1, 40, 98)];
  const a = run(head);
  assert.equal(a.log.at(-1).id, 'P1:cancel');          // остаток лимитки не должен стать новым входом
  assert.deepEqual([a.rep.status, a.rep.net], ['flat_entry_unconfirmed', null]);
  const b = feed(a.state, [order('b', E, 'canceled'), fill('f3', E, 10, 100)]);
  assert.deepEqual([b.rep.status, b.rep.position, brief(b.log)], ['open', 10, [[S2, 10]]]);
  const c = feed(b.state, [fill('f4', S2, 10, 98)]);
  assert.deepEqual([c.rep.status, c.rep.net], ['flat_entry_unconfirmed', null]);   // отмена без итога не доказательство
  assert.equal(feed(c.state, [order('d', E, 'canceled', 50)]).rep.net, -109.9);
});

test('обрыв после каждого события: журнал восстанавливает то же состояние', () => {
  const base = run(story);
  for (let i = 0; i <= story.length; i++) {
    const cut = run(story.slice(0, i)), back = L.restore(L.dump(cut.state), plan);
    assert.deepEqual(back, cut.state);
    assert.deepEqual(L.pending(back), L.pending(cut.state));
    // После обрыва источник присылает всё заново.
    assert.deepEqual(feed(back, story).rep, base.rep);
    if (!i) continue;
    const file = L.dump(cut.state), torn = L.restore(file.slice(0, -5), plan);    // последняя строка недописана
    assert.equal(torn.journal.length, i - 1);
    assert.deepEqual(feed(torn, story).rep, base.rep);
  }
});

test('обрыв вокруг отправки: до записи намерения отправить, после неё только спросить', () => {
  const ask = n => L.pending(L.restore(L.dump(run(story.slice(0, n)).state), plan));
  const ids = x => [x.send.map(c => c.id), x.query];
  assert.deepEqual(ids(ask(1)), [[E], []]);
  assert.deepEqual(ids(ask(2)), [[], [E]]);
  assert.deepEqual(ids(ask(3)), [[], []]);
  assert.deepEqual(ids(ask(4)), [[S1], []]);
  assert.deepEqual(ids(ask(5)), [[], [S1]]);
  assert.deepEqual(ids(ask(7)), [['P1:cancel'], []]);
  assert.deepEqual(ids(ask(8)), [[], [E]]);
  assert.deepEqual(ids(ask(9)), [[S2], []]);
  assert.deepEqual(ids(ask(13)), [[], []]);
  const lost = run([...story.slice(0, 2), order('u', E, 'unknown'), ev('confirmed', 'c2')]);
  assert.deepEqual([ids(L.pending(lost.state)), lost.log.length, codes(lost.rep)], [[[], [E]], 1, ['unknown']]);
});

test('повреждённый журнал и другая версия плана отклоняются', () => {
  const file = L.dump(run(story).state);
  assert.throws(() => L.restore('', plan), /пуст/);
  assert.throws(() => L.restore(file.replace('"fill"', '"fi'), plan), /повреждён/);
  assert.throws(() => L.restore(file, { ...plan, stop: 97 }), /другой версии/);
});

test('снятая при нулевом остатке защита не считается действующей для позднего исполнения', () => {
  for (const status of ['canceled', 'rejected']) {
    const r = run([confirmed, fill('f1', E, 40, 100), order('a', S1, 'accepted'), fill('f2', E, 10, 100), fill('f3', S1, 40, 98),
      fill('f4', S2, 10, 98), order('z', 'P1:protect:3', status), fill('f5', E, 10, 100)]);
    assert.deepEqual([r.rep.position, brief(r.log).at(-1), codes(r.rep)], [10, ['P1:protect:4', 10], []]);
  }
});

test('отказ защиты: тревога, позиция открыта до подтверждённого исполнения выхода', () => {
  const a = run([confirmed, fill('f1', E, 40, 100), order('r', S1, 'rejected')]);
  assert.deepEqual(brief(a.log), [[E, 100], [S1, 40], ['P1:cancel', undefined], [S2, 40], [X1, 40]]);
  assert.deepEqual(codes(a.rep), ['protection_failed']);
  const b = feed(a.state, [order('x', X1, 'accepted'), order('e', E, 'canceled', 40), ev('time', '1')]);
  assert.deepEqual([b.rep.status, b.rep.position, b.rep.net, b.log.length], ['open', 40, null, 0]);
  const c = feed(b.state, [fill('f2', X1, 15, 97)]);
  assert.deepEqual([c.rep.status, c.rep.position, c.log.length], ['open', 25, 1]);
  assert.deepEqual(brief(c.log), [['P1:protect:3',25]]);
  const d = feed(c.state, [fill('f3', X1, 25, 96)]);
  assert.deepEqual([d.rep.status, d.rep.gross, d.rep.net], ['closed', -145, -152.855]);
  // Поздний вход во время выхода: добавляется только недостающий объём.
  assert.deepEqual(brief(feed(a.state, [fill('f4', E, 10, 100)]).log), [['P1:protect:3',50],['P1:exit:2', 10]]);
});

test('отказ выхода: остаётся открытой, без повторов вслепую', () => {
  const r = run([confirmed, fill('f1', E, 100, 100), order('r', S1, 'rejected'), order('x', X1, 'rejected'), ev('time', '1')]);
  assert.deepEqual([r.rep.status, r.rep.position, r.rep.net, r.log.length], ['open', 100, null, 4]);
  assert.deepEqual(brief(r.log).slice(-2),[[S2,100],[X1,100]]);
  assert.deepEqual(codes(r.rep), ['protection_failed', 'exit_failed', 'manual_review']);
});

test('отказ новой защиты не снимает старую, отмена действующей это тревога', () => {
  const r = run([confirmed, fill('f1', E, 40, 100), order('a', S1, 'accepted'), fill('f2', E, 10, 100), order('r', S2, 'rejected')]);
  assert.deepEqual([r.rep.position, r.rep.protected, codes(r.rep)], [50, 40, ['protection_failed']]);
  const c = run([confirmed, fill('f1', E, 100, 100), order('a', S1, 'accepted'), order('z', S1, 'canceled')]);
  assert.deepEqual([c.rep.protected, codes(c.rep), c.log.at(-1).id], [0, ['protection_failed'], X1]);
  const ok = run([confirmed, fill('f1', E, 40, 100), order('a', S1, 'accepted'), fill('f2', E, 60, 100),
    order('b', S2, 'accepted'), order('z', S1, 'canceled', 0)]);
  assert.deepEqual([ok.rep.protected, codes(ok.rep)], [100, []]);
});

test('запоздалый ответ по старой защите не вытесняет новую', () => {
  const r = run([confirmed, fill('f1', E, 40, 100), fill('f2', E, 10, 100), order('b', S2, 'accepted'), order('a', S1, 'accepted')]);
  assert.deepEqual([r.rep.position, r.rep.protected], [50, 50]);
});

test('остаток без защиты дольше предела даёт тревогу, ровно предел ещё нет', () => {
  const at = wait => {
    let s = run([confirmed, fill('f1', E, 40, 100)]).state;
    return feed(s, [{ ...order('a', S1, 'accepted'), t: s.t + wait }]).rep;
  };
  assert.deepEqual(codes(at(1000)), []);
  assert.deepEqual(codes(at(1001)), ['unprotected']);  // хотя защиту в итоге приняли
});

test('без выхода сделка остаётся открытой, срок входа защиту не снимает', () => {
  const r = run([...story.slice(0, 12), ev('time', '1')]);
  assert.deepEqual([r.rep.status, r.rep.position, r.rep.protected, r.rep.gross, r.rep.net, r.rep.fees], ['open', 50, 50, null, null, 5]);
  assert.deepEqual(L.pending(r.state), { send: [], query: [] });
});

test('частичный стоп уменьшает остаток, новая защита не нужна', () => {
  const r = run([confirmed, fill('f1', E, 100, 100), order('a', S1, 'accepted'), fill('f2', S1, 30, 98)]);
  assert.deepEqual([r.rep.position, r.rep.protected, r.log.length], [70, 70, 2]);
});

test('переворот, лишний объём и противоречия не проводятся и видны', () => {
  const head = [confirmed, fill('f1', E, 40, 100), order('a', S1, 'accepted'), fill('f2', E, 10, 100), order('b', S2, 'accepted')];
  const flip = run([...head, fill('f3', S1, 40, 98), fill('f4', S2, 50, 98)]);
  assert.deepEqual([flip.rep.position, flip.rep.exited, flip.rep.status, codes(flip.rep)], [10, 40, 'unreconciled', ['flip']]);
  const bad = (events, code) => {
    const r = run(events);
    assert.deepEqual([r.rep.status, r.rep.net, codes(r.rep)], ['unreconciled', null, [code]]);
    assert.deepEqual(L.restore(L.dump(r.state), plan), r.state);
  };
  bad([...story, fill('f9', S2, 1, 98)], 'overfill');
  bad([...story, fill('f9', E, 1, 100)], 'overfill');
  bad([...story, fill('f9', 'чужая', 1, 98)], 'unknown_order');
  bad([...story, fill('f3', S2, 50, 99)], 'same_id_other_data');
  bad([...story, order('a9', E, 'canceled', 60)], 'bad_total');
  bad([confirmed, fill('f1', E, 40, 101)], 'worse_than_limit');
  bad([confirmed, fill('f1', E, 40, 100), order('r', E, 'rejected')], 'reject_after_fill');
  bad([confirmed, order('r', S1, 'accepted')], 'unknown_order');
});

test('неверные планы и события отклоняются без изменения состояния', () => {
  for (const bad of [{ permit: '' }, { side: 0 }, { stop: 100 }, { stop: 101 }, { qty: 1.5 }, { feePpm: -1 }, { protectMs: null }, { priceScale: 0 }])
    assert.throws(() => L.create({ ...plan, ...bad }));
  const { state } = run(story.slice(0, 4));
  for (const bad of [ev('нет', '1'), ev('time', ''), fill('q', E, 0, 100), fill('q', E, 1, 1.5), order('q', E, 'готово'),
    order('q', E, 'accepted', 5), ev('sent', 'q', { command: 'нет' }), { ...ev('time', 'q'), t: 1 }])
    assert.throws(() => L.step(state, { t: state.t + 1, ...bad }));
});

test('случайные потоки: повторы, перестановки, обрывы; запреты и учёт денег', () => {
  let seed = 7; const rnd = n => (seed = (seed * 48271) % 2147483647) % n;
  let closed = 0, open = 0;
  for (let k = 0; k < 400; k++) {
    const p = { ...plan, side: rnd(2) ? 1 : -1 }; p.stop = 100 - 2 * p.side;
    let { state } = run([confirmed], p), cash = 0, n = 0, late = [], sent = [];
    const put = e => { state = feed(state, [e], rnd(300)).state; sent.push(e); };
    const pay = (o, qty, price, sign) => { cash -= sign * p.side * qty * price * 1000 + qty * price; return fill('f' + ++n, o, qty, price); };
    let total = 0;
    for (let i = 0; i < 12; i++) {
      const position = Math.abs(L.report(state).position), top = state.orders.filter(o => o.kind === 'protect').at(-1);
      if (total < 60 && rnd(2)) { const q = 1 + rnd(20); total += q; const f = pay(E, q, 100 - p.side * rnd(2), 1); rnd(3) ? put(f) : late.push(f); }
      else if (top && top.status === 'new') put(order('a' + top.id, top.id, rnd(9) ? 'accepted' : 'rejected'));
      else if (top && top.status === 'accepted' && position && !rnd(3)) {
        const rest = top.qty - top.fills.reduce((a, [q]) => a + q, 0), q = 1 + rnd(Math.min(rest, position));
        if (rest>0) put(pay(top.id, q, p.stop - p.side * rnd(3), -1));
      }
      if (sent.length && !rnd(3)) put(sent[rnd(sent.length)]);
      if (!rnd(4)) state = L.restore(L.dump(state), p);
    }
    const tail = [order('end', E, 'canceled', total), ...late];
    while (tail.length) put(tail.splice(rnd(tail.length), 1)[0]);
    for (let i = 0; i < 9 && rnd(9); i++) {            // дожать выход, но не всегда
      const { position } = L.report(state); if (!position) break;
      const o = state.orders.filter(x => x.kind !== 'entry' && !['rejected', 'canceled'].includes(x.status)).at(-1); if (!o) break;
      const rest = o.qty - o.fills.reduce((a, [q]) => a + q, 0); if (!rest) break;
      put(pay(o.id, Math.min(rest, Math.abs(position)), p.stop, -1));
    }
    const rep = L.report(state);
    assert(!rep.alarms.some(a => ['flip', 'overfill', 'bad_total', 'unknown_order'].includes(a.code)), JSON.stringify(rep));
    if (rep.status === 'closed') { closed++; assert.equal(Math.round(rep.net * 1000), cash); } else { open++; assert.equal(rep.net, null); }
  }
  assert(closed > 50 && open > 50, `${closed}/${open}`);
});
