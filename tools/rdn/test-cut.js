'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const L=require('./ledger'),C=require('./safe-cut');
const plan={permit:'P',side:1,entry:100,stop:98,qty:100,feePpm:400,
  priceScale:1,qtyScale:1,protectMs:20};
const scope={cut:'cycle1',account:'demo',symbol:'ABC',host:'exchange',
  trigger:'last',start:100,maxAge:50};
const stop='P:protect:1', entry='P:entry';
const fill={order:entry,qty:100,id:'fill1',price:100};
const events=[{type:'confirmed'},{type:'sent',command:entry},{type:'fill',...fill},
  {type:'sent',command:stop},{type:'order',order:stop,status:'accepted'}];
const state=events.reduce((s,e,i)=>L.step(s,{t:i+1,id:String(i),...e}).state,L.create(plan));
const log=L.dump(state);
const order={id:stop,qty:100,remaining:100,side:-1,reduceOnly:true,price:98,status:'active'};
const packet=(kind,data,received)=>({...scope,permit:'P',complete:true,kind,data,
  received,version:'v5',asOf:100});
const parts=[packet('orders',[order],110),packet('trades',[fill],120),packet('position',100,115)];
function held(r){
  assert.deepEqual([r.status,r.position,r.protected,r.net,r.send,r.query.length],
    ['unverified',null,0,null,[],3]);
}
test('one coherent version regardless of arrival order, exact age boundary',()=>{
  for(const p of [parts,[...parts].reverse()]){
    const r=C.inspectParts(log,plan,scope,p,150);
    assert.deepEqual([r.status,r.asOf,r.age,r.protected],['verified_at_cut',100,50,100]);
    held(C.inspectParts(log,plan,scope,p,151));
    held(C.inspectParts(log,plan,scope,p,119));
  }
});
test('mixed and stale parts never combine into a positive answer',()=>{
  for(let i=0;i<3;i++) {
    const missing=parts.filter((_,j)=>i!==j);
    held(C.inspectParts(log,plan,scope,missing,125));
    for(const patch of [{asOf:99},{asOf:101},{received:99},{version:'v4'},{version:''},
      {cut:'cycle0'},{account:'wrong'},{symbol:'other'},{trigger:'mark'},{host:'local'},
      {complete:false},{permit:'other'},{kind:missing[0].kind}]){
      held(C.inspectParts(log,plan,scope,[...missing,{...parts[i],...patch}],125));
    }
  }
});
test('disk checkpoint, stale generation, dropped bytes, duplicated or deleted records',t=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-log-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  const {file,receipt}=C.save(dir,state);
  const check=(receiptArg=receipt)=>C.restart(file,receiptArg,plan,{...scope,latestEpoch:receipt.epoch},parts,125);
  assert.equal(check().status,'verified_at_cut');
  held(check(null));
  held(C.restart(file,receipt,plan,scope,parts,125));
  const next=C.save(dir,state);
  held(C.restart(file,receipt,plan,{...scope,latestEpoch:next.receipt.epoch},parts,125));
  held(check(C.save(dir,state).receipt));
  held(check({...receipt,events:2}));
  const lines=log.trimEnd().split('\n');
  for(let i=0;i<lines.length;i++){
    const missing=lines.filter((_,j)=>j!==i),duplicate=lines.slice();
    duplicate.splice(i,0,lines[i]);
    for(const rows of [missing,duplicate]){
      fs.writeFileSync(file,rows.join('\n')+'\n');
      held(check());
    }
  }
  for(let n=0;n<Buffer.byteLength(log);n++){
    fs.writeFileSync(file,Buffer.from(log).subarray(0,n));
    held(check());
  }
  fs.unlinkSync(file);held(check());
});
test('strict execution identity, same trade from two feeds and lost identifier',()=>{
  const p={...plan,requireTradeId:true};
  const initial=events.map(e=>e.type==='fill'?{...e,tradeId:e.id}:e);
  const state=initial.reduce((s,e,i)=>L.step(s,{t:i+1,id:String(i),...e}).state,L.create(p));
  const partial={type:'fill',order:stop,qty:50,price:98};
  const a=L.step(state,{...partial,t:6,id:'ws-7',tradeId:'t7'}).state;
  const b=L.step(L.restore(L.dump(a),p),{...partial,t:7,id:'rest-7',tradeId:'t7'}).state;
  assert.equal(L.report(b).position,50);
  const c=L.step(b,{...partial,t:8,id:'rest-8',tradeId:'t8'}).state;
  assert.equal(L.report(c).status,'closed');
  const bad=L.step(a,{...partial,t:8,id:'rest-7'}).state;
  const r=L.report(L.restore(L.dump(bad),p));
  assert.deepEqual([r.status,r.position,r.protected,r.net],['unreconciled',null,0,null]);
  assert.throws(()=>L.restore(L.dump(bad),plan));
});
test('incomplete journal cannot send or issue verdict, old format is read-only',()=>{
  const lines=log.trimEnd().split('\n');
  const torn=L.restore(lines.slice(0,2).join('\n')+'\n',plan);
  assert.deepEqual(L.pending(torn).send,[]);
  assert.equal(L.report(torn).status,'unreconciled');
  assert.deepEqual(L.step(torn,{id:'another',type:'confirmed',t:30}).commands,[]);
  const legacy=JSON.stringify({format:'rdn-ledger-1',plan})+'\n'+lines.slice(1).join('\n')+'\n';
  const old=L.restore(legacy,plan);
  assert.deepEqual(L.pending(old).send,[]);
  assert.equal(L.report(old).protected,0);
  assert.throws(()=>L.step(old,{id:'any',type:'time',t:30}));
  held(C.inspectParts(legacy,plan,scope,parts,125));
});
test('bad trade IDs are journaled as uncertainty even when the caller passes null or a number',()=>{
  const p={...plan,requireTradeId:true};
  const s=events.reduce((s,e,i)=>L.step(s,{t:i+1,id:String(i),...e,
    ...(e.type==='fill'?{tradeId:e.id}:{})}).state,L.create(p));
  for(const tradeId of [undefined,null,'',' ',' 42',0,42,false]){
    const a=L.step(s,{type:'fill',order:stop,t:6,id:'message',price:98,qty:10,tradeId}).state;
    const r=L.report(L.restore(L.dump(a),p));
    assert.deepEqual([r.position,r.protected,r.alarms.at(-1).code],[null,0,'missing_trade_id']);
  }
});
test('reused uncertainty event in the same millisecond invalidates protection',()=>{
  const u={id:'duplicate',type:'order',order:stop,status:'unknown',t:7};
  const a=L.step(state,u).state;
  const b=L.step(a,{id:'ok',type:'order',order:stop,status:'accepted',t:7,
    reconciled:true,remaining:100}).state;
  assert.equal(L.report(b).protected,100);
  const c=L.step(b,u).state;
  assert.equal(L.report(c).protected,0);
  assert.deepEqual(L.restore(L.dump(c),plan),c);
});
