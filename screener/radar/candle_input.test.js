'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const assert=require('node:assert/strict'),vm=require('node:vm'),{test}=require('node:test');
const {Radar:R,MinuteFeed:F}=vm.runInContext('({Radar,MinuteFeed})',page().ctx);
const symbol='AUSDT',pairs={[symbol]:0};
const forms=['1',1,'1.0','01','0.5',.5,['1'],[1],[['1']],true,' 1','1 ','1\n','\t1',
 '0x1','0X1','0b1','0o1','1e0','1E0','1e-7',1e-7,1e21,'+1','1.','.5',['0x1'],[' 1'],
 null,undefined,false,'',' ',[],{},['1','2'],[true],[null],'-1',-1,'-0','0',0,
 '1,5','1_0','abc','NaN','Infinity','1e999','9'.repeat(400)];
function tape(end){
 return Array.from({length:95},(_,i)=>{
   const t=end+(i-95)*M;
   return [t,0,0,0,String((984+Math.max(0,14+(t+M-T)/M))/1000),0,t+M-1,'30000'];
 });
}
const prev=R.series(tape(T-M),T-M);
function compare(column,value){
 const bars=tape(T),last=bars.at(-1);
 last[column]=value;
 const a=R.series(bars,T),b=F.append(prev,{t:T-M,T:T-1,x:true,i:'1m',c:last[4],q:last[7]},T);
 if(a&&b)assert.deepEqual(a,b);
 return [a,b];
}
async function scanCase(close,volume='30000',tick){
 const p=page(null,T-M,new Map()),fetch=p.ctx.fetch;
 let socket;
 p.ctx.WebSocket=class {constructor(){socket=this;this.readyState=1} send(){} close(){}};
 p.ctx.fetch=async url=>{
   const resp=await fetch(url),u=new URL(url);
   if(!u.pathname.endsWith('klines')||u.searchParams.get('symbol')!==symbol)return resp;
   const end=Number(u.searchParams.get('endTime'))+1,rows=tape(end);
   if(end===T){
     if(close===undefined)rows.pop();
     else {rows.at(-1)[4]=close;rows.at(-1)[7]=volume}
   }
   return {...resp,json:async()=>rows};
 };
 if(tick){
   assert.equal((await p.scan(pairs,{},T-M)).status,'skip');
   const k={s:symbol,t:T-M,T:T-1,x:true,i:'1m',c:'0.998',q:'30000',...tick};
   socket.onmessage({data:JSON.stringify({e:'kline',s:symbol,k})});
 }
 const row=await p.scan(pairs,{},T);
 const original=new Map(p.data),q=page(null,T,p.data);
 assert.deepEqual(p.data,original);
 assert.equal(q.els.paperRows.innerHTML,p.els.paperRows.innerHTML);
 return [row.status,row.checked,row.score,p.requested.length,row.coverage.streamed];
}

const Focus=require('./focus.js');
test('REST, final stream and focus agree on 50 close forms; volume alone allows zero',()=>{
 assert.equal(forms.length,50);
 const positives=new Set(['1',1,'1.0','01','0.5',.5,1e-7,1e21]);
 for(const x of forms){
   const ok=positives.has(x);
   for(const col of [4,7]){
     const expected=ok||col===7&&(x==='0'||x===0);
     for(const series of compare(col,x)){
       assert.equal(!!series,expected,String(col)+' '+JSON.stringify(x));
       if(series)assert.equal(series[col===4?'c':'v'].at(-1),Number(x));
     }
   }
   const base={T,c:Array(50).fill(1)},model=Focus.model(symbol,base);
   const k={s:symbol,i:'1m',c:x,x:false,t:T,T:T+M-1};
   const u=model.ingest({e:'kline',E:T+200,s:symbol,k},T+201);
   assert.equal(!u.bad,ok);
   if(ok)assert.equal(u.price,Number(x));
 }
});
test('all 95 positions reject malformed values before conversion',()=>{
 for(const col of [4,7]){
   for(let i=0;i<95;i++){
     const bars=tape(T);
     bars[i][col]=i%2?[1]:true;
     assert.equal(R.series(bars,T),null);
   }
   for(const x of [NaN,Infinity,-Infinity,'0.'+'0'.repeat(330)+'1',{toString:null},Symbol('x')])
     assert.deepEqual(compare(col,x),[null,null]);
   for(const x of ['0.0000001',1e-7,1e21])assert.ok(compare(col,x).every(Boolean));
 }
});
test('bad close or volume cannot invent a plan, and bad stream retries via REST',async()=>{
 const missing=await scanCase(undefined),skip=await scanCase('0.998'),control=await scanCase('1');
 assert.deepEqual(missing,['skip',0,undefined,1,0]);
 assert.deepEqual(skip,['skip',1,undefined,1,0]);
 assert.equal(control[0],'planned');
 assert.deepEqual(await scanCase('0.998','30000',{c:'1'}),['planned',1,control[2],0,1]);
 for(const v of [true,['1'],' 1 ','0x1','1e0',null]){
   assert.deepEqual(await scanCase(v),missing);
   assert.deepEqual(await scanCase('0.998','30000',{c:v}),skip);
   assert.deepEqual(await scanCase(v,'30000',{c:v}),missing);
   assert.deepEqual(await scanCase('1','30000',{c:v}),control);
 }
 assert.deepEqual(await scanCase('1',['30000']),missing);
 assert.deepEqual(await scanCase('0.998','30000',{c:'1',q:['30000']}),skip);
});
test('a pending entry and exit wait for their original candles, including after reload',async()=>{
 const data=new Map(),p=page(null,T,data);
 assert.equal((await p.scan({[symbol]:.35})).status,'planned');
 async function pass(n,close){
   const q=page(null,T+n*M,data),fetch=q.ctx.fetch;
   q.ctx.fetch=async url=>{
     const r=await fetch(url);
     if(new URL(url).searchParams.get('symbol')!==symbol)return r;
     const rows=await r.json();
     for(const row of rows)row[4]=String(100+(row[0]+M-T)/M);
     if(close!==undefined)rows.at(-1)[4]=close;
     return {...r,json:async()=>rows};
   };
   await q.scan(pairs,{},T+n*M);
   const before=new Map(data);
   const restored=page(null,T+n*M,data);
   assert.deepEqual(data,before);
   assert.equal(restored.els.paperRows.innerHTML,q.els.paperRows.innerHTML);
   return JSON.parse(data.get(key)).log[0];
 }
 const early=await pass(2,true);
 assert.equal(early.status,'planned');assert.equal(early.entry,undefined);
 const entered=await pass(3);
 assert.equal(entered.entry,102);assert.equal(entered.entryAudit.first.T,T+3*M);
 const waiting=await pass(5,['9']);
 assert.equal(waiting.status,'entered');assert.equal(waiting.exit,undefined);
 const closed=await pass(6);
 assert.equal(closed.status,'closed');assert.equal(closed.exit,105);
 assert.ok(Math.abs(closed.net-(100*(105/102-1)-.07*(1+105/102)))<1e-12);
});

test('an invalid BTC reference interrupts the scan before any alt decision',async()=>{
 const p=page(null,T,new Map()),original=p.ctx.fetch;
 p.ctx.fetch=async url=>{
   const r=await original(url);
   if(new URL(url).searchParams.get('symbol')!=='BTCUSDT')return r;
   const bars=await r.json();bars[31][4]=true;
   return {...r,json:async()=>bars};
 };
 p.configure({[symbol]:.35},{},T);
 await vm.runInContext('toggle();cycle()',p.ctx);
 assert.equal(p.data.has(key),false);
 assert.deepEqual(p.requested,[]);
 const last=JSON.parse(p.data.get('enot-paper-runs-v1')).events.at(-1);
 assert.equal(last.outcome,'btc_short');
 assert.equal(last.stage,'btc');
});
test('one malformed alt cannot displace a healthy candidate',async()=>{
 const p=page(null,T,new Map()),original=p.ctx.fetch;
 p.ctx.fetch=async url=>{
   const r=await original(url);
   if(new URL(url).searchParams.get('symbol')!==symbol)return r;
   const bars=await r.json();bars[85][7]=['30000'];
   return {...r,json:async()=>bars};
 };
 const row=await p.scan({[symbol]:.35,BUSDT:.18});
 assert.equal(row.symbol,'BUSDT');
 assert.equal(row.checked,1);assert.equal(row.eligible,1);
 assert.equal(row.coverage.attempts,2);assert.equal(row.coverage.usable,1);
});
test('malformed focus extremes cannot create an apparent break of continuity',()=>{
 function probe(l){
   const model=Focus.model(symbol,{T,c:Array(42).fill(100).concat(Array(8).fill(99))});
   const send=(offset,low)=>model.ingest({e:'kline',s:symbol,E:T+offset,
      k:{i:'1m',s:symbol,t:T,T:T+M-1,c:'112',x:false,h:'113',l:low}},T+offset+1);
   assert.equal(send(1000,'111').events[0].status,'early');
   return send(2000,l).events.map(e=>e.status);
 }
 assert.deepEqual(probe('90'),['unknown','early']);
 for(const l of [['90'],true,'0x1',' 90 '])assert.deepEqual(probe(l),[]);
});
