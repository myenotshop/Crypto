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
 assert.deepEqual(fills,['#ffc36c','#ffffff','#ff9394']);
 assert.equal(pick('BBBUSDT'),'');
 assert.deepEqual(fills,['#ffc36c']);
 c[46]=101;
 assert.match(pick('AAAUSDT'),/цена отличается/);
 assert.deepEqual(fills,['#ffc36c','#ff9394']);
 el.focusStop.onclick();assert.equal(el.focusPaper.textContent,'');
});

test('CSS-sized peak, edge arrows and redraw stay aligned across sizes and densities',()=>{
 const points=Array(51).fill(100),markers=[],frames=[],shapes=[],nodes={};
 let width=336,socket,resize,transform,path,disconnected=0;
 const pen={
   setTransform(a,b,c,d){transform=[a,d]},clearRect(){shapes.length=0},
   setLineDash(){},beginPath(){path=[]},closePath(){},
   moveTo(x,y){path.push([x,y])},lineTo(x,y){path.push([x,y])},arc(x,y,r){path.push([x,y,r])},
   stroke(){shapes.push({path,color:this.strokeStyle,stroke:this.lineWidth})},
   fill(){shapes.push({path,color:this.fillStyle})}
 };
 const plot={getContext:()=>pen,getBoundingClientRect:()=>({width,height:116})};
 nodes.focusPlot=plot;
 const now=T+M-1,s='AAAUSDT',snap={T,now,local:now,res:[]};
 const ctx=vm.createContext({snap,running:true,document:{hidden:false},$:id=>nodes[id]??={},
   set(id,value){nodes[id]=value},time:String,price:String,fmt:String,valid:()=>true,
   Date:class extends Date{static now(){return now}},crypto:require('node:crypto'),
   performance:{timeOrigin:T,now:()=>100},requestAnimationFrame:f=>frames.push(f),setTimeout(){},clearTimeout(){},
   ResizeObserver:class{constructor(f){resize=f}observe(target){assert.equal(target,plot)}disconnect(){disconnected++}},
   WebSocket:class{constructor(){socket=this}close(){}},
   paperUI:{chart:()=>markers,chartLabel:m=>m.kind}
 });
 const ui=vm.runInContext(require('node:fs').readFileSync(__dirname+'/focus.js','utf8')+'\ninstallFocus()',ctx);
 const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-7,`${a} vs ${b}`);
 for(const [index,kind,price] of [[46,'entry',101],[0,'entry',99],[50,'exit',101],[49,'exit',100]]){
   points.fill(100);points[index]=price;
   markers.length=0;
   markers.push({kind,index,value:price},{kind:'plan',index});
   snap.res=[[s,{T,c:points.slice(0,50)}]];
   ui.select(s);
   socket.onmessage({data:JSON.stringify({s,e:'kline',E:now,k:{s,t:T,T:now,i:'1m',c:String(points[50]),x:true}})});
   for(const f of frames.splice(0))f();
   assert.ok(shapes.length);
   for(width of [266,336,1173.22]){
     for(ctx.devicePixelRatio of [1,1.25,2,3,4]){
       resize();
       near(transform[0]*width,plot.width);near(transform[1]*116,plot.height);
       assert.equal(plot.width,Math.round(width*Math.min(3,ctx.devicePixelRatio)));
       const line=shapes[0],arrow=shapes.at(-1),outline=shapes.at(-2);
       assert.notEqual(arrow.color,line.color);
       assert.notEqual(outline.color,line.color);
       assert.equal(outline.stroke,2);
       assert.equal(line.path.length,51);assert.deepEqual(arrow.path,outline.path);
       const [[x,y],[left,base],[right]]=arrow.path;
       assert.deepEqual([x,y],line.path[index]);
       near(x,7+index*(width-14)/50);near(y,price===101?12:price===99?104:58);
       near(right-left,width===266?7.056:9);near(base-y,kind==='entry'?9:-9);
       for(const [u,v] of arrow.path)assert.ok(u>=1&&u<=width-1&&v>=1&&v<=115);
       if(index===49)assert.ok(right+1<width-7);
     }
   }
   ui.stop();
   shapes.length=0;resize();
   assert.equal(shapes.length,0);
   assert.equal(plot.hidden,true);
 }
 assert.equal(disconnected,4);
});
