// Compare a small, manually read control sample with Binance and our chart calculations.
// Node 22+; place raw *public Binance* responses in DIR if checking offline.
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const a1=require('../a1/detect.js');
const charts=vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../records.js'),'utf8')+'\nWorkspace',{location:{pathname:'/check'}});
const end=Date.UTC(2026,11,22,21);
const sample={
 ETH:[[1,1520.18,1525.54,1519.73,1524.85,'10.63K'],
      [5,1522.86,1525.54,1518.78,1524.85,'32.17K'],
      [15,1517.69,1525.54,1509.59,1524.85,'109.96K'],
      [60,1481.82,1526.07,1478.10,1524.85,'542.35K']],
 BTC:[[1,46904.0,47074.8,46894.6,47044.7,'926'],
      [5,47038.2,47086.5,46850.2,47044.7,'2.82K'],
      [15,46734.6,47086.5,46522.5,47044.7,'9.97K'],
      [60,45424.8,47086.5,45405.5,47044.7,'40.48K']]
};
// Closes of five-minute OI candles for 20:45, 20:50, 20:55 UTC.
const oiClose={ETH:[2754187.271,2755641.818,2756745.678],BTC:[115393.373,115981.429,116044.083]};
async function source(symbol,n){
 const dir=process.argv[2];
 if(dir)return JSON.parse(fs.readFileSync(path.join(dir,symbol+n+'_tv.json'),'utf8'));
 const url='https://fapi.binance.com/'+(n==='oi'?
  'futures/data/openInterestHist?period=5m':'fapi/v1/klines?interval='+n)+
  '&symbol='+symbol+'USDT&startTime='+(end-3600000)+'&endTime='+(n==='oi'?end:end-1)+'&limit=60';
 const r=await fetch(url,{signal:AbortSignal.timeout(18000),credentials:'omit'});
 if(!r.ok)throw Error(symbol+' '+n+' HTTP '+r.status);
 return await r.json();
}
function rows(raw,n){
 const step=n*60000;
 assert.equal(raw.length,60/n);
 return raw.map((r,i)=>{
   assert.equal(r[0],end-3600000+i*step);assert.equal(r[6],r[0]+step-1);
   return [r[0],+r[1],+r[2],+r[3],+r[4],+r[7],+r[5]];
 });
}
async function check(s){
 const [raw,m15,h1,oi]=await Promise.all(['1m','15m','1h','oi'].map(k=>source(s,k)));
 const m=rows(raw,1),series=a1.series(rows(m15,15).map(r=>r.slice(0,6)));
 for(const [n,o,h,l,c,vol] of sample[s]){
   const slice=m.slice(-n),quantity=slice.reduce((a,r)=>a+Math.round(r[6]*1000),0)/1000;
   const a= n<15?charts.bars(m.map(r=>r.slice(1,6)),end,n+'m').at(-1):null;
   const bar=a?[a.t,a.o,a.h,a.l,a.c,a.v]:series[n].at(-1);
   assert.deepEqual(bar.slice(0,5),[end-n*60000,o,h,l,c]);
   const v=slice.reduce((a,r)=>a+r[5],0);
   assert(Math.abs(bar[5]-v)<.00001);
   assert.deepEqual([slice[0][1],Math.max(...slice.map(r=>r[2])),Math.min(...slice.map(r=>r[3])),slice.at(-1)[4]],[o,h,l,c]);
   if(n===60)assert.deepEqual(rows(h1,60)[0].slice(0,5),bar.slice(0,5));
   const display=vol.endsWith('K')?(quantity/1000).toFixed(2)+'K':quantity.toFixed(0);
   assert.equal(display,vol);
   console.log(s,n,'OHLC OK',c,quantity,vol,'quote',v.toFixed(5));
 }
 for(const [i,tv] of oiClose[s].entries()){
   const t=end-(2-i)*300000,ref=oi.find(r=>r.timestamp===t&&r.symbol===s+'USDT');
   if(!ref){console.log(s,t,'OI missing');continue}
   const v=Number(ref.sumOpenInterest);
   console.log(s,new Date(t).toISOString(),'OI',tv,v,(tv-v).toFixed(3),((tv/v-1)*100).toFixed(6)+'%');
 }
}
(async()=>{for(const s of ['ETH','BTC'])await check(s)})().catch(err=>{console.error(err);process.exitCode=1});
