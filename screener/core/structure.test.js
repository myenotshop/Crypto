'use strict';
const test=require('node:test'), A=require('node:assert/strict'), fs=require('node:fs');
const {scan,swings,direction}=require('./structure.js');
const MIN=60000;
const rows=(...bars)=>bars.map((b,i)=>[i*MIN,...b,1]);
const start=Array.from({length:24},(_,i)=>[85+i,87+i,84+i,86+i]);
const pull=[[109,109,103,104],[104,105,100,101],[101,102,90,98]];
const inside=[[98,107,98,106],[106,106,95,100]];
const run=[[100,112,99,111],[111,115,110,114],[114,120,112,118]];
const base=[...start,...pull,...inside];
const reverse=[[118,119,113,114],[114,115,109,110],[110,111,104,105],
               [105,124,100,104],[104,105,88,89],[89,90,86,87],[87,88,84,85]];
const mirror=a=>a.map(([t,o,h,l,c,v])=>[t,300-o,300-l,300-h,300-c,v]);
const only=(s,k)=>s.events.filter(e=>e.type===k);

test('Swing проверяет по одной свече слева и справа, тени, равенство и внешний бар',()=>{
 const a=rows([6,11,4,7],[7,12,3,6],[6,10,5,8]);
 A.deepEqual(swings(a.slice(0,2)),[]);
 A.deepEqual(swings(a).map(m=>[m.tag,m.i,m.p,m.confirm]),[['SH',1,12,2],['SL',1,3,2]]);
 for(const i of [0,2]){
   const z=a.map(r=>r.slice());z[i][2]=12;z[i][3]=3;
   A.deepEqual(swings(z),[]);
 }
});

test('На 23 барах старт недоступен, на 24 разрешён. Боковой участок не задаёт направление',()=>{
 const a=rows(...start);
 A.equal(direction(a,22),0);A.equal(direction(a,23),1);A.equal(direction(mirror(a),23),-1);
 A.deepEqual(scan(rows(...Array(50).fill([10,11,9,10]))).events,[]);
});

test('Права точки. Внутренняя вершина 107 не заменяет 110, до CONF у 90 нет статуса HL',()=>{
 const a=rows(...base,...run);
 A.deepEqual(scan(a.slice(0,26)).marks,[]);
 for(let n=27;n<=31;n++){
   const partial=scan(a.slice(0,n));
   A.deepEqual(partial.marks.map(m=>[m.tag,m.p,m.confirm]),[['HH',110,26]]);
   A.equal(partial.guard,undefined);A.equal(partial.level,110);
   A.equal(only(partial,'CONF').length,0);
 }
 const s=scan(a);
 A.deepEqual(s.marks.map(m=>[m.i,m.p,m.tag,m.confirm]),[[23,110,'HH',26],[26,90,'HL',31]]);
 A.equal(s.guard,90);A.deepEqual(only(s,'CONF')[0].bodies,[29,30,31]);
 A.deepEqual(scan(mirror(a)).marks.map(m=>[m.i,m.p,m.tag,m.confirm]),[[23,190,'LL',26],[26,210,'LH',31]]);
});

test('Только тень, касание линии и доджи не увеличивают счёт. Пропуск между разными телами допустим',()=>{
 const a=rows(...base,[100,114,99,110],[110,114,99,101],[101,113,100,111],
              [111,115,110,111],[111,113,99,102],[102,106,101,104],[104,114,103,113]);
 A.deepEqual([30,31,32,33,34,35].map(n=>scan(a.slice(0,n)).toward),[0,0,1,1,2,2]);
 for(const x of [a,mirror(a)]){
   const e=only(scan(x),'CONF')[0];
   A.deepEqual(e.bodies,[31,33,35]);A.equal(e.at,35);
   A.equal(e.bodies.filter(i=>e.d*(x[i][4]-e.level)>0).length,2);
 }
});

test('Возврат третьей отделён от подтверждения последующим закрытием для CONF и зеркала',()=>{
 const a=rows(...base,run[0],run[1],[114,116,103,105],[105,109,104,108],[108,113,107,112]);
 for(const x of [a,mirror(a)]){
   const snap=x.slice(0,32),held=scan(snap),back=scan(snap,{allowReturn:true});
   A.equal(held.toward,3);A.equal(held.guard,undefined);A.equal(only(held,'CONF').length,0);
   A.equal(only(back,'CONF')[0].at,31);A.deepEqual(only(back,'CONF')[0].bodies,[29,30,31]);
   A.equal(only(scan(x.slice(0,33)),'CONF').length,0);
   A.equal(only(scan(x),'CONF')[0].at,33);
 }
});

test('Три тела за защищённой опорой. Возврат третьей не даёт BOS в базовом режиме',()=>{
 const a=rows(...base,...run,...reverse.slice(0,-1),[87,95,86,94],[94,98,91,95],[95,95,84,86]);
 for(const x of [a,mirror(a)]){
   const cut=x.slice(0,39);
   A.equal(only(scan(cut),'BOS').length,0);
   A.equal(only(scan(cut,{allowReturn:true}),'BOS')[0].at,38);
   A.equal(only(scan(x),'BOS')[0].at,40);
 }
});

test('Тень 124 перед BOS старше ближайшей вершины 120. Три тела внутри неё не дают обратный BOS',()=>{
 const a=rows(...base,...run,...reverse,[85,122,85,121],[121,123,120,122],[122,123,120,121]);
 for(const [x,guard] of [[a,124],[mirror(a),176]]){
   const s=scan(x);
   A.equal(only(s,'BOS').length,1);
   A.equal(only(s,'BOS')[0].at,38);
   A.equal(s.guard,guard);
 }
});

test('После CONF следующий HH расположен правее HL. Более ранняя высокая тень не становится новым HH',()=>{
 const a=rows(...base,[100,125,99,107],[107,108,89,100],...run,
              [118,119,113,114],[114,115,109,110],[110,111,104,105]);
 for(const x of [a,mirror(a)]){
   const s=scan(x);
   A.equal(s.marks[1].i,30);
   A.ok(s.marks.length>2);
   A.equal(s.marks[2].i,33);
 }
});

test('История Binance. Обрезка справа сохраняет уже известные события и точки во всех режимах',()=>{
 const h=require('./history.json');
 for(const a of Object.values(h)){
   const sw=swings(a);
   for(const allowReturn of [false,true]){
     const s=scan(a,{allowReturn});
     const ends=new Set([0,1,23,24,a.length-1,a.length]);
     for(const i of [...s.events.map(e=>e.at),...s.marks.map(m=>m.confirm)]){ends.add(i);ends.add(i+1)}
     for(const n of ends){
       const b=a.slice(0,n),prefix=scan(b,{allowReturn});
       A.deepEqual(prefix.marks,s.marks.filter(m=>m.confirm<n));
       A.deepEqual(prefix.events,s.events.filter(e=>e.at<n));
       A.deepEqual(swings(b),sw.filter(m=>m.confirm<n));
     }
   }
 }
});

// External data, kept outside the repository. Use fapi klines in timestamp order.
const fixture=process.env.ENOT_BTC_M1;
test('BTCUSDT M1 Киев 31.12.2026 02:00–04:35. У поддержки 50 648,8 не было BOS',
     {skip:fixture?false:'Для повтора укажи ENOT_BTC_M1, путь к исходному JSON Binance'},()=>{
 const first=Date.parse('2026-12-31T00:00:00Z'),last=first+155*MIN;
 const a=JSON.parse(fs.readFileSync(fixture,'utf8')).map(r=>r.slice(0,6).map(Number))
  .filter(r=>r[0]>=first&&r[0]<last);
 A.equal(a.length,155);a.forEach((r,i)=>A.equal(r[0],first+i*MIN));
 A.equal(Math.min(...a.slice(60).map(r=>r[3])),50661.5);
 for(const allowReturn of [false,true]){
   const s=scan(a,{allowReturn});
   A.deepEqual(s.marks.map(m=>[m.tag,m.i,m.p,m.confirm]),
     [['HH',36,51220.8,39],['HL',38,50648.8,62],['HH',60,51740,73]]);
   A.equal(s.guard,50648.8);A.equal(s.level,51740);
   A.equal(only(s,'BOS').length,0);A.deepEqual(only(s,'CONF')[0].bodies,[60,61,62]);
   A.equal(scan(a.slice(0,62),{allowReturn}).guard,undefined);
   A.equal(scan(a.slice(0,63),{allowReturn}).guard,50648.8);
 }
});

test('Общий бар HL и наибольшей тени не даёт права на HH на той же свече',()=>{
 const a=rows(...base,...run.slice(0,2),[114,125,88,119],[119,120,111,112],
              [112,115,110,111],[111,113,105,108],[108,110,100,105]);
 for(const x of [a,mirror(a)]){
   const s=scan(x);
   A.equal(s.marks[1].i,31);A.equal(s.marks[1].confirm,31);
   A.ok(s.marks.slice(2).every(m=>m.i>31));
 }
});

const data=process.env.ENOT_BINANCE_DIR;
test('Все 30 блоков Binance и десять серий M3. Порядок, цена опоры, права пробоя, зеркальные стороны',
     {skip:data?false:'Для внешних рядов укажи ENOT_BINANCE_DIR'},t=>{
 const path=require('node:path');
 let series=0,bos=0,conf=0,marks=0;
 function check(a){
   series++;
   for(const allowReturn of [false,true]){
     const state=scan(a,{allowReturn});
     let prior=-1;
     for(const m of state.marks){
       A.ok(m.i>prior&&m.i<=m.confirm);prior=m.i;
       A.equal(m.p,a[m.i][m.low?3:2]);marks++;
     }
     for(const [i,e] of state.events.entries()){
       if(e.type==='start')continue;
       A.ok(e.bodies.length>=3);A.equal(e.bodies.at(-1),e.at);
       let prev=state.events[i-1].at;
       for(const k of e.bodies){
         A.ok(k>prev&&k<=e.at);prev=k;
         const [,o,,,c]=a[k];A.notEqual(o,c);A.ok(Math.max(e.d*(o-e.level),e.d*(c-e.level))>0);
       }
       if(!allowReturn)A.ok(e.d*(a[e.at][4]-e.level)>0);
       const from=e.type==='BOS'?e.from:e.extreme;
       A.ok(e.bodies[0]>from);
       const p=e.d>0?Math.min(...a.slice(from+1,e.at+1).map(x=>x[3])):
                      Math.max(...a.slice(from+1,e.at+1).map(x=>x[2]));
       const next=state.events[i+1];
       A.equal(next?(next.type==='BOS'?next.level:next.previous):state.guard,p);
       if(e.type==='CONF'){A.equal(e.ref,p);conf++}else{A.equal(e.type,'BOS');bos++}
     }
   }
 }
 for(const block of ['older',''])for(const coin of ['BTC','ETH','LINK','SOL','XRP'])for(const tf of ['1h','15m','1m']){
   const b=JSON.parse(fs.readFileSync(path.join(data,block+coin+tf+'.json'),'utf8'));
   A.equal(b.t.length,8000);
   const a=b.t.map((s,i)=>[1000*s,b.o[i],b.h[i],b.l[i],b.c[i],b.v[i]]);
   check(a);
   if(tf==='1m'){
     const triples=[];
     for(let i=0;i+2<a.length;i++)if(a[i][0]%(3*MIN)===0){
       const z=a.slice(i,i+3);
       triples.push([a[i][0],a[i][1],Math.max(...z.map(r=>r[2])),Math.min(...z.map(r=>r[3])),a[i+2][4],z.reduce((s,r)=>s+r[5],0)]);
     }
     check(triples);
   }
 }
 A.equal(series,40);
 t.diagnostic('Два режима, пересекающиеся данные. '+JSON.stringify({series,bos,conf,marks}));
});

test('Старшая опора доступна лишь после закрытия группы, повторный счёт BOS исключён',()=>{
 const {context}=require('./structure.js');
 const a=rows(...base,...run);
 const small=a.flatMap(([t,o,h,l,c])=>Array.from({length:3},(_,j)=>[t*3+j*MIN,o,h,l,c,1]));
 const local={events:[{at:94,type:'BOS',d:-1},{at:95,type:'BOS',d:-1}]};
 A.deepEqual(context(small.slice(0,95),'1m',{events:[]}).flags,[]);
 // M15 -> H1, four children; the first candidate is one bar too early.
 const quarters=a.flatMap(([t,o,h,l,c])=>Array.from({length:4},(_,j)=>[(t*4+j*MIN)*15,o,h,l,c,1]));
 const probes={events:[{at:126,type:'BOS',d:-1},{at:127,type:'BOS',d:-1}]};
 A.deepEqual(context(quarters,'15m',probes).flags.map(x=>[x.at,x.ref]),[[127,90]]);
 A.equal(context(quarters.slice(0,127),'15m',{events:probes.events.slice(0,1)}).flags.length,0);
 A.equal(context(quarters,'15m',{events:[{at:127,type:'BOS',d:1}]}).flags.length,0);
 A.equal(context(small,'1M',local).flags.length,0);
});
test('Д57 · при сломе старые два тела CONF больше не действуют',()=>{
 const a=rows(...base,...run,...reverse.slice(0,3),[105,122,104,121],[121,122,104,105],
 [105,106,88,89],[89,91,86,88],[88,89.5,84,85],[85,121.8,84.5,121.5]);
 for(const x of [a,mirror(a)]){
  const s=scan(x);
  A.deepEqual(s.events.map(e=>e.type),['start','CONF','BOS']);
  A.equal(s.toward,0);
 }
});
test('Д58 · исходный диапазон нарушен до первой опоры. Новый поиск без ложного BOS',()=>{
 const btc=require('./history.json');
 for(const tf of ['1m','4h']) {
  const a=btc[tf],s=scan(a);
  A.equal(s.events.filter(e=>e.type==='start').length,2);
  A.deepEqual(s.events.map(e=>e.type),['start','start','CONF']);
  A.ok(s.marks.every((m,i)=>!i||m.i>s.marks[i-1].i));
  for(let n=1;n<=a.length;n+=11){
    const p=scan(a.slice(0,n));
    A.deepEqual(p.events,s.events.filter(e=>e.at<n));
    A.deepEqual(p.marks,s.marks.filter(m=>m.confirm<n));
  }
 }
});
test('Д58 · CONF снимает два старых тела BOS. Прокол новой опоры одним телом не ломает тренд',()=>{
 const a=rows(...base,...run,...reverse.slice(0,3),[105,109.5,87.5,88],[88,92,87,91],
 [91,122,90.5,121],[121,124,120.5,123],[123,126,122,125],[125,125.5,85,86]);
 for(const x of [a,mirror(a)]){
  const s=scan(x);A.deepEqual(s.events.map(e=>e.type),['start','CONF','CONF']);
  A.equal(s.against,1);A.equal(s.guard,x===a?87:213);
 }
});
test('Д58 · одно тело завершает сразу оба счёта в альтернативной версии',()=>{
 const a=rows(...base,...run,...reverse.slice(0,3),[105,122,104,121],[121,122,104,105],
 [105,106,88,89],[89,91,86,88],[88,123,84,122]);
 for(const x of [a,mirror(a)]){
  const s=scan(x,{allowReturn:true});A.equal(s.ambiguous.length,1);
  A.deepEqual(s.events.map(e=>e.type),['start','CONF']);A.equal(only(scan(x),'CONF').length,2);
 }
});

test('Д59 · после отмены новый диапазон заново требует три тела',()=>{
 const falling=Array.from({length:27},(_,i)=>[85-i,86-i,83-i,84-i]);
 const bits=[...start,...falling,[58,87,57,86],[86,90,85,89],[89,92,87,91]];
 const a=rows(...bits);
 for(const z of [a,mirror(a)]){
  const v=[1,2,3].map(n=>scan(z.slice(0,bits.length-3+n)));
  A.ok(v.every(s=>only(s,'start').length===2&&only(s,'BOS').length===0));
  A.deepEqual(v.map(s=>s.d),z===a?[-1,-1,0]:[1,1,0]);
 }
});
test('Д59 · после двух одновременных сигналов даже длинное продолжение не меняет состояние',()=>{
 const a=rows(...base,...run,...reverse.slice(0,3),[105,122,104,121],[121,122,104,105],
 [105,106,88,89],[89,91,86,88],[88,123,84,122]);
 for(const z of [a,mirror(a)]){
  const before=scan(z,{allowReturn:true});
  A.equal(before.ambiguous.length,1);
  const after=scan(z.concat(rows(...start,...pull,...run).map(r=>[r[0]+z.length*MIN,...r.slice(1)])),{allowReturn:true});
  A.deepEqual(after,before);
 }
});
