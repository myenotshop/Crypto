'use strict'; // node feed.cjs Enot-Radar.html → {сценарий:[binding,export]}
const fs=require('node:fs'),vm=require('node:vm'),T=1800000000000,S='STRKUSDT';
const html=fs.readFileSync(process.argv[2],'utf8');
async function run(steps){
 let t=T+300,drift=0,ws,out,bind;const el={},fr=[];
 class Clock extends Date{static now(){return t+drift}}
 class Socket{constructor(){ws=this}send(){}close(){}}
 const c=vm.createContext({crypto:require('node:crypto'),document:{hidden:false,addEventListener(){},createElement:()=>({click(){}}),
  getElementById:k=>el[k]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},
   getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})}},Date:Clock,WebSocket:Socket,Blob,
  URL:{createObjectURL(b){out=b;return 'x'}},performance:{now:()=>t-T,timeOrigin:T},
  requestAnimationFrame:f=>fr.push(f),setInterval(){},setTimeout(){},clearTimeout(){},AbortController});
 for(const [,s] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(s.replace('?installFocus():null',"?installFocus('fixture'):null"),c);
 const row=(T)=>({T,c:Array(42).fill(100).concat(Array(8).fill(99))});
 const fresh=()=>{const b=T+Math.floor((t-T)/60000)*60000;c.input={T:b,now:t,local:t+drift,res:[[S,row(b)],['SOLUSDT',row(b)]]};vm.runInContext('snap=input;running=true',c)};
 let sym;const api={
  pick(s=S){fresh();sym=s;el.rows.onclick({target:{dataset:{focus:s}}});ws.onopen()},
  bind(){bind=vm.runInContext('focusM1.binding()',c)},at(x){t=T+x},drift(x){drift=x},
  send(ms,p,o={}){t=T+ms;const bar=o.bar??T;ws.onmessage({data:JSON.stringify({e:'kline',E:'E' in o?o.E:t-1,s:sym,
    k:{t:bar,T:bar+59999,i:'1m',s:sym,x:!!o.x,c:String(p)}})});for(const f of fr.splice(0))f();for(const f of fr.splice(0))f()},
  hold(a,b,p){for(let i=a;i<=b;i+=5000)api.send(i,p)}};
 steps(api);el.focusExport.onclick();return [bind,JSON.parse(await out.text())];
}
const start=a=>{a.pick();a.bind();a.send(500,112)};
const cases={
 normal:a=>{start(a);a.hold(5000,55000,112);a.send(60000,98,{x:true})},
 future_E:a=>{start(a);a.hold(5000,55000,112);a.send(59000,112,{E:T+62000})},
 broken_E:a=>{start(a);a.send(1000,112,{E:'bad'})},
 skewed_cancel:a=>{start(a);a.hold(5000,55000,112);a.send(60050,98,{x:true,E:T+60120})},
 equal_ms:a=>{start(a);a.hold(5000,55000,112);a.send(60100,98,{x:true})},
 dispute_before:a=>{start(a);a.hold(5000,55000,112);a.send(60000,112,{x:true});a.send(60050,98,{x:true})},
 dispute_after:a=>{start(a);a.hold(5000,55000,112);a.send(60000,112,{x:true});a.send(60200,98,{x:true})},
 stop_after:a=>{start(a);a.hold(5000,55000,112);a.send(60000,112,{x:true});a.at(60200);a.pick('SOLUSDT')},
 late_bind:a=>{a.pick();a.send(500,112);a.bind()},
 switched:a=>{start(a);a.at(1000);a.pick('SOLUSDT');a.send(1500,112);a.at(2000);a.pick();a.send(2500,112)},
 drift_later:a=>{start(a);a.hold(5000,55000,112);a.send(60000,112,{x:true});a.at(60200);a.drift(4);a.pick('SOLUSDT');a.send(60300,112,{bar:T+60000})},
 step_2ms:a=>{start(a);a.drift(-2);a.send(501,98)},
 window_before:a=>{start(a);for(let i=0;i<600;i++)a.send(600+i*10,i%2?112:98)},
 window_after:a=>{start(a);a.hold(5000,55000,112);a.send(60000,112,{x:true});
   for(let i=0;i<600;i++)a.send(60200+i*10,i%2?112:80,{bar:T+60000})},
};
(async()=>{const r={};for(const [k,f] of Object.entries(cases))r[k]=await run(f);process.stdout.write(JSON.stringify(r))})();

