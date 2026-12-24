'use strict';
/* HQ-ENTRY, этап 2. Сводка по многим результатам simulate(input). Только чтение JSON, без сети. Описание: SUMMARY.md.
     node summary.js результаты.json            массив результатов simulate; { id, error } = отклонённый вход
     node summary.js --inputs события.json      массив входов entry-1, сначала считает их через entry.js */

const KEYS = ['A', 'B', 'C'], STATUS = ['closed', 'no_entry', 'open', 'unknown'];
const PAIRS = [['B', 'A'], ['C', 'B'], ['C', 'A']];
const DIGITS = 30, ONE = 10n ** BigInt(DIGITS), SHOWN = 12;
function need(ok, why) { if (!ok) throw Error(why); }

// ---------- точные десятичные ----------
function parse(s) {
  need(typeof s === 'string' && /^-?\d+(\.\d{1,30})?$/.test(s), `неверное число ${s}`);
  const [a, b = ''] = s.replace('-', '').split('.'), x = BigInt(a + b.padEnd(DIGITS, '0'));
  return s[0] === '-' ? -x : x;
}
// x / n, округление половины от нуля до 12 знаков.
function show(x, n = 1n) {
  const d = n * 10n ** BigInt(DIGITS - SHOWN), a = x < 0n ? -x : x, q = (2n * a + d) / (2n * d);
  const s = q.toString().padStart(SHOWN + 1, '0');
  return (x < 0n && q ? '-' : '') + `${s.slice(0, -SHOWN)}.${s.slice(-SHOWN)}`.replace(/\.?0+$/, '');
}
const total = list => list.reduce((s, x) => s + x, 0n);
function stats(list) {
  const n = list.length, s = [...list].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0)), m = n >> 1;
  return {
    n, positive: list.filter(x => x > 0n).length, negative: list.filter(x => x < 0n).length, zero: list.filter(x => x === 0n).length,
    mean: n ? show(total(list), BigInt(n)) : null,
    median: n ? (n % 2 ? show(s[m]) : show(s[m - 1] + s[m], 2n)) : null,
    min: n ? show(s[0]) : null, max: n ? show(s.at(-1)) : null,
  };
}
const tally = list => Object.fromEntries([...list.reduce((m, x) => m.set(x, (m.get(x) ?? 0) + 1), new Map())].sort(([a], [b]) => (a < b ? -1 : 1)));

// ---------- проверка входа ----------
function check(list) {
  need(Array.isArray(list), 'нужен массив результатов');
  const ids = new Set();
  return list.map((r, i) => {
    const at = `результат ${i}`;
    need(r && typeof r.id === 'string' && r.id && !ids.has(r.id), `${at}: нет id или повтор`);
    ids.add(r.id);
    if (r.error !== undefined) return { id: r.id, error: String(r.error) };
    need(r.format === 'entry-result-1' && [true, false, null].includes(r.confirmed), `${at}: не результат simulate`);
    const net = {};
    for (const k of KEYS) {
      const v = r.variants?.[k];
      need(v && STATUS.includes(v.status) && Array.isArray(v.entries) && v.decision, `${at}: неполный вариант ${k}`);
      const settled = v.status === 'closed' || v.status === 'no_entry';
      need(settled === (v.net !== null), `${at}: ${k} итог не соответствует статусу`);
      net[k] = settled ? parse(v.net) : null;
      need(v.status !== 'no_entry' || (net[k] === 0n && !v.entries.length), `${at}: ${k} без входа, но не ноль`);
      need(v.status !== 'closed' || v.entries.length, `${at}: ${k} закрыт без входа`);
    }
    for (const [x, y] of PAIRS.slice(0, 2)) {
      const d = r.diff?.[`${x}_${y}`], both = net[x] !== null && net[y] !== null;
      need(both ? typeof d === 'string' && parse(d) === net[x] - net[y] : d === null, `${at}: разница ${x}-${y} не сходится`);
    }
    return { ...r, net };
  });
}

// ---------- состояние входа отдельно от итога ----------
// Нехватка данных после входа не делает сам вход неизвестным.
const entered = v => v.entries.length > 0 && v.filled !== null;
const entryUnknown = v => v.status === 'unknown' && !entered(v);
// Полный объём в результате не записан. A и B исполняются только целиком, по ним его и узнаём.
const size = r => [r.variants.A, r.variants.B].find(entered)?.filled ?? null;

// Одновременные позиции: такие события нельзя сложить как один депозит.
function overlap(rows, k) {
  const spans = rows.map(r => r.variants[k]).filter(entered).map(v => [Math.min(...v.entries.map(e => e[2])),
    v.status === 'closed' ? Math.max(...v.exits.map(e => e.t)) : Infinity]);
  const cross = ([a, b], [c, d]) => a < d && c < b || a === c;
  return {
    positions: spans.length,
    overlapping: spans.filter((s, i) => spans.some((t, j) => i !== j && cross(s, t))).length,
    max_at_once: Math.max(0, ...spans.map(([a]) => spans.filter(([c, d]) => c <= a && (a < d || a === c)).length)),
  };
}

function pair(rows, x, y) {
  const both = rows.filter(r => r.net[x] !== null && r.net[y] !== null), delta = r => r.net[x] - r.net[y];
  const n = BigInt(both.length || 1);
  // contribution: вклад группы в общее среднее; вклады складываются в mean.
  const group = f => { const list = both.filter(f).map(delta); return { ...stats(list), contribution: both.length ? show(total(list), n) : null }; };
  const e = k => r => entered(r.variants[k]), [ex, ey] = [e(x), e(y)];
  return {
    both, group,
    out: {
      jointly_known: both.length, not_comparable: rows.length - both.length, ...stats(both.map(delta)),
      by_entry: { both: group(r => ex(r) && ey(r)), [`only_${x}`]: group(r => ex(r) && !ey(r)), [`only_${y}`]: group(r => !ex(r) && ey(r)), neither: group(r => !ex(r) && !ey(r)) },
    },
  };
}

function summarize(list) {
  const all = check(list), rows = all.filter(r => !r.error), bad = all.filter(r => r.error);
  const share = (n, of) => (of ? show(BigInt(n) * ONE, BigInt(of)) : null);
  const variants = {}, count = (a, f) => a.filter(f).length;

  for (const k of KEYS) {
    const vs = rows.map(r => ({ r, v: r.variants[k], net: r.net[k], want: size(r) }));
    const of = s => vs.filter(({ v }) => v.status === s), known = vs.filter(x => x.net !== null);
    const inside = vs.filter(({ v }) => entered(v)), sent = vs.filter(({ v }) => v.decision.action === 'send');
    const cancels = vs.filter(({ v }) => v.model_cancel);
    variants[k] = {
      status: Object.fromEntries(STATUS.map(s => [s, of(s).length])),
      reasons: Object.fromEntries(STATUS.slice(1).map(s => [s, tally(of(s).map(({ v }) => v.reason))])),
      known: known.length, coverage: share(known.length, list.length),
      // Решение, вычисленное по полученным событиям; при неполных данных само может быть неверным.
      sent: sent.length,
      entry: {
        full: count(inside, x => x.want !== null && x.v.filled === x.want),
        partial: count(inside, x => x.want !== null && x.v.filled < x.want),
        size_unknown: count(inside, x => x.want === null),
        none: count(vs, x => !entered(x.v) && !entryUnknown(x.v)),
        unknown: count(vs, x => entryUnknown(x.v)),
      },
      model_cancel: { n: cancels.length, of_sent: share(cancels.length, sent.length), by: tally(cancels.map(({ v }) => `${v.model_cancel.why}/${v.model_cancel.by}`)) },
      per_event: stats(known.map(x => x.net)),                       // все известные, доказанный ноль входит
      per_closed: stats(of('closed').map(x => x.net)),
      overlap: overlap(rows, k),
    };
  }

  const pairs = {}, work = {};
  for (const [x, y] of PAIRS) { const p = pair(rows, x, y); work[`${x}_${y}`] = p; pairs[`${x}_${y}`] = p.out; }

  // B − A: отсев (подтверждения нет, B не вошёл) и цена ожидания (вошли оба). Остальное не приписываем ни тому, ни другому.
  const { group } = work.B_A, inA = r => entered(r.variants.A), inB = r => entered(r.variants.B);
  const filter = r => r.confirmed === false && inA(r) && !inB(r), price = r => inA(r) && inB(r);
  const idle = r => !inA(r) && !inB(r);
  const effect_B = {
    filter: group(filter), price: group(price), neither: group(idle),
    other: group(r => !filter(r) && !price(r) && !idle(r)),
  };

  // Пропуск C: сигнал подтверждён и отправлен, входа доказанно нет. Рядом то, что на этих событиях получил B.
  const signals = rows.filter(r => r.confirmed === true && r.variants.C.decision.action === 'send');
  const missed = signals.filter(r => !entered(r.variants.C) && !entryUnknown(r.variants.C)), beside = missed.filter(inB);
  const missed_C = {
    signals: signals.length, entered: count(signals, r => entered(r.variants.C)), missed: missed.length,
    entry_unknown: count(signals, r => entryUnknown(r.variants.C)), reasons: tally(missed.map(r => r.variants.C.reason)),
    B_entered: beside.length, B_not_settled: count(beside, r => r.net.B === null),
    B_net: stats(beside.filter(r => r.net.B !== null).map(r => r.net.B)),
  };

  const touches = rows.filter(r => r.touch).map(r => `${r.touch.t}:${r.touch.price}`);
  const sizes = [...new Set(rows.map(size).filter(x => x !== null))].sort((a, b) => a - b);
  return {
    format: 'entry-summary-1',
    events: {
      total: list.length, rejected: bad.length, rejected_reasons: tally(bad.map(r => r.error)), simulated: rows.length,
      touch: count(rows, r => r.touch), confirmed: count(rows, r => r.confirmed === true),
      not_confirmed: count(rows, r => r.confirmed === false), confirmation_unknown: count(rows, r => r.confirmed === null),
      distinct_touches: new Set(touches).size, known_all_three: count(rows, r => KEYS.every(k => r.net[k] !== null)),
    },
    comparable: { sizes_seen: sizes, same_size: sizes.length < 2 },
    variants, pairs, effect_B, missed_C,
    notice: 'Числа на одно исходное событие, не доход счёта. Неизвестные и открытые в средние не входят.',
  };
}

function run(inputs) {
  need(Array.isArray(inputs), 'нужен массив событий');
  const { simulate } = require('./entry');
  return inputs.map((w, i) => {
    try { return simulate(w); } catch (e) { return { id: typeof w?.id === 'string' && w.id ? w.id : `без id, номер ${i}`, error: e.message }; }
  });
}

module.exports = { summarize, run };

if (require.main === module) {
  try {
    const args = process.argv.slice(2), raw = args[0] === '--inputs'; if (raw) args.shift();
    need(args.length === 1, 'нужен один файл: node summary.js [--inputs] файл.json');
    const data = JSON.parse(require('node:fs').readFileSync(args[0], 'utf8'));
    console.log(JSON.stringify(summarize(raw ? run(data) : data), null, 1));
  } catch (e) { console.error('ОТКЛОНЕНО:', e.message); process.exit(1); }
}
