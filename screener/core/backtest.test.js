'use strict';
const test=require('node:test'),A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const B=require('./backtest.js'),Q=900000;
const {walk,markets}=require('./null.cjs');
test('старшие свечи только полные и по границам UTC',()=>{
 const rows=walk(9,103).slice(3),h=B.group(rows,'1h');A.equal(h[0][0],4*Q);A.equal(h.length,24);
 A.equal(h[0][1],rows[1][1]);A.equal(h[0][4],rows[4][4]);A.equal(h[0][2],Math.max(...rows.slice(1,5).map(r=>r[2])));
});
test('на случайных рынках правило в среднем не отличается от монетки, повтор даёт то же самое',()=>{
 const all=[0,10,20,30].map(k=>B.study({tf:'15m',width:1},markets(k)));
 A.deepEqual(B.study({tf:'15m',width:1},markets(0)),all[0]);
 for(const a of all){
  A.ok(a.trades>200);A.ok(a.interval[0]<a.netR&&a.netR<a.interval[1]);A.ok(Math.abs(a.grossR)<.15);
  A.ok(a.netR<a.grossR);A.ok(Math.abs(a.grossR-a.costR-a.fundingR-a.netR)<1e-9);
 }
 // Один рынок может попасть в хвост, поэтому смотрим среднее. Полная проверка на 60 рынках в null.cjs.
 const mean=all.reduce((x,a)=>x+a.coin.beaten,0)/4;A.ok(mean>.1&&mean<.9,String(mean));
});
test('монеты с разным началом: ответ не зависит от имени первой, сделки не теряются',()=>{
 const T0=Date.UTC(2024,0,1),coin=(symbol,seed,from,n)=>{
  let x=seed,p=50000;const rnd=k=>(x=x*48271%2147483647)%k,rows=[];
  for(let i=0;i<n;i++){const o=p,c=o+rnd(401)-200;rows.push([T0+(from+i)*Q,o,Math.max(o,c)+rnd(90),Math.min(o,c)-rnd(90),c,1]);p=c>20000&&c<90000?c:50000}
  return {symbol,rows,funding:[]};
 };
 const long=coin('LONG',7,0,96*84),late=coin('LATE',77,96*49,96*35),v={tf:'1h',width:1};
 const third=coin('MID',777,96*20,96*50),[a,...rest]=[[long,late,third],[late,long,third],[third,late,long],[late,third,long]].map(s=>B.study(v,s));
 A.ok(a.trades>20);A.ok(Math.abs(a.curve.at(-1)-a.totalR)<.01);
 for(const b of rest)A.deepEqual(b,a);
});
test('закрытый период отклоняется',()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-'));
 try{fs.writeFileSync(path.join(dir,'X.json'),JSON.stringify({symbol:'X',rows:[[Date.UTC(2026,6,1),1,1,1,1,1]],funding:[]}));A.throws(()=>B.load(dir),/закрытый период/)}
 finally{fs.rmSync(dir,{recursive:true})}
});
// Снятая монета. Условия: tools/data01/DELISTED.md в ветке claude/enot-data-check.
const Trade=require('./trade.js'),H=36e5;
const near=(a,b)=>A.ok(Math.abs(a-b)<1e-9,a+' '+b);
test('закрытие при снятии: числа посчитаны руками',()=>{
 const rows=[...Array(30)].map((_,i)=>[i*H,100,104,98,101,1]);rows[1][3]=90;rows[1][2]=112;rows[8][3]=94;rows[8][2]=109;rows[29]=[29*H,101,104,100,103,1];
 const pos=d=>({...Trade.create(),pos:{d,t:7*H,entry:100,stop:100-5*d,target:100+10*d,risk:5,qty:2},plan:{d:1}});
 // Лонг: +3×2, расходы 0,0007×(100+103)×2, риск 10. Плохой: минимум последних суток 94 ниже стопа 95. Свеча 1 с минимумом 90 старше суток.
 let s=pos(1),[e]=Trade.finish(s,rows,'1h');near(e.netR,(6-.2842)/10);A.equal(e.why,'delisted');A.equal(s.pos,null);A.equal(s.plan,null);
 near(Trade.finish(pos(1),rows,'1h',Trade.base,{},'delisted',true)[0].netR,(-12-.2716)/10);
 near(Trade.finish(pos(-1),rows,'1h')[0].netR,(-6-.2842)/10);
 near(Trade.finish(pos(-1),rows,'1h',Trade.base,{},'delisted',true)[0].netR,(-18-.2926)/10);
 rows[8][3]=98;rows[8][2]=104;near(Trade.finish(pos(1),rows,'1h',Trade.base,{},'delisted',true)[0].netR,(-10-.273)/10);
 near(Trade.finish(pos(1),rows,'1h',Trade.base,{funding:[[8*H,.001],[29*H,.002]]})[0].netR,(6-.2842-.2-.404)/10);
 A.deepEqual(Trade.finish(Trade.create(),rows,'1h'),[]);
 // Пустые свечи архива после снятия цены не дают.
 const blank=[...rows,[30*H,50,50,50,50,0],[31*H,50,50,50,50,0]];e=Trade.finish(pos(1),blank,'1h')[0];near(e.netR,(6-.2842)/10);A.equal(e.bar,29*H);
});
const T0=Date.UTC(2024,0,1),noisy=(seed,n)=>{let x=seed,p=50000;const rnd=k=>(x=x*48271%2147483647)%k,rows=[];
 for(let i=0;i<n;i++){const o=p,c=o+rnd(401)-200;rows.push([T0+i*Q,o,Math.max(o,c)+rnd(90),Math.min(o,c)-rnd(90),c,1]);p=c}return rows};
test('снятая монета в бэктесте: сделка закрыта, прежние не изменились',()=>{
 const all=noisy(7,96*40),v={tf:'1h',width:1};let seen=0,tail=0,plans=0,worse=0;
 for(let n=96*30;n<96*30+160;n+=3){
  const rows=all.slice(0,n),coin=ended=>({symbol:'X',rows,funding:[],...(ended?{ended:rows.at(-1)[0]+Q}:{})});
  const run=B.group(rows,'1h',true),state=Trade.create(),ev=Trade.advance(state,run,'1h',Trade.base,{funding:[]}).filter(e=>e.type==='exit');
  const a=B.study(v,[coin(false)]),b=B.study(v,[coin(true)]);
  A.equal(a.delisted,undefined);A.equal(b.open,0);
  if(state.plan)plans++;
  if(!state.pos){A.equal(b.delisted,undefined);A.equal(b.trades,ev.length);if(ev.length>a.trades)tail++;continue}
  seen++;A.equal(b.delisted.trades,1);A.equal(b.trades,ev.length+1);A.equal(b.why.delisted,1);
  const p=state.pos,c=rows.at(-1)[4],net=(p.d*(c-p.entry)-.0007*(p.entry+c))/p.risk;near(b.delisted.netR,net);
  near(b.netR,(ev.reduce((s,e)=>s+e.netR,0)+net)/(ev.length+1));near(b.delisted.badNetR,Trade.finish(JSON.parse(JSON.stringify(state)),run,'1h',Trade.base,{funding:[]},'delisted',true)[0].netR);if(b.delisted.badNetR<b.delisted.netR-.01)worse++;
  near(b.delisted.allBadNetR,(ev.reduce((s,e)=>s+e.netR,0)+b.delisted.badNetR)/(ev.length+1));
 }
 A.ok(worse>5&&seen>10&&tail>0&&plans>0,[seen,tail,plans].join());
});
test('старшая свеча снятой монеты остаётся неполной, живой — отбрасывается',()=>{
 const rows=noisy(9,103).slice(3);A.equal(B.group(rows.slice(0,-2),'1h').length,24);
 const h=B.group(rows.slice(0,-2),'1h',true);A.equal(h.length,25);A.equal(h[24][4],rows.at(-3)[4]);A.deepEqual(h.slice(0,24),B.group(rows.slice(0,-2),'1h'));
 const whole=rows.slice(0,-3);A.equal(B.group(whole,'1h').at(-1)[4],whole.at(-1)[4]);A.deepEqual(B.group(whole,'1h',true),B.group(whole,'1h'));
});
test('монетка закрывается при снятии так же',()=>{
 const rows=noisy(7,96*30+3),v={tf:'1h',width:1},a=B.study(v,[{symbol:'X',rows,funding:[]}]),b=B.study(v,[{symbol:'X',rows,funding:[],ended:rows.at(-1)[0]+1}]);
 A.notDeepEqual(a.coin,b.coin);
});
test('конец торгов из check.jsonl: только при точном совпадении',()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-')),rows=noisy(3,8),last=rows.at(-1)[0];
 const load=text=>{if(text===null)fs.rmSync(path.join(dir,'check.jsonl'),{force:true});else fs.writeFileSync(path.join(dir,'check.jsonl'),text);return B.load(dir)[0]};
 const line=(ended,symbol='X')=>JSON.stringify({symbol,ended})+'\n';
 try{
  fs.writeFileSync(path.join(dir,'X.json'),JSON.stringify({symbol:'X',rows,funding:[]}));
  A.equal(load(null).ended,undefined);A.equal(load(line(null)).ended,null);A.equal(load('{"symbol":"X"}\n').ended,null);
  A.equal(load(line(last+1)).ended,last+1);A.equal(load(line(last+Q)).ended,last+Q);
  for(const bad of [line(last),line(last+Q+1),line(last-Q),line('x'),line(last+.5),line(null,'Y'),line(null)+line(null),line(null)+'{"ended":null}\n','не json'])A.throws(()=>load(bad),undefined,bad);
  for(const none of ['',line(null,'Y')])A.throws(()=>load(none),/нет монеты X/);
 }finally{fs.rmSync(dir,{recursive:true})}
});
