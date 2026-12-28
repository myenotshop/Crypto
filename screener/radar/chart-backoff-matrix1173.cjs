'use strict';
// Independent interleaving/property check on the exact new candidate's HTML.
// node chart-backoff-matrix1173.cjs Enot.html. All transport is mocked in the shared VM harness.
const {sim,NOW,tick}=require('./chart-backoff1173.cjs');
const A=require('node:assert/strict');
let count=0,bad=0,events=0;
const ck=(label,ok)=>{count++;if(!ok){bad++;console.log('FAIL',label)}};
const op=[
 async h=>h.click('Refresh'),
 async h=>{await h.hide(true);await h.hide(false)},
 async h=>h.period('1m'),
 async h=>{await h.click('Auto');await h.click('Auto')},
 async h=>{h.ids.swSymbol.value='SOL';h.ids.swSymbol.oninput();await h.click('Refresh')},
 async h=>h.click('Archive'),
 async h=>{h.jumpWall(86400000);await h.click('Refresh')},
 async h=>{h.jumpWall(-86400000);await h.hide(true);await h.hide(false)}
];
(async()=>{
 for(let a=0;a<op.length;a++)for(let b=0;b<op.length;b++){
  const h=sim({code:503});await tick();await h.advance(3000);await op[a](h);events++;
  ck('first action '+a+'/'+b,h.calls.length===1);
  await h.advance(6000);await op[b](h);events++;
  ck('second action '+a+'/'+b,h.calls.length===1);
  await h.advance(10999);ck('all actions before deadline '+a+'/'+b,h.calls.length===1);
  await h.advance(1);ck('at deadline at most one next GET '+a+'/'+b,h.calls.length<=2);
 }
 // Keep one rate-limit guard per storage origin across active instances and restart.
 for(const code of [418,429])for(const ra of [null,'garbage','9999999999999999999999999']){
  const map=new Map(),a=sim(null,map);await tick();A.equal(a.calls.length,2);
  const b=sim({code,ra},map);await tick();
  ck('first response '+code+' '+ra,b.calls.length===1);
  await a.advance(10000);ck('active peer next auto cycle locally blocked '+code+' '+ra,a.calls.length===2);
  await a.click('Refresh');await b.advance(6*60*60*1000);await b.click('Auto');
  ck('shared unresolved wait stays active after six hours '+code+' '+ra,a.calls.length===2&&b.calls.length===1);
  const c=sim(null,map,NOW+24*60*60*1000);await tick();await c.click('Refresh');
  ck('reload after 24 hours cannot infer permission '+code+' '+ra,c.calls.length===0);
  // New finite records may coexist but cannot shorten or replace the unknown marker.
  const at=NOW+3600000,until=at+180000;
  map.set('enot-radar-pause-v1:'+until,JSON.stringify({at,until,http:429}));
  const d=sim(null,map,at);await tick();await d.advance(181000);await d.click('Auto');
  ck('finite record does not shorten unresolved wait '+code+' '+ra,d.calls.length===0);
 }
 // Known finite header retains ordinary allowed recovery after the actual wall-clock due time.
 for(const delta of [0,60,180,300]) {
  const h=sim({code:429,ra:String(delta)});await tick();const wait=Math.max(120,delta)*1000;
  await h.advance(wait-1);h.mode(null);await h.click('Auto');
  ck('known '+delta+' blocked until floor/deadline',h.calls.length===1);
  await h.advance(1);await h.click('Auto');ck('known '+delta+' permits manual retry on threshold',h.calls.length===3);
 }
 console.log('64 ordered pairs, '+events+' actions; '+(count-bad)+'/'+count+' assertions');
 if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
