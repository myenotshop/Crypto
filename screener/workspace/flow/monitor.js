// Short foreground test of the published feed. Node 22+, no credentials or saved ticks.
'use strict';
const start=require('./feed'),model=require('./model');
const seconds=Number(process.argv[2]||300);
if(!Number.isInteger(seconds)||seconds<65||seconds>1800)throw Error('Duration must be 65–1800 seconds.');
const began=Date.now(),iso=t=>new Date(t).toISOString();
const tests=['ETHUSDT','BTCUSDT'].map(symbol=>{
  let count=0,prev=null,pause=0,first=null,latest=null,oi=0,old=null;
  const io={fetch:globalThis.fetch,WebSocket:class extends WebSocket{
    constructor(url){super(url);this.addEventListener('message',event=>{
      const now=Date.now(),x=JSON.parse(event.data);
      if(prev!==null)pause=Math.max(pause,now-prev);
      prev=now;first??=x.a;latest=x.a;count++;
    })}
  }};
  const session=start(symbol,io,model);
  let full=0,stale=0,staleOI=0,rest=0,failures=0,seen=0,firstFull=null,ready=null;
  return {close:session.close,read(t){
    const f=session.frame(t),elapsed=Math.round((t-began)/1000);
    if(f.last&&f.last.t!==old){oi++;old=f.last.t}
    if(f.latest&&f.last)ready??=elapsed;
    if(f.complete)firstFull??=elapsed;
    if(t-began>=65000){
      seen++;full+=+f.complete;stale+=+f.stale;staleOI+=+f.staleOI;
      rest+=+f.polling;failures+=+!!(f.tapeError||f.oiError);
    }
    return {symbol,elapsed,ready,firstFull,count,first,latest,pause,oi,seen,full,stale,staleOI,rest,failures,
      gaps:f.gaps,skipped:f.skipped,invalid:f.invalid,clock:f.timing.clock?.rtt??null,validClock:f.timing.reliable,
      rawMedian:f.timing.raw50,rawP95:f.timing.raw95,ageOI:f.last?Math.round(f.exchangeNow-f.last.t):null,errors:[f.tapeError,f.oiError].filter(Boolean)};
  }};
});
console.log(iso(began),'start');
let step=0;
const loop=setInterval(()=>{
  const t=Date.now(),rows=tests.map(test=>test.read(t));step++;
  if(step%30===0||step===5||t-began>=seconds*1000)console.log(iso(t),JSON.stringify(rows));
  if(t-began>=seconds*1000){
    clearInterval(loop);for(const test of tests)test.close();
    if(rows.some(v=>!v.count||!v.oi||!v.seen||v.rest||v.failures||v.stale||v.staleOI||v.gaps||v.invalid||v.skipped))process.exitCode=1;
  }
},1000);
