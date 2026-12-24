// Public STRKUSDT USD-M only. A closed segment has an end marker and a checksum.
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {createGzip} from 'node:zlib';
import {pipeline} from 'node:stream/promises';
import {setTimeout as sleep} from 'node:timers/promises';
import {join} from 'node:path';
process.umask(0o077);
const [dir,seconds,drop='0']=process.argv.slice(2);
if(!dir||!/^\d+$/.test(seconds)||seconds<30||seconds>86400||!/^\d+$/.test(drop)||+drop>=+seconds)throw Error('collect.mjs NEW_DIR seconds [disconnect_at_seconds]');
fs.mkdirSync(dir,{mode:0o700});
const symbol='STRKUSDT', start=Date.now(), deadline=start+1000*seconds;
const rest='https://fapi.binance.com/fapi/v1/',path='depth?symbol=STRKUSDT&limit=1000';
const routes={bar:'wss://fstream.binance.com/market/ws/strkusdt@kline_5m',top:'wss://fstream.binance.com/public/ws/strkusdt@depth20@100ms',depth:'wss://fstream.binance.com/public/ws/strkusdt@depth@100ms',trade:'wss://fstream.binance.com/market/ws/strkusdt@aggTrade'};
let stopping=false,cut=false,serial=0,failures=0,total=0,active,good=0;
for(const sig of ['SIGINT','SIGTERM'])process.once(sig,()=>{stopping=true;active?.('signal')});
const space=()=>{const d=fs.statfsSync(dir);return d.bavail*d.bsize>=8*2**30};
async function api(route){
 const r=await fetch(rest+route,{redirect:'error',signal:AbortSignal.timeout(16000)});
 if(!r.ok){
   if([403,418,429,451].includes(r.status)){stopping=true;process.exitCode=78}
   throw Error('HTTP '+r.status);
 }
 return r.text();
}
const meta=JSON.parse(await api('exchangeInfo')).symbols.find(x=>x.symbol===symbol);
if(meta?.status!=='TRADING'||meta.contractType!=='PERPETUAL'||meta.quoteAsset!=='USDT')throw Error('contract inactive');
const tick=meta.filters.find(x=>x.filterType==='PRICE_FILTER').tickSize,step=meta.filters.find(x=>x.filterType==='LOT_SIZE').stepSize;
if(+tick!==.00001||+step!==.1)throw Error('recheck STRK scales');
async function collect(){
 const begun=Date.now(),name=String(++serial).padStart(4,'0')+'.jsonl.gz',file=join(dir,name);
 const raw=createGzip({level:3}),out=fs.createWriteStream(file+'.part',{flags:'wx',mode:0o600});
 let problem,finish,closed=false,requested=false,anchored=false,bridge,previous,agg,lastTrade,dt=0,tt=0,queue=[],depths=0,trades=0;
 let lastTop=0,lastDepth=begun,lastTradeAt=begun,checkAt=begun+20000,checking=false;
 const sockets=[],end=new Promise(resolve=>{finish=resolve});
 const done=pipeline(raw,out).catch(e=>{problem=e;finish('io')});
 function stop(reason){if(!closed){closed=true;finish(reason)}}
 active=stop;
 const log=(kind,data)=>{
   const row=JSON.stringify([kind,Date.now(),process.hrtime.bigint().toString(),data])+'\n';
   if(raw.writableLength>4*1024*1024&&!closed)stop('backpressure');
   raw.write(row);
 };
 log('meta',{version:1,symbol,tick,step,routes,depthLimit:1000,price_scale:100000,quantity_scale:10});
 function apply(d){
   if(!anchored){
     if(d.u<bridge)return;
     if(d.U>bridge)throw Error('no_bridge');
     anchored=true;
   }else if(d.pu!==previous||d.u<=previous)throw Error('depth_gap');
   if(d.T<dt)throw Error('depth_time');
   previous=d.u;dt=d.T;depths++;
 }
 async function snapshot(initial){
   checking=true;
   try{
     const body=await api(path);if(closed)return;
     const s=JSON.parse(body);
     if(!Number.isSafeInteger(s.lastUpdateId)||!s.bids?.length||!s.asks?.length)throw Error('snapshot');
     log(initial?'snapshot':'check',body);
     if(initial){bridge=s.lastUpdateId;for(const d of queue)apply(d);queue=[]}
   }catch(e){stop(e.message)}finally{checking=false}
 }
 let sampling=false;
 async function clock(){
   if(sampling||closed||stopping)return;
   sampling=true;
   try{
     for(let sample=0;sample<3;sample++){
       if(sample)await sleep(1000);
       if(closed||stopping)return;
       const sent=Date.now(),started=performance.now();
       const remote=JSON.parse(await api('time')).serverTime,recv=Date.now();
       if(!Number.isSafeInteger(remote)||Math.abs(performance.now()-started-(recv-sent))>20)throw Error('clock_jump');
       if(!closed)log('clock',{sent,remote,recv,rtt:recv-sent,offset:remote-(sent+recv)/2,sample});
     }
   }catch(e){if(!closed){log('clock_error',String(e.message));if(stopping)stop(e.message)}}
   finally{sampling=false}
 }
 for(const [kind,url] of Object.entries(routes)){
   const s=new WebSocket(url);sockets.push(s);
   s.onerror=()=>stop(kind+'_error');s.onclose=()=>stop(kind+'_closed');
   s.onmessage=e=>{
     if(closed)return;
     try{
       const d=JSON.parse(e.data);
       if(d.s!==symbol||(kind!=='bar'&&!Number.isSafeInteger(d.T))||!Number.isSafeInteger(d.E))throw Error('bad_event');
       if(kind==='bar'){
         if(d.e!=='kline'||d.k.i!=='5m'||d.k.s!==symbol||d.k.T+1!==d.k.t+300000)throw Error('bad_bar');
         if(d.k.x===true)log('bar',e.data);
         return;
       }
       if(kind==='top'){
         if(d.e!=='depthUpdate'||!Number.isSafeInteger(d.u)||!d.b?.length||!d.a?.length)throw Error('top_format');
         if(d.T-lastTop>=1000){log('top',e.data);lastTop=d.T}
         return;
       }
       if(kind==='depth'){
         if(d.e!=='depthUpdate'||![d.U,d.u,d.pu].every(Number.isSafeInteger)||d.U>d.u||!Array.isArray(d.b)||!Array.isArray(d.a))throw Error('depth_format');
         if(bridge===undefined){
           if(queue.length>=1200)throw Error('buffer');
           queue.push(d);
         }else apply(d);
         lastDepth=Date.now();
       }else{
         if(d.e!=='aggTrade'||![d.a,d.f,d.l].every(Number.isSafeInteger)||d.f>d.l||typeof d.m!=='boolean')throw Error('trade_format');
         if(agg!==undefined&&(d.a!==agg+1||d.f!==lastTrade+1))throw Error('trade_gap');
         if(d.T<tt)throw Error('trade_time');
         agg=d.a;lastTrade=d.l;tt=d.T;trades++;lastTradeAt=Date.now();
       }
       log(kind,e.data);
       if(!requested&&queue.length&&sockets.every(x=>x.readyState===1)){requested=true;void snapshot(true);void clock()}
     }catch(err){stop(err.message)}
   };
 }
 const timer=setInterval(()=>{
   const t=Date.now();
   if(stopping||t>=deadline)return stop(stopping?'signal':'complete');
   if(!space()||total+out.bytesWritten>=2**30){stopping=true;process.exitCode=78;return stop('space_limit')}
   if(+drop&&!cut&&t-start>=1000*drop){cut=true;return stop('test_disconnect')}
   if(t-lastDepth>30000||t-lastTradeAt>120000)return stop('silence_resync');
   if(t-begun>=1200000)return stop('rotation');
   if(anchored&&!checking&&t>=checkAt){checkAt=t+60000;void snapshot(false);void clock()}
 },500);
 const reason=await end;closed=true;clearInterval(timer);active=null;
 for(const s of sockets){s.onmessage=s.onerror=s.onclose=null;try{s.close()}catch{}}
 log('end',{reason,depths,trades,anchored,dt,tt});
 raw.end();await done;if(problem)throw problem;
 const fd=fs.openSync(file+'.part','r');fs.fsyncSync(fd);fs.closeSync(fd);
 const hash=createHash('sha256');for await(const buf of fs.createReadStream(file+'.part'))hash.update(buf);
 const digest=hash.digest('hex');
 fs.renameSync(file+'.part',file);
 fs.writeFileSync(file+'.sha256',digest+'  '+name+'\n',{flag:'wx',flush:true});
 total+=out.bytesWritten;
 const result={name,begun,ended:Date.now(),reason,anchored,depths,trades,bytes:out.bytesWritten,digest};
 fs.appendFileSync(join(dir,'manifest.jsonl'),JSON.stringify(result)+'\n',{flush:true});
 console.log(JSON.stringify(result));
 if(anchored&&depths>1&&trades>0)good++;
 return reason;
}
while(!stopping&&Date.now()<deadline-10000){
 if(!space()){console.error('Free space below 8 GiB');process.exitCode=78;break}
 const reason=await collect();
 if(reason==='complete'||stopping)break;
 const planned=['test_disconnect','rotation'].includes(reason);
 failures=planned?0:failures+1;
 if(failures>=5){process.exitCode=2;break}
 await sleep(planned?500:Math.min(30000,2000*2**failures));
}
if(!good&&!process.exitCode)process.exitCode=2;
console.log(JSON.stringify({seconds:(Date.now()-start)/1000,total,good,maxRSSKiB:process.resourceUsage().maxRSS,cpu:process.cpuUsage()}));
