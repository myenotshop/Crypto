'use strict';
// Artificial slow replies; count dispatched GET, not server-received packets.
// node chart-cancel-burst1180.cjs Enot-SYNTHETIC.html
const {sim,NOW,tick}=require('./chart-backoff1173.cjs');
let n=0,bad=0;const ck=(s,ok)=>{n++;if(!ok)bad++;console.log(ok?'PASS':'FAIL',s)};
const stop=h=>h.ids.swAuto.textContent==='Включить рынок';
const noPrice=h=>!h.ids.swPrice.textContent&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
async function burst(h,endpoint='time'){
 // two outstanding time requests; first cancellation may immediately replace the job.
 h.defer(endpoint);const p=h.click('Refresh');await tick();
 h.defer(endpoint);const q=h.click('Refresh');await tick();
 const base=h.calls.length;
 // third attempt cancels a second pending request less than one second later.
 await h.click('Refresh');
 return {p,q,base,async release(){h.release();h.release();await p;await q;await tick()}}
}
(async()=>{
 let h=sim(null);await tick();
 const b=await burst(h);ck('two pending time requests, one immediate replacement permitted',b.base===4);
 ck('second cancellation opens a quiet window before new GET',h.calls.length===b.base);
 for(let i=0;i<12;i++)await h.click('Refresh');
 h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();await h.click('Auto');await h.period('1m');await h.period('5m');
 ck('latest pair/interval and 12 Refresh remain queued during quiet window',h.calls.length===b.base&&noPrice(h));
 await b.release();
 ck('cancelled replies do not paint or dispatch old klines',h.calls.length===b.base&&noPrice(h));
 await h.advance(999);ck('no GET before threshold',h.calls.length===b.base);
 await h.advance(1);ck('one latest two-GET cycle at threshold',h.calls.length===b.base+2&&h.calls.at(-1).sym==='ETHUSDT'&&h.calls.at(-1).frame==='5m'&&/ETHUSDT/.test(h.ids.swPrice.textContent));
 await h.advance(10000);ck('normal next poll after the queued cycle',h.calls.length===b.base+4);
 for(const action of ['archive','pause','hide']){
  h=sim(null);await tick();const r=await burst(h);
  if(action==='archive')await h.click('Archive');
  if(action==='pause')await h.click('Auto');
  if(action==='hide')await h.hide(true);
  const expected=h.calls.length;await r.release();await h.advance(2000);
  ck(action+' cancels queued request and late replies',h.calls.length===expected&&noPrice(h));
  if(action==='archive')ck('archive source retained',/Архив/.test(h.ids.swMeta.textContent));
  if(action==='pause')ck('explicit pause stays off',stop(h));
  if(action==='hide'){await h.hide(false);ck('visible current cycle can resume safely',h.calls.length===expected+2)}
 }
 h=sim(null);await tick();const r=await burst(h);
 // An already dispatched reply contains an authoritative rate-limit response.
 h.mode({code:429,ra:'180'});await r.release();await h.advance(1000);
 ck('known refusal observed in discarded response blocks queued request',h.calls.length===r.base&&stop(h)&&noPrice(h));
 h=sim(null);await tick();const s=await burst(h);
 h.mode(null);await s.release();h.jumpWall(86400000);await h.click('Refresh');ck('forward wall jump cannot shorten local quiet window',h.calls.length===s.base);
 // klines already dispatched: count both GET, but never start another cycle in the quiet window.
 h=sim(null);await tick();const k=await burst(h,'klines');
 ck('klines burst starts only the two pending cycles',k.base===6&&h.calls.length===k.base);
 await h.period('1m');await h.period('5m');await k.release();
 ck('cancelled klines cannot commit behind newest selection',h.calls.length===k.base&&noPrice(h));
 await h.advance(1000);ck('klines burst latest interval loaded once',h.calls.length===k.base+2&&h.calls.at(-1).frame==='5m');
 // A one-shot queue is also cancellable; peer storage event must stop it before the timer fires.
 h=sim(null);await tick();await h.click('Auto');const m=await burst(h);
 ck('manual one-shot queued with auto off',stop(h)&&h.calls.length===m.base);
 const key='enot-radar-pause-v1:'+(NOW+180000),val=JSON.stringify({at:NOW,until:NOW+180000,http:429});
 h.store.set(key,val);await h.storage(key,val);
 ck('peer cancels manual queue and replaces quiet notice',stop(h)&&/Пауза до/.test(h.ids.swStatus.textContent)&&h.timers.size<=2);
 await m.release();await h.advance(2000);ck('manual one-shot no GET after peer pause',h.calls.length===m.base&&noPrice(h));
 console.log((n-bad)+'/'+n);if(bad)process.exitCode=2
})().catch(e=>{console.error(e);process.exitCode=1});
