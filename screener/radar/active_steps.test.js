'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const {page,T,M,key}=require('./scan_fixture.js');
const {Radar:R,MinuteFeed:F}=vm.runInContext('({Radar,MinuteFeed})',page().ctx);
const repeat=(n,x)=>Array(n).fill(x);
function stepPrices(side,late,delta=0,scale=1){
 const start=side>0?1020000:1000000,end=start+side*(start/2000+delta);
 const price=n=>((start+n*side*5000)*scale/10000).toFixed(4);
 const boundary=(end*scale/10000).toFixed(4);
 return late?[...repeat(80,price(-5)),...repeat(2,price(-4)),...repeat(3,price(-3)),
    ...repeat(3,price(-2)),...repeat(3,price(-1)),...repeat(3,price(0)),boundary]:
    [...repeat(80,price(0)),...repeat(3,boundary),...repeat(3,price(1)),
    ...repeat(5,price(2)),...repeat(2,price(3)),...repeat(2,price(4))];
}
const bars=(prices,burst=false)=>prices.map((x,i)=>{
 const t=T+(i-95)*M;
 return [t,0,0,0,x,0,t+M-1,burst&&i>=90?'90000':'30000'];
});
function both(prices,burst=false){
 const rows=bars(prices,burst),prev=[[T-96*M,0,0,0,prices[0],0,T-95*M-1,'30000'],...rows.slice(0,-1)];
 const full=R.series(rows,T),last=F.append(R.series(prev,T-M),
   {x:true,t:T-M,T:T-1,i:'1m',c:prices.at(-1),q:rows.at(-1)[7]},T);
 const m=R.movement(full);
 assert.deepEqual(R.movement(last),m);
 return m;
}
async function scan(prices,rival=false){
 const p=page(null,T,new Map()),orig=p.ctx.fetch;
 p.ctx.fetch=async url=>{
   const r=await orig(url);
   return new URL(url).searchParams.get('symbol')==='AUSDT'?{...r,json:async()=>bars(prices)}:r;
 };
 const x=await p.scan(rival?{AUSDT:0,BUSDT:.12}:{AUSDT:0});
 const before=new Map(p.data),q=page(null,T,p.data);
 assert.deepEqual(before,p.data);
 assert.equal(p.els.paperRows.innerHTML,q.els.paperRows.innerHTML);
 assert.equal(p.els.paperStatus.textContent,q.els.paperStatus.textContent);
 assert.deepEqual(JSON.parse(p.data.get(key)).log[0],x);
 return [x.status,x.symbol,x.eligible,JSON.parse(p.data.get('enot-paper-exclusions-v1')).records[0].counts.motion];
}

test('busy and last five steps include equality on either side without moving the threshold',async()=>{
 for(const side of [1,-1])for(const late of [false,true])for(const delta of [-1,0,1]){
   for(const scale of [1,3,7]){
     const prices=stepPrices(side,late,delta,scale),m=both(prices);
     const ok=delta>=0;
     assert.equal(m.busy,(late?5:4)+Number(ok));
     assert.equal(m.reason,ok?'':'isolated');
     assert.equal(m.regime,side===1?'up':'down');
     assert.deepEqual(await scan(prices),ok?['planned','AUSDT',1,0]:['skip',undefined,0,1]);
     assert.deepEqual(await scan(prices,true),ok?['planned','AUSDT',2,0]:['planned','BUSDT',1,1]);
   }
 }
});
test('stream and REST retain original decimals even when Number rounds neighbours together',()=>{
 for(const side of [-1,1]){
   const prices=stepPrices(side,true);
   const edge=side>0?'102.051':'99.950';
   const inside=side>0?'102.050999999999999999':'99.950000000000000001';
   assert.equal(+edge,+inside);
   prices[94]=inside;
   assert.equal(both(prices).reason,'isolated');
   prices[94]=edge;
   assert.equal(both(prices).busy,6);
   const series=R.series(bars(prices),T);
   series.c[94]=series.c[93];
   assert.equal(R.movement(series).reason,'isolated');
 }
});
test('5, 15 and 60 minute spans use the intended extrema and inclusive thresholds',()=>{
 for(const delta of [-1,0,1]){
   const last=x=>((x+delta)/1e6).toFixed(6);
   const five=[...repeat(80,98),...repeat(10,100),100.1,100,100.1,100.2,last(100250000)];
   assert.equal(both(five).reason,delta<0?'cooled':'');
   const fifteen=[...repeat(79,98),...repeat(11,100),100.1,100.3,100.5,100.7,last(100800000)];
   assert.equal(both(fifteen).reason,delta<0?'quiet':'');
   const hour=[...repeat(90,100),100.1,100.3,100.5,100.7,last(101500000)];
   assert.equal(both(hour).reason,delta<0?'short_history':'');
   const fast=[...repeat(80,99.7),...repeat(10,100),100.1,100.3,100.5,100.7,last(100800000)];
   const m=both(fast,true);
   assert.equal(m.burst,delta>=0);assert.equal(m.reason,delta<0?'short_history':'');
 }
 const small=[...repeat(90,'0.017'),'0.01702','0.01704','0.01706','0.01708','0.017136'];
 assert.ok(both(small,true).moving);
 small[94]='0.01713599999999999999';
 assert.equal(both(small,true).reason,'quiet');
});
function grid(run){
 let total=0,errors=[0,0,0];
 for(const digits of [0,2,4,6,8,12,18]){
   const unit=10n**BigInt(digits);
   const format=n=>digits?(n/unit)+'.'+String(n%unit).padStart(digits,'0'):String(n);
   for(const side of [-1n,1n])for(let j=1n;j<=250n;j++){
     const step=j*1021n+unit,base=step*2000n;
     for(const delta of [-1n,0n,1n]){
       const first=format(base),last=format(base+side*(step+delta));
       const input=bars([...repeat(94,first),last]);
       const result=run.movement(run.series(input,T));
       if(result.busy!==Number(delta>=0n))errors[Number(delta)+1]++;
       total++;
     }
   }
 }
 return {total,errors};
}

test('10,500 unit comparisons for rises and falls at seven decimal scales',()=>{
 assert.deepEqual(grid(R),{total:10500,errors:[0,0,0]});
});
