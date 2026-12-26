import { openStore,pairs,markets,code,name,snapshot } from './store.mjs';
import { statfsSync,existsSync,realpathSync } from 'node:fs';
import { dirname } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import { execFileSync } from 'node:child_process';

process.umask(0o077);
const [file,mode,arg] = process.argv.slice(2);
const service=mode==='service';
if (!file || !service && (!['run','drop','backup'].includes(mode) ||
    (mode==='backup' ? !arg||!existsSync(file) : !/^\d+$/.test(arg)||Number(arg)<15||Number(arg)>86400)))
  throw Error('use run.sh DATABASE run|drop SECONDS (15..86400) or run.sh DATABASE backup NEW_DIRECTORY');
const store=openStore(file);
const {db,batch,log,holes,interest}=store;
if(mode==='backup') {
  console.log(JSON.stringify(await snapshot(db,arg)));
  db.close(); process.exit(0);
}

const urls={
  spot:['https://api.binance.com/api/v3/','wss://stream.binance.com:443/stream?streams='],
  um:['https://fapi.binance.com/fapi/v1/','wss://fstream.binance.com/market/stream?streams=']
};
const start=Date.now(), end=service?Infinity:start+Number(arg)*1000;
let lastOI=0, lastHealthy=start;
const sockets=new Map(), reconnects={spot:0,um:0}, clocks={}, events=new Map();
let stopped=false, queue=[], blockedUntil=0, cursor=0, oiCount=0, lastFlush=start;
const brief = e => String(e.message).slice(0,180);
function flush() {
  if(queue.length) {batch(queue);queue=[];}
  lastFlush=Date.now();
}
function stop() {
  if(stopped) return;
  stopped=true;
  for(const ws of sockets.values()) ws.close();
}
for(const sig of ['SIGINT','SIGTERM']) process.once(sig,stop);
async function rest(m,route) {
  if(Date.now()<blockedUntil) throw Error('REST paused');
  const r=await fetch(urls[m][0]+route,{signal:AbortSignal.timeout(8000),redirect:'error'});
  if(!r.ok) {
    if([403,451,418].includes(r.status)) {blockedUntil=Infinity;process.exitCode=service?78:2;console.error('REST stopped',r.status);stop();}
    if(r.status===429) blockedUntil=Date.now()+1000*Math.max(60,Number(r.headers.get('retry-after'))||0);
    throw Error('HTTP '+r.status);
  }
  return r.json();
}
async function clock(m) {
  const t=Date.now();
  try {
    const x=await rest(m,'time'), now=Date.now();
    if(!Number.isSafeInteger(x.serverTime)) throw Error('bad server time');
    const sample={rtt:now-t,offset:x.serverTime-(now+t)/2};
    if(!clocks[m]||sample.rtt<clocks[m].rtt) clocks[m]=sample;
    log('clock',JSON.stringify({m,...sample}));
  } catch(e){ log('clock_error',m+' '+brief(e)); }
}
async function poll(s) {
  let x;
  try {
    x=await rest('um','openInterest?symbol='+s);
    if(x.symbol!==s||!Number.isSafeInteger(x.time)||!(+x.openInterest>0)) throw Error('bad OI');
  } catch(e) {interest(s,Date.now(),null,brief(e));return;}
  interest(s,Date.now(),x); oiCount++;lastOI=Date.now();
}
async function recover() {
  const list=holes();
  if(!list.length||Date.now()<blockedUntil)return;
  const {k,lo,hi}=list[cursor++%list.length], [m,s]=name(k).split('/');
  const n=Math.min(1000,hi-lo+1);
  let rows;
  try {
    rows=await rest(m,'aggTrades?symbol='+s+'&fromId='+lo+'&limit='+n);
    if(!Array.isArray(rows)||!rows.length||rows[0].a!==lo) throw Error('missing first id '+lo);
  } catch(e){log('repair_error',name(k)+' '+brief(e));return;}
  const received=Date.now();
  flush();
  const count=batch(rows.filter(x=>x.a>=lo&&x.a<=hi).map(x=>({k,x,via:'rest',received})));
  log('repair',JSON.stringify([name(k),lo,count]));
}
async function listen(m) {
  let wait=1000;
  while(!stopped && Date.now()<end) {
    await new Promise(resolve=>{
      const ws=new WebSocket(urls[m][1]+pairs.map(s=>s.toLowerCase()+'@aggTrade').join('/'));
      sockets.set(m,ws);
      let seen=Date.now(), finished=false;
      const watchdog=setInterval(()=>{
        if(Date.now()-seen>20000){log('stale',m);ws.close();finish();}
      },1000);
      function finish(){
        if(finished)return;
        finished=true;clearInterval(watchdog);sockets.delete(m);resolve();
      }
      ws.onopen=()=>log('open',m);
      ws.onmessage=e=>{
        if(stopped||finished)return;
        const received=Date.now();
        const packet=JSON.parse(e.data),x=packet.data;
        if(x.e!=='aggTrade'||packet.stream!==x.s.toLowerCase()+'@aggTrade') throw Error('unexpected stream');
        const k=code(m,x.s);
        seen=received;wait=1000;
        events.set(k,received);
        queue.push({k,x,via:'ws',received});
        if(queue.length>=1000)flush();
      };
      ws.onerror=e=>{log('error',m+' '+e.message);finish();};
      ws.onclose=e=>{log('close',m+' '+e.code);finish();};
    });
    if(stopped)break;
    reconnects[m]++;
    await delay(Math.min(wait,Math.max(0,end-Date.now())));
    wait=Math.min(30000,wait*2);
  }
}
function stats(){
  const fs=statfsSync(dirname(realpathSync(file)));
  const free=fs.bavail*fs.bsize;
  const bytes=db.prepare('PRAGMA page_count').get().page_count*db.prepare('PRAGMA page_size').get().page_size;
  const silent=[...events].filter(([,at])=>Date.now()-at>60000).map(([k])=>name(k));
  log('health',JSON.stringify({free,bytes,rss:process.memoryUsage().rss,silent,series:events.size}));
  if(free<(service?5:1)*1024**3){process.exitCode=service?78:2;console.error('Disk reserve reached');stop();}
  if(service && !stopped){
    const now=Date.now();
    const stale=markets.filter((m,i)=>!pairs.some(s=>now-(events.get(code(m,s))||0)<90000));
    if(!stale.length)lastHealthy=now;
    if(now-start>90000 && (stale.length || silent.length || events.size!==12 || now-lastOI>90000 || holes().length))
      console.error('Degraded',JSON.stringify({stale,silent,series:events.size,gaps:holes().length,lastOI}));
    if(now-lastHealthy>240000 && now>=blockedUntil){process.exitCode=1;stop();}
    if(process.env.NOTIFY_SOCKET && !stopped)
      execFileSync('/usr/bin/systemd-notify',['WATCHDOG=1','STATUS='+events.size+' series, '+holes().length+' gaps, '+Math.floor(free/1048576)+' MiB free'],{timeout:5000});
  }
  return {free,bytes};
}
log('start',mode);
stats();
const tasks=stopped?[]:markets.map(listen);
let jobs=[],busy=false, nextOI=start,nextClock=start,nextStats=start+60000,nextRepair=start;
let dropAt=mode==='drop'?start+Math.floor((end-start)/3):Infinity;
while(!stopped && Date.now()<end) {
  const now=Date.now();
  if(now-lastFlush>=500) flush();
  if(now>=dropAt) {
    log('test','forced disconnect');dropAt=Infinity;
    for(const ws of sockets.values())ws.close();
  }
  if(now>=nextClock){jobs.push(...markets.map(clock));nextClock=now+(now-start<30000?10000:60000);}
  if(now>=nextOI){jobs.push(...pairs.map(poll));nextOI=now+30000;}
  if(now>=nextStats){stats();nextStats=now+60000;}
  if(!busy && now>=nextRepair){
    busy=true;nextRepair=now+1250;
    jobs.push(recover().finally(()=>{busy=false;}));
  }
  if(jobs.length>90){await Promise.all(jobs);jobs=[];}
  await delay(100);
}
stop();flush();
await Promise.all(jobs);
await Promise.race([Promise.all(tasks),delay(2000)]);
// One final pass after a finite test. Retain all unresolved gaps for the next run.
for(let n=0;mode==='drop'&&n<12&&holes().length&&Date.now()>=blockedUntil;n++){
  await recover();if(holes().length)await delay(1100);
}
log('end',mode);
const storage=stats();
if(service){db.close();process.exit(process.exitCode||0);}
const flow=db.prepare(`SELECT k,count(*) AS n,sum(via='rest') AS repaired,
 round(sum(delta_usdt),2) AS observed_delta_usdt,
 round(avg(CASE WHEN via='ws' THEN received-t END),1) AS mean_raw_ms
 FROM flow WHERE received>=? GROUP BY k ORDER BY k`).all(start).map(r=>({...r,pair:name(r.k)}));
const oiSeries=db.prepare('SELECT count(distinct k) n FROM oi WHERE received>=? AND error IS NULL').get(start).n;
const missing=holes(), reconnected=mode!=='drop'||(reconnects.um>0 && reconnects.spot>0 &&
  [...events.values()].every(t=>t>start+Math.floor((end-start)/3)));
const ok=events.size===12 && oiSeries===6 && missing.length===0 && clocks.um && clocks.spot && reconnected;
console.log(JSON.stringify({start,end:Date.now(),storage,clocks,reconnects,oiCount,oiSeries,
 liveSeries:events.size,reconnected,missing,flow,rss:process.memoryUsage().rss,check:ok?'sample received':'incomplete'},null,2));
db.close();
process.exit(process.exitCode || (ok?0:2));
