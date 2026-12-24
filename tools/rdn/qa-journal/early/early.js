'use strict';
/* HQ-PROTECT. 25 сценариев раннего выхода и сравнение двух порядков сообщений, лонг и шорт.
   SRC=папка с ledger.js   node early.js [--check] [--json]
   Только модель: без сети, рынка, случайности и записи файлов.
   Строка сценария: [событие, позиция на бирже, действующий стоп на бирже]. Правда задана вручную. */
const path = require('node:path'), { isDeepStrictEqual: same } = require('node:util');
if (!process.env.SRC) throw Error('SRC=папка с ledger.js');
const L = require(path.resolve(process.env.SRC, 'ledger.js'));

const E = 'X:entry', p = n => `X:protect:${n}`, x = n => `X:exit:${n}`;
const sent = command => ({ type: 'sent', command }), early = qty => ({ type: 'early_exit', qty });
const ord = (order, status, more) => ({ type: 'order', order, status, ...more });
const fill = (order, qty, tradeId) => ({ type: 'fill', order, qty, tradeId });
const off = (order, filled) => ord(order, 'canceled', { filled });
const wait = { type: 'time', dt: 5000 };

const head = [{ type: 'confirmed' }, sent(E), fill(E, 100, 't1'), sent(p(1)), ord(p(1), 'accepted')];
const go = [[early(100), 100, 100], [sent(x(1)), 100, 100]];
const part = [...go, [ord(x(1), 'accepted'), 100, 100], [fill(x(1), 40, 't2'), 60, 60]];          // вышли 40 из 100
const swapped = [...part, [sent(p(2)), 60, 60], [ord(p(2), 'accepted'), 60, 60], [off(p(1), 0), 60, 60]];
const lost = [...swapped, [off(p(2), 0), 60, 0]];                                                    // стоп снят, выход висит
const lostSent = [...lost, [sent(p(3)), 60, 0]];

const SCENARIOS = {
  // Стоп раньше выхода
  '1а стоп целиком до отправки выхода': [go[0], [fill(p(1), 100, 's1'), 0, 0], [sent(x(1)), 0, 0]],
  '1б стоп частью до отправки выхода': [go[0], [fill(p(1), 40, 's1'), 60, 60], [sent(x(1)), 60, 60]],
  '1в новый выход после частичного стопа': [go[0], [fill(p(1), 40, 's1'), 60, 60], [early(60), 60, 60], [sent(x(2)), 60, 60], [fill(x(2), 60, 't2'), 0, 0]],
  '2а стоп целиком до ответа, выход снят': [...go, [fill(p(1), 100, 's1'), 0, 0], [off(x(1), 0), 0, 0]],
  '2б стоп целиком до ответа, выход отклонён': [...go, [fill(p(1), 100, 's1'), 0, 0], [ord(x(1), 'rejected'), 0, 0]],
  '2в стоп 60, выход добрал 40': [...go, [fill(p(1), 60, 's1'), 40, 40], [fill(x(1), 40, 't2'), 0, 0], [off(x(1), 40), 0, 0], [off(p(1), 60), 0, 0]],
  '2г стоп 60, выход отклонён': [...go, [fill(p(1), 60, 's1'), 40, 40], [ord(x(1), 'rejected'), 40, 40]],
  // Потеря стопа при зависшем остатке выхода
  '3а старый стоп снят до отправки замены': [...part, [off(p(1), 0), 60, 0], [sent(p(2)), 60, 0], [ord(p(2), 'accepted'), 60, 60], [off(x(1), 40), 60, 60]],
  '3б снята принятая замена': [...lost, [wait, 60, 0], [off(x(1), 40), 60, 0], [sent(x(2)), 60, 0], [ord(x(2), 'rejected'), 60, 0], [wait, 60, 0]],
  '3в то же, остаток выхода unknown': [...lost, [ord(x(1), 'unknown'), 60, 0], [wait, 60, 0], [off(x(1), 40), 60, 0]],
  '3г то же, остаток выхода rejected': [...lost, [ord(x(1), 'rejected'), 60, 0], [wait, 60, 0]],
  '3д замена отклонена, старый стоп снят позже': [...part, [sent(p(2)), 60, 60], [ord(p(2), 'rejected'), 60, 60], [off(p(1), 0), 60, 0], [wait, 60, 0], [off(x(1), 40), 60, 0]],
  '3е замена без ответа, старый стоп снят': [...part, [sent(p(2)), 60, 60], [off(p(1), 0), 60, 0], [wait, 60, 0], [off(x(1), 40), 60, 0]],
  '3ж стоп жив, остаток выхода отменён': [...swapped, [off(x(1), 40), 60, 60], [early(60), 60, 60]],
  '3з стоп жив, остаток выхода rejected': [...swapped, [ord(x(1), 'rejected'), 60, 60], [wait, 60, 60]],
  '3и стоп снят до первого исполнения выхода': [...go, [ord(x(1), 'accepted'), 100, 100], [off(p(1), 0), 100, 0], [wait, 100, 0], [fill(x(1), 40, 't2'), 60, 0], [off(x(1), 40), 60, 0]],
  // Что дальше с новым стопом
  '4а новый стоп принят, выход отменён': [...lostSent, [ord(p(3), 'accepted'), 60, 60], [off(x(1), 40), 60, 60]],
  '4б новый стоп принят, выход добирает 20, стоп 40': [...lostSent, [ord(p(3), 'accepted'), 60, 60], [fill(x(1), 20, 't3'), 40, 40], [fill(p(3), 40, 's3'), 0, 0], [off(x(1), 60), 0, 0]],
  '4в отклонены новый стоп и аварийный выход': [...lostSent, [ord(p(3), 'rejected'), 60, 0], [wait, 60, 0], [off(x(1), 40), 60, 0], [sent(x(2)), 60, 0], [ord(x(2), 'rejected'), 60, 0], [wait, 60, 0]],
  '4г новый стоп без ответа, затем unknown': [...lostSent, [wait, 60, 0], [off(x(1), 40), 60, 0], [ord(p(3), 'unknown'), 60, 0], [wait, 60, 0]],
  '4д выход unknown ДО снятия стопа': [...swapped, [ord(x(1), 'unknown'), 60, 60], [off(p(2), 0), 60, 0], [wait, 60, 0], [ord(x(1), 'accepted', { reconciled: true, remaining: 60 }), 60, 0]],
  '4е неизвестен сам стоп, потом подтверждено снятие': [...swapped, [ord(p(2), 'unknown'), 60, 0], [wait, 60, 0], [off(p(2), 0), 60, 0]],
  '4ж выход исполнился, пока новый стоп в пути': [...lostSent, [fill(x(1), 60, 't3'), 0, 0], [ord(p(3), 'accepted'), 0, 0]],
  '4з новый стоп принят, потом снят': [...lostSent, [ord(p(3), 'accepted'), 60, 60], [off(p(3), 0), 60, 0], [wait, 60, 0]],
  '4и выход добрал 20, новый стоп отклонён': [...lostSent, [fill(x(1), 20, 't3'), 40, 0], [ord(p(3), 'rejected'), 40, 0], [wait, 40, 0]],
};

// Одни и те же два факта в разном порядке, затем одинаковое продолжение.
const unknownExit = ord(x(1), 'unknown'), noStop = off(p(2), 0);
const ORDERS = { 'выход, потом стоп': [[unknownExit, 60, 60], [noStop, 60, 0]], 'стоп, потом выход': [[noStop, 60, 0], [unknownExit, 60, 0]] };
const reconciled = remaining => ord(x(1), 'accepted', { reconciled: true, remaining });
const NEXT = {
  'стоп принят, выход сверен': [[sent(p(3)), 60, 0], [ord(p(3), 'accepted'), 60, 60], [reconciled(60), 60, 60]],
  'стоп отклонён, выход ещё неизвестен': [[sent(p(3)), 60, 0], [ord(p(3), 'rejected'), 60, 0], [wait, 60, 0]],
  'стоп тоже unknown': [[sent(p(3)), 60, 0], [ord(p(3), 'unknown'), 60, 0], [wait, 60, 0]],
  'выход успел добрать 20 до отправки стопа': [[fill(x(1), 20, 't3'), 40, 0]],
  'выход успел добрать 20 после отправки стопа': [[sent(p(3)), 60, 0], [fill(x(1), 20, 't3'), 40, 0], [ord(p(3), 'accepted'), 40, 40], [reconciled(40), 40, 40]],
  'выход исполнился целиком, стоп ещё в пути': [[sent(p(3)), 60, 0], [fill(x(1), 60, 't3'), 0, 0], [off(p(3), 0), 0, 0]],
};

const say = e => [e.type, e.order ?? e.command, e.status, e.qty, e.filled !== undefined && `filled=${e.filled}`].filter(Boolean).join(' ');

function run(steps, side) {
  const plan = { permit: 'X', side, entry: 1000, stop: 1000 - 10 * side, qty: 100, feePpm: 0, protectMs: 1000, priceScale: 1, qtyScale: 1, requireTradeId: true };
  let s = L.create(plan), t = 0, alarms = 0, repairs = 0;
  const feed = ({ dt = 1, ...e }) => {
    t += dt;
    s = L.step(s, { id: `q${t}`, t, ...e, ...(e.type === 'fill' && { price: e.order === E ? 1000 : plan.stop }) }).state;
  };
  head.forEach(feed);
  const rows = [], broken = [];
  for (const [e, pos, stop] of steps) {
    const failed = s.failed;
    try { feed(e); } catch (err) { broken.push(`ход прерван (${err.message}): ${say(e)}`); break; }   // например, стоп не был предложен
    const r = L.report(s), q = L.pending(s), send = q.send.map(c => `${c.id}=${c.qty ?? '-'}`);
    const row = { event: say(e), exchange: [pos, stop], module: [r.position === null ? null : r.position * side, r.protected], status: r.status,
      send, query: q.query, review: !!q.review, alarms: r.alarms.slice(alarms).map(a => a.code) };
    alarms = r.alarms.length;
    rows.push(row);
    const bad = why => broken.push(`${why}: ${row.event}`);
    const unknown = kind => s.orders.some(o => o.kind === kind && o.status === 'unknown' && o.total === null);
    if (failed && e.type === 'sent' && e.command.includes('protect')) repairs++;
    if (r.protected > stop) bad('ложная защита');
    if (pos > stop && !send.length && !q.query.length) bad('без стопа, pending пуст');
    if (unknown('exit') && pos && r.protected) bad('защита подтверждена при неизвестном выходе');
    if (unknown('protect') && pos && (send.length || !q.query.some(id => id.includes('protect')))) bad('стоп неизвестен, но вопроса нет или есть отправка');
    if (repairs > 1) bad('вторая попытка нового стопа');
    if (!same(L.pending(L.restore(L.dump(s), plan)), q)) bad('перезапуск изменил pending');
  }
  return { rows, broken };
}

function all() {
  const scenarios = {}, orders = {}, broken = [];
  const both = (name, steps) => {
    const a = run(steps, 1), b = run(steps, -1);
    broken.push(...a.broken.map(w => `${name} · ${w}`));
    if (!same(a, b)) broken.push(`${name} · лонг и шорт различаются`);
    return a.rows;
  };
  for (const [name, steps] of Object.entries(SCENARIOS)) scenarios[name] = both(name, steps).slice(name[0] === '4' ? swapped.length : 0);
  for (const [name, next] of Object.entries({ 'сразу после двух сообщений': [], ...NEXT })) {
    const [a, b] = Object.entries(ORDERS).map(([o, two]) => both(`${o} · ${name}`, [...swapped, ...two, ...next]).slice(swapped.length));
    const facts = rows => rows.slice(1).map(({ event, alarms, ...r }) => r);        // с момента, когда известны оба факта
    const equal = same(facts(a), facts(b));
    if (!equal) broken.push(`порядок сообщений меняет ответ · ${name}`);
    orders[name] = { equal, 'выход, потом стоп': a, 'стоп, потом выход': b };
  }
  return { scenarios, orders, broken };
}

const r = all(), args = process.argv;
if (args.includes('--json')) console.log(JSON.stringify(r, null, 1).replace(/\[\s+([^[\]{}]*?)\s+\]/g, (_, m) => `[${m.replace(/\s*\n\s*/g, ' ')}]`));
else {
  const line = w => console.log(`  ${w.event.padEnd(36)} биржа ${w.exchange.join('/')} модуль ${w.module.join('/')} ${w.status} | send ${w.send.join() || '-'} query ${w.query.join() || '-'}${w.review ? ' +сверка' : ''} | ${w.alarms.join() || '-'}`);
  for (const [k, v] of Object.entries(r.scenarios)) { console.log(`\n${k}`); v.forEach(line); }
  for (const [k, v] of Object.entries(r.orders)) {
    console.log(`\nДва порядка · ${k}: ${v.equal ? 'ответ одинаков' : 'ОТВЕТ РАЗНЫЙ'}`);
    (v.equal ? [v['выход, потом стоп']] : [v['выход, потом стоп'], v['стоп, потом выход']]).forEach((rows, i) => { if (i) console.log('  --'); rows.forEach(line); });
  }
  console.log(`\nсценариев ${Object.keys(r.scenarios).length}, сравнений порядка ${Object.keys(r.orders).length}, нарушений ${r.broken.length}`);
  r.broken.forEach(b => console.log(`  ${b}`));
}
if (args.includes('--check') && r.broken.length) process.exitCode = 1;
