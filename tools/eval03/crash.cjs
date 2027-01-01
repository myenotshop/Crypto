'use strict';
// node crash.cjs ПАПКА_CORE [эпизодов] — случайные обрывы и откаты журнала с контрольной точкой. Придуманные данные, около полуминуты.
// Второй счёт: судья помнит всё, что когда-либо было записано целиком, и сам решает, должен ли быть отказ.
const A=require('node:assert/strict'),path=require('node:path'),root=path.resolve(process.argv[2]),N=+process.argv[3]||1500;
const E=require(path.join(root,'exam.js')),X=require(path.join(root,'exam.cjs')),W=require(path.join(root,'world.js')),B=require(path.join(root,'backtest.js'));
const START=Date.UTC(2029,0,1),NOW=START-90*E.DAY,names=['TESTAUSDT'],years=[.25,.25,.25];
const list=B.versions.map(({tf,width})=>({tf,width,trades:60,netR:.31,interval:[.22,.39],coin:{beaten:.99}}));
const plan=k=>({kind:'rehearsal',history:{...X.past(list),symbols:names,to:NOW},pick:list[k],terms:[{mu:.2,years}],start:START,coins:1});
const END=START+91*E.DAY,DATA=[1,2].map(s=>W.market(names,s,START,END,{pull:.1}));
const rnd=B.random(20270101),pick=n=>Math.floor(rnd()*n),count={},tick=k=>count[k]=(count[k]||0)+1;
for(let ep=0;ep<N;ep++){
 let log=[],mark=null,left=Infinity;const past=[[]],answers=new Map();
 // Каждая запись на диск может не случиться: обрыв до неё.
 const disk=f=>{if(left--<=0)throw Error('ОБРЫВ');f()};
 const book={read:()=>log,write:x=>disk(()=>{log=x;past.push(x)}),mark:{read:()=>mark,write:x=>disk(()=>{mark=x})}};
 let t=NOW;
 for(let step=0;step<6;step++){
  if(rnd()<.3){log=past[pick(past.length)];tick('журнал подменён старой копией')}
  // Судья: номер и отпечаток точки против журнала, без кода exam.js.
  const ok=mark===null?log.length===0:log.length-1-mark.n<=1&&(mark.n===-1||log.length>mark.n&&log[mark.n].id===mark.id),was=log,at=mark;
  left=rnd()<.4?pick(5):Infinity;t++;
  const protocols=log.filter(e=>e.type==='protocol'),reading=protocols.length&&rnd()<.6,p=reading?protocols[pick(protocols.length)]:null,d=pick(2);let got,bad;
  try{got=reading?E.open(book,p.id,DATA[d],END+t-NOW):E.enroll(book,plan(pick(9)),t)}catch(e){bad=e.message}
  left=Infinity;
  if(!ok){A.ok(bad,'откат не замечен');A.match(bad,/контрольной точк/);A.equal(log,was);A.equal(mark,at);tick('откат отклонён');continue}
  A.ok(!/контрольной точкой|точки нет|вперёд/.test(bad??''),'целый журнал отклонён: '+bad);
  if(bad){tick(bad==='ОБРЫВ'?'обрыв':'отказ по правилам');continue}
  A.deepEqual(mark,{n:log.length-1,id:log.at(-1).id});
  if(!reading){tick('протокол записан');continue}
  // Главное: на один протокол — одни данные и один ответ, что бы ни случилось раньше.
  if(answers.has(p.id))A.equal(answers.get(p.id),E.sha(got));else answers.set(p.id,E.sha(got));
  // Открытие записано, ответа ещё не было: данные уже закреплены.
  const opened=was.find(e=>e.type==='open'&&e.body.protocol===p.id);if(opened)A.equal(got.data,opened.body.data,'другие данные после открытия');
  tick('ответ прочитан');
 }
}
console.log(N,'эпизодов, нарушений 0',count);
