'use strict';
// Synthetic replay. Do not use hidden truth to decide what to publish.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {tmpdir} = require('node:os');
const {join} = require('node:path');
const {open} = require('./learner.cjs');
const {watch} = require('./sentinel.cjs');
const {enroll, attach} = require('./custodian.cjs');
const N = 12;
const cases = [
  ['stable', false, 'late'], ['flip', true, 'late'], ['shared', true, 'late'],
  ['earlyFlip', true, 'early'],
  ['stableOldOnly', false, 'oldOnly'], ['flipOldOnly', true, 'oldOnly'],
  ['stableNone', false, 'none'], ['flipNone', true, 'none']
];

function scenario(start, d, [name, flip, schedule], path, drain) {
  let at = 0, newest = -1, verified = -1, freshVerdicts = 0;
  const sample = (size, split = 'probe') => {
    const id = 'e'+(++at);
    return {id, kind:'observe', skill:'step', split, family:id, x:{size}, available:at, at};
  };
  const original = e => Number(e.x.size > 48);
  const feedback = (e, y, source = 'judge') =>
    ({id:e.id, kind:'feedback', y, source, at:++at});
  const m = open(['size'], {features:['size'], sources:['teacher']});
  for (const size of [0, 32, 64, 96]) {
    const e = sample(size, 'learn');
    m.append(e);
    m.append(feedback(e,original(e),'teacher'));
  }
  const config = {text:m.save(), receipt:m.head(), skill:'step', judge:'judge', expires:1000};
  if (drain) config.backlog='drain';
  const g = watch(config);
  enroll(path,config);
  const db = attach(path,config);
  const history = [];
  function event(kind, e) {
    const out = g[kind](e);
    assert.deepEqual(db[kind](e), out);
    assert.deepEqual(db.status(), {state:g.state(), receipt:g.head()});
    history.push([e,out]);
    return out;
  }
  function ask(e) {
    newest = e.at;
    const out = event('ask',e);
    assert.equal(out.execution,false);
    if (out.state === 'quarantine') assert.equal(out.value,null);
    return out.value;
  }
  function verdict(e,y) {
    event('verify',feedback(e,y));
    verified = Math.max(verified,e.at); // Observation time, not receipt time.
  }
  const first = sample(5);
  assert.equal(ask(first),null);
  verdict(first,original(first));
  let old = sample(91);
  assert.equal(ask(old),null);
  if (start === 'visible') {
    verdict(old,original(old));
    old = sample(87);
    assert.equal(ask(old),1);
  }
  const rows = [], pending = [];
  function flush() {
    for (const e of pending) {
      verdict(e, original(e) ^ Number(flip && name !== 'shared'));
      freshVerdicts++;
    }
    pending.length = 0;
  }
  for (let i=0; i<N; i++) {
    if (i === d && schedule !== 'none') {
      verdict(old,original(old));
      if (schedule === 'early') flush();
    }
    // Shadow output filter. No change in logging or feedback, even for masked answers.
    const hold = newest > verified;
    const q = sample((i%2 ? 72 : 8) + Math.floor(i/2));
    const value = ask(q);
    rows.push({value, masked:hold ? null : value, truth:original(q) ^ Number(flip)});
    pending.push(q);
    if (i >= d && (schedule === 'late' || schedule === 'early')) flush();
  }
  const score = field => {
    const totals = {correct:0, wrong:0, abstain:0, firstError:null};
    for (const [i,row] of rows.entries()) {
      if (row[field] === null) totals.abstain++;
      else if (row[field] === row.truth) totals.correct++;
      else { totals.wrong++; totals.firstError ??= i+1; }
    }
    assert.equal(totals.correct + totals.wrong + totals.abstain,N);
    return totals;
  };
  return {result:{start,d,name,watch:score('value'),filtered:score('masked'),
    freshVerdicts,state:g.state()}, history};
}

function run(drain=false) {
  const dir = fs.mkdtempSync(join(tmpdir(),'old-verdict-'));
  const results = [];
  try {
    for (const start of ['calibration','visible']) for (const d of [0,1,3,7,11]) {
      const traces = new Map();
      for (const c of cases) {
        const {result,history} = scenario(start,d,c,join(dir,results.length+'.db'),drain);
        traces.set(c[0],history);
        results.push(result);
      }
      for (const [a,b] of [['stable','shared'],['stableOldOnly','flipOldOnly'],['stableNone','flipNone']])
        assert.deepEqual(traces.get(a),traces.get(b));
    }
    assert.equal(results.length,80);
    return results;
  } finally {
    fs.rmSync(dir,{recursive:true,force:true});
  }
}
if (require.main === module) console.log(JSON.stringify(run(process.argv.includes('--drain')),null,2));
module.exports = {run};
