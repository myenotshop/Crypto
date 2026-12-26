import { test } from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {openStore,code,signature,snapshot} from './store.mjs';

const row=(id,k=0,via='ws')=>({k,via,received:5000+id,x:{a:id,T:4000+id,p:'2.000',q:'3.5',m:id%2===0}});
function fixture(t){
  const s=openStore(':memory:');t.after(()=>s.db.close());return s;
}
test('IDs separate for markets and symbols, replay keeps original receipt', t=>{
  const s=fixture(t);
  assert.equal(s.batch([row(7),row(7,code('um','BTCUSDT')),row(7,1),row(7,0,'rest')]),3);
  assert.equal(s.db.prepare("SELECT count(*) n FROM trades WHERE via='ws'").get().n,3);
  assert.throws(()=>code('um','OTHER'));
});
test('gap split, shrinking from either side, closing out of order', t=>{
  const s=fixture(t);s.batch([row(1),row(7),row(4)]);
  assert.deepEqual(s.holes().map(x=>[x.lo,x.hi]),[[2,3],[5,6]]);
  s.batch([3,5,2,6].map(i=>row(i,0,'rest')));assert.deepEqual(s.holes(),[]);
});
test('duplicate with conflicting value rolls back an entire batch', t=>{
  const s=fixture(t);s.batch([row(1)]);const bad=row(1);bad.x.p='1';
  assert.throws(()=>s.batch([row(5),bad]),/conflicting/);
  assert.equal(signature(s.db)[0][0].n,1);assert.equal(s.holes().length,0);
});
test('invalid event rejected and missing OI remains null', t=>{
  const s=fixture(t); const bad=row(1);bad.x.q='NaN';
  assert.throws(()=>s.batch([bad]));
  s.interest('ETHUSDT',1234,null,'timeout');
  assert.equal(s.db.prepare('SELECT value FROM oi').get().value,null);
});
test('signed net taker turnover',t=>{
  const s=fixture(t);s.batch([row(1),row(2),row(3)]);
  assert.equal(s.db.prepare('SELECT sum(delta_usdt) v FROM flow').get().v,7);
});
test('restart, backfill, verified snapshot and refusal to overwrite',async t=>{
  const dir=mkdtempSync(join(tmpdir(),'enot-'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const file=join(dir,'a.sqlite'),copy=join(dir,'copy');
  const a=openStore(file);a.batch([row(1),row(3)]);a.db.close();
  const b=openStore(file);assert.equal(b.holes()[0].lo,2);
  b.batch([row(2,0,'rest'),row(3)]);assert.equal(b.holes().length,0);
  b.interest('ETHUSDT',111,{symbol:'ETHUSDT',time:110,openInterest:'3'});
  await snapshot(b.db,copy);await assert.rejects(snapshot(b.db,copy),/EEXIST/);
  const c=openStore(join(copy,'enot.sqlite'));assert.deepEqual(signature(c.db),signature(b.db));
  c.db.close();b.db.close();
});
