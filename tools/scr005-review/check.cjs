// Run with Node.js and the pinned copy of SCR-001. No market data or network.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const src = path.resolve(process.argv[2] || 'screener/scr-core.js');
const bytes = fs.readFileSync(src);
const id = createHash('sha1').update('blob ' + bytes.length + '\0').update(bytes).digest('hex');
assert.equal(id, 'aea46db3c5c786591b4db118ecc34a42cea9a3a7', 'expected scr-core.js from 3fbe3683, Git blob, LF');
const {evaluate} = require(src);
const base = {
  symbol:'TESTUSDT', turnover24:'10000000', q5:'100000', prev12:Array(12).fill('50000'),
  open:'100', close:'100', high:'100.5', low:'99.5', complete:true,
  bid:'99.95', ask:'100.05', quoteAgeS:'5'
};
const cases = [
  ['equal',{},'active'],
  ['below_range',{high:'100.4999999999999999'},'narrow_range'],
  ['below_ratio',{prev12:Array(12).fill('50000.000000000001')},'normal_volume'],
  ['order_ratio_before_range',{prev12:Array(12).fill('50001'),high:'100'},'normal_volume'],
  ['below_5m',{q5:'99999.999999999999'},'low_5m'],
  ['below_day',{turnover24:'9999999.9999999999'},'low_24h'],
  ['median_even',{prev12:[...Array(6).fill('30000'),...Array(6).fill('70000')]},'active'],
  ['zero_median',{prev12:Array(12).fill('0')},'invalid'],
  ['missing',{complete:false},'gap'],
  ['old_quote',{quoteAgeS:'5.000001'},'stale'],
  ['wide',{ask:'100.050001'},'wide_spread'],
  ['no_quote',{bid:null,ask:null,quoteAgeS:null},'invalid'],
];
for (const [name, patch, expected] of cases) {
  const input = {...base,...patch};
  const {status} = evaluate(input);
  assert.equal(status, expected, name);
  console.log(JSON.stringify({name,input,status}));
}
