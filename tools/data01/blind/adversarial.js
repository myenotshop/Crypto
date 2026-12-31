const B=require('./bt/screener/core/backtest.js'),T=require('./bt/screener/core/trade.js');
// stub engine: one trade per coin, both exits at the same time
const mk=(n,a,days,r)=>({symbol:n,r,rows:Array.from({length:days*96},(_,i)=>[a+i*9e5,1,1.1,.9,1,1]),funding:[]});
const t0=Date.UTC(2024,0,1);T.create=()=>({pos:null,equity:1000});T.decisions=()=>[];
let plan;T.advance=(st,rows,tf,cfg,o)=>plan(rows,o);
plan=(rows)=>{const w=rows[0][4]===1?1:-1;return[{type:'exit',t:t0+864e5,opened:t0+8e7,netR:w,net:w,r:w,costs:0,entry:2,stop:1,qty:1,funding:0,why:'x'}]};
const a=mk('A',t0,14,1),b=mk('B',t0,14,1);b.rows.forEach(r=>{r[4]=1.05});
console.log('tie dropR',B.study({tf:'1h',width:1},[a,b]).dropR,B.study({tf:'1h',width:1},[b,a]).dropR);
for(const [n,off] of [['exit 5 weeks after end',7*7*864e5],['exit exactly at end',14*864e5]]){
 plan=()=>[{type:'exit',t:t0+off,opened:t0,netR:1,net:1,r:1,costs:0,entry:2,stop:1,qty:1,funding:0,why:'x'}];
 try{console.log(n,'curve',B.study({tf:'1h',width:1},[a]).curve)}catch(e){console.log(n,e.message)}}
{const ex=(d,r)=>({type:'exit',t:t0+d*864e5,opened:t0+(d-.5)*864e5,netR:r,net:r,r,costs:0,entry:2,stop:1,qty:1,funding:0,why:'x'});
plan=rows=>rows[0][4]===1?[ex(1,1)]:[ex(1,-1),ex(2,-1)];
console.log('tie dropR A,B / B,A',B.study({tf:'1h',width:1},[a,b]).dropR,B.study({tf:'1h',width:1},[b,a]).dropR);}
