'use strict';
/* Прогон кода Людочки на готовых вопросах, свой адаптер.
   SRC=папка с auto-a.js, retry-a1.js, ledger.js, exit-policy.js   node run-a1.js вопросы.json [--json]
   Вопросы: n3.js --fixtures или ../retry-a1/retry.js --fixtures. Каждый случай получает свою базу SQLite во временном файле,
   поэтому перезапуск настоящий: база закрывается и открывается. Причина отмены передаётся в поле cancel события и записи заявки. */
const fs = require('node:fs'), os = require('node:os'), path = require('node:path');
const from = f => require(path.resolve(process.env.SRC, f)), L = from('ledger.js'), { open } = from('auto-a.js');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'n3-')), rows = [], connect = file => open(file, { simulatedRetry: 'A1' });
let key, db, file, first, log = [], spent = false, n = 0;
const replay = (plan, events) => events.reduce((s, e) => L.step(s, e).state, L.create(plan));
const cancelOf = o => o.cancel === undefined ? {} : { cancel: o.cancel };

for (const q of JSON.parse(fs.readFileSync(process.argv[2]))) {
  const { plan, journal, now, want } = q, { side, account, instrument, permit } = plan, tag = { account, instrument, permit, incident: q.incident ?? 'loss-1' };
  const id = `${q.name}/${instrument}/${side}`, prefix = q.prefix ?? 8;
  const record = (o, kind) => ({ ...tag, id: o.id, kind, side: kind === 'entry' ? side : -side, qty: 100, reduceOnly: kind !== 'entry', price: { entry: plan.entry, protect: plan.stop, exit: null }[kind],
    status: o.status, filled: o.filled, final: ['filled', 'canceled', 'rejected'].includes(o.status), ...cancelOf(o) });
  const deal = f => ({ ...tag, order: f.order, tradeId: f.tradeId, qty: f.qty, price: f.price });
  const setup = [record({ id: 'P:entry', status: 'filled', filled: 100 }, 'entry'), record({ id: 'P:protect:1', status: 'canceled', filled: 0 }, 'protect'), record({ id: 'P:protect:2', status: 'rejected', filled: 0 }, 'protect')];
  if (id !== key) {                                       // новая база: первая аварийная попытка бронируется кодом Людочки
    db?.close(); key = id; file = path.join(dir, `${++n}.db`); db = connect(file);
    const s = replay(plan, journal.slice(0, prefix)), t = s.t;
    const packets = (asOf, version) => [setup, journal.slice(0, prefix).filter(e => e.type === 'fill').map(deal), side * 100].map((data, i) => ({ ...tag, cycle: 'c1', kind: ['orders', 'fills', 'position'][i], data, asOf, received: asOf + 1, version, complete: true, instrumentWide: true, exclusive: true, foreignActivity: false }));
    db.enroll(tag, plan);
    db.observe(permit, 0, L.dump(s), { ...tag, cycle: 'c1', start: t, maxAge: 250, routeFrozen: true, reserved: false, modelReduceOnly: true, outboundPending: 0 }, packets(t + 1, 'one'));
    first = db.claim({ ...tag, now: t + 10, generation: 1, version: 'one', cycle: 'c1', recheck: packets(t + 4, 'two') });
    if (first.decision !== 'simulate_once') throw Error(`${q.name}: первая попытка не разрешена (${first.reason})`);
  }
  if (q.restarted) { db.close(); db = connect(file); }
  const cuts = q.snaps.map(p => {
    const list = p.orders ? p.orders.map(o => record(o, o.id.split(':')[1])) : [...setup, record({ id: q.first, ...p.first }, 'exit')];
    return { ...tag, version: `v${p.asOf}`, asOf: p.asOf, received: p.received, complete: true, instrumentWide: true, exclusive: !p.foreign, foreignActivity: p.foreign, frozen: true, outboundPending: 0, reduceOnlySupported: true,
      cancelRequests: q.requests ?? [], live: list.filter(o => !o.final), orders: list, fills: p.fills.map(deal), position: p.position };
  });
  const second = journal.findIndex(e => e.command === 'P:exit:2');       // вторая попытка живёт в базе, не в журнале первой
  let s, a;
  try { s = replay(plan, second < 0 ? journal : journal.slice(0, second)); } catch (e) { a = { reason: `журнал: ${e.message}` }; }
  a ??= db.retry({ ...tag, first: first.id, generation: 1, now, log: L.dump(s), firstCut: cuts[0], secondCut: cuts[1] }, 'A1');
  rows.push({ name: q.name, instrument, side, want, got: a.qty ?? 'ждать', reason: a.reason ?? 'A1', keeps_reason: s ? /"cancel":/.test(L.dump(s)) : null });
}
db.close(); fs.rmSync(dir, { recursive: true });
const diff = rows.filter(r => r.want !== r.got), group = f => [...new Map(diff.filter(f).map(r => [r.name, `${r.name}: надо ${r.want}, код ${r.got} (${r.reason})`])).values()];
const out = { questions: rows.length, same: rows.length - diff.length, danger: group(r => r.want === 'ждать' || r.got !== 'ждать'), needless_hold: group(r => r.want !== 'ждать' && r.got === 'ждать'), reason_kept_in_journal: rows.some(r => r.keeps_reason) };
console.log(process.argv.includes('--json') ? JSON.stringify(out, null, 1) : [`вопросов ${out.questions}, совпало ${out.same}, причина сохранена в журнале: ${out.reason_kept_in_journal ? 'да' : 'нет'}`, 'ОПАСНО:', ...out.danger.map(x => `  ${x}`), 'ЗРЯ ЖДЁТ:', ...out.needless_hold.map(x => `  ${x}`)].join('\n'));
if (out.danger.length || out.needless_hold.length) process.exitCode = 1;
