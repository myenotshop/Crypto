'use strict';
const fs=require('node:fs'),vm=require('node:vm'),a=require('node:assert/strict');
const M=60000,T=1798020000000;
const input=process.argv[2]?JSON.parse(fs.readFileSync(process.argv[2],'utf8')):{
  T,now:T+45000,
  tape:[{a:1,T:T-2,m:false,p:'10',q:'10'},{a:2,T:T-1,m:true,p:'10',q:'6'}],
  cvd:Array.from({length:15},(_,i)=>{const t=T+(i-15)*M;return [t,1,2,1,2,0,t+M-1,160,0,0,100]}),
  spot:[[T-5*M,1,2,1,2,0,T-1,100,0,0,30]],
  oi:[20,5,0].map((k,i)=>({symbol:'LINKUSDT',timestamp:T-k*M,sumOpenInterest:[100,103,500][i]}))};
const ctx={performance,SETTLE_MS:40000,Workspace:{validSymbol:s=>s==='LINKUSDT'},window:{planContext:()=>({clock:()=>input.now})},
 fetch:async(url,opt)=>{a.equal(opt.credentials,'omit');return {ok:true,json:()=>input[url.includes('aggTrades')?'tape':url.includes('openInterest')?'oi':url.includes('api.binance.com/api/')?'spot':'cvd']}}};
vm.runInNewContext(['flow.js','flow-feed.js'].map(f=>fs.readFileSync(f,'utf8')).join('\n')+';this.read=FlowFeed.snapshot',ctx);
const read=()=>ctx.read('LINKUSDT',input.T,null,new AbortController().signal);
(async()=>{
 const v=await read();console.log(v);
 if(process.argv[2])return;
 a.equal(v.tape[0],40);a.equal(v.spot[0],-40);a.equal(v.oi[0],3);a.equal(v.cvd[0],600);
 const original=ctx.fetch;
 const stream=Array.from({length:1200},(_,i)=>({a:i+1,T:T-M+i*50,m:i%2===0,p:'1',q:'1'}));
 const intervals=[];
 ctx.fetch=async(url,opt)=>{
   if(!url.includes('aggTrades'))return original(url,opt);
   const q=new URL(url).searchParams,lo=+q.get('startTime'),hi=+q.get('endTime');
   intervals.push([lo,hi]);
   return {ok:true,json:()=>stream.filter(x=>x.T>=lo&&x.T<=hi).slice(0,1000)};
 };
 const last=input.cvd.at(-1);
 last[7]=1200;last[10]=600;
 const fast=await read();a.equal(fast.tapeRequests,3);a.equal(fast.tape[1],200);a.equal(fast.tape[0],0);
 a.equal(intervals[1][1]+1,intervals[2][0]);
 stream.splice(600,1);
 a.equal((await read()).tape,null);
 last[7]=160;last[10]=100;ctx.fetch=original;
 input.tape[0].q='11';a.equal((await read()).tape,null);
 input.oi.shift();input.cvd.shift();input.spot=[];const x=await read();
 for(const k of ['spot','oi','tape','cvd'])a.equal(x[k],null);
 console.log('Feed boundary and missing source checks OK');
})().catch(e=>{console.error(e);process.exitCode=1});
