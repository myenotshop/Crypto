'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const {page,T,M,key}=require('./scan_fixture.js');
const {Radar:R,MinuteFeed:F}=vm.runInContext('({Radar,MinuteFeed})',page().ctx);
const repeat=(n,x)=>Array(n).fill(x);
function prices(side,d=0,k=1){
 const [a,b,end]=side===1?[10000,10220,10132]:[10045,9800,9850];
 return [...repeat(80,10000),...Array.from({length:14},(_,i)=>i%4<2?a:b),end+d*side].map(x=>(x*k/100).toFixed(2));
}
const bars=(prices)=>prices.map((x,i)=>{
 const t=T+(i-95)*M;
 return [t,0,0,0,x,0,t+M-1,'30000'];
});
function both(prices){
 const rows=bars(prices),prev=[[T-96*M,0,0,0,prices[0],0,T-95*M-1,'30000'],...rows.slice(0,-1)];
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
 return [x.status,x.symbol,x.side,x.eligible,JSON.parse(p.data.get('enot-paper-exclusions-v1')).records[0].counts.direction];
}

test('direction at three fifths survives scaling, competition and reload',async()=>{
 for(const side of [1,-1])for(const k of [1,5])for(const d of [-1,0,1]){
   const ps=prices(side,d,k),x=both(ps);
   assert.ok(x.moving);
   assert.equal(x.regime,d<0?'swing':side>0?'up':'down');
   assert.deepEqual(await scan(ps),d<0?['skip',undefined,undefined,0,1]:['planned','AUSDT',side,1,0]);
   assert.deepEqual(await scan(ps,true),d<0?['planned','BUSDT',1,1,1]:['planned','AUSDT',side,2,0]);
 }
});

test('source digits decide the last tick and repeated extrema in both feeds',()=>{
 const ps=prices(1);
 for(const [end,regime] of [['101.31999999999999999','swing'],['101.32000000000000001','up']]){
   ps[94]=end;
   assert.equal(both(ps).regime,regime);
 }
 ps[94]='101.32';
 for(const [i,x] of [[82,'102.20000000000000001'],[90,'99.99999999999999999']]){
   const changed=ps.slice();
   changed[i]=x;
   assert.equal(both(changed).regime,'swing');
 }
 const a=R.series(bars(ps),T);
 a.c[94]=101.30;
 assert.equal(R.movement(a).regime,'swing');
 assert.equal(both(repeat(95,'100')).regime,'swing');
 assert.equal(both([...repeat(94,'100'),'100.0000000001']).regime,'swing');
 assert.equal(both(prices(1).map(x=>Number(x+'e-9'))).regime,'up');
});

test('direction agrees with independently constructed exact windows and adjacent ticks',()=>{
 for(const side of [1,-1])for(let j=1;j<=400;j++)for(const digits of [0,4,11]){
   // low=10000, range=5*j, so the boundary distance is 3*j*first/10000.
   const hi=10000+5*j,first=side>0?10000:hi;
   const tick=n=>{
     const s=String(n).padStart(digits+1,'0');
     return digits?s.slice(0,-digits)+'.'+s.slice(-digits):s;
   };
   const a=tick(first*10000),b=tick((side>0?hi:10000)*10000);
   for(const offset of [-1,0,1]){
     const last=tick(first*(10000+side*3*j)+side*offset);
     const m=R.movement(R.series(bars([...repeat(93,a),b,last]),T));
     assert.equal(m.regime,offset<0?'swing':side>0?'up':'down',[side,j,digits,offset].join('/'));
   }
 }
});
