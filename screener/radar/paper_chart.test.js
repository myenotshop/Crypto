'use strict';
const assert=require('node:assert/strict'),{test}=require('node:test');
const {page,T,M,key}=require('./scan_fixture.js');
async function play(side,steps){
 let p=page();
 await p.scan({AAAUSDT:side*.14});
 for(const d of steps){
   p=page(p.data.get(key),T+d*M);
   await p.scan({AAAUSDT:0},{closes:{2:100+side*2.38,5:100+side*2.8}},T+d*M);
 }
 const s=JSON.parse(p.data.get(key));
 const loaded=page(p.data.get(key),T+(steps.at(-1)??0)*M);
 assert.equal(loaded.els.paperRows.innerHTML,p.els.paperRows.innerHTML);
 return {row:s.log[0],next:s.log[1],html:loaded.els.paperRows.innerHTML,ctx:loaded.ctx};
}
const vm=require('node:vm');
const chart=ctx=>vm.runInContext('paperUI.chart',ctx);
test('both directions: actual closes, planned times and delayed observations after reload',async()=>{
 for(const side of [1,-1]){
   const planned=await play(side,[]),entered=await play(side,[2]);
   assert.match(planned.html,/Вход по плану/);
   assert.match(entered.html,/Выход по плану/);
   const values=Array(51).fill(100);
   values[46]=100+side*2.38;values[49]=100+side*2.8;
   const get=x=>Array.from(chart(x.ctx)('AAAUSDT',T+5*M,values,false));
   assert.deepEqual(get(planned).map(m=>m.kind),['plan']);
   assert.equal(get(planned)[0].value,null);
   assert.deepEqual(get(entered).map(m=>m.kind),['plan','entry']);
   const full=await play(side,[2,5]),late=await play(side,[2,40]),both=await play(side,[9]);
   assert.deepEqual(get(full).map(m=>m.index),[44,46,49]);
   assert.ok(get(full).every(m=>!m.conflict&&m.side===side));
   assert.equal(get(full)[2].seen,T+5*M+2600);
   assert.equal(get(late)[2].seen,T+40*M+2600);
   assert.equal(get(both)[1].seen,get(both)[2].seen);
   assert.doesNotMatch(full.html,/позднее чтение/);
   assert.match(late.html,/Выход · закрытие.*позднее чтение/);
   assert.match(full.html,/Между закрытиями 3 мин/);
   assert.equal(full.row.net,late.row.net);
   assert.equal(full.row.net,both.row.net);
   for(const steps of [[97],[2,100]]){
     const gap=await play(side,steps);
     assert.doesNotMatch(gap.html,/3 мин|Выход по плану/);
     assert.match(gap.html,/Пробел обнаружен к/);
     assert.ok(!get(gap).some(m=>m.kind==='exit'));
     assert.equal(get(gap).length,steps.length);
   }
 }
});
test('symbol and exact closing candle only, never clamp or use a forming bar',async()=>{
 const full=await play(1,[2,5]),get=chart(full.ctx),values=Array(51).fill(100);
 const marks=(n,closed=false)=>Array.from(get('AAAUSDT',T+n*M,values,closed));
 assert.equal(get('BBBUSDT',T+5*M,values,false).length,0);
 assert.deepEqual(marks(4).map(m=>m.kind),['plan','entry']);
 values[50]=102.8;
 assert.equal(marks(4,true).at(-1).index,50);
 assert.equal(marks(4,true).at(-1).conflict,false);
 assert.equal(marks(4,true)[1].conflict,true);
 assert.equal(marks(54)[0].index,0);
 assert.equal(marks(55).length,0);
 const old=JSON.parse(JSON.stringify({v:1,last:full.next.T,log:[full.row,full.next]}));
 delete old.log[0].entryAudit;
 const reload=page(JSON.stringify(old),T+6*M);
 assert.equal(chart(reload.ctx)('AAAUSDT',T+5*M,values,false)[1].seen,null);
 assert.match(reload.els.paperRows.innerHTML,/время чтения неизвестно/);
});
test('assembled shadow canvas: two arrows, revised point suppressed, no stale marks on switch',async()=>{
 const {row,next}=await play(1,[2,5]),bar=T+5*M,now=bar+3000,queue=[],el={};
 const storage=new Map([[key,JSON.stringify({v:1,last:bar,log:[row,next]})]]);
 let socket;
 class Socket{constructor(){socket=this}close(){}send(){}}
 const fills=[],canvas=new Proxy({},{get:(o,k)=>k in o?o[k]:k==='fill'?()=>fills.push(o.fillStyle):()=>{}});
 const document={hidden:false,addEventListener(){},getElementById:id=>el[id]??={
    value:'',checkValidity:()=>true,classList:{toggle(){},remove(){},add(){}},getContext:()=>canvas}};
 const ctx=vm.createContext({document,WebSocket:Socket,AbortController,crypto:require('node:crypto'),
   Date:class extends Date{static now(){return now}},localStorage:{getItem:k=>storage.get(k)??null},
   requestAnimationFrame:fn=>queue.push(fn),setInterval(){},setTimeout(){},clearTimeout(){},
   performance:{now:()=>3000,timeOrigin:bar}});
 const html=require('node:fs').readFileSync(require('node:path').join(__dirname,'Enot-Radar.html'),'utf8');
 for(const [,s] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(s,ctx);
 const c=Array(50).fill(100);c[46]=102.38;c[49]=102.8;
 ctx.fixture={T:bar,now,local:now,res:['AAAUSDT','BBBUSDT'].map(symbol=>[symbol,{T:bar,c}])};
 vm.runInContext('snap=fixture;running=true',ctx);
 function pick(s){
   fills.length=0;
   el.rows.onclick({target:{dataset:{focus:s}}});
   socket.onmessage({data:JSON.stringify({s,e:'kline',E:now,k:{s,i:'1m',t:bar,T:bar+M-1,c:'101',x:false}})});
   for(const f of queue.splice(0))f();
   return el.focusPaper.textContent;
 }
 assert.match(pick('AAAUSDT'),/Вход · лонг[\s\S]*Выход · лонг/);
 assert.deepEqual(fills,['#ffc36c','#62e1bc','#ff9394']);
 assert.equal(pick('BBBUSDT'),'');
 assert.deepEqual(fills,['#ffc36c']);
 c[46]=101;
 assert.match(pick('AAAUSDT'),/цена отличается/);
 assert.deepEqual(fills,['#ffc36c','#ff9394']);
 el.focusStop.onclick();assert.equal(el.focusPaper.textContent,'');
});
