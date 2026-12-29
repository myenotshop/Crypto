// node journal-replay.cjs path/to/Enot.html · Node 22+ · no browser or network
'use strict';
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
const blocks=Array.from(html.matchAll(/<script>([\s\S]*?)<\/script>/g),m=>m[1]);
const code=blocks.filter(b=>/^\s*['"]use strict['"]/.test(b)&&(/const (Market|Trade)=\(\(\)=>/.test(b)||b.includes("KEY='enot-trial-v1'")));
assert.equal(code.length,3);
const program=new vm.Script(code.join('\n'));
const engine=html.match(/ENGINE='([a-f0-9]+)'/)[1];
const H=3600000,T=50000*H,noop=()=>{};
const elem=()=>({dataset:{},append:noop,addEventListener:noop,replaceChildren:noop,setAttribute:noop});
async function scenario(dir,kind){
 const funded=kind==='fund-old'||kind==='fund-pages';
 const age=kind==='fund-old'?300:kind==='fund-pages'?1001:0;
 const pos={d:dir,t:T-age*H,entry:100,stop:100-dir*5,target:100+dir*10,risk:5,qty:1};
 const initial=JSON.stringify({v:1,engine,symbol:'BTCUSDT',tf:'1h',since:pos.t-2*H,state:{cursor:T,equity:1000,pos,plan:null},events:[{type:'enter',...pos,seen:T+H,intime:false}]});
 const last=kind.startsWith('page')?760:2,now=T+(last+1)*H+10000;
 let raw=initial,fund=0,writes=0;
 async function reload(mode){
  const elements={},starts=[];
  async function get(path){
   if(path==='time')return {serverTime:now};
   if(path.startsWith('fundingRate?')){
    fund++;
    const q=new URLSearchParams(path.split('?')[1]),list=[];
    if(mode==='no-rates')return [];
    // Complete coverage, with pre-entry anchor and zero charges outside the test case.
    for(let k=0;k<=age+last;k++){
     const rate=k>0&&k<=age&&(kind==='fund-pages'||k===3)?'0.0001':'0';
     const when=pos.t+k*H;
     if(when>=+q.get('startTime')&&(!q.has('endTime')||when<=+q.get('endTime')))list.push({symbol:'BTCUSDT',fundingTime:when,fundingRate:rate});
    }
    return list.slice(0,1000);
   }
   assert(path.startsWith('klines?'));
   if(mode==='offline')throw TypeError();
   const q=new URLSearchParams(path.split('?')[1]);
   let j=(Number(q.get('startTime'))-T)/H;
   starts.push(j);
   if(+q.get('startTime')===0)return [[T-2000*H,100,101,99,100,1,T-1999*H-1,1,10]];
   if(mode==='head')j=Math.max(j,2);
   if(mode==='page-gap'&&j>0)j++;
   if(mode==='short')j=Math.max(j,0);
   const rows=[];
   for(;j<=last+1&&rows.length<1000;j++){
    if(mode==='inside'&&j===1)continue;
    const t=T+j*H,x=100+dir*(j===last-1?-6:j===last?11:0);
    const o=funded&&j===3-age?102:100;
    rows.push([t,o,Math.max(o,101,x),Math.min(99,x),100,1,t+H-1,1,10]);
   }
   return rows;
  }
  program.runInNewContext({get,navigator:{},document:{getElementById:id=>elements[id]??=elem(),createElement:elem,addEventListener:noop},
   localStorage:{getItem:()=>raw,setItem:(k,v)=>{writes++;raw=v}},
   LightweightCharts:{createSeriesMarkers:()=>({setMarkers:noop})},
   EnotChart:{clock:String,stamp:String,money:String,fresh:()=>()=>{},onDraw:noop},
   ResizeObserver:class{observe(){}},AbortController,Date:class extends Date{static now(){return now}},setTimeout:noop,clearTimeout:noop,console,URLSearchParams},{timeout:2000});
  await new Promise(r=>setImmediate(r));
  return {status:elements.trFeed?.dataset.state,starts};
 }
 const rejected=!funded&&!['full','page'].includes(kind);
 const first=await reload(kind),initialResult=JSON.parse(raw).events.at(-1)?.why||'unchanged';
 const intact=raw===initial&&writes===0&&(kind==='no-rates'?fund===1:fund===0);
 const second=await reload('full'),recovered=raw,w=writes,third=await reload('full');
 const log=JSON.parse(raw),xs=log.events.filter(e=>e.type==='exit');
 const paid=dir*.0001*(kind==='fund-old'?102:kind==='fund-pages'?100*age+2:0);
 const ok=(rejected?first.status==='lost'&&intact:first.status==='live'&&initialResult==='stop')&&second.status==='live'&&third.status==='live'&&raw===recovered&&w===1&&writes===1&&xs.length===1&&xs[0].why==='stop'&&log.state.cursor===T+last*H&&Math.abs(log.state.equity-(995-.0007*(100+pos.stop)-paid))<1e-7;
 console.log(JSON.stringify({dir,kind,first,initialResult,intact,exits:xs.map(e=>e.why),equity:log.state.equity,paid,funding:xs[0]?.funding,writes,ok}));return ok;
}
(async()=>{let n=0;for(const k of ['full','head','inside','offline','page','page-gap','short','fund-old','fund-pages','no-rates'])for(const d of [1,-1])n+=Number(await scenario(d,k));console.log(n+'/20');assert.equal(n,20)})()
