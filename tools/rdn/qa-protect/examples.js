'use strict';
/* HQ-PROTECT. Минимальные примеры, где учёт расходится с биржей. Без сети и записи файлов.
   node examples.js           таблица
   node examples.js --check   код 1, если A–E ещё расходятся с биржей незаметно (E: позиция 0) либо сломан один из ok1–ok4
   LEDGER=путь                проверить другую версию ledger.js с тем же интерфейсом */
const path = require('node:path');
const L = require(process.env.LEDGER ? path.resolve(process.env.LEDGER) : '../ledger.js');

const plan = { permit: 'X', side: 1, entry: 100, stop: 90, qty: 100, feePpm: 0, protectMs: 1000, priceScale: 1, qtyScale: 1 };
const E = 'X:entry', P = 'X:protect:1', P2 = 'X:protect:2';
const ok = { type: 'confirmed' }, late = { type: 'time', t: 99999 };
const sent = command => ({ type: 'sent', command });
const ord = (order, status, more) => ({ type: 'order', order, status, ...more });
const fill = (order, qty, price, id) => ({ type: 'fill', order, qty, price, ...(id && { id }) });
const head = q => [ok, sent(E), fill(E, q, 100), sent(P), ord(P, 'accepted')];
const swap = [...head(40), fill(E, 60, 100), sent(P2)];

// truth = [позиция, действующая защита] на бирже; cut = сколько последних строк журнала потеряно.
const cases = [
  ['A', 'принятый стоп стал неизвестен, на бирже его нет', [...head(100), ord(P, 'unknown'), late], [100, 0]],
  ['B', 'вход исполнен на 100, дошло 40, затем unknown', [...head(40), ord(E, 'unknown')], [100, 40]],
  ['C', 'биржа подтвердила стоп 40 по 80', [...head(100), ord(P, 'accepted', { qty: 40, price: 80 })], [100, 40]],
  ['D', 'одна сделка пришла под двумя номерами', [...head(100), fill(P, 50, 90, 'ws-7'), fill(P, 50, 90, 'rest-7')], [50, 50]],
  ['E', '«не найдено» записано отказом, вход исполнился', [ok, sent(E), ord(E, 'rejected'), fill(E, 100, 100)], [100, 0]],
  ['F', 'снятие стопа было в потерянной строке журнала', [...head(100), ord(P, 'canceled')], [100, 0], 1],
  ['G', 'строка sent потеряна: вход предложен повторно', [ok, sent(E)], [0, 0], 1],
  ['H', 'повторный вход исполнен', [...head(100), fill(E, 100, 100)], [200, 100]],
  ['ok1', 'ответ на первый стоп потерян', head(100).slice(0, 4), [100, 0]],
  ['ok2', 'замена 40 -> 100 без ответа', swap, [100, 40]],
  ['ok3', 'старый стоп снят, новый неизвестен', [...swap, ord(P, 'canceled')], [100, 0]],
  ['ok4', 'ответы по старому стопу после нового', [...swap, ord(P2, 'accepted'), ord(P, 'accepted'), ord(P, 'canceled')], [100, 100]],
];

function run([name, note, events, truth, cut = 0]) {
  let s = L.create(plan);
  events.forEach((e, i) => { s = L.step(s, { id: `e${i}`, t: i + 1, ...e }).state; });
  const lines = L.dump(s).split('\n').slice(0, -1);
  s = L.restore(lines.slice(0, lines.length - cut).join('\n') + '\n', plan);   // перезапуск
  const r = L.report(s), p = L.pending(s);
  return { name, note, truth, status: r.status, ledger: [r.position, r.protected], alarms: r.alarms.map(a => a.code),
    send: p.send.map(c => c.id), query: p.query };
}

module.exports = { cases, run };
if (require.main === module) {
  let bad = 0;
  for (const c of cases) {
    const x = run(c), same = String(x.ledger) === String(x.truth);
    const silent = !same && !x.alarms.length && !x.query.length && x.status !== 'unreconciled';
    // В E тревога есть, но позиция 0 при настоящих 100 сама по себе опасна.
    const fail = 'ABCD'.includes(x.name) && silent || x.name === 'E' && x.ledger[0] === 0 || x.name.startsWith('ok') && !same;
    if (fail) bad++;
    console.log(`${x.name.padEnd(3)} ${(fail ? 'РАСХОДИТСЯ' : 'FGH'.includes(x.name) ? 'справка' : '-').padEnd(10)} биржа ${x.truth.join('/')} модуль ${x.ledger.join('/')} ${x.status}`,
      `тревоги ${x.alarms.join() || '-'} send ${x.send.join() || '-'} query ${x.query.join() || '-'} | ${x.note}`);
  }
  if (process.argv.includes('--check') && bad) { console.log(`расходится: ${bad} из 9`); process.exitCode = 1; }
}
