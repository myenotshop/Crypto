'use strict';
// Из screener/radar: node --test путь/qa.test.js
const {test}=require('node:test'),A=require('node:assert/strict'),fs=require('fs'),vm=require('vm'),path=require('path');
const F=require(path.resolve('focus.js')),M=60000,T=1800000000000,S='STRKUSDT';
const base=()=>({T,c:Array(42).fill(100).concat(Array(8).fill(99))}); // SMA9 ниже SMA50
const msg=(v,t,x=false,o={})=>({e:'kline',s:o.s||S,E:T+t,k:{t:o.bar??T,T:(o.bar??T)+M-1,x,s:o.s||S,i:'1m',c:String(v),...(o.h?{h:String(o.h),l:String(o.l)}:{})}});
const run=(m,...a)=>{const d=msg(...a);return m.ingest(d,d.E+24)};
const st=u=>u?u.events.map(e=>e.status):null;
function page(){ // настоящая собранная страница, имитация сети, кадров и часов
 const el={},ws=[],q=[],tm=new Map();let id=0,now=T+500,blob;
 class WS{constructor(){ws.push(this)}send(){}close(){this.closed=1}}
 class D extends Date{static now(){return now}}
 const doc={hidden:false,addEventListener(){},createElement:()=>({click(){}}),getElementById:k=>el[k]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})}};
 const c=vm.createContext({crypto:require("node:crypto"),document:doc,WebSocket:WS,Date:D,AbortController,URL:{createObjectURL:()=>'',revokeObjectURL(){}},Blob:class{constructor(a){blob=a[0]}},
  requestAnimationFrame:f=>q.push(f),performance:{now:()=>now-T,timeOrigin:T},setInterval(){},setTimeout(f,ms){tm.set(++id,[now+ms,f]);return id},clearTimeout(k){tm.delete(k)}});
 for(const [,s] of fs.readFileSync('Enot-Radar.html','utf8').matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(s,c);
 c.input={T,local:now,now,res:[[S,base()],['SOLUSDT',base()]]};vm.runInContext('snap=input;running=true',c);
 return {el,ws,doc,at(t){for(const [k,[w,f]] of [...tm])if(w<=T+t){tm.delete(k);now=w;f()}now=T+t},
  pick(s=S){el.rows.onclick({target:{dataset:{focus:s}}});return ws.at(-1)},
  put(w,...a){w.onmessage?.({data:JSON.stringify(msg(...a))})},frame(){for(const f of q.splice(0))f()},
  out(){el.focusExport.onclick();return JSON.parse(blob).events}};
}
// --- расхождения
test('1 спорное закрытие отзывает подтверждение своей минуты',()=>{
 const m=F.model(S,base());run(m,112,1000);for(let i=9;i<60;i+=9)run(m,112,i*1000);
 A.deepEqual(st(run(m,112,60000,true)),['confirmed']);
 const u=run(m,98,60001,true);
 A.ok(u.events.some(e=>e.status==='unknown'&&e.bar===T),JSON.stringify(u.events));
});
test('2 новый минимум между сообщениями рвёт сигнал',()=>{
 const m=F.model(S,base()),o={h:112,l:99};run(m,99,500,false,{h:99,l:99});A.deepEqual(st(run(m,112,1000,false,o)),['early']);
 const all=[];for(let i=9;i<60;i+=9)all.push(...st(run(m,112,i*1000,false,{h:112,l:i<18?99:90})));
 A.ok(all.includes('unknown'),'l упал до 90, а выгрузка: '+all.concat(st(run(m,112,60000,true,{h:112,l:90}))));
});
test('3 выход из равенства создаёт ровно одно раннее событие',()=>{
 const c=Array(41).fill(100).concat(Array(9).fill(101)),m=F.model(S,{T,c});A.equal(F.side(c),1);
 // подобрать цену закрытия, при которой SMA9 = SMA50 в пределах допуска кода
 let lo=1,hi=101;for(let i=0;i<200;i++){const v=(lo+hi)/2;F.side(c.slice(1).concat(v))>0?hi=v:lo=v}
 A.equal(F.side(c.slice(1).concat(lo)),0,'равенство не найдено');
 A.deepEqual(st(run(m,lo,1000)),[]);for(let i=9;i<60;i+=9)run(m,lo,i*1000);A.deepEqual(st(run(m,lo,60000,true)),[]);
 A.deepEqual(st(run(m,120,60500,false,{bar:T+M})),['early']);
 A.deepEqual(st(run(m,120,61000,false,{bar:T+M})),[],'повторного раннего события нет');
});
test('4 вытесненный кадр не занижает задержку',()=>{
 let now=0,r;const q=[],m=F.meter(f=>q.push(f),()=>now,()=>true,s=>r=s);
 const a={received:0};m.submit(a,()=>{});now=90;m.submit({received:90},()=>{});
 for(const t of [100,116]){now=t;for(const f of q.splice(0))f()}
 A.equal(r.p95,116,'первое сообщение ждало 116 мс, в статистике '+r.p95);
});
test('5 остановка сразу после закрытия оставляет границу',()=>{
 const p=page(),w=p.pick();for(let i=1;i<60;i+=9){p.at(i*1000);p.put(w,112,i*1000)}
 p.at(60000);p.put(w,112,60000,true);p.at(60100);p.el.focusStop.onclick();
 A.equal(p.out().at(-1).status,'unknown');
});
test('6 обрыв сообщает время последнего сообщения',()=>{
 const p=page(),w=p.pick();p.at(1000);p.put(w,112,1000);p.at(11000);A.deepEqual(p.out().map(e=>e.status),['early']);
 p.at(14000);const e=p.out().at(-1);A.equal(e.status,'unknown');A.equal(e.tick.local,T+13000);A.equal(e.tick.lastExchange,T+1000);
});
// --- контроли
test('7 смена пары при отложенном кадре',()=>{
 const p=page(),w=p.pick(),old=w.onmessage;p.at(1000);p.put(w,112,1000);p.frame();const n=p.pick('SOLUSDT');
 p.at(1100);old({data:JSON.stringify(msg(98,1100))});p.put(n,112,1100,false,{s:'SOLUSDT'});p.at(1116);p.frame();p.at(1132);p.frame();
 const e=p.out();A.deepEqual(e.map(x=>[x.symbol,x.status]),[[S,'early'],[S,'unknown'],['SOLUSDT','early']]);
 A.equal(e[0].tick.frame,null);A.equal(e[2].tick.frameMs,32);A.match(p.el.focusText.textContent,/SOLUSDT/);
});
test('8 потеря закрытия, повтор и неполная минута',()=>{
 let m=F.model(S,base());run(m,112,1000);A.equal(run(m,112,1000),null);for(let i=9;i<60;i+=9)run(m,112,i*1000);
 A.deepEqual(st(run(m,112,60100,false,{bar:T+M})),['unknown']);A.equal(run(m,112,60200,true),null);
 m=F.model(S,base());A.deepEqual(st(run(m,112,10001)),['partial','early']);
 m=F.model(S,base());A.deepEqual(st(run(m,112,10000)),['early']); // порог: до 10 с пропуск начала не помечен
});
test('9 пропуск до и после раннего пересечения',()=>{
 let m=F.model(S,base());run(m,99,1000);A.deepEqual(st(run(m,112,12000)),['partial','early']);
 A.deepEqual(st(run(m,98,13000)),['cancelled']);
 m=F.model(S,base());run(m,112,1000);A.deepEqual(st(run(m,112,12000)),['partial','unknown','early']);
 for(let i=20;i<60;i+=9)run(m,112,i*1000);A.deepEqual(st(run(m,112,60000,true)),['confirmed']); // относится ко второму early
});
test('10 граница: событие показано в списке, а в выгрузке frame=null',()=>{
 const p=page(),w=p.pick();p.at(1000);p.put(w,112,1000);p.at(1010);p.put(w,113,1010);
 p.at(1016);p.frame();p.at(1032);p.frame();
 A.match(p.el.focusLog.textContent,/Предварительно/);A.equal(p.out()[0].tick.frame,null);
});
test('11 граница: кадр реже сообщений, рисуем, но замеров нет',()=>{
 const p=page(),w=p.pick();for(let i=1;i<=20;i++){p.at(1000+i*250);p.put(w,112+i/10,1000+i*250);p.frame()}
 A.match(p.el.focusText.textContent,/предварительно/);A.match(p.el.focusSpeed.textContent,/нужны новые кадры/);
});

