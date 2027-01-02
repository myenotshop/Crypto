'use strict';
// node --test memory-parity.test.js. Достаточно трёх исходников памяти и Node.
// Загрузчика данных, службы, торгового движка, таймеров, потоков и сети здесь нет.
const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const source=name=>require('node:fs').readFileSync(require('node:path').join(__dirname,name),'utf8');
function load(file,imports){
 const module={};
 const get=name=>{assert.ok(Object.hasOwn(imports,name),name);return imports[name]};
 vm.compileFunction(source(file),['module','require','process'])(module,get,{env:{}});
 return module.exports;
}
const M=load('memory.js',{'./trade.js':{},'./drift.js':{}});
const R=load('memory.cjs',{'node:fs':{},'node:path':{},'node:crypto':{},'node:worker_threads':{isMainThread:true},
 './market.js':{},'./trade.js':{},'./memory.js':M,'./backtest.js':{},'./drift.cjs':{}});
const DAY=864e5,HOUR=36e5,WEEK=7*DAY,now=Date.UTC(2025,1,3)+123;
const one=(opened,x,r,symbol='SUSDT',closed=opened+HOUR)=>({id:symbol+' '+opened,symbol,d:1,opened,closed:r===null?null:closed,x,r});
const q=one(now,[0,0,0,0],null);
const row=(i,a,r)=>one(now-(42-i)*WEEK,[a,0,0,0],r);
const pairs=Array.from({length:40},(_,i)=>i<20?row(i,(i%10+1)*1e-6+(i<10?1e-7:2e-7),i<10?-1.1:1.8):row(i,(i%2===0?1:-1)*(1+(i-20)*.001),-1.1));
const distinct=pairs.map((c,i)=>i<20?row(i,(i+1)*1e-4,c.r):c);
const tiny=distinct.map((c,i)=>i<20?row(i,(i+1)*1e-8,c.r):row(i,c.x[0]*1e-6,c.r));
const smallR=distinct.map((c,i)=>({...c,r:i<8?1.8004:-1.2}));
const json=x=>JSON.parse(JSON.stringify(x));
const packet=(cases,until=now+DAY)=>json(M.pack(cases,[...new Set(cases.map(c=>c.symbol))],until));
const brief=({answer,value})=>({answer,value});
function compare(rows,query=q,until=now+DAY){
 const list=[...rows,query],full=M.recall(M.store(list),query,true),bank=M.unpack(packet(list,until));
 const {fate,...shown}=full;
 assert.deepEqual(R.shadows(list).at(-1),brief(full));
 assert.deepEqual(R.shadows(list,true).at(-1),full);
 assert.equal(R.judge(list).at(-1).answer,full.answer);
 assert.deepEqual(M.screen(bank,query),shown);
 return full;
}
test('округление признаков и исходов больше не меняет состав соседей и знак',()=>{
 for(const rows of [pairs,distinct,tiny,smallR]){
  const full=compare(rows);
  assert.equal(full.answer,'yes');assert.equal(full.weeks,20);assert.equal(full.left.copy,0);
  assert.ok(Math.abs(full.value-(rows===smallR?.00016:.35))<1e-15);
  assert.deepEqual(full.chosen.map(c=>c.id).sort(),rows.slice(0,20).map(c=>c.id).sort());
 }
 // Отрицательные контроли воспроизводят оба переворота при старом округлении.
 const lossy=rows=>rows.map(c=>({...c,r:+c.r.toFixed(3),x:c.x.map(x=>+x.toFixed(6))}));
 const lost=compare(lossy(pairs)),zero=compare(lossy(smallR));
 assert.equal(lost.answer,'no');assert.equal(lost.weeks,10);assert.equal(lost.left.copy,10);
 assert.ok(Math.abs(lost.value+1.1)<1e-15);
 assert.equal(zero.answer,'no');assert.ok(Math.abs(zero.value)<1e-15);
});
test('точные миллисекунды, четыре исходных числа, ноль и неизвестный исход',()=>{
 const rows=[...pairs,one(now-123,[Math.PI,-1e-200,.00123456789,0],Math.SQRT2),q];
 const data=packet(rows),bank=M.unpack(data);
 assert.deepEqual(bank.list,M.store(rows));
 assert.equal(data.cases.at(-1)[2],now);assert.equal(data.cases.at(-1)[4],null);
 assert.equal(compare(rows.slice(0,-1),{...q,x:null}).why,'blank');
 assert.equal(compare([]).answer,'unknown');
});
test('граничные даты, судьба дубля при одновременном входе, копии вопроса и неизвестные данные',()=>{
 const cut=now-WEEK,year=now-365*DAY;
 const a=one(year,[.00011,0,0,0],1,'A'),b=one(year,a.x,-1,'B'),invalid=[
  one(year-1,[0,0,0,1],1),one(cut-1,[.00012,0,0,0],1,'W',cut),
  one(cut-2,[.00013,0,0,0],1,'N',cut+1),one(cut-3,null,1,'X',cut),
  one(cut-4,null,1,'O',now),one(cut-5,[0,0,0,-1e-10],1,'C',cut),
  one(cut-6,a.x,null),one(now+1,[0,0,0,1],1)
 ];
 const rows=[...pairs,b,a,...invalid],v=compare(rows);
 assert.deepEqual(invalid.map(c=>v.fate[c.id]),['old','chosen','near','blank','open','copy','open','open']);
 assert.equal(v.fate[a.id],'chosen');assert.equal(v.fate[b.id],'copy');assert.equal(v.fate[q.id],'self');
 assert.deepEqual(compare([...rows].reverse()),v);
 assert.deepEqual(compare(rows.map(c=>c.id===invalid[7].id?{...c,r:-50}:c)),v);
});
test('нулевой и очень малый разброс, очень большие числа, расстояние ровно один',()=>{
 const constant=distinct.map(c=>({...c,x:[c.x[0],.1,0,0]}));
 assert.equal(compare(constant,{...q,x:[0,.1,0,0]}).answer,'yes');
 assert.equal(compare(constant,{...q,x:[0,.1+Number.EPSILON,0,0]}).left.far,40);
 const modifiers=[1e-200,1e200];
 for(const scale of modifiers){
  const rows=distinct.map(c=>({...c,x:[c.x[0],scale*c.x[0],0,0]}));
  assert.equal(compare(rows).weeks,20);
 }
 const boundary=Array.from({length:30},(_,i)=>({...row(i,0,1),x:[i<15?1:-1,i-1,0,0]}));
 const at=compare(boundary);
 assert.equal(at.chosen[0].id,boundary[1].id);assert.equal(at.chosen[0].far,1);assert.equal(at.weeks,1);
 assert.equal(compare(boundary,{...q,x:[-1e-7,0,0,0]}).fate[boundary[1].id],'far');
});
test('29 и 30 подходящих, 9 и 10 недель, строгое превышение 1e-9',()=>{
 const choose=(n,r)=>[...distinct.slice(0,n),...distinct.slice(20)].map(c=>({...c,r}));
 const few=compare(choose(9,1));assert.equal(few.answer,'unknown');assert.equal(few.left.far,29);
 const nine=compare([...choose(9,1),one(distinct[2].opened+1,[.00021,0,0,0],1)]);
 assert.equal(nine.weeks,9);assert.equal(nine.answer,'unknown');
 const ten=compare(choose(10,1e-9));assert.equal(ten.weeks,10);assert.equal(ten.answer,'no');
 assert.equal(compare(choose(10,1.000001e-9)).answer,'yes');
 assert.equal(compare(choose(10,0)).answer,'no');
});
test('давний последний пример доступен, остаток старых записей учитывается, прошлое вне окна закрыто',()=>{
 const old=one(now-2*M.OLD,[1,2,3,4],1),pending=one(old.opened-1,null,null);
 const rows=[...pairs,old,pending],until=now+180*DAY,shown=compare(rows,q,until);
 assert.equal(shown.weeks,20);assert.equal(shown.left.old,1);assert.equal(shown.left.open,1);
 const bank=M.unpack(packet([...rows,q],until));
 assert.equal(bank.omitted,1);assert.equal(bank.from,now);assert.throws(()=>M.screen(bank,{...q,opened:now-1}));
 const next=one(now+2*M.OLD,q.x,null),expired=M.screen(bank,next);
 assert.deepEqual(expired,M.recall(M.store([...rows,q]),next));assert.equal(expired.answer,'unknown');
});
test('разнородный банк, одинаковые даты и перестановки. Проверяется каждый ответ и состав полного журнала',()=>{
 let seed=73;
 const rnd=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/2**32);
 const rows=[];
 for(let i=0;i<450;i++){
  const t=now-682*DAY+Math.floor(i/2)*3*DAY;
  const x=i%23===0?null:i%17===0?rows[i-1].x:[rnd(),rnd(),rnd()*1e-7,rnd()*.02];
  rows.push(one(t,x,i%19?rnd()*3-1:null,i%2?'A':'B',t+Math.floor(rnd()*10*DAY)+1));
 }
 rows.reverse();
 const canonical=M.store(rows),fast=R.shadows(rows),audit=R.shadows(rows,true),bank=M.unpack(packet(rows));
 let screens=0;
 rows.forEach((c,i)=>{
  const v=M.recall(canonical,c,true);
  assert.deepEqual(fast[i],brief(v));assert.deepEqual(audit[i],v);
  if(c.opened>=bank.from){const {fate,...rest}=v;assert.deepEqual(M.screen(bank,c),rest);screens++}
 });
 assert.ok(screens>10);
});
test('отказ для старого, повреждённого и неподтверждённого пакета',()=>{
 const data=packet([...pairs,q]);
 const old={symbols:data.symbols,cases:data.cases.map(([i,d,o,c,r,...x])=>[i,d,o/HOUR,c/HOUR,r,...x])};
 assert.throws(()=>M.unpack(old),/формат/);
 for(const mutate of [
  d=>d.format=1,d=>d.format=3,d=>d.cases=[],d=>d.trades--,d=>d.from--,d=>d.example.answer='no',
  d=>d.symbols.push(d.symbols[0]),d=>d.cases[0][0]=1,d=>d.cases[0][1]=0,d=>d.cases[0][2]/=HOUR,
  d=>d.cases[0][3]=d.until+1,d=>d.cases[0][4]=null,d=>d.cases[0][5]=Infinity,
  d=>d.cases[0].pop(),d=>d.cases[1]=d.cases[0],d=>d.cases[0][4]=-2
 ]){const copy=json(data);mutate(copy);assert.throws(()=>M.unpack(copy))}
 assert.throws(()=>M.pack([{...q,id:'другой'}],[q.symbol],now));
 assert.throws(()=>M.store([{...q,x:Array(4)}]));
 assert.throws(()=>M.recall([],{...q,x:[1,2,3,NaN]}));
 assert.throws(()=>R.shadows([q,q]));
});
function display(data){
 const elements={};
 const node=()=>({dataset:{},append(){},replaceChildren(...rows){this.children=rows},addEventListener(){}});
 const document={hidden:true,body:node(),getElementById:id=>elements[id]??=node(),createElement:node};
 const code=source('memory-view.js').replace('/* MEMORY */null',()=>JSON.stringify(data));
 vm.runInNewContext(code,{document,Memory:M,setInterval(){}});
 return elements;
}
test('представление читает сериализованный пакет до вывода, малое значение видно, разрешение молчать сохранено',()=>{
 const data={...packet([...smallR,q]),real:{state:'silent',yes:0,no:0},chance:{},runs:200,
  table:['own','even','lift','replay','keep','flip'].flatMap(name=>[0,.1,.2,.4].map(edge=>({name,edge,spoke:0,naive:0})))};
 const view=display(data);
 assert.equal(view.memory.dataset.state,'silent');assert.equal(view.meCase.dataset.answer,'yes');
 assert.match(view.meCase.textContent,/20 разных недель/);assert.match(view.meCase.textContent,/0,00016/);
 assert.match(view.meCase.textContent,/На решение это не влияет/);
 assert.equal(view.meList.children.length,5);
 assert.match(view.meWhy.textContent,/Недостаточно данных/);
 const blank=display({...data,...packet([...smallR,{...q,x:null}])});
 assert.match(blank.meCase.textContent,/мало истории/);assert.equal(blank.meLeft.textContent,'');
 const zero=display({...data,...packet([...smallR.map(c=>({...c,r:0})),q])});
 assert.match(zero.meCase.textContent,/не превысил порог/);assert.equal(zero.meCase.dataset.answer,'no');
 assert.throws(()=>display({...data,format:1}),/формат/);
});
