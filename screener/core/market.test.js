'use strict';
const test=require('node:test'),A=require('node:assert/strict'),M=require('./market.js');
const {marks,waiting,validate,parse,merge,next,frames}=M,MIN=60000;
const sample=[8,7,4,6,7,5,6,7,3,8,7,3,9,8,2,4].map((l,i)=>[i*MIN,10,21-l,l,11,1]);
const raw=(t,f,n=10,c=5)=>[t,'3','7','2',String(c),'1',next(t,f)-1,'9',n];
test('лои, хаи и момент подтверждения',()=>{
 const low=d=>marks(d,2).filter(m=>m.low).map(m=>m.tag);
 A.deepEqual(low(sample),['L','HL','LL','EQL']);
 A.deepEqual(marks(sample,2).filter(m=>!m.low).map(m=>m.tag),['H','LH','HH','EQH']);
 A.deepEqual(low(sample.slice(0,7)),['L']);A.deepEqual(low(sample.slice(0,8)),['L','HL']);
});
test('будущие свечи не меняют прошлые метки, ширина 1–3 и равные цены',()=>{
 for(const w of [1,2,3]){
  const rows=Array.from({length:205},(_,i)=>[i*MIN,4,(i*17%13)+6,(i*7%3)+1,5,1]);rows[5][3]=rows[6][3]=.5;
  for(let n=1;n<rows.length;n++)A.deepEqual(marks(rows.slice(0,n),w),marks(rows,w).filter(m=>m.confirm<n));
 }
});
test('то же на настоящих свечах архива, все интервалы',()=>{
 const h=require('./history.json');A.deepEqual(Object.keys(h).sort(),Object.keys(frames).sort());
 for(const f of Object.keys(frames)){
  const rows=validate(h[f],f);A.ok(rows.length>=70);A.ok(rows.at(-1)[0]<Date.UTC(2026,6,1));
  for(const w of [1,2,3]){
   const all=marks(rows,w);A.ok(all.length>5);
   for(let n=5;n<=rows.length;n+=7)A.deepEqual(marks(rows.slice(0,n),w),all.filter(m=>m.confirm<n));
  }
 }
});
test('кандидат отделён от меток, работает для лоя и хая',()=>{
 A.deepEqual(waiting(sample.slice(0,7),2),{i:5,p:5,low:true,have:1,need:2});
 A.equal(waiting(sample.slice(0,8),2),null);
 A.deepEqual(waiting(sample.slice(0,7),2,false),{i:5,p:16,low:false,have:1,need:2});A.equal(waiting(sample.slice(0,8),2,false),null);
 const up=sample.map(r=>[r[0],11,21-r[3],21-r[2],10,1]);
 A.deepEqual(waiting(up.slice(0,7),2,false),{i:5,p:16,low:false,have:1,need:2});
});
test('разрыв, сдвиг и невозможная свеча отклоняются',()=>{
 A.throws(()=>validate([sample[0],sample[2]],'1m'));A.throws(()=>validate([[0,1,2,3,4]],'1m'));
 A.throws(()=>validate([[1,3,7,2,4]],'1m'));A.throws(()=>validate([[0,3,7,2,4]],'15s'));
 A.equal(next(Date.UTC(2024,1,1),'1M'),Date.UTC(2024,2,1));
});
test('открытая свеча не попадает в закрытые, все интервалы',()=>{
 for(const f of Object.keys(frames)){
  const a=[];let t=f==='1w'?Date.UTC(2024,0,1):Date.UTC(2024,0,1);
  for(let i=0;i<9;i++){a.push(raw(t,f));t=next(t,f)}
  const open=a[8][0],p=parse(a,f,open+1);
  A.equal(p.closed.length,8);A.equal(p.open[0],open);A.equal(p.trades,10);
  // Ровно в момент закрытия свеча уже закрыта.
  const q=parse(a,f,t);A.equal(q.closed.length,9);A.equal(q.open,null);
  // При конфликте разбор не сдвигает срез. Новый запрос в потоке проверяется в source.test.js.
  A.throws(()=>parse(a,f,open-1),{code:'KLINE_AHEAD'});
  A.equal(parse(a,f,open).closed.length,8);
 }
});
test('старый, пустой и повреждённый ответ отклоняется',()=>{
 const a=[0,1,2].map(i=>raw(i*MIN,'1m'));
 A.throws(()=>parse(a,'1m',10*MIN),/устарела/);A.throws(()=>parse([],'1m',1));A.throws(()=>parse(a,'1m',undefined));
 A.throws(()=>parse([a[0],a[2]],'1m',2*MIN+1));A.throws(()=>parse([[...a[0].slice(0,6),5]],'1m',1));
});
test('склейка: новая свеча, пропуск, отставший сервер, исправление истории',()=>{
 const s=sample;
 A.deepEqual(merge(s.slice(0,8),s.slice(5,10),'1m'),s.slice(0,10));
 A.deepEqual(merge(s.slice(0,8),s.slice(5,8),'1m'),s.slice(0,8));
 A.deepEqual(merge(s.slice(0,8),s.slice(8,10),'1m'),s.slice(0,10));
 A.equal(merge(s.slice(0,4),s.slice(6,10),'1m'),null);A.equal(merge([],s,'1m'),null);
 A.throws(()=>merge(s.slice(0,8),s.slice(3,7),'1m'),/старый/);
 const fixed=s.slice(5,10).map(r=>[...r]);fixed[1][4]=12;A.equal(merge(s.slice(0,8),fixed,'1m'),null);
 A.equal(merge(s.slice(4,8),s.slice(0,8),'1m'),null);
});
test('тикер и точность цены',()=>{
 A.equal(M.ticker(' btc '),'BTCUSDT');A.equal(M.ticker('sol/usdt.p'),'SOLUSDT');A.equal(M.ticker('1000pepe'),'1000PEPEUSDT');
 A.equal(M.ticker(''),'');A.equal(M.ticker('a b'),'');A.equal(M.ticker('<x>'),'');
 A.equal(M.decimals([[0,87000.1,87000.25,1,2]]),2);A.equal(M.decimals([[0,1.2e-7,1,1,1]]),8);A.equal(M.decimals([[0,5,5,5,5]]),0);
});
