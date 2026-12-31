'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const {Radar:R,MinuteFeed:F}=vm.runInContext('({Radar,MinuteFeed})',page().ctx);
const a=Array(10).fill('19999.8').concat(Array(5).fill('20000.4')),b=a.slice().reverse();
const low=b.slice(0,-1).concat('19999.7'),high=b.slice(0,-1).concat('19999.9');
const rows=(v,side=1)=>Array.from({length:95},(_,i)=>{
 const t=T+(i-95)*M;
 return [t,0,0,0,String(100+side*.6*Math.max(0,i-79)),0,t+M-1,v[i-80]??'1000'];
});
function both(v,side=1){
 const bars=rows(v,side),last=bars.at(-1);
 const before=bars.slice(0,-1);
 before.unshift([bars[0][0]-M,0,0,0,'100',0,bars[0][0]-1,'1000']);
 const prev=R.series(before,T-M);
 const updated=F.append(prev,{i:'1m',x:true,t:T-M,T:T-1,c:last[4],q:last[7]},T);
 const full=R.series(bars,T);
 assert.deepEqual(updated,full);
 const m=R.movement(full);
 assert.deepEqual(R.movement(updated),m);
 return m;
}
async function scan(v,side=1,rival=false){
 const p=page(null,T,new Map()),orig=p.ctx.fetch;
 p.ctx.fetch=async url=>{
   const r=await orig(url);
   if(new URL(url).searchParams.get('symbol')!=='AUSDT')return r;
   return {...r,json:async()=>rows(v,side)};
 };
 const row=await p.scan(rival?{AUSDT:0,BUSDT:.14}:{AUSDT:0});
 const before=new Map(p.data),q=page(null,T,p.data);
 assert.deepEqual(p.data,before);
 assert.equal(p.els.paperRows.innerHTML,q.els.paperRows.innerHTML);
 assert.equal(q.els.paperStatus.textContent,p.els.paperStatus.textContent);
 assert.deepEqual(JSON.parse(q.data.get(key)).log[0],row);
 return [row.status,row.symbol,row.eligible,row.q15,
   JSON.parse(p.data.get('enot-paper-exclusions-v1')).records[0].counts.turnover];
}

test('the same exact turnover admits the same leader and leaves the same evidence after reload',async()=>{
 for(const side of [-1,1]){
   for(const v of [a,b]){
     const m=both(v,side);
     assert.equal(m.q15,300000);assert.equal(m.moving,true);
     assert.deepEqual(await scan(v,side),['planned','AUSDT',1,300000,0]);
     assert.deepEqual(await scan(v,side,true),['planned','AUSDT',2,300000,0]);
   }
   assert.deepEqual(await scan(low,side),['skip',undefined,0,undefined,1]);
   assert.deepEqual(await scan(low,side,true),['planned','BUSDT',1,450000,1]);
   assert.equal((await scan(high,side,true))[1],'AUSDT');
 }
});
test('one decimal unit below, at and above the floor across scales and rotations',()=>{
 for(const places of [0,1,2,4,6,8,10,11,18,30]){
   const unit=10n**BigInt(places);
   const amounts=Array.from({length:14},(_,i)=>BigInt(19000+i)*unit+BigInt(i*7+1));
   amounts.push(300000n*unit-amounts.reduce((s,x)=>s+x,0n));
   const fmt=x=>places?(x/unit)+'.'+String(x%unit).padStart(places,'0'):String(x);
   for(let i=0;i<15;i++){
     for(const step of [-1n,0n,1n]){
       const v=amounts.map(fmt);
       v[i]=fmt(amounts[i]+step);
       const m=both(v);
       assert.equal(m.reason,step<0n?'low_cash':'');
       if(step===0n)assert.equal(m.q15,300000);
     }
     amounts.push(amounts.shift());
   }
 }
});
test('unrounded turnover rolls through 15 stream updates and expires with its own candle',()=>{
 let series=R.series(rows(Array(15).fill('20000')),T);
 const first=series,original=JSON.stringify(first);
 for(let n=1;n<=16;n++){
   const end=T+n*M;
   series=F.append(series,{t:end-M,T:end-1,i:'1m',x:true,c:String(109+n),q:n===1?'19999.99999999999999999':'20000'},end);
   assert.equal(R.movement(series).reason,n<=15?'low_cash':'');
   assert.deepEqual(Object.keys(series).sort(),['T','c','r','v']);
 }
 assert.equal(JSON.stringify(first),original);
});
test('both burst gates use inclusive decimal comparisons with separate 5 and 60 minute windows',()=>{
 function evaluate(first,last){
   const bars=rows([]);
   for(let i=0;i<95;i++){
     bars[i][4]=String(100+.2*Math.max(0,i-89));
     bars[i][7]=i<90?'20000':'40000';
   }
   bars[30][7]=first;bars[94][7]=last;
   return R.movement(R.series(bars,T));
 }
 for(const [prior,last,ok] of [
   ['20000','40000',true],['20000.000000000000001','40000',false],
   ['19999.999999999999999','40000',true],['19000','39999.999999999999999',false],
   ['19000','40000.000000000000001',true],['20006','40001',true],
   ['20006.000000001','40001',false]
 ]){
   const x=evaluate(prior,last);
   assert.equal(x.burst,ok);assert.equal(x.reason,ok?'':'short_history');
 }
});
test('numeric-only series retain a decimal fallback and nonfinite sums cannot become plans',()=>{
 const x=JSON.parse(JSON.stringify(R.series(rows(b),T)));
 assert.equal(R.movement(x).q15,300000);
 x.v.fill(Number.MAX_VALUE);
 assert.equal(R.movement(x),null);
});

if(process.env.QA_TURNOVER_GRID==='1')test('36,000 deterministic floor comparisons in integer units',()=>{
 let seed=132;
 function rand(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed}
 const bars=rows([]);
 for(const [i,bar] of bars.entries())bar[4]=String(100+.35*Math.max(i-79,0));
 for(const d of [0,1,2,3,4,5,6,7,8,10,11,18]){
   const unit=10n**BigInt(d);
   const fmt=n=>d?(n/unit)+'.'+String(n%unit).padStart(d,'0'):String(n);
   for(let i=0;i<1000;i++){
     const v=Array.from({length:14},()=>BigInt(15000+rand()%8001)*unit+BigInt(rand())%unit);
     v.push(300000n*unit-v.reduce((s,x)=>s+x,0n));
     for(let j=14;j>0;j--){const k=rand()%(j+1);[v[j],v[k]]=[v[k],v[j]]}
     for(let j=0;j<14;j++)bars[80+j][7]=fmt(v[j]);
     for(const delta of [-1n,0n,1n]){
       bars[94][7]=fmt(v[14]+delta);
       assert.equal(R.movement(R.series(bars,T)).moving,delta>=0n,'places '+d+', row '+i+', delta '+delta);
     }
   }
 }
});
