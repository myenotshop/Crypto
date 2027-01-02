'use strict';
const a=require('node:assert/strict'),test=require('node:test');
const {SCHEMA}=require('../residual/residual.cjs');
const {inspect}=require('./bridge.cjs');
function inputs(mode){
 const c={schema:SCHEMA.input,variants:[{id:'no'},{id:'yes'}],
  groups:[{id:'a',seen:false},{id:'b',seen:false},{id:'unrelated',seen:false}],
  observations:[{id:'p',group:'a',situation:'left',control:true},{id:'q',group:'b',situation:'right'},
                {id:'z',group:'unrelated',situation:'z'}],
  answers:{no:{p:0,q:0,z:0},yes:{p:1,q:1,z:1}}};
 const book=[{id:'p',origin:'a'.repeat(64),offset:5,question:1},{id:'q',origin:'a'.repeat(64),offset:6,question:1},
             {id:'z',origin:'b'.repeat(64),offset:30,question:1}];
 let win;
 if(['sameQuestion','otherQuestion'].includes(mode))book[1].offset=5;
 if(mode==='otherQuestion'){book[1].question=2;c.answers.no.p=1}
 if(mode==='overlap')win=[{id:'a',start:1,end:9,asset:'A'},{id:'b',start:5,end:10,asset:'A'},
                         {id:'unrelated',start:5,end:10,asset:'B'}];
 if(mode==='declared')c.groups[0].dependsOn=['b'];
 if(mode==='chain')c.groups.push({id:'v',dependsOn:['a','b'],seen:false});
 if(mode==='incomplete')book.pop();
 if(mode==='inside')c.observations[0].group='b';
 return [c,win,book];
}
test('Keep diagnostic counts separate from the claim of independent support across controls',()=>{
 for(const mode of ['unrelated','sameQuestion','otherQuestion','overlap','declared','chain','inside','incomplete']){
  const args=inputs(mode),before=structuredClone(args);
  const r=inspect(...args);
  a.deepEqual(args,before);
  a.equal(r.execution,false);a.equal(r.accepted,false);
  if(mode==='sameQuestion'){a.equal(r.report,null);a.equal(r.conflicts[0].leakage,true);continue}
  a.equal(r.report.controls.total,1);
  const isolated=mode==='unrelated'||mode==='incomplete';
  const n=mode==='incomplete'?0:isolated?2:1;
  a.deepEqual(r.report.distinguish.pairs.byFresh,{[n]:1},mode);
  a.deepEqual(r.controlContacts,isolated?[]:[{controls:['p'],ordinary:['q']}],mode);
  a.deepEqual(r.conflicts,[],mode);
  args[0].observations.reverse();args[0].groups.reverse();args[2].reverse();
  a.deepEqual(inspect(...args).controlContacts,r.controlContacts);
 }
});

test('Every 3-group link and control assignment, including transitive links',()=>{
 const edges=[[0,1],[0,2],[1,2]],ids=[0,1,2];
 let n=0;
 for(let graph=0;graph<8;graph++)for(let ctrl=0;ctrl<7;ctrl++)for(let seen=0;seen<8;seen++){
  const [c,,book]=inputs('unrelated');
  ids.forEach(i=>{
   c.groups[i].seen=!!(seen&(1<<i));
   c.groups[i].dependsOn=[];
   c.observations[i].control=!!(ctrl&(1<<i));
  });
  edges.forEach(([i,j],bit)=>{if(graph&(1<<bit))c.groups[i].dependsOn.push(c.groups[j].id)});
  // With three groups, any two distinct edges connect all three.
  const parts=graph===0?[[0],[1],[2]]:graph===1?[[0,1],[2]]:graph===2?[[0,2],[1]]:graph===4?[[1,2],[0]]:[[0,1,2]];
  const mixed=parts.filter(g=>g.some(i=>c.observations[i].control)&&g.some(i=>!c.observations[i].control));
  const fresh=parts.filter(g=>g.every(i=>!c.observations[i].control&&!c.groups[i].seen));
  const r=inspect(c,undefined,book);
  a.equal(r.controlContacts.length,mixed.length);
  a.deepEqual(r.report.distinguish.pairs.byFresh,{[fresh.length]:1});
  n++;
 }
 a.equal(n,448);
});

test('Controls sharing one address cannot turn two failures into two complete explanations',()=>{
 for(const reverse of [false,true])for(const label of ['m',' m '])for(const target of [undefined,0,1,2]){
  const ids=['u','v','p','q'],c={schema:SCHEMA.input,variants:[{id:'zero'},{id:'one'}],
   groups:ids.map(id=>({id,seen:false})),
   observations:ids.map((id,i)=>({id,group:id,situation:['k','m','k',label][i],
    ...(i<2?{value:i}:{control:true,...(target===undefined?{}:{value:target})})})),
   answers:{zero:{u:0,v:0,p:0,q:0},one:{u:1,v:1,p:1,q:1}}};
  const b=ids.map((id,i)=>({id,origin:'abcc'[i].repeat(64),offset:0,question:1}));
  if(reverse){b.reverse();c.groups.reverse();c.observations.reverse()}
  const r=inspect(c,undefined,b);
  a.equal(r.report.unexplained.variants.noRule,true);
  a.equal(r.report.unexplained.variants.explainAll,0);
  a.equal(r.report.repeats.conflicts,0);
  a.equal(r.report.repeats.fresh.confirmed,0);
  a.deepEqual(r.physicalDiagnostics.copies,[]);
  a.deepEqual(r.controlContacts,[{ordinary:['u','v'],controls:['p','q']}]);
  a.equal(r.physicalDiagnostics.control.length,1);
  a.equal(r.accepted,false);a.equal(r.execution,false);
 }
});

test('A different number on a control cannot remove an ordinary dispute or its own disclosed value',()=>{
 for(const alias of [false,true])for(const q of [1,2])for(const target of [undefined,0,2]){
  const ids=['u','v','p','q'],c={schema:SCHEMA.input,variants:[{id:'one'},{id:'two'}],
   groups:ids.map(id=>({id,seen:false})),
   observations:[{id:'u',group:'u',situation:'k',value:0},{id:'v',group:'v',situation:'k',value:1},
    {id:'p',group:'p',situation:alias?'m':'k',value:0},
    {id:'q',group:'q',situation:'k',control:true,...(target===undefined?{}:{value:target})}],
   answers:{one:{u:1,v:1,p:1,q:1},two:{u:2,v:2,p:2,q:2}}};
  const b=ids.map((id,i)=>({id,origin:'abac'[i].repeat(64),offset:7,question:i===3?q:1}));
  const r=inspect(c,undefined,b);
  a.deepEqual(r.withheldTargets,[]);a.equal(r.report.repeats.conflicts,1);
  a.equal(r.report.unexplained.variants.noRule,false);
  a.equal(r.report.controls.valued,+(target!==undefined&&!(q===1&&target===0)));
  a.ok(r.inputDiagnostics.gaps.some(g=>g.id==='C:k'));
  a.equal(r.report.repeats.fresh.confirmed,0);
  if(alias){
   b[1].question=2;
   const z=inspect(c,undefined,b);
   a.deepEqual(z.withheldTargets,['u','v']);
   a.equal(z.report.counts.valued,1);a.equal(z.report.unexplained.variants.noRule,true);
   // With q1 the retained alias p still identifies a disclosed 0 as a copy.
   const copy=q===1&&target===0;
   a.deepEqual(z.report.controls.copies,copy?['q']:[]);
   a.equal(z.report.controls.valued,+(target!==undefined&&!copy));
   a.deepEqual(z.physicalDiagnostics.copies,[]);
  }
 }
});

test('A diagnostic inside a real group cannot move a no-rule warning between groups',()=>{
 for(const mode of ['key','point','separate','repeat','overlap','chain','declared','leak','unrelated'])for(const reverse of [false,true]){
  const c={schema:SCHEMA.input,variants:[{id:'zero'},{id:'one'}],
   groups:['A','B','K','T'].map(id=>({id,seen:false})),
   observations:[{id:'u',group:'A',situation:'p',value:0},{id:'v',group:'B',situation:'q',value:1},
    {id:'d',group:mode==='separate'?'K':'B',situation:mode==='unrelated'?'k':'p',value:2,control:true}],
   answers:{zero:{u:0,v:0,d:0},one:{u:1,v:1,d:1}}};
  const book=c.observations.map(({id},i)=>({id,origin:'abc'[i].repeat(64),offset:1,question:1}));
  if(['point','leak','separate'].includes(mode)){book[2].origin=book[0].origin;book[2].question=mode==='leak'?1:2;c.observations[2].situation='k'}
  if(mode==='repeat'){book[1].origin=book[0].origin;book[1].question=2}
  if(mode==='declared')c.groups[0].dependsOn=['B'];
  if(mode==='chain')c.groups[3].dependsOn=['A','B'];
  const w=mode==='overlap'?c.groups.map(({id},i)=>({id,asset:i<2?'x':id,start:2,end:3})):undefined;
  if(reverse){book.reverse();c.groups.reverse();c.observations.reverse()}
  const r=inspect(c,w,book);
  a.equal(r.accepted,false);a.equal(r.execution,false);
  if(mode==='leak'){a.equal(r.report,null);a.ok(r.conflicts[0].leakage);continue}
  const actual=['declared','chain','overlap','repeat'].includes(mode);
  a.equal(r.report.unexplained.variants.noRule,true);
  a.equal(r.report.gaps.filter(g=>g.kind==='no-rule-cluster').length,+actual);
  a.equal(r.report.unexplained.byCluster.length,actual?1:2);
  a.equal(r.report.repeats.fresh.confirmed,['unrelated','separate'].includes(mode)?1:0);
  if(mode==='point'||mode==='key'){
   a.deepEqual(r.links,[{a:'A',b:'B',reason:mode==='point'?'same-point':'disputed-key',scope:'freshness'}]);
   a.deepEqual(r.controlContacts,[{controls:['d'],ordinary:['u','v']}]);
  }
  if(mode==='overlap'||mode==='repeat')a.ok(r.links.some(l=>!l.scope&&l.reason===(mode==='repeat'?'same-point':'overlap')));
 }
});

test('A mixed graph may have both a real repeat and a contact-only extension',()=>{
 const ids=['u','v','w','d'];
 const c={schema:SCHEMA.input,groups:ids.slice(0,3).map(id=>({id,seen:false})),
  observations:ids.map((id,i)=>({id,group:i===3?'w':id,control:i===3,situation:id,value:i%2})),
  variants:[{id:'zero'},{id:'one'}],answers:{zero:{u:0,v:0,w:0,d:0},one:{u:1,v:1,w:1,d:1}}};
 const b=ids.map((id,i)=>({id,origin:(i===2?'b':'a').repeat(64),offset:7,question:i+1}));
 const r=inspect(c,undefined,b);
 a.deepEqual(r.report.unexplained.byCluster.map(x=>x.variants.noRule),[true,false]);
 a.deepEqual(r.report.clusters.map(g=>g.groups),[['u','v'],['w']]);
 a.equal(r.report.repeats.fresh.confirmed,0);
 a.deepEqual(r.links,[{a:'u',b:'v',reason:'same-point'},{a:'u',b:'w',reason:'same-point',scope:'freshness'}]);
 a.deepEqual(r.controlContacts,[{controls:['d'],ordinary:['u','v','w']}]);
});
