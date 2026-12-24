// Standalone, read-only sample of REST response times. Not a retrospective
// correction. A single process may reuse its HTTP connections.
import {setTimeout as delay} from 'node:timers/promises';
import fs from 'node:fs';
const rows=[];
for(let i=0;i<6;i++){
  if(i)await delay(1000);
  const sent=Date.now(),start=performance.now();
  const r=await fetch('https://fapi.binance.com/fapi/v1/time',{redirect:'error',cache:'no-store',signal:AbortSignal.timeout(16000)});
  if(!r.ok)throw Error('HTTP '+r.status);
  const {serverTime:remote}=await r.json();
  const recv=Date.now(),elapsed=performance.now()-start;
  if(!Number.isSafeInteger(remote)||Math.abs(elapsed-(recv-sent))>20)throw Error('timestamp');
  rows.push({sent,recv,remote,rtt:recv-sent,min:remote-recv,max:remote-sent});
}
console.log(rows);
fs.writeFileSync(process.argv[2],JSON.stringify(rows,null,1)+'\n',{flag:'wx'});
