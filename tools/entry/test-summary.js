'use strict';
// node --test tools/entry/test-summary.js
const test = require('node:test'), assert = require('node:assert/strict');
const fs = require('node:fs'), path = require('node:path'), os = require('node:os'), { execFileSync, spawnSync } = require('node:child_process');
const { summarize, run } = require('./summary'), { simulate } = require('./entry');
const inputs = require('./examples.json').map(x => x.input), copy = structuredClone;
const results = () => run(copy(inputs)), pick = (o, ...k) => k.map(x => o[x]);

test('восемь примеров: числа посчитаны вручную', () => {
  const s = summarize(results()), { A, B, C } = s.variants;
  assert.deepEqual(s.events, { total: 8, rejected: 0, rejected_reasons: {}, simulated: 8, touch: 8, confirmed: 6, not_confirmed: 2,
    confirmation_unknown: 0, distinct_touches: 1, known_all_three: 6 });
  assert.deepEqual([A.status, B.status, C.status], [{ closed: 7, no_entry: 0, open: 0, unknown: 1 },
    { closed: 6, no_entry: 2, open: 0, unknown: 0 }, { closed: 3, no_entry: 4, open: 0, unknown: 1 }]);
  assert.deepEqual([A.reasons.unknown, B.reasons.no_entry, C.reasons.no_entry, C.reasons.unknown], [{ book_entry: 1 }, { stop_first: 2 }, { not_filled: 2, stop_first: 2 }, { trades_gap: 1 }]);
  assert.deepEqual([A.coverage, B.coverage], ['0.875', '1']);
  // 4 × 36.5586 − 3 × 23.3814 = 76.0902; 5 × 27.95 − 31.99 = 107.76; 2 × 37.96 − 8.792 = 67.128.
  assert.deepEqual([A, B, C].map(v => [v.per_event.n, v.per_event.mean]), [[7, '10.870028571429'], [8, '13.47'], [7, '9.589714285714']]);
  assert.deepEqual([A, B, C].map(v => v.per_event.median), ['36.5586', '27.95', '0']);
  assert.deepEqual(pick(C.per_closed, 'n', 'mean', 'min', 'max', 'positive', 'negative'), [3, '22.376', '-8.792', '37.96', 2, 1]);
  assert.deepEqual(C.entry, { full: 2, partial: 1, size_unknown: 0, none: 4, unknown: 1 });
  assert.deepEqual(A.entry, { full: 7, partial: 0, size_unknown: 0, none: 0, unknown: 1 });
});

test('пары только на совместно известных: № 7 выпадает из B−A, № 6 из C−B, оба из C−A', () => {
  const { B_A, C_B, C_A } = summarize(results()).pairs;
  assert.deepEqual([B_A, C_B, C_A].map(p => [p.jointly_known, p.not_comparable, p.mean]), [
    [7, 1, '0.5314'],                                                              // (−5 × 8.6086 + 2 × 23.3814) / 7
    [7, 1, '-1.811714285714'],                                                     // (20.02 − 55.9 + 23.198) / 7
    [6, 2, '-1.727266666667'],                                                     // №1 1.4014, №2 и №8 23.3814, №3 и №5 −36.5586, №4 14.5894
  ]);
  assert.equal(C_A.median, '7.9954');                                              // (1.4014 + 14.5894) / 2
  assert.deepEqual(Object.values(C_B.by_entry).map(g => g.n), [3, 0, 2, 2]);
  assert.equal(C_B.by_entry.only_B.contribution, '-7.985714285714');
});

test('B − A: отсев и цена раздельно, вклады складываются в среднее', () => {
  const { effect_B: e, pairs } = summarize(results());
  assert.deepEqual(pick(e.filter, 'n', 'mean', 'contribution'), [2, '23.3814', '6.6804']);
  assert.deepEqual(pick(e.price, 'n', 'mean', 'contribution'), [5, '-8.6086', '-6.149']);
  assert.deepEqual([e.other.n, e.neither.n], [0, 0]);
  assert.equal(pairs.B_A.mean, '0.5314');                                          // 6.6804 − 6.149
});

test('пропуски C и результат B рядом', () => {
  assert.deepEqual(pick(summarize(results()).missed_C, 'signals', 'entered', 'missed', 'entry_unknown', 'reasons', 'B_entered', 'B_not_settled'),
    [6, 3, 2, 1, { not_filled: 2 }, 2, 0]);
  assert.deepEqual(pick(summarize(results()).missed_C.B_net, 'n', 'mean', 'positive'), [2, '27.95', 2]);
});

test('пропуск C при убытке B, неподтверждаемый сигнал не считается пропуском', () => {
  const loss = copy(inputs[3]); loss.id = 'стоп без C'; loss.events.find(e => e.qty === 9).qty = 5;
  const blind = copy(inputs[0]); blind.id = 'нет M5'; blind.events = blind.events.filter(e => !(e.type === 'bar' && e.open === blind.time.start));
  blind.time.confirm_until += 100000; blind.events.find(e => e.type === 'bar').c = 1006;                               // вторая M5 подтверждает, но первая неизвестна
  const s = summarize(run([inputs[4], loss, blind]));
  assert.deepEqual(pick(s.missed_C.B_net, 'n', 'positive', 'negative', 'mean'), [2, 1, 1, '-2.02']);
  assert.deepEqual([s.missed_C.signals, s.variants.C.sent, s.events.confirmation_unknown], [2, 3, 1]);
});

const withTrade = (n, s, price) => { const w = copy(inputs[n - 1]), t = w.time.start + s * 1000;
  w.events.push({ type: 'trade', r: t + 20, t, price, qty: 1, side: 'sell' }); w.events.sort((a, b) => a.r - b.r); w.id = `отмена-${s}`; return w; };

test('model_cancel считается отдельно и не приписывается отсеву', () => {
  const s = summarize(run([withTrade(1, 60.05, 980), withTrade(1, 300.1, 1040)]));
  assert.deepEqual(s.variants.A.model_cancel, { n: 1, of_sent: '0.5', by: { 'stop/trade': 1 } });
  assert.deepEqual(s.variants.B.model_cancel, { n: 1, of_sent: '1', by: { 'target/trade': 1 } });
  // Первое: оба без входа. Второе: сигнал подтверждён, B снят моделью: ни отсев, ни цена.
  assert.deepEqual(Object.values(s.effect_B).map(g => g.n), [0, 0, 1, 1]);
  assert.equal(s.variants.A.per_event.zero, 1);
});

test('открытые и неизвестные не становятся нулём и не входят в средние', () => {
  const w = copy(inputs[0]); w.id = 'открыта'; w.time.end = w.time.start + 650000; w.events = w.events.filter(e => e.r <= w.time.end);
  const s = summarize(run([w]));
  for (const v of Object.values(s.variants)) {
    assert.deepEqual([v.status.open, v.known, v.coverage, v.per_event], [1, 0, '0', { n: 0, positive: 0, negative: 0, zero: 0, mean: null, median: null, min: null, max: null }]);
    assert.equal(v.entry.full, 1);                                                 // вход известен, итог нет
  }
  assert.deepEqual([s.pairs.B_A.jointly_known, s.pairs.B_A.mean, s.effect_B.price.contribution], [0, null, null]);
  // Добавление неизвестного не меняет средних, только покрытие.
  const more = summarize([...results(), ...run([w])]), base = summarize(results());
  assert.deepEqual(more.variants.A.per_event, base.variants.A.per_event);
  assert.deepEqual([more.pairs.B_A.mean, more.pairs.B_A.not_comparable, more.variants.B.coverage], [base.pairs.B_A.mean, 2, '0.888888888889']);
});

test('вход известен, выход нет: частичность видна, итог неизвестен; без A и B полный объём не узнать', () => {
  const w = copy(inputs[3]); w.id = 'нет выхода'; w.segments.book = [[w.time.start, w.time.start + 600000]];
  const s = summarize(run([w]));
  assert.deepEqual([s.variants.C.status.unknown, s.variants.C.reasons.unknown, s.variants.C.entry], [1, { book_exit: 1 }, { full: 0, partial: 1, size_unknown: 0, none: 0, unknown: 0 }]);
  const lone = results()[3]; for (const k of ['A', 'B']) lone.variants[k] = { ...lone.variants[k], status: 'unknown', net: null, entries: [], filled: 0 };
  lone.diff = { B_A: null, C_B: null };
  assert.deepEqual(summarize([lone]).variants.C.entry, { full: 0, partial: 0, size_unknown: 1, none: 0, unknown: 0 });
});

test('одновременные позиции видны, соседние встык не пересекаются', () => {
  const shift = (n, ms, id) => { const w = copy(inputs[n]); w.id = id; for (const k of ['start', 'touch_until', 'confirm_until', 'end']) w.time[k] += ms;
    for (const k of ['trades', 'book']) w.segments[k] = w.segments[k].map(x => x.map(y => y + ms));
    for (const e of w.events) for (const k of ['r', 't', 'open']) if (k in e) e[k] += ms; return w; };
  assert.deepEqual(summarize(results()).variants.A.overlap, { positions: 7, overlapping: 7, max_at_once: 7 });
  const s = summarize(run([shift(0, 0, 'а'), shift(0, 900000, 'б')]));
  assert.deepEqual([s.variants.A.overlap, s.events.distinct_touches], [{ positions: 2, overlapping: 0, max_at_once: 1 }, 2]);
  // A держит 60.120–700.100. Встык начинается ровно в 700.100 после первого входа.
  const at = ms => { const r = run([shift(0, 0, 'а'), shift(0, 900000, 'б')]), v = r[1].variants.A; v.entries = v.entries.map(([p, q]) => [p, q, inputs[0].time.start + ms]); return summarize(r).variants.A.overlap; };
  assert.deepEqual([at(700100).overlapping, at(700099).overlapping, at(700099).max_at_once], [0, 2, 2]);
  const open = run([shift(0, 0, 'а'), shift(0, 900000, 'б')]); Object.assign(open[0].variants.A, { status: 'open', net: null }); open[0].diff.B_A = null;
  assert.equal(summarize(open).variants.A.overlap.overlapping, 2);                 // конец открытой неизвестен
});

test('разный объём помечается, отклонённые входы остаются в покрытии', () => {
  const w = copy(inputs[0]); w.id = 'другой объём'; w.rule.qty = 5;
  const broken = copy(inputs[0]); broken.id = 'плохой'; broken.price_scale = 3;
  const s = summarize(run([inputs[0], w, broken]));
  assert.deepEqual(s.comparable, { sizes_seen: [5, 10], same_size: false });
  assert.deepEqual([s.events.total, s.events.rejected, s.events.simulated, s.variants.A.coverage], [3, 1, 2, '0.666666666667']);
  assert.equal(summarize([]).variants.A.coverage, null);
});

test('порядок не важен, вход не меняется, повреждённые результаты отклоняются', () => {
  const r = results(), before = JSON.stringify(r);
  assert.deepEqual(summarize([...r].reverse()), summarize(r));
  assert.equal(JSON.stringify(r), before);
  const bad = (f, why) => { const x = results(); f(x); assert.throws(() => summarize(x), why); };
  bad(x => { x[1].id = x[0].id; }, /повтор/); bad(x => { x[0].variants.A.net = null; }, /не соответствует/);
  bad(x => { x[6].variants.A.net = '0'; }, /не соответствует/); bad(x => { x[1].variants.B.net = '1'; }, /не ноль/);
  bad(x => { x[0].diff.B_A = '1'; }, /не сходится/); bad(x => { x[6].diff.B_A = '0'; }, /не сходится/);
  bad(x => { x[0].variants.A.net = '1e3'; }, /неверное число/); bad(x => { x[0].variants.A.entries = []; }, /без входа/);
  bad(x => { delete x[0].variants.C; }, /неполный/); assert.throws(() => summarize({}), /массив/); assert.throws(() => summarize([inputs[0]]), /не результат/);
});

test('командная строка: результаты и входы дают одно и то же', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'entry-')), file = n => path.join(dir, n), cli = path.join(__dirname, 'summary.js');
  try {
    fs.writeFileSync(file('r'), JSON.stringify(results())); fs.writeFileSync(file('i'), JSON.stringify(inputs)); fs.writeFileSync(file('x'), '{}');
    const a = execFileSync(process.execPath, [cli, file('r')], { encoding: 'utf8' });
    assert.equal(a, execFileSync(process.execPath, [cli, '--inputs', file('i')], { encoding: 'utf8' }));
    assert.deepEqual(JSON.parse(a), summarize(results()));
    assert.equal(spawnSync(process.execPath, [cli, file('x')]).status, 1);
  } finally { fs.rmSync(dir, { recursive: true }); }
});

// ---------- реальный фрагмент STRK ----------
const FROM = 'aeb0bf87e33d5ae6aa60734f5c70354a92abf8f8:tools/entry/receipt_sample.json';
function fragment() {
  const local = path.join(__dirname, 'receipt_sample.json');
  return JSON.parse(fs.existsSync(local) ? fs.readFileSync(local) : execFileSync('git', ['show', FROM], { cwd: __dirname, encoding: 'utf8' }));
}

test('фрагмент STRK 10 с: пересчёт из сырых строк без entry.js, свечей не добавлено', () => {
  const d = fragment(), { start, end } = d, level = 5926, latency = 100, qty = 10;
  assert.deepEqual([d.symbol, d.events.length, d.price_scale, d.quantity_scale, end - start], ['STRKUSDT', 122, 100000, 10, 10000]);
  const trades = d.events.filter(e => e[0] === 'trade'), books = d.events.filter(e => e[0] === 'book');
  assert.deepEqual([trades.length, books.length], [36, 86]);
  assert.equal(Math.floor(start / 300000), Math.floor(end / 300000));              // границы M5 внутри нет, подтверждению взяться неоткуда
  // Пересчёт A по сырым строкам: первая полученная сделка не выше уровня, книга биржи на момент прибытия.
  const touch = trades.find(e => e[2] >= start && e[3] <= level), arrival = touch[1] + latency;
  let book; for (const e of books) if (e[2] <= arrival) book = e;
  const [[price, depth]] = book[4];
  assert.deepEqual([touch[1], arrival, price, arrival - book[2]], [1798112645605, 1798112645705, 5924, 99]);
  assert(depth >= qty);
  assert(trades.every(e => e[3] > 5850 && e[3] < 6000));                           // ни стопа, ни цели до конца
  const input = {
    format: 'entry-1', id: 'strk-10с', symbol: d.symbol, price_scale: d.price_scale, quantity_scale: d.quantity_scale,
    rule: { side: 1, level, confirm: 5927, limit: 5926, stop: 5850, target: 6000, qty },
    time: { start, touch_until: start + 3000, confirm_until: start + 7000, end, latency, exit_latency: 100, limit_ttl: 2000, max_age: 500 },
    fees: { taker_ppm: 1000, maker_ppm: 1000 }, segments: { trades: [[start, end]], book: [[start, end]] },
    events: d.events.map(([type, r, t, ...x]) => type === 'book' ? { type, r, t, bids: x[0], asks: x[1] } : { type, r, t, price: x[0], qty: x[1], side: x[2] }),
  };
  assert(!input.events.some(e => e.type === 'bar'));
  const r = simulate(input), { A, B, C } = r.variants;
  assert.deepEqual([A.decision, A.entries, A.status, A.net], [{ action: 'send', at: touch[1] }, [[price, qty, arrival]], 'open', null]);
  assert.deepEqual([B, C].map(v => [v.status, v.reason, v.decision.action]), Array(2).fill(['no_entry', 'not_confirmed', 'skip']));
  const s = summarize([r]);
  assert.deepEqual([s.variants.A.status.open, s.variants.A.per_event.n, s.variants.B.status.no_entry, s.events.confirmed], [1, 0, 1, 0]);
  assert.deepEqual([s.pairs.B_A.jointly_known, s.pairs.C_B.jointly_known, s.pairs.C_B.mean, s.effect_B.filter.n, s.missed_C.signals], [0, 1, '0', 0, 0]);
});
