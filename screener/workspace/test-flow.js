const f=require('./flow.js'),a=require('node:assert/strict'),M=60000,T=1798020000000;
const r=[{a:1,T:T-2,m:false,p:'10',q:'10'},{a:2,T:T-1,m:true,p:'10',q:'6'},{a:3,T,m:false,p:'5',q:'100'}];
a.deepEqual(f.tape([r[0],r[1],r[1],r[2]],T),[40,160]);
a.throws(()=>f.tape([...r,{...r[0],q:1}],T));
a.throws(()=>f.tape([r[0],{...r[1],a:3}],T));
const bars=Array.from({length:15},(_,i)=>{let t=T+(i-15)*M;return [t,0,0,0,0,0,t+M-1,100,0,0,55]});
a.deepEqual(f.cvd(bars,T),[150,1500]);
a.throws(()=>f.cvd(bars.filter((_,i)=>i!==12),T));
a.throws(()=>f.cvd(bars.slice(1).concat([bars[14]]),T));
const oi=[20,5,0].map((k,i)=>({symbol:'ETHUSDT',timestamp:T-k*M,sumOpenInterest:[100,103,500][i]}));
a.deepEqual(f.oi(oi,T,'ETHUSDT'),[3,100]);
a.throws(()=>f.oi(oi,T,'BTCUSDT'));
a.equal(f.ratio(null),null);a.equal(f.ratio([0,1]),0);
for(const side of [1,-1]){
 const p={trigger:100,stop:100-2*side,side},rows=Array.from({length:30},(_,i)=>[T+i*M,100,101,99,100]);
 a.equal(f.outcome(p,2,T,rows),'unresolved');
 rows[4][4]=100-.5*side;a.equal(f.outcome(p,2,T,rows),'unresolved');
 rows[4][4]=100-side;a.equal(f.outcome(p,2,T,rows),'false');
 rows[4][side===1?2:3]=100+2*side;a.equal(f.outcome(p,2,T,rows),'ambiguous');
 rows[3][side===1?2:3]=100+2*side;a.equal(f.outcome(p,2,T,rows),'extended');
 a.equal(f.outcome(p,2,T,rows.slice(1)),'missing');
}
console.log('Boundary, duplicate, gap, lag, ambiguity and mirrored outcomes OK');
