'use strict';
const test=require('node:test'), assert=require('node:assert/strict');
const L=require('./ledger'),{evaluate}=require('./exit-policy');
const {scenario,run}=require('./compare-exit');
for(const side of [1,-1]){
  const base=scenario(side),changed=scenario(side,40,10);
  function verdict(x,mode='A',approval=x.approval,now=150){
    return evaluate(x.state,x.scope,x.packets,now,mode,approval);
  }
  const bothHold=x=>{
    for(const mode of ['A','B']){
      const v=verdict(x,mode);
      assert.deepEqual([v.decision,v.blockNew,v.alert],['hold',true,true]);
    }
  };
  test('late execution invalidates old size and human approval '+side,()=>{
    assert.equal(verdict(base).qty,60);
    assert.equal(verdict(changed).qty,50);
    assert.equal(verdict(changed,'B',base.approval).decision,'hold');
    assert.equal(verdict(changed,'B').qty,50);
    bothHold({...base,packets:changed.packets});
    bothHold({...changed,packets:base.packets});
    bothHold({...base,state:base.beforeCancel});
    bothHold(scenario(side,40,60));
  });
  test('no implicit policy, no stale approval '+side,()=>{
    assert.equal(verdict(base,'none').decision,'hold');
    for(const change of [{confirmed:false},{account:'wrong'},{instrument:'XYZ'},
      {incident:'previous'},{cycle:'old'},{permit:'wrong'},{version:'v0'},{qty:100},{side},
      {id:'other'},{until:149},{token:'reused'},{at:110},{at:160}]){
      assert.equal(verdict(base,'B',{...base.approval,...change}).decision,'hold');
    }
    assert.equal(verdict(base,'A',null,351).decision,'hold');
    bothHold({...base,scope:{...base.scope,modelReduceOnly:false}});
  });
  test('mismatched cut, open prior order, absent trade, nonterminal repair '+side,()=>{
    for(const repair of ['silent','unknown','accepted'])bothHold(scenario(side,40,0,repair));
    for(const mutate of [
      p=>p.pop(),p=>p[0].version='old',p=>p[1].asOf=101,p=>p[1].received=160,
      p=>p[1].complete=false,p=>p[2].cycle='old cycle',p=>p[0].data.pop(),
      p=>p[0].data[2].final=false,p=>p[0].data[2].status='accepted',
      p=>delete p[0].data[2].filled,p=>p[0].data[4].reduceOnly=false,
      p=>p[1].data.pop(),p=>p[1].data[0].price=101,
      p=>p[1].data[1]=p[1].data[0],p=>p[2].data=0,p=>p[2].data=-side*60
    ]){const x=structuredClone(base); mutate(x.packets);bothHold(x);}
  });
  test('in-flight, missing evidence, consumed consent and contradictory response '+side,()=>{
    for(const patch of [{outboundPending:1},{outboundPending:undefined},{reserved:true},
      {reserved:undefined},{routeFrozen:false},{routeFrozen:undefined}]){
      bothHold({...base,scope:{...base.scope,...patch}});
    }
    assert.equal(verdict({...base,scope:{...base.scope,unusedApproval:null}},'B').decision,'hold');
    for(const event of [{type:'order',order:'P:protect:3',status:'accepted'},
                        {type:'sent',command:'P:exit:1'}]){
      const state=L.step(base.state,{t:19,id:'again',...event}).state;
      bothHold({...base,state});
    }
  });
  test('restart after recorded intent does not repeat '+side,()=>{
    const v=verdict(base);
    const s=L.step(base.state,{t:150,type:'sent',id:'one',command:v.id}).state;
    bothHold({...base,state:L.restore(L.dump(s),s.plan)});
  });
}
test('paired grid does not misclassify late or partial outcomes',()=>{
  const rows=run();
  assert.equal(rows.length,384);
  assert.equal(rows.filter(x=>x.a.status==='closed').length,96);
  assert.equal(rows.filter(x=>x.b.status==='closed').length,72);
  for(const {delay,outcome,a,b} of rows){
    if(outcome==='filled' && delay!==null)assert.equal(b.exposureMs-a.exposureMs,delay);
    if(outcome!=='filled')assert.ok(a.remaining>0 && b.remaining>0);
  }
});
