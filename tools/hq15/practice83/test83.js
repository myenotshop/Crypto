'use strict';
// PRICES=ПАПКА node --test test83.js     На исходы опыта не смотрит: печатает только совпадения и придуманный рынок.
const test=require('node:test'),A=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const T=require(process.env.MODULE83||'./trade83.js'),CORE='../../../screener/core/',M=require(CORE+'market.js'),Trade=require(CORE+'trade.js'),B=require(CORE+'backtest.js');
const Q=900000,DAY=864e5,sets=B.load(process.env.PRICES),short=n=>sets.slice(0,2).map(s=>({...s,rows:s.rows.slice(0,n)}));
const all=s=>Object.fromEntries(['1d','4h','1h','15m'].map(f=>[f,T.read(T.group(s.rows,f))]));
test('старшие свечи: 1 ч и 4 ч как в бэктесте, день полный и с полуночи UTC',()=>{
 for(const s of short(4000)){
  for(const f of ['1h','4h'])A.deepEqual(T.group(s.rows,f),B.group(s.rows,f));
  const d=T.group(s.rows.slice(7,4000),'1d');A.equal(d[0][0]%DAY,0);A.equal(d.length,40);M.validate(d,'1d');
  const part=s.rows.filter(r=>r[0]>=d[3][0]&&r[0]<d[3][0]+DAY);
  A.deepEqual(d[3].slice(0,5),[part[0][0],part[0][1],Math.max(...part.map(r=>r[2])),Math.min(...part.map(r=>r[3])),part.at(-1)[4]]);
 }
});
test('простые точки через мой прогон дают числа progress.json',()=>{
 const want=JSON.parse(fs.readFileSync(path.join(__dirname,CORE,'progress.json'))).versions;
 for(const [tf,coins] of [['1h',200],['15m',0]]){
  const w=want.find(v=>v.tf===tf&&v.width===1),data=sets.map(s=>{const rows=B.group(s.rows,tf);return {...s,rows,at:Trade.decisions(rows,1)}});
  const got=T.study(data,tf,{seed:1000+tf.length*100+tf.charCodeAt(0),coins});
  for(const k of ['trades','open','netR','interval','grossR','costR','fundingR','wins','halves','why'])A.deepEqual(got[k],w[k],tf+' '+k);
  if(coins)for(const k of ['mean','low','high','beaten'])A.equal(got.coin[k],w.coin[k],k);
  A.ok(Math.abs(got.usdt.earned-got.usdt.lost-got.usdt.net)<1e-6&&Math.abs(got.usdt.gross-got.usdt.costs-got.usdt.funding-got.usdt.net)<1e-6);
 }
});
test('старший виден только после своего закрытия, и сразу после него',()=>{
 for(const [of,yf] of [['1d','1h'],['1d','15m'],['4h','15m'],['1h','15m']]){
  const s=short(3000)[0],y=T.group(s.rows,yf),o=T.group(s.rows,of),k=T.seen(y,o,yf,of);
  y.forEach((r,i)=>{const now=M.next(r[0],yf);if(k[i]>=0)A.ok(M.next(o[k[i]][0],of)<=now);if(k[i]+1<o.length)A.ok(M.next(o[k[i]+1][0],of)>now)});
 }
});
// Ряды от руки: старший и событие заданы прямо, ответ известен заранее.
test('вход только по старшему: сторона, «жду», против, спорное место, точка стопа',()=>{
 const H=3600000,D0=Date.UTC(2024,0,1),young=Array.from({length:48},(_,i)=>[D0+i*H,100,101,99,100,1]),old=[[D0,1,1,1,1,1],[D0+DAY,1,1,1,1,1]];
 const v={old:'1d',young:'1h',kind:'слом'},ask=(dir,e,i=30)=>[...T.decisions({rows:young,events:[{i,kind:'слом',k:25,p:97,clear:true,...e}]},{rows:old,say:[[dir],[-dir]]},v).values()].flat();
 A.deepEqual(ask(1,{d:1}),[{d:1,p:97,t:young[25][0],tag:'слом',other:'да',trend:true}]);
 A.equal(ask(-1,{d:-1})[0].trend,true);A.equal(ask(-1,{d:1})[0].trend,false);A.equal(ask(1,{d:-1})[0].other,'старший против');
 A.equal(ask(0,{d:1})[0].trend,false);A.equal(ask(0,{d:1})[0].other,'старший ждёт');A.equal(ask(1,{d:1,clear:false})[0].trend,false);
 A.equal(ask(1,{d:1},10)[0].other,'старший ждёт'); // день ещё не закрыт
 A.equal(ask(1,{d:1,kind:'продолжение'}).length,0);
});
test('точка стопа — самый дальний край с её свечи, цена закрытия по нужную сторону',()=>{
 let n=0;
 for(const s of sets)for(const f of ['1h','15m']){
  const r=T.read(T.group(s.rows,f).slice(0,20000));
  for(const e of r.events)if(e.clear){
   const part=r.rows.slice(e.k,e.i+1),edge=e.d>0?Math.min(...part.map(x=>x[3])):Math.max(...part.map(x=>x[2]));n++;
   A.equal(e.p,edge,`${s.symbol} ${f} ${e.i} ${e.kind}`);A.ok(e.d*(r.rows[e.i][4]-e.p)>0||e.d*(r.rows[e.i][1]-e.p)>0);
  }
 }
 A.ok(n>1000);
});
test('«спорно» у события то же, что Енот говорит словами на этой свече',()=>{
 let bad=0,n=0;
 for(const s of sets){const r=T.read(T.group(s.rows,'15m').slice(0,30000));for(const e of r.events){const why=r.say[e.i][1]||'';n++;bad+=!e.clear;A.equal(e.clear,!/^(спорное место|направление ещё ни разу|первой точки)/.test(why))}}
 A.ok(bad>50&&bad<n/2,bad+' из '+n);
});
test('монетка с долей лонгов: всегда лонг остаётся лонгом, движок не меняется',()=>{
 // Правило из одних лонгов: доля 1, значит монетка обязана повторить само правило.
 const data=short(9000).map(s=>{const rows=B.group(s.rows,'1h'),at=new Map([...Trade.decisions(rows,1)].map(([i,l])=>[i,l.filter(x=>x.d>0)]).filter(([,l])=>l.length));return {...s,rows,at}});
 const x=T.study(data,'1h',{seed:7,coins:3});A.equal(x.same.longs,1);A.ok(Math.abs(x.same.mean-x.netR)<1e-12);A.ok(Math.abs(x.coin.mean-x.netR)>1e-6);
});
test('порядок выводов',()=>{
 const a=(trades,interval,net,gross,same=1)=>T.verdict({trades,interval,coin:{beaten:net,grossBeaten:gross},same:{beaten:same*net,grossBeaten:same*gross}});
 A.equal(a(99,[1,2],1,1),'Мало сделок');A.match(a(200,[-2,-1],0,1),/^Теряет, до расходов лучше/);A.match(a(200,[-2,-1],0,.5),/не лучше/);
 A.equal(a(200,[.1,1],1,1),'Повод проверить на других данных');A.equal(a(200,[.1,1],1,1,.9),'Не видно');
 A.equal(a(200,[-1,1],.5,.97),'Направление что-то даёт, расходы съедают');A.equal(a(200,[-1,1],.9,.9),'Не видно');
});
test('будущее не меняет прошлых решений: обрезка и чужой хвост',()=>{
 const rnd=B.random(83);let n=0;
 for(const s of short(12000)){
  const full=all(s);
  for(let t=0;t<6;t++){
   const cut=3000+Math.floor(rnd()*8000),tail=s.rows.slice(cut).map((r,j)=>{const x=s.rows[(cut+j*7+500)%12000];return [r[0],...x.slice(1)]});
   for(const rows of [s.rows.slice(0,cut),[...s.rows.slice(0,cut),...tail]]){
    const other=all({rows});
    for(const v of T.versions){
     const edge=s.rows[cut-1][0]+Q,done=(r)=>JSON.stringify([...T.decisions(r[v.young],r[v.old],v)].filter(([i])=>M.next(r[v.young].rows[i][0],v.young)<=edge));
     A.equal(done(other),done(full));n+=done(full).length>2;
    }
   }
  }
 }
 A.ok(n>150,String(n));
});
test('на придуманном рынке до расходов пользы нет',{skip:!!process.env.QUICK},()=>{
 // Мелкие шаги: при крупных цена перескакивает стоп, это нашла линия «Риск».
 const walk=(seed,n)=>{const r=B.random(seed),a=.004*Math.sqrt(15/120),rows=[];let p=100;for(let i=0;i<n;i++){let c=p,h=p,l=p;for(let k=0;k<120;k++){c*=1+(r()-.5)*a;if(c>h)h=c;if(c<l)l=c}rows.push([i*Q,p,h,l,c,1]);p=c}return rows};
 const by=[];let N=0;
 for(let k=0;k<+(process.env.MARKETS||60);k++){
  const s=all({rows:walk(8300+k*7,96*210)});let a=0,m=0;
  for(const v of T.versions){const st=Trade.create(),e=Trade.advance(st,s[v.young].rows,v.young,Trade.base,{at:T.decisions(s[v.young],s[v.old],v),funding:[]}).filter(x=>x.type==='exit');for(const x of e){a+=x.r;m++}}
  by.push([a,m]);N+=m;
 }
 const mean=by.reduce((x,y)=>x+y[0],0)/N,err=Math.sqrt(by.reduce((x,[a,m])=>x+(a-mean*m)**2,0))/N;
 console.log(`придуманный рынок: сделок ${N}, до расходов ${mean.toFixed(4)} R, ошибка ${err.toFixed(4)}`);
 A.ok(N>1500);A.ok(Math.abs(mean)<3*err);
});
