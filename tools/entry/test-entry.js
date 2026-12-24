'use strict';
// node --test tools/entry/test-entry.js   Только искусственные события.
const test = require('node:test'), assert = require('node:assert/strict');
const { execFileSync, spawnSync } = require('node:child_process'), path = require('node:path');
const { simulate } = require('./entry'), examples = require('./examples.json');

const Z = 1800000000000, at = s => Z + Math.round(s * 1000), copy = structuredClone;
const base = n => copy(examples[n - 1].input);
const trade = (s, price, qty = 1, side = 'sell', late = 20) => ({ type: 'trade', r: at(s) + late, t: at(s), price, qty, side });
const book = (s, bids, asks) => ({ type: 'book', r: at(s) + 20, t: at(s), bids, asks });
const order = w => { w.events = w.events.map((e, i) => [e, i]).sort((a, b) => a[0].r - b[0].r || a[1] - b[1]).map(x => x[0]); return w; };
const add = (w, ...e) => { w.events.push(...e); return order(w); };
const drop = (w, f) => { w.events = w.events.filter(e => !f(e)); return w; };
const nets = r => ['A', 'B', 'C'].map(k => r.variants[k].net);
const why = r => ['A', 'B', 'C'].map(k => r.variants[k].reason);
const C = w => simulate(w).variants.C;
// Зеркало: цена p -> 2000 - p.
function mirror(w) {
  const m = copy(w), f = p => 2000 - p, rows = x => x.map(([p, q]) => [f(p), q]);
  m.rule.side = -w.rule.side;
  for (const k of ['level', 'confirm', 'limit', 'stop', 'target']) m.rule[k] = f(w.rule[k]);
  m.events = w.events.map(e => e.type === 'trade' ? { ...e, price: f(e.price), side: e.side === 'buy' ? 'sell' : 'buy' } :
    e.type === 'bar' ? { ...e, h: f(e.l), l: f(e.h), c: f(e.c) } :
    { ...e, bids: rows(e.asks), asks: rows(e.bids), ...(e.bid_edge && { bid_edge: f(e.ask_edge), ask_edge: f(e.bid_edge) }) });
  return m;
}
// То же без денег: комиссии зеркала другие, потому что цены другие.
const shape = (r, f = p => p) => ['A', 'B', 'C'].map(k => { const v = r.variants[k];
  return [v.status, v.reason, v.decision, v.arrival, v.model_cancel, v.queue, v.cancel, v.filled, v.open,
    v.entries.map(([p, ...x]) => [f(p), ...x]), v.exits.map(x => ({ ...x, fills: x.fills.map(([p, q]) => [f(p), q]) }))]; });

test('восемь эталонных примеров', () => {
  assert.equal(examples.length, 8);
  for (const x of examples) assert.deepEqual(nets(simulate(x.input)), Object.values(x.expected), x.name);
});

test('зеркальный шорт: те же решения и исполнения, комиссии от своих цен', () => {
  for (const x of examples) assert.deepEqual(shape(simulate(mirror(x.input)), p => 2000 - p), shape(simulate(x.input)));
  // A: 6 по 99.9 и 4 по 99.8 = 998.6, выход 96: 38.6 − 1.9586. B: 99 -> 96. C: 100 -> 96.
  assert.deepEqual(nets(simulate(mirror(base(1)))), ['36.6414', '28.05', '38.04']);
});

test('разницы считаются только между известными исходами', () => {
  assert.deepEqual(simulate(base(1)).diff, { B_A: '-8.6086', C_B: '10.01' });
  assert.deepEqual(simulate(base(6)).diff, { B_A: '-8.6086', C_B: null });
  assert.deepEqual(simulate(base(7)).diff, { B_A: null, C_B: '10.01' });
});

test('B и C отправлены вместе и только после получения закрытой M5', () => {
  const r = simulate(base(1)), { B, C } = r.variants;
  assert.deepEqual([B.decision, B.arrival], [C.decision, C.arrival]);
  assert.deepEqual([B.decision.at, r.confirm], [at(300) + 50, { closed: at(300), r: at(300) + 50, price: 1010 }]);
  const same = base(1); same.events.find(e => e.type === 'bar').c = 1005;          // ровно на пороге: не подтверждение
  assert.equal(simulate(same).confirmed, false);
  const late = base(1); late.time.confirm_until = at(300) + 50;                    // получено ровно в срок: поздно
  assert.deepEqual(why(simulate(late)).slice(1), ['not_confirmed', 'not_confirmed']);
  const m1 = base(1); m1.events.push({ type: 'bar', r: at(120) + 20, open: at(60), ms: 60000, h: 1010, l: 1000, c: 1009 });
  assert.equal(simulate(order(m1)).confirm.closed, at(300));                       // M1 не подтверждает
});

test('свеча, закрывшаяся до касания, не подтверждает; первое касание берётся по получению', () => {
  const w = base(1); w.time.touch_until = at(500); w.time.confirm_until = at(600) + 100;
  w.events.filter(e => e.type === 'trade')[1].price = 1001;                        // прежнего касания нет
  const r = simulate(w);
  assert.equal(r.touch.t, at(400));
  assert.deepEqual([r.confirmed, r.variants.A.reason], [false, 'book_entry']);
});

test('задержка: берётся книга на момент прибытия, а не решения', () => {
  const w = add(base(1), book(60.5, [[1000, 9]], [[1004, 10]]));
  w.time.latency = 480;                                                            // решение 60.020, прибытие 60.500
  assert.deepEqual(simulate(w).variants.A.entries, [[1004, 10, at(60.5)]]);
  w.time.latency = 479;
  assert.deepEqual(simulate(w).variants.A.entries.map(x => x[0]), [1001, 1002]);
});

test('свежесть книги: ровно max_age годится, больше нет, разрыв книги внутри max_age тоже нет', () => {
  const w = base(1); w.time.max_age = 50; w.time.latency = 130;                     // кадр 60.100, прибытие 60.150
  assert.equal(simulate(w).variants.A.arrival, at(60.15));
  assert.notEqual(simulate(w).variants.A.reason, 'book_entry');
  w.time.max_age = 49; assert.equal(simulate(w).variants.A.reason, 'book_entry');
  const g = base(1); g.segments.book = [[Z, at(60.11)], [at(60.115), at(900)]];
  assert.deepEqual([simulate(g).variants.A.reason, ...nets(simulate(g)).slice(1)], ['book_entry', '27.95', '37.96']);
});

test('нехватка глубины это неизвестно, а не частичный вход или выход', () => {
  const w = base(1); w.events.find(e => e.type === 'book').asks = [[1001, 9]];
  assert.deepEqual([why(simulate(w))[0], nets(simulate(w))[0]], ['depth_entry', null]);
  const x = base(1); x.events.filter(e => e.type === 'book').at(-1).bids = [[1040, 9]];
  assert.deepEqual(why(simulate(x)), ['depth_exit', 'depth_exit', 'depth_exit']);
  assert.equal(simulate(x).variants.A.open, 10);
});

test('стоп или цель до отправки: позднего входа нет', () => {
  const through = add(drop(base(2), e => e.t === at(60)), trade(60, 980));
  assert.deepEqual(why(simulate(through)), ['stop_first', 'stop_first', 'stop_first']);
  const far = add(base(1), trade(30, 1040, 1, 'buy'));                             // цель раньше касания
  assert.deepEqual(why(simulate(far)), ['target_first', 'target_first', 'target_first']);
  const mid = add(base(1), trade(200, 1040, 1, 'buy'));
  assert.deepEqual(why(simulate(mid)).slice(1), ['target_first', 'target_first']);
});

test('стоп или цель, пока заявка в пути: решение сохранено, входа в модели нет', () => {
  // Контрпример Людочки: решение A 60.020, сделка 980 в 60.050 (получена 60.070), прибытие 60.120.
  for (const [price, name] of [[980, 'stop'], [1040, 'target']]) {
    const { A, B, C } = simulate(add(base(1), trade(60.05, price))).variants;
    assert.deepEqual([A.status, A.reason, A.net, A.entries], ['no_entry', `${name}_before_fill`, '0', []]);
    assert.deepEqual(A.decision, simulate(base(1)).variants.A.decision);
    assert.deepEqual(A.model_cancel, { why: name, by: 'trade', t: at(60.05), r: at(60.07) });
    assert.deepEqual([B.reason, C.reason], [`${name}_first`, `${name}_first`]);
    const both = simulate(add(base(1), trade(300.1, price))).variants;              // решение B и C 300.050, прибытие 300.150
    for (const k of ['B', 'C']) assert.deepEqual([both[k].reason, both[k].decision, both[k].model_cancel.t], [`${name}_before_fill`, simulate(base(1)).variants[k].decision, at(300.1)]);
  }
  // Биржевое время до решения, получено после: решения не меняет, входа тоже нет.
  const w = add(base(1), trade(60.01, 980, 1, 'sell', 80));
  assert.deepEqual([simulate(w).variants.A.decision.action, simulate(w).variants.A.reason], ['send', 'stop_before_fill']);
  assert.equal(simulate(add(base(1), trade(60.05, 981))).variants.A.net, '36.5586');
});

test('в пути: та же мс или пропуск ленты дают неизвестно, после прибытия вход состоялся', () => {
  assert.deepEqual(why(simulate(add(base(1), trade(60.12, 980))))[0], 'same_ms');
  assert.deepEqual(why(simulate(add(base(1), trade(300.15, 1040)))).slice(1), ['same_ms', 'same_ms']);
  const later = simulate(add(base(1), trade(60.121, 980), book(60.2, [[979, 10]], [[981, 9]]))).variants.A;
  assert.deepEqual([later.status, later.net], ['closed', '-24.3804']);             // 979 − 1001.4 = −22.4; −1.9804
  const gap = base(1); gap.segments.trades = [[Z, at(60.03)], [at(60.11), at(900)]];
  assert.deepEqual(nets(simulate(gap)), ['36.5586', '27.95', '37.96']);            // M5 0:00-5:00 доказывает тишину
  gap.events.find(e => e.type === 'bar').l = 980;
  assert.deepEqual([...why(simulate(gap))], ['trades_gap', 'trades_gap', 'trades_gap']);
  assert.equal(simulate(gap).variants.A.decision.action, 'send');
  const both = base(1); both.segments.trades = [[Z, at(300.06)], [at(300.14), at(900)]];
  both.events.filter(e => e.type === 'bar')[1].h = 1040;
  assert.deepEqual(why(simulate(both)).slice(1), ['trades_gap', 'trades_gap']);
});

test('цена самого входа на стопе, на цели или за ними: входа нет, рядом с границей есть', () => {
  const A = (asks, n = 1) => { const w = base(n); w.events.find(e => e.type === 'book').asks = asks; w.events.find(e => e.type === 'book').bids = [[900, 9]]; return simulate(w).variants.A; };
  for (const [asks, reason] of [[[[980, 10]], 'price_at_stop'], [[[979, 10]], 'price_at_stop'], [[[1040, 10]], 'price_at_target'], [[[1041, 10]], 'price_at_target'],
    [[[1001, 9], [1040, 1]], 'price_at_target'], [[[980, 1], [1001, 9]], 'price_at_stop'], [[[1040, 1]], 'price_at_target']])
    assert.deepEqual([A(asks).status, A(asks).reason, A(asks).net, A(asks).model_cancel.by], ['no_entry', reason, '0', 'price']);
  assert.deepEqual([A([[981, 10]]).status, A([[1039, 10]]).status, A([[1001, 10], [1040, 1]]).status], ['closed', 'closed', 'closed']);
  const w = base(1); w.events.filter(e => e.type === 'book')[1].asks = [[1040, 10]];
  assert.deepEqual([...why(simulate(w)).slice(1), nets(simulate(w))[2]], ['price_at_target', null, '37.96']);   // лимитка стоит на своей цене
});

test('C: цель после постановки, но до первого исполнения снимает вход; после частичного уже нет', () => {
  const w = add(drop(base(1), x => x.t === at(400)), trade(400, 1040), trade(400.01, 1000, 15), book(400.05, [[1040, 10]], [[1041, 9]]));
  w.events.filter(e => e.type === 'bar')[1].h = 1040;
  const c = C(w);                                                                  // 1000 прошла ещё до получения сделки 1040
  assert.deepEqual([c.reason, c.net, c.decision.action, c.model_cancel], ['target_before_fill', '0', 'send', { why: 'target', by: 'trade', t: at(400), r: at(400.02) }]);
  const part = add(w, trade(390, 1000, 7));
  assert.deepEqual(C(part).entries, [[1000, 2, at(390)], [1000, 8, at(400.01)]]);  // остаток ещё не снят
  assert.equal(C(part).model_cancel, null);
});

test('границы времени: до start, касание на стопе, поздняя M5, конец наблюдения', () => {
  const early = base(1); early.events.unshift(trade(-5, 1040), trade(-4, 980));
  assert.deepEqual(nets(simulate(early)), ['36.5586', '27.95', '37.96']);          // прошлое до start не считается
  const crash = add(drop(base(1), e => e.t === at(60)), trade(60, 980));           // потом цена вернулась и M5 подтвердила
  assert.deepEqual(why(simulate(crash)), ['stop_first', 'stop_first', 'stop_first']);
  const late = add(drop(base(1), e => e.t === at(60)), trade(300.01, 1000));       // M5 закрылась до касания, получена после
  late.time.touch_until = at(400);
  assert.deepEqual([simulate(late).touch.t, simulate(late).confirmed], [at(300.01), false]);
  const slow = base(1); slow.time.latency = 900000;
  assert.deepEqual(why(simulate(slow)), ['end', 'end', 'end']);
  assert.equal(simulate(slow).variants.A.decision.action, 'send');
  const w = drop(base(1), e => e.r > at(550) || e.t === at(400)); w.time.confirm_until = w.time.end = at(390);
  assert.equal(C(add(copy(w), trade(389, 1000, 15))).filled, 10);
  assert.equal(C(add(copy(w), trade(391, 1000, 15))).reason, 'not_filled');        // после конца не считается
});

test('пропуск ленты после решённого исхода C ничего не меняет', () => {
  const w = base(1); w.segments.trades = [[Z, at(410)], [at(420), at(900)]];
  assert.equal(C(w).net, '37.96');                                                 // уже исполнена целиком
  const t = add(drop(base(1), e => e.t === at(400)), trade(400, 1040));
  t.events.filter(e => e.type === 'bar')[1].h = 1040; t.segments.trades = [[Z, at(400.05)], [at(400.1), at(900)]];
  assert.equal(C(t).reason, 'target_before_fill');
});

test('C: очередь, чужая сторона, проход цены, неизвестный объём', () => {
  const sold = (...e) => add(drop(base(1), x => x.t === at(400)), ...e);
  assert.equal(C(base(1)).queue, 5);
  assert.equal(C(sold(trade(400, 1000, 5))).reason, 'not_filled');
  assert.equal(C(sold(trade(400, 1000, 6))).filled, 1);
  assert.equal(C(sold(trade(400, 1000, 99, 'buy'))).reason, 'not_filled');
  assert.equal(C(sold(trade(400, 1001, 99))).reason, 'not_filled');
  assert.equal(C(sold(trade(400, 999, 1))).filled, 10);
  assert.deepEqual(C(sold(trade(400, 1000, 7), trade(410, 1000, 4))).entries, [[1000, 2, at(400)], [1000, 4, at(410)]]);
  assert.equal(C(sold(trade(400, 1000, null))).reason, 'qty_unknown');
  assert.equal(C(sold(trade(400, 1000, 15), trade(410, 1000, null))).filled, 10);  // уже исполнена целиком
  assert.equal(C(sold(trade(300.149, 1000, 99))).reason, 'not_filled');            // до прибытия
  assert.equal(C(sold(trade(300.15, 1000, 99))).reason, 'same_ms');                // в ту же мс порядок неизвестен
});

test('C: пересечение отклоняется, очередь за краем неизвестна, пустой уровень внутри края это ноль', () => {
  const set = (bids, asks, more = {}) => { const w = base(1); Object.assign(w.events.filter(e => e.type === 'book')[1], { bids, asks }, more); return w; };
  assert.equal(C(set([[999, 5]], [[1000, 10]])).reason, 'would_cross');
  assert.equal(C(set([[999, 5]], [[1001, 10]])).queue, 0);
  assert.equal(C(set([[1009, 5]], [[1010, 10]])).reason, 'queue_unknown');
  assert.equal(C(set([[1009, 5]], [[1010, 10]], { bid_edge: 1000, ask_edge: 1010 })).queue, 0);
});

test('C: срок и отмена, поздняя сделка до снятия засчитывается, добора по рынку нет', () => {
  const until = at(500.15), w = s => add(drop(base(1), x => x.t === at(400)), trade((s - Z) / 1000, 1000, 9));
  assert.equal(C(base(1)).cancel, until);
  assert.equal(C(w(until - 1)).filled, 4);
  assert.equal(C(w(until)).reason, 'same_ms');
  assert.equal(C(w(until + 1)).reason, 'not_filled');
  // После частичного входа цель снимает остаток только после получения сделки и задержки.
  const t = add(base(3), trade(390, 1000, 7)); t.time.limit_ttl = 590000;
  assert.equal(C(t).cancel, at(700) + 120);
  assert.equal(C(add(copy(t), trade(700.119, 1000, 15))).filled, 10);
  assert.equal(C(add(copy(t), trade(700.121, 1000, 15))).filled, 2);
});

test('C: одна сделка прошла лимитку и стоп, убыток не теряется', () => {
  const w = add(drop(base(1), x => x.t === at(400)), trade(400, 980), book(400.05, [[978, 50]], [[981, 9]]));
  w.events.filter(e => e.type === 'bar')[1].l = 980;
  const r = simulate(w);
  assert.deepEqual(r.variants.C.exits, [{ why: 'stop', trigger: at(400), t: at(400.1), fills: [[978, 10]] }]);
  assert.equal(r.variants.C.net, '-23.978');                                       // −22 − 1 − 0.978
});

test('частичный вход и общий конец: открытая позиция отдельно, итога нет', () => {
  const w = drop(base(4), e => e.r > at(620));
  w.time.end = at(650);
  const r = simulate(w);
  assert.deepEqual(['A', 'B', 'C'].map(k => [r.variants[k].status, r.variants[k].open, r.variants[k].net]), [['open', 10, null], ['open', 10, null], ['open', 4, null]]);
  const edge = base(1); edge.time.end = at(700.1);
  assert.equal(simulate(edge).variants.A.status, 'closed');
  edge.time.end -= 1;                                                              // выход пришёлся бы за конец
  assert.equal(simulate(edge).variants.A.status, 'open');
});

test('разрывы: неизвестно не превращается в ноль', () => {
  const cut = (n, a, b) => { const w = base(n); w.segments.trades = [[Z, at(a)], [at(b), at(900)]]; return drop(w, e => e.type === 'trade' && e.t > at(a) && e.t < at(b)); };
  assert.deepEqual(why(simulate(cut(1, 10, 20))), ['trades_gap', 'trades_gap', 'trades_gap']);      // касание могло быть раньше
  assert.equal(simulate(cut(1, 10, 20)).confirmed, null);
  assert.deepEqual(why(simulate(cut(1, 650, 660))), ['trades_gap', 'trades_gap', 'trades_gap']);    // свеча содержит цель
  assert.deepEqual(nets(simulate(cut(1, 750, 760))), ['36.5586', '27.95', '37.96']);                // уже закрыты
  const m = cut(1, 650, 660);                                                                       // узкая свеча доказывает тишину
  add(m, { type: 'bar', r: at(660) + 50, open: at(600), ms: 60000, h: 1012, l: 1000, c: 1005 });
  assert.deepEqual(nets(simulate(m)), ['36.5586', '27.95', '37.96']);
  m.events.find(e => e.ms === 60000).l = 980;                                                       // касание стопа внутри: уже нет
  assert.equal(simulate(m).variants.A.reason, 'trades_gap');
  const none = drop(base(1), e => e.type === 'bar' && e.open === Z);
  assert.deepEqual([...nets(simulate(none)), ...why(simulate(none)).slice(1)], ['36.5586', null, null, 'bar_missing', 'bar_missing']);
});

test('без касания и без подтверждения: честный ноль только при полных данных', () => {
  const w = base(1); w.rule.level = 999; w.rule.limit = 999;
  assert.deepEqual([...nets(simulate(w)), ...why(simulate(w))], ['0', '0', '0', 'no_touch', 'no_touch', 'no_touch']);
  w.segments.trades = [[Z, at(100)], [at(110), at(900)]];
  assert.deepEqual(nets(simulate(w)), ['0', '0', '0']);                            // M5 с минимумом 1000 это доказывает
  drop(w, e => e.type === 'bar');
  assert.deepEqual(nets(simulate(w)), [null, null, null]);
});

test('комиссии раздельные, масштабы только в итоге, вход не изменяется', () => {
  const w = base(1); w.fees = { taker_ppm: 500, maker_ppm: 200 }; w.price_scale = 100; w.quantity_scale = 10;
  const before = JSON.stringify(w);
  assert.equal(simulate(w).variants.C.net, '0.3928');                              // (400 − 2 − 5.2) / 1000
  assert.equal(JSON.stringify(w), before);
});

test('неверный вход отклоняется', () => {
  const bad = f => { const w = base(1); f(w); assert.throws(() => simulate(w)); };
  bad(w => { w.format = 'x'; }); bad(w => { w.price_scale = 20; }); bad(w => { w.rule.side = 0; });
  bad(w => { w.rule.stop = 1000; }); bad(w => { w.rule.limit = 1040; }); bad(w => { w.rule.qty = 1.5; });
  bad(w => { w.time.start = 1800000000; }); bad(w => { w.time.end = w.time.confirm_until - 1; }); bad(w => { delete w.time.latency; });
  bad(w => { w.time.max_age = 0; }); bad(w => { w.fees.maker_ppm = -1; }); bad(w => { delete w.segments.book; });
  bad(w => { w.segments.trades = [[Z, at(9)], [at(9), at(20)]]; });
  bad(w => { w.events.reverse(); }); bad(w => { w.events[0].t = w.events[0].r + 1; }); bad(w => { w.events[0].qty = 0; });
  bad(w => { w.events.push({ ...w.events.at(-1) }); }); bad(w => { w.events.find(e => e.type === 'bar').r = at(299); });
  bad(w => { w.events.find(e => e.type === 'bar').c = 1; }); bad(w => { w.events.find(e => e.type === 'book').asks.reverse(); });
  bad(w => { w.events.find(e => e.type === 'book').bids[0][0] = 1001; }); bad(w => { w.events.find(e => e.type === 'book').ask_edge = 1001; });
});

test('командная строка', () => {
  const fs = require('node:fs'), dir = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'entry-')), file = path.join(dir, 'e.json');
  try {
    fs.writeFileSync(file, JSON.stringify(base(1)));
    assert.deepEqual(nets(JSON.parse(execFileSync(process.execPath, [path.join(__dirname, 'entry.js'), file]))), ['36.5586', '27.95', '37.96']);
    fs.writeFileSync(file, '{}');
    const r = spawnSync(process.execPath, [path.join(__dirname, 'entry.js'), file], { encoding: 'utf8' });
    assert.equal(r.status, 1); assert.match(r.stderr, /ОТКЛОНЕНО/);
  } finally { fs.rmSync(dir, { recursive: true }); }
});

// ---------- случайные рынки ----------
let seed = 11; const rnd = n => (seed = (seed * 48271) % 2147483647) % n;
function market() {
  const w = base(1); w.events = []; w.time.confirm_until = at(840);
  w.rule.qty = 1 + rnd(20); w.time.latency = rnd(1500); w.time.exit_latency = rnd(800); w.time.limit_ttl = 1000 * (1 + rnd(400));
  w.rule.confirm = 1001 + rnd(8); w.time.max_age = 1000;
  let p = 1003 + rnd(10); const list = [], spread = 1 + rnd(3);
  for (let t = 0; t <= 900; t++) {
    if (!rnd(3)) p += rnd(2) ? 1 : -1;
    if (!rnd(400)) p += rnd(41) - 20;
    list.push(book(t, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map(i => [p - i, 1 + rnd(9)]), [0, 1, 2, 3].map(i => [p + spread + i, 1 + rnd(9)])));
    if (rnd(4)) { const buy = rnd(2); list.push(trade(t + 0.4, buy ? p + spread : p, 1 + rnd(12), buy ? 'buy' : 'sell', rnd(60))); }
  }
  for (const ms of [60000, 300000]) for (let o = Z; o + ms <= at(900); o += ms) {
    const x = list.filter(e => e.type === 'trade' && e.t >= o && e.t < o + ms).map(e => e.price);
    if (x.length) list.push({ type: 'bar', r: o + ms + 40, open: o, ms, h: Math.max(...x), l: Math.min(...x), c: x.at(-1) });
  }
  w.events = list; order(w);
  // Задержки получения не должны переставлять сделки по биржевому времени.
  let last = 0; w.events = w.events.filter(e => e.type !== 'trade' || (e.t >= last && (last = e.t)));
  return w;
}

test('случайные рынки: зеркало, будущее, разрывы', () => {
  const seen = {}, count = k => { seen[k] = (seen[k] ?? 0) + 1; };
  for (let n = 0; n < 250; n++) {
    const w = market(), full = simulate(w);
    const past = { stop: p => p <= w.rule.stop, target: p => p >= w.rule.target };
    for (const k of ['A', 'B', 'C']) {
      const x = full.variants[k];                                                  // прямая проверка условия по ленте
      if (!x.entries.length) continue;
      const first = x.entries[0][2], early = w.events.filter(e => e.type === 'trade' && e.t >= Z && e.t < first);
      assert(!early.some(e => past.stop(e.price) || past.target(e.price)), 'вход после стопа или цели');
      assert(!x.entries.some(([p]) => past.stop(p) || past.target(p)), 'цена входа за границей');
    }
    for (const k of ['A', 'B', 'C']) {
      const v = full.variants[k]; count(`${k} ${v.status}`);
      assert.equal(v.net === null, v.status === 'open' || v.status === 'unknown');
      if (v.status !== 'unknown') assert.equal(v.filled - v.open, v.exits.reduce((s, x) => s + x.fills.reduce((a, [, q]) => a + q, 0), 0));
    }
    assert.deepEqual(shape(simulate(mirror(w)), p => 2000 - p), shape(full));

    // Другое будущее не меняет решений, принятых раньше.
    const i = rnd(w.events.length), other = market(), cut = w.events[i].r;
    const f = { ...copy(w), events: [...w.events.slice(0, i), ...other.events.filter(e => e.r >= cut && e.type !== 'bar' && e.t >= cut), ...w.events.slice(i).filter(e => e.type === 'bar').map(e => ({ ...e, c: e.l }))] };
    const fresh = simulate(order(f));
    for (const k of ['A', 'B', 'C']) { const d = full.variants[k].decision;
      if (d.at < cut) { assert.deepEqual(fresh.variants[k].decision, d); count(`решение ${d.action}`); } }

    // Меньше данных: либо тот же исход, либо неизвестно.
    const feed = n % 2 ? 'trades' : 'book', g = copy(w), hot = full.variants[['A', 'B', 'C'][rnd(3)]].arrival;
    const a = feed === 'book' && hot ? Math.max(0, Math.floor((hot - Z) / 1000) - rnd(4)) : rnd(870), b = a + 1 + rnd(20), type = { trades: 'trade', book: 'book' }[feed];
    g.segments[feed] = [[Z, at(a)], [at(b), at(900)]];
    drop(g, e => e.type === type && e.t > at(a) && e.t < at(b));
    const less = simulate(g);
    for (const k of ['A', 'B', 'C']) {
      if (less.variants[k].status === 'unknown') { if (full.variants[k].status !== 'unknown') count(`${feed} скрыли`); }
      else { assert.deepEqual(less.variants[k], full.variants[k]); count(`${feed} не помешали`); }
    }
  }
  for (const k of ['A closed', 'B closed', 'C closed', 'C no_entry', 'A open', 'B open', 'C open', 'решение send', 'решение skip',
    'trades скрыли', 'trades не помешали', 'book скрыли', 'book не помешали']) assert(seen[k] > 4, `${k}: ${JSON.stringify(seen)}`);
  if (process.env.SHOW) console.log(seen);
});
