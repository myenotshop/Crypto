'use strict';
// Independent VM integration of production-generated HTML; only artificial transport and clocks.
// node chart-retry-after1177.cjs Enot.html
const {sim,NOW,tick}=require('./chart-backoff1173.cjs');
let n=0,bad=0;
const ck=(label,ok)=>{n++;if(!ok)bad++;console.log(ok?'PASS':'FAIL',label)};
const off=h=>h.ids.swAuto.textContent==='Включить рынок';
const unknown=h=>/срок.*неизвестен/i.test(h.ids.swStatus.textContent);
const marker=h=>h.store.has('enot-radar-pause-v1:unknown');
const times=h=>h.calls.map(x=>x.t).join(',');
(async()=>{
 for(const header of ['60',new Date(NOW+60000).toUTCString()]){
  const h=sim({code:503,ra:header});await tick();
  ck('503 first request with '+header,h.calls.length===1);
  ck('503 honest next retry 60 s '+header,/60 с/.test(h.ids.swFeed.textContent));
  await h.advance(19000);await h.click('Refresh');await h.period('1m');await h.hide(true);await h.advance(40000);await h.hide(false);
  ck('503 header survives early controls/visibility '+header,h.calls.length===1);
  await h.advance(999);ck('503 no GET before 60s '+header,h.calls.length===1);
  await h.advance(1);ck('503 first retry at 60s '+header,times(h)==='0,60000');
 }
 const h=sim({code:503,ra:'2147484'});await tick();
 ck('long server deadline timer capped to signed JS timeout', [...h.timers.values()].every(t=>t.at-h.time()<=2147483647));
 await h.advance(2147483647);ck('long timer chunk not a premature retry',h.calls.length===1);
 await h.advance(352);ck('long deadline 1ms before due',h.calls.length===1);
 await h.advance(1);ck('long deadline exactly due',times(h)==='0,2147484000');
 for(const st of [418,429,503])for(const ra of ['soon 5 GMT','Tue, 28 Dec 2026 21:09:30 GMT','Mon, 31 Nov 2026 21:09:30 GMT','1.5','+60','60, 70','9999999999999999999999','']){
  const g=sim({code:st,ra});await tick();
  ck('invalid '+st+' '+JSON.stringify(ra)+' unknown hold/status',marker(g)&&off(g)&&unknown(g)&&g.calls.length===1);
  g.mode(null);await g.advance(181000);await g.click('Refresh');ck('invalid '+st+' '+JSON.stringify(ra)+' held after 181s',g.calls.length===1);
 }
 for(const st of [418,429]){
  for(const ra of ['130',new Date(NOW+130000).toUTCString()]){
   const g=sim({code:st,ra});await tick();
   ck('canonical '+st+' '+ra+' finite',!marker(g)&&off(g)&&[...g.store.values()].some(v=>JSON.parse(v).until===NOW+130000));
   g.mode(null);await g.advance(129999);await g.click('Auto');ck('canonical '+st+' not early',g.calls.length===1);
   await g.advance(1);await g.click('Auto');ck('canonical '+st+' at due',g.calls.length===3);
  }
  const g=sim({code:st,ra:'130'});await tick();g.mode(null);g.jumpWall(86400000);await g.click('Auto');await g.click('Refresh');
  ck('known '+st+' same-instance forward clock jump cannot shorten deadline',g.calls.length===1);
 }
 // Shared visible server deadline, including graph start in same storage on a new instance.
 const store=new Map(),a=sim({code:503,ra:'60'},store);await tick();a.mode(null);
 const b=sim(null,store,NOW+1000);await tick();ck('503 visible server deadline shared on restart',b.calls.length===0);
 await b.advance(58999);await b.click('Refresh');ck('503 visible server deadline blocks manual peer before due',b.calls.length===0);
 await b.advance(1);await b.click('Refresh');ck('503 peer can manually recover at due',b.calls.length===2);
 await a.advance(60000);ck('503 auto owner recovers at due',a.calls.length===3);
 // 503 without a readable header remains bounded LOCAL policy; never claim known deadline.
 const l=sim({code:503,ra:null});await tick();await l.advance(19999);ck('header not visible: no early local GET',l.calls.length===1);
 await l.advance(1);ck('header not visible: local 20s',times(l)==='0,20000');
 console.log((n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
