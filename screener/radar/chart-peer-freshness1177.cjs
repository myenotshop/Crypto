'use strict';
// Offline VM: artificial prices and manually delivered storage events; no real browser/network.
// node chart-peer-freshness1177.cjs Enot-SYNTHETIC.html
const {sim,NOW,tick}=require('./chart-backoff1173.cjs');
const prefix='enot-radar-pause-v1:';
let n=0,bad=0;
function check(s,ok){n++;if(!ok)bad++;console.log(ok?'PASS':'FAIL',s)}
const stopped=h=>h.ids.swAuto.textContent==='Включить рынок';
const noPrice=h=>!h.ids.swPrice.textContent&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
const active=h=>!stopped(h)&&!noPrice(h);
const record=(h,code,ms)=>{const key=ms===null?prefix+'unknown':prefix+(NOW+ms);
 const value=JSON.stringify(ms===null?{at:NOW,http:code,reason:'retry-after-unreadable-or-invalid'}:{at:NOW,until:NOW+ms,http:code});h.store.set(key,value);return [key,value]};
(async()=>{
 for(const [code,ms] of [[429,180000],[418,null],[503,60000]]){
  const h=sim(null);await tick();
  check(code+' healthy graph prior: current price and draft',active(h)&&h.calls.length===2);
  const meta=h.ids.swMeta.textContent;
  await h.advance(1000);await h.storage(...record(h,code,ms));
  check(code+' peer event immediately stops, clears live price and open candle',stopped(h)&&noPrice(h));
  check(code+' peer event keeps closed chart and source label',h.ids.swMeta.textContent===meta&&!!h.ids.swCanvas.innerHTML);
  check(code+' peer event displays honest paused state',/Нет свежих данных/.test(h.ids.swFeed.textContent)&&/Пауза|срок.*неизвестен/i.test(h.ids.swStatus.textContent));
  check(code+' no GET on notification',h.calls.length===2);
  await h.advance(10000);check(code+' no follow-up GET',h.calls.length===2);
  if(ms!==null){await h.advance(ms-11000);check(code+' no automatic resume after deadline',h.calls.length===2&&stopped(h));
   await h.click('Auto');check(code+' explicit resume after deadline',h.calls.length===4&&active(h))}
 }
 const h=sim(null);await tick();
 await h.storage('other','1');check('unrelated storage ignored',active(h));
 await h.storage(prefix+'0',null);check('deletion event ignored',active(h));
 await h.advance(1000);await h.storage(...record(h,503,500));check('expired pause event ignored',active(h));
 await h.click('Archive');const archive=h.ids.swMeta.textContent,feed=h.ids.swFeed.textContent;
 await h.storage(...record(h,429,180000));check('offline archive remains archive with no network',stopped(h)&&noPrice(h)&&h.ids.swMeta.textContent===archive&&h.ids.swFeed.textContent===feed&&h.calls.length===2);
 for(const events of [true,false]){
  const t=sim(null);await tick();t.defer('klines');const inFlight=t.click('Refresh');await tick();
  check('in-flight '+events+' old graph before hold',t.calls.length===4&&noPrice(t));
  const before=t.ids.swMeta.textContent,rec=record(t,429,180000);
  if(events)await t.storage(...rec);
  t.release();await inFlight;await tick();
  check('in-flight '+events+' no commit of new response after shared pause',stopped(t)&&noPrice(t)&&t.ids.swMeta.textContent===before);
  await t.advance(15000);check('in-flight '+events+' no new request after pause',t.calls.length===4);
 }
 console.log((n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
