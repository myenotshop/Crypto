'use strict';
// SCR-005 4e8d5bb transport grid. Feed bound packets to the pure filter,
// not the persistent claim (each historical cut is an independent probe).
const {World}=require('./cross-a'),{evaluate}=require('./exit-policy');
const assert=require('node:assert/strict');
function transport() {
  const out = { runs: 0, refused_by_ledger: 0, asked: 0, allowed_runs: 0, wrong: 0, hold: {} };
  let turn = 0;
  for (const side of [1, -1]) for (const early of [100, 50]) for (const stopFill of [0, 10]) for (const late of [0, 10]) for (const repair of ['rejected', 'canceled', 'silent']) {
    const tape = [['send', 'entry'], ['hit', 'entry', 'accepted'], ['hit', 'entry', 'fill', 70], ['hit', 'entry', 'fill', 30], ['send', 'protect1'], ['hit', 'protect1', 'accepted'], ['early'],
      ['send', 'exit1'], ['hit', 'exit1', 'accepted'], ['hit', 'exit1', 'fill', 40], ['send', 'protect2'], ['hit', 'protect2', 'accepted'], ['hit', 'protect1', 'canceled'],
      ...(stopFill ? [['hit', 'protect2', 'fill', stopFill]] : []), ['hit', 'protect2', 'canceled'], ['send', 'protect3'], ...(repair === 'canceled' ? [['hit', 'protect3', 'accepted']] : []),
      ...(repair === 'silent' ? [] : [['hit', 'protect3', repair]]), ...(late ? [['hit', 'exit1', 'fill', late]] : []), ['hit', 'exit1', 'canceled']];
    const msgs = tape.flatMap((x, i) => x[0] === 'hit' ? [i] : []), faults = [{}];
    for (const [a, i] of msgs.entries()) for (const f of ['потеря', 'опоздание']) { faults.push({ [i]: f }); for (const j of msgs.slice(a + 1)) for (const g of ['потеря', 'опоздание']) faults.push({ [i]: f, [j]: g }); }
    for (const fault of faults) {
      const symbol = turn % 2 ? 'ETHUSDT' : 'BTCUSDT', w = new World({ symbol, side, day: turn++ % 31 }), delayed = [], cuts = [];
      out.runs++;
      try {
        tape.forEach(([op, ...a], i) => {
          if (op === 'send') w.send(a[0]); else if (op === 'early') w.tell({ type: 'early_exit', qty: early });
          else { const m = w.hit(...a); w.now += 1; if (m && fault[i] === 'опоздание') delayed.push(m); else if (m && !fault[i]) w.tell(m); }
          cuts.push(w.packets(w.scope(), w.now + 1));
        });
        delayed.forEach(m => w.tell(m));
      } catch { out.refused_by_ledger++; continue; }
      cuts.push(w.packets());
      const live = [...w.orders.values()].some(o => o.status === 'accepted'), left = w.position() * side;
      let allowed = false;
      for (const packets of cuts) {
        const a = evaluate(w.s,w.scope({start:0}),packets,w.now+20,'A'); out.asked++;
        if (a.decision === 'simulate_once') { allowed = true; if (live || a.qty !== left || a.side !== -side) out.wrong++; }
        else if (packets === cuts.at(-1)) out.hold[a.reason] = (out.hold[a.reason] ?? 0) + 1;
      }
      if (allowed) out.allowed_runs++;
    }
  }
  return out;
}


const result=transport();
console.log(JSON.stringify(result,null,2));
assert.equal(result.runs,13984);
assert.equal(result.refused_by_ledger,0);
assert.equal(result.wrong,0);
assert.ok(result.allowed_runs>0);
