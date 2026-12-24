'use strict';
/* Образец условий перед аварийным выходом, только для стенда. Ничего не отправляет и политику не выбирает.
   check(L, state, snapshot, now)                  вариант А: можно ли доверять предложению сейчас
   check(L, state, snapshot, now, approval, used)  вариант Б: то же и согласие именно на это состояние
   snapshot: {complete, asOf, position, openOrders, fills}, position со знаком, fills {id, order, qty, price} */
const MAX_AGE = 250;
const filled = o => o.fills.reduce((a, [q]) => a + q, 0);

// Отпечаток всего, что определяет объём. Согласие относится только к нему.
const basis = (L, s) => JSON.stringify([L.pending(s).send.map(c => [c.id, c.kind, c.side, c.qty]), s.orders.map(o => [o.id, o.status, o.total, o.fills])]);

function check(L, s, snap, now, approval, used) {
  const no = reason => ({ ok: false, reason });
  if (s.conflict || s.incomplete || s.legacy) return no('журнал противоречив или неполон');
  const entry = s.orders.find(o => o.kind === 'entry'), final = o => o.total !== null || o.status === 'rejected' || filled(o) === o.qty;
  if (!entry || !final(entry)) return no('вход ещё может исполниться');
  const wasSent = o => s.commands.some(c => c.id === o.id && c.sent);
  if (s.orders.some(o => wasSent(o) && !final(o))) return no('есть заявка без окончательного объёма');
  if (s.orders.some(o => o.total !== null && o.total !== filled(o))) return no('не все сделки получены');
  if (!snap || snap.complete !== true || snap.asOf < s.t || snap.asOf > now || now - snap.asOf > MAX_AGE) return no('снимок старый или неполный');
  if (snap.openOrders.length) return no('на бирже есть действующая заявка');
  const own = s.journal.filter(e => e.type === 'fill');
  if (own.length !== snap.fills.length || own.some(e => !snap.fills.some(f => f.id === e.id && f.order === e.order && f.qty === e.qty && f.price === e.price)))
    return no('сделки не совпали');
  const size = s.orders.reduce((a, o) => a + (o.kind === 'entry' ? 1 : -1) * filled(o), 0);
  if (snap.position !== s.plan.side * size) return no('позиция не совпала');
  if (!size) return no('уже закрыто');
  const stop = s.orders.filter(o => o.kind === 'protect').at(-1);
  if (!stop?.repair) return no('восстановление стопа не пробовали');
  const send = L.pending(s).send;
  if (send.length !== 1) return no('предложений не одно');
  const [c] = send;
  if (c.kind !== 'exit' || c.qty !== size || c.side !== -s.plan.side || c.reduceOnly !== true) return no('предложение не равно остатку');
  if (approval !== undefined) {
    if (!approval) return no('нет согласия');
    if (used?.has(approval.key)) return no('согласие уже использовано');
    if (now > approval.until) return no('срок согласия истёк');
    if (approval.basis !== basis(L, s)) return no('состояние изменилось после согласия');
  }
  return { ok: true, id: c.id, qty: c.qty };
}
module.exports = { check, basis, MAX_AGE };
