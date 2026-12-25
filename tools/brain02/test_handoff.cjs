'use strict';
// Run with the path to enot-chart02/screener/radar/Enot-Radar.html. No external requests.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const T=1800000000000,S='STRKUSDT';
let t=T+300,connection,output;
const elements={},frames=[];
class Clock extends Date {static now(){return t}}
class Socket {constructor(){connection=this}send(){}close(){}}
const ctx=vm.createContext({crypto:require('node:crypto'),
 document:{hidden:false,addEventListener(){},createElement(){return {click(){}}},
  getElementById(k){return elements[k]??={value:'',checkValidity:()=>true,
    classList:{toggle(){},add(){},remove(){}},getContext:()=>({
      clearRect(){},beginPath(){},moveTo(){},lineTo(){},stroke(){},arc(){},fill(){}
    })}}},
 Date:Clock,WebSocket:Socket,Blob,URL:{createObjectURL(b){output=b;return 'mock'}},
 performance:{now:()=>t-T,timeOrigin:T},requestAnimationFrame:f=>frames.push(f),
 setInterval(){},setTimeout(){},clearTimeout(){},AbortController
});
const html=fs.readFileSync(process.argv[2],'utf8');
for(const [,src] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(src.replace('?installFocus():null',"?installFocus('fixture'):null"),ctx);
ctx.input={T,now:t,local:t,res:[[S,{T,c:Array(42).fill(100).concat(Array(8).fill(99))}]]};
vm.runInContext('snap=input;running=true',ctx);
elements.rows.onclick({target:{dataset:{focus:S}}});connection.onopen();
const binding=vm.runInContext("focusM1.binding()",ctx);
assert.equal(binding.mode,"fixture");assert.equal(binding.through,0);
function send(offset,c,x=false){
 t=T+offset;
 connection.onmessage({data:JSON.stringify({e:'kline',E:t-1,s:S,k:{t:T,T:T+59999,i:'1m',s:S,x,c:String(c)}})});
 for(let i=0;i<2;i++){t+=16;for(const f of frames.splice(0))f()}
}
send(500,112);
for(let i=10000;i<=50000;i+=10000)send(i,112);
send(60000,98,true);
elements.focusExport.onclick();
output.text().then(raw=>{
 const code=`import json, sys
from test_link_m1 import sample, ID, T
from link_m1 import inspect, binding_source
binding, feed=json.load(sys.stdin)
rows=sample(binding_source(binding,'STRKUSDT','fixture'))
print(json.dumps(inspect(rows,feed,ID,T)))`;
 const result=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-B','-c',code],
   {cwd:__dirname,input:JSON.stringify([binding,JSON.parse(raw)]),encoding:'utf8'}));
 assert.deepEqual(result.timeline.map(e=>e.status),['early','cancelled']);
 assert.deepEqual(result.timeline.map(e=>e.frame_estimate_ms),[T+532,T+60032]);
 assert.equal(result.viewed_by_user,null);
 assert.equal(result.action,'pass');assert.equal(result.bound_session,true);assert.equal(result.sequence_gap,false);
 console.log('FocusM1 JSON → Python journal OK',result.timeline);
}).catch(e=>{console.error(e);process.exitCode=1});
