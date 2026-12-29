'use strict';
// node start-check.cjs /path/to/Enot.html
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
const code=Array.from(html.matchAll(/<script>([\s\S]*?)<\/script>/g),m=>m[1])
 .filter(b=>/^\s*['"]use strict['"]/.test(b)&&(/const (Market|Trade)=\(\(\)=>/.test(b)||b.includes("KEY='enot-trial-v1'")));
assert.equal(code.length,3);
const program=new vm.Script(code.join('\n'));
const noop=()=>{}, element=()=>({dataset:{},append:noop,addEventListener:noop,replaceChildren:noop,setAttribute:noop});
const T=720000000000;
async function start(tf,S,delay,young){
 const now=T+delay;
 const el={},writes=[],birth=T-150*S;
 async function get(path){
  if(path==='time')return {serverTime:now};
  if(path.startsWith('fundingRate?'))return [{fundingTime:T-S,fundingRate:'0'}];
  assert(path.startsWith('klines?'));
  const q=new URLSearchParams(path.split('?')[1]);
  const first=Number(q.get('startTime')),n=Number(q.get('limit'));
  const rows=[];
  for(let t=young?Math.max(first,birth):first;t<=T&&rows.length<n;t+=S)rows.push([t,100,101,99,100,1,t+S-1,1,10]);
  return rows
 }
 const ctx={get,navigator:{},document:{getElementById:id=>el[id]??=element(),createElement:element,addEventListener:noop},
  localStorage:{getItem:()=>writes.at(-1)||null,setItem:(k,v)=>writes.push(v)},
  LightweightCharts:{createSeriesMarkers:()=>({setMarkers:noop})},
  EnotChart:{clock:String,stamp:String,money:String,fresh:()=>noop,onDraw:fn=>fn({source:'live',tf,symbol:'BTCUSDT',live:true,rows:[]}),trades:noop},
  ResizeObserver:class{observe(){}},AbortController,Date:class extends Date{static now(){return now}},setTimeout:noop,clearTimeout:noop,console,URLSearchParams};
 program.runInNewContext(ctx,{timeout:2000});
 await el.trStart.onclick();
 await new Promise(r=>setImmediate(r));
 const log=JSON.parse(writes[0]||'{}');
 const ok=log.initialCursor===T-S&&log.state?.cursor===T-S&&log.since===now&&log.events.length===0&&writes.length===1;
 console.log(tf,delay,young,log.initialCursor,log.state?.cursor,ok);
 return ok;
}
(async()=>{let n=0;for(const [tf,size] of [['5m',300000],['15m',900000],['1h',3600000],['4h',14400000]])for(const delay of [-10,10])for(const young of [true,false])n+=Number(await start(tf,size,delay,young));console.log(n+'/16');assert.equal(n,16)})()
