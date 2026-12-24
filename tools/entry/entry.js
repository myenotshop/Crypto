'use strict';
/* HQ-ENTRY. Три входа на одном исходном событии, только имитация: ни сети, ни ключей, ни заявок.
   A: рыночная после первого касания. B: рыночная после касания и закрытой M5. C: пассивная лимитка,
   отправленная в тот же момент, что B. Формат и допущения: README.md.
     node entry.js событие.json      -> результат JSON; код 1 и причина, если вход отклонён */

const CONFIRM_MS = 300000;
const whole = x => Number.isSafeInteger(x) && x > 0;
const natural = x => Number.isSafeInteger(x) && x >= 0;
const stamp = x => Number.isSafeInteger(x) && x >= 1e12 && x < 1e13;    // не секунды и не микросекунды
const text = x => typeof x === 'string' && x.length > 0;
function need(ok, why) { if (!ok) throw Error(why); }

function check(w) {
  need(w && w.format === 'entry-1' && text(w.id) && text(w.symbol), 'неверные format, id или symbol');
  for (const k of ['price_scale', 'quantity_scale']) need(whole(w[k]) && /^10*$/.test(String(w[k])), `${k}: степень десяти`);
  for (const k of ['rule', 'time', 'fees', 'segments']) need(w[k] && typeof w[k] === 'object', `нет ${k}`);
  const { side, level, confirm, limit, stop, target, qty } = w.rule;
  need(side === 1 || side === -1, 'side: 1 или -1');
  need([level, confirm, limit, stop, target, qty].every(whole), 'цены и объём: целые больше нуля');
  for (const [k, p] of Object.entries({ level, confirm, limit }))
    need(side * (p - stop) > 0 && side * (target - p) > 0, `${k} не между стопом и целью`);
  const { start, touch_until, confirm_until, end, latency, exit_latency, limit_ttl, max_age } = w.time;
  need([start, touch_until, confirm_until, end].every(stamp), 'время не в мс UTC');
  need(start < touch_until && touch_until <= confirm_until && confirm_until <= end, 'сроки не по порядку');
  need([latency, exit_latency].every(natural) && whole(limit_ttl) && whole(max_age), 'неверные задержки, срок лимитки или max_age');
  need([w.fees.taker_ppm, w.fees.maker_ppm].every(x => natural(x) && x < 1e6), 'комиссии: целые ppm');
  for (const k of ['trades', 'book']) {
    need(Array.isArray(w.segments[k]), `нет segments.${k}`);
    w.segments[k].forEach((s, i, all) => need(Array.isArray(s) && s.length === 2 && s.every(stamp) && s[0] <= s[1] &&
      (!i || all[i - 1][1] < s[0]), `segments.${k}: участки не по порядку`));
  }
  need(Array.isArray(w.events), 'нет events');
  let r = 0; const last = { trade: 0, book: 0 }, bars = new Set();
  w.events.forEach((e, i) => {
    const bad = why => need(false, `событие ${i}: ${why}`);
    if (!e || !stamp(e.r) || e.r < r) bad('время получения убывает или неверно');
    r = e.r;
    if (e.type === 'bar') {
      if (!stamp(e.open) || !whole(e.ms) || e.open % e.ms) bad('свеча не на границе');
      if (e.r < e.open + e.ms) bad('свеча получена до закрытия');
      if (![e.h, e.l, e.c].every(whole) || e.l > e.c || e.c > e.h) bad('неверные цены свечи');
      const key = `${e.ms}:${e.open}`; if (bars.has(key)) bad('повтор свечи'); bars.add(key);
      return;
    }
    if (e.type !== 'trade' && e.type !== 'book') bad('неизвестный тип');
    if (!stamp(e.t) || e.t > e.r) bad('биржевое время неверно или позже получения');
    if (e.t < last[e.type]) bad('биржевое время убывает');
    last[e.type] = e.t;
    if (e.type === 'trade') {
      if (!whole(e.price) || !(e.qty === null || whole(e.qty)) || !['buy', 'sell'].includes(e.side)) bad('неверная сделка');
      return;
    }
    for (const [rows, sign, edge] of [[e.bids, -1, e.bid_edge], [e.asks, 1, e.ask_edge]]) {
      if (!Array.isArray(rows) || !rows.length || rows.some(x => !Array.isArray(x) || x.length !== 2 || !x.every(whole))) bad('неверная книга');
      if (rows.some((x, j) => j && sign * (x[0] - rows[j - 1][0]) <= 0)) bad('уровни не по порядку');
      if (edge !== undefined && (!whole(edge) || sign * (edge - rows.at(-1)[0]) < 0)) bad('уровень за краем глубины');
    }
    if (e.bids[0][0] >= e.asks[0][0]) bad('покупка не ниже продажи');
  });
  return w;
}

function simulate(input) {
  const w = check(input), { side, level, confirm, limit, stop, target, qty } = w.rule, T = w.time;
  const all = w.events.map((e, i) => ({ ...e, i })).filter(e => e.type !== 'trade' || e.t >= T.start);
  const trades = all.filter(e => e.type === 'trade'), books = all.filter(e => e.type === 'book'), bars = all.filter(e => e.type === 'bar');
  const beyond = (p, x) => side * (p - x) <= 0;                 // цена дошла до x в сторону стопа
  const hit = e => beyond(e.price, stop) ? 'stop' : beyond(target, e.price) ? 'target' : null;

  // ---------- чего мы не знаем ----------
  // На (a, b] сделки известны либо свечи доказывают, что в пропусках цена осталась строго между x и y.
  function quiet(a, b, x, y) {
    const low = Math.min(x, y), high = Math.max(x, y), holes = [];
    let from = a;
    for (const [s, e] of w.segments.trades) {
      if (e < from) continue;
      if (s > b) break;
      if (s > from) holes.push([from, s]);
      from = e;
    }
    if (from < b) holes.push([from, b]);
    return holes.every(([p, q]) => {
      while (p < q) {
        const next = Math.max(0, ...bars.filter(k => k.open <= p && k.open + k.ms > p && k.l > low && k.h < high).map(k => k.open + k.ms));
        if (!next) return false;
        p = next;
      }
      return true;
    });
  }
  function bookAt(t) {
    const f = books.findLast(e => e.t <= t);
    return f && t - f.t <= T.max_age && w.segments.book.some(([a, b]) => a <= f.t && t <= b) ? f : null;
  }
  function walk(rows, want) {
    const out = [];
    for (const [p, q] of rows) { if (!want) break; const got = Math.min(q, want); out.push([p, got]); want -= got; }
    return { out, want };                                       // want > 0: дальше объём неизвестен, не достраиваем
  }

  // ---------- сигналы: только то, что получено к этому моменту ----------
  let touch = null, before = null, signal = null, dead = null;
  for (const e of all) {
    if (e.type === 'trade' && !touch) {
      if (e.r >= T.touch_until) break;
      if (beyond(target, e.price)) { before = e; break; }
      if (beyond(e.price, level)) { touch = e; if (hit(e)) { dead = e; break; } }
    } else if (touch && e.type === 'trade') {
      if (e.r >= T.confirm_until) break;
      if (hit(e)) { dead = e; break; }
    } else if (touch && e.type === 'bar' && e.ms === CONFIRM_MS && e.open + e.ms > touch.t) {
      if (e.r >= T.confirm_until) break;
      if (side * (e.c - confirm) > 0) { signal = e; break; }
    }
  }
  const touchKnown = quiet(T.start, touch ? touch.t : before ? before.t : T.touch_until, level, target);
  function confirmKnown() {
    // Пропущенная M5 могла подтвердить сигнал раньше.
    const until = signal ? signal.open + CONFIRM_MS : dead ? dead.r : T.confirm_until;
    for (let c = (Math.floor(touch.t / CONFIRM_MS) + 1) * CONFIRM_MS; c < until; c += CONFIRM_MS)
      if (!bars.some(k => k.ms === CONFIRM_MS && k.open + k.ms === c)) return 'bar_missing';
    return quiet(touch.t, dead ? dead.t : signal ? signal.r : T.confirm_until, stop, target) ? null : 'trades_gap';
  }

  // ---------- исполнение по биржевому времени ----------
  const empty = decision => ({ status: 'no_entry', reason: decision.reason ?? null, decision, arrival: null, model_cancel: null,
    entries: [], exits: [], filled: 0, open: 0 });
  const unknown = (v, reason) => ({ ...v, status: 'unknown', reason });

  // lots: [{price, qty, t, from: номер сделки, с которой следим за стопом и целью}]
  function leave(v, lots) {
    v.entries = lots.map(({ price, qty: q, t }) => [price, q, t]);
    v.filled = v.open = lots.reduce((s, x) => s + x.qty, 0);
    const groups = new Map(); let fault = null;
    for (const lot of lots) {
      const e = trades.slice(lot.from).find(hit), at = e && e.t + T.exit_latency;
      if (!quiet(trades[lot.from].t, e ? e.t : T.end, stop, target)) { fault = 'trades_gap'; continue; }
      if (!e || at > T.end) continue;                           // к концу наблюдения не закрыта
      const g = groups.get(at) ?? { why: hit(e), trigger: e.t, t: at, qty: 0 };
      g.qty += lot.qty; groups.set(at, g);
    }
    for (const g of groups.values()) {
      const f = bookAt(g.t), x = f && walk(side === 1 ? f.bids : f.asks, g.qty);
      if (!f || x.want) { fault = f ? 'depth_exit' : 'book_exit'; continue; }
      v.exits.push({ why: g.why, trigger: g.trigger, t: g.t, fills: x.out }); v.open -= g.qty;
    }
    if (fault) return unknown(v, fault);
    return { ...v, status: v.open ? 'open' : 'closed', reason: v.open ? 'end' : null };
  }
  // Условие опыта: стоп или цель до первого исполнения -> входа нет. Это отказ внутри модели, а не
  // возможность отозвать рыночную заявку на бирже. Решение send остаётся как было принято.
  const refuse = (v, why, by, t, r) => ({ ...v, status: 'no_entry', reason: by === 'trade' ? `${why}_before_fill` : `price_at_${why}`,
    model_cancel: { why, by, t, r } });
  // Отправка: состояние с решением и, если исход уже ясен до прибытия, result.
  function send(at, i) {
    const v = { ...empty({ action: 'send', at }), arrival: at + T.latency };
    if (v.arrival > T.end) return { v, result: { ...v, reason: 'end' } };
    const e = trades.find(x => x.i > i && x.t <= v.arrival && hit(x));
    const from = trades.findLast(x => x.i <= i).t;
    if (!quiet(from, e ? e.t : v.arrival, stop, target)) return { v, result: unknown(v, 'trades_gap') };
    if (e && e.t === v.arrival) return { v, result: unknown(v, 'same_ms') };      // что было раньше, не установить
    return { v, result: e ? refuse(v, hit(e), 'trade', e.t, e.r) : null };
  }
  function market(at, i) {
    const { v, result } = send(at, i);
    if (result) return result;
    const f = bookAt(v.arrival);
    if (!f) return unknown(v, 'book_entry');
    const { out, want } = walk(side === 1 ? f.asks : f.bids, qty);
    const wrong = out.map(([p]) => hit({ price: p })).find(Boolean);
    if (wrong) return refuse(v, wrong, 'price', v.arrival, null);
    if (want) return unknown(v, 'depth_entry');
    const from = trades.findLastIndex(x => x.t <= v.arrival);   // последняя цена к моменту входа
    return leave(v, out.map(([price, q]) => ({ price, qty: q, t: v.arrival, from })));
  }
  function passive(at, i) {
    const { v, result } = send(at, i);
    if (result) return result;
    const f = bookAt(v.arrival);
    if (!f) return unknown(v, 'book_entry');
    const [own, other, edge] = side === 1 ? [f.bids, f.asks, f.bid_edge] : [f.asks, f.bids, f.ask_edge];
    if (beyond(other[0][0], limit)) return { ...v, reason: 'would_cross' };
    if (side * (limit - (edge ?? own.at(-1)[0])) < 0) return unknown(v, 'queue_unknown');
    let ahead = own.find(([p]) => p === limit)?.[1] ?? 0, left = qty, stopAt = null, fault = null, refused = null;
    v.queue = ahead;
    // Остаток частично исполненной лимитки снимаем по сроку или после ПОЛУЧЕНИЯ сделки на стопе или цели; отмена идёт latency.
    const seen = trades.find(x => x.i > i && hit(x));
    const cancel = Math.min(at + T.limit_ttl, seen ? seen.r : Infinity) + T.latency, lots = [];
    v.cancel = Math.min(cancel, T.end);
    for (let j = 0; j < trades.length && left; j++) {
      const x = trades[j];
      if (x.t < v.arrival) continue;
      if (x.t > cancel || x.t > T.end) break;
      if (!lots.length && hit(x) === 'target' && x.t < cancel) { refused = x; stopAt = x.t; break; }
      const through = side * (x.price - limit) < 0;
      if (!through && (x.price !== limit || x.side !== (side === 1 ? 'sell' : 'buy'))) continue;
      if (x.t === v.arrival || x.t === cancel) { fault = 'same_ms'; break; }
      if (!through && x.qty === null) { fault = 'qty_unknown'; break; }
      const used = through ? 0 : Math.min(ahead, x.qty), got = through ? left : Math.min(left, x.qty - used);
      ahead -= used;
      // Сделка сразу за лимиткой и за стопом: по цене лимитка исполняется раньше, поэтому это вход и убыток.
      if (got) { lots.push({ price: limit, qty: got, t: x.t, from: j }); left -= got; if (!left) stopAt = x.t; }
    }
    if (!quiet(v.arrival, stopAt ?? v.cancel, limit, target)) fault ??= 'trades_gap';
    if (fault) return unknown({ ...v, filled: null, open: null }, fault);
    if (refused) return refuse(v, 'target', 'trade', refused.t, refused.r);
    return lots.length ? leave(v, lots) : { ...v, reason: 'not_filled' };
  }

  // ---------- сборка ----------
  const skip = (at, reason) => empty({ action: 'skip', at, reason });
  let A, B, C, confirmed = false;
  if (!touch) {
    [A, B, C] = [0, 0, 0].map(() => skip(before ? before.r : T.touch_until, before ? 'target_first' : 'no_touch'));
  } else {
    A = hit(touch) ? skip(touch.r, 'stop_first') : market(touch.r, touch.i);
    if (signal) { confirmed = true; B = market(signal.r, signal.i); C = passive(signal.r, signal.i); }
    else [B, C] = [0, 0].map(() => dead ? skip(dead.r, `${hit(dead)}_first`) : skip(T.confirm_until, 'not_confirmed'));
    const why = confirmKnown();
    if (why) { confirmed = null; [B, C] = [B, C].map(v => unknown({ ...v, filled: null, open: null }, why)); }
  }
  if (!touchKnown) { confirmed = null; [A, B, C] = [A, B, C].map(v => unknown({ ...v, filled: null, open: null }, 'trades_gap')); }

  // ---------- деньги: целые числа до последнего шага ----------
  const unit = 1000000n * BigInt(w.price_scale) * BigInt(w.quantity_scale), digits = unit.toString().length - 1;
  function money(x) {
    const s = (x < 0n ? -x : x).toString().padStart(digits + 1, '0');
    return (x < 0n ? '-' : '') + (s.slice(0, -digits) + '.' + s.slice(-digits)).replace(/\.?0+$/, '');
  }
  const cash = rows => rows.reduce((s, [p, q]) => s + BigInt(p) * BigInt(q), 0n);
  const raw = {}, variants = {};
  for (const [k, v] of Object.entries({ A, B, C })) {
    const paid = cash(v.entries), got = v.exits.reduce((s, x) => s + cash(x.fills), 0n);
    const fees = paid * BigInt(k === 'C' ? w.fees.maker_ppm : w.fees.taker_ppm) + got * BigInt(w.fees.taker_ppm);
    const settled = v.status === 'closed' || v.status === 'no_entry';
    raw[k] = settled ? BigInt(side) * (got - paid) * 1000000n - fees : null;
    variants[k] = { ...v, fees: settled ? money(fees) : null, net: settled ? money(raw[k]) : null };
  }
  const diff = (x, y) => raw[x] === null || raw[y] === null ? null : money(raw[x] - raw[y]);
  return {
    format: 'entry-result-1', id: w.id,
    touch: touch && touchKnown ? { t: touch.t, r: touch.r, price: touch.price } : null, confirmed,
    confirm: confirmed ? { closed: signal.open + signal.ms, r: signal.r, price: signal.c } : null,
    variants, diff: { B_A: diff('B', 'A'), C_B: diff('C', 'B') },
  };
}

module.exports = { check, simulate };

if (require.main === module) {
  try {
    need(process.argv.length === 3, 'нужен один файл: node entry.js событие.json');
    console.log(JSON.stringify(simulate(JSON.parse(require('node:fs').readFileSync(process.argv[2], 'utf8'))), null, 1));
  } catch (e) { console.error('ОТКЛОНЕНО:', e.message); process.exit(1); }
}
