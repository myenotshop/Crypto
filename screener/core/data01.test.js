'use strict';
// node --test data01.test.js — временная папка, без сети.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs'), path = require('node:path'), os = require('node:os');
const {load, study} = require('./backtest.js');
const Q = 900000, T = Date.UTC(2024, 0, 1);

function files(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'data01-'));
  t.after(() => fs.rmSync(dir, {recursive:true, force:true}));
  const put = (file, data) => fs.writeFileSync(path.join(dir, file), JSON.stringify(data));
  const rows = Array.from({length:8}, (_, i) => [T+i*Q, 2, 3, 1, 2, 0.49]);
  return {
    source: extra => put('X.json', {symbol:'X', rows, funding:[], ...extra}),
    check: ended => put('check.jsonl', {symbol:'X', ended}),
    read: () => load(dir)[0],
    rows,
  };
}

test('ended в файле инструмента без отчёта не закрывает позицию', t => {
  const f = files(t);
  let seed = 7, price = 50000;
  const next = n => (seed = seed*48271 % 2147483647) % n;
  const rows = Array.from({length:2883}, (_, i) => {
    const o = price, c = price += next(401)-200;
    return [T+i*Q, o, Math.max(o,c)+next(90), Math.min(o,c)-next(90), c, 1];
  });
  const run = () => study({tf:'1h', width:1}, [f.read()]);
  f.source({rows});
  const live = run();
  assert.equal(live.open, 1);
  const ended = rows.at(-1)[0]+Q;
  f.source({rows, ended});
  const injected = run();
  assert.equal(injected.open, 1);
  assert.deepEqual(injected, live);
  assert.equal(f.read().ended, undefined);
  f.check(ended);
  assert.equal(run().delisted.trades, 1);
});

test('только check.jsonl определяет конец в интервале (последнее начало, конец]', t => {
  const f = files(t), end = T + 8*Q;
  f.source({ended:end});
  for (const at of [null, end-Q+1, end-1, end]) {
    f.check(at);
    assert.equal(f.read().ended, at);
  }
  for (const at of [false, end-Q, end+1, String(end)]) {
    f.check(at);
    assert.throws(f.read);
  }
});

test('бэктест отклоняет повреждённый оборот или ставку до расчёта', t => {
  const f = files(t);
  for (const value of [false, null, '1', -1]) {
    const rows = f.rows.map(r => r.slice());
    rows[2][5] = value;
    f.source({rows});
    assert.throws(f.read);
  }
  for (const funding of [[[T, false]], [[T, null]], [[T, '0.1']], [[T, 1]], [[false, 0]], [[T, 0],[T, 0.01]]]) {
    f.source({funding});
    assert.throws(f.read);
  }
  f.source({funding:[[T, -0.001]]});
  assert.equal(f.read().rows[0][5], 0.49);
});
