'use strict';
const test=require('node:test'),A=require('node:assert/strict'),T=require('./trade.js'),M=require('./market.js');
const H=3600000,near=(a,b)=>A.ok(Math.abs(a-b)<1e-9,a+' ≠ '+b);
const cfg={...T.base,atr:2,buffer:0,maxCost:9};
// Рост: H 110 → L 100 → HH 120 → HL 105, подтверждение на следующей свече.
const up=[[104,106,102,105],[106,110,105,107],[106,107,100,102],[106,120,106,118],[116,117,105,108],[108,113,107,112]];
const make=list=>list.map(([o,h,l,c],i)=>[i*H,o,h,l,c,1]);
const run=(list,opt={},c=cfg)=>{const s=T.create();return {s,e:T.advance(s,make(list),'1h',c,opt)}};
const kinds=e=>e.map(x=>x.type+(x.why?':'+x.why:''));
const mirror=list=>list.map(([o,h,l,c])=>[300-o,300-l,300-h,300-c]);
test('лонг по HL после HH: план, вход на следующем открытии, цель, расходы',()=>{
 const {e,s}=run([...up,[112,114,111,113],[113,127,112,126]]);
 A.deepEqual(kinds(e).slice(-3),['plan','enter','exit:target']);
 const [plan,enter,exit]=e.slice(-3);
 A.equal(plan.t,6*H);A.equal(plan.stop,105);A.equal(enter.t,6*H);A.equal(enter.entry,112);A.equal(enter.target,126);
 A.equal(exit.price,126);near(exit.r,2);near(exit.costs,.0007*(112+126)*enter.qty);near(exit.netR,(14-.0007*238)/7);near(s.equity,1000+exit.net);
 // Риск вместе с расходами не больше 1%, позиция не больше счёта.
 A.ok(enter.qty*(7+.0007*(112+105))<=10+1e-9);A.ok(enter.qty*112<=1000);
});
test('шорт зеркален лонгу',()=>{
 const tail=[[112,114,111,113],[113,127,112,126]],a=run([...up,...tail]).e.at(-1),b=run(mirror([...up,...tail])).e.at(-1);
 A.equal(b.d,-1);A.equal(b.why,'target');near(a.r,b.r);near(b.entry,300-a.entry);near(b.stop,300-a.stop);
});
test('стоп: касание, гэп через стоп, обе границы в одной свече',()=>{
 const at=x=>run([...up,...x]).e.at(-1);
 let q=at([[112,113,105,106]]);A.equal(q.why,'stop');A.equal(q.price,105);near(q.r,-1);A.ok(q.netR<-1);
 q=at([[112,113,111,112],[98,99,97,98]]);A.equal(q.why,'gap');A.equal(q.price,98);near(q.r,-2);
 q=at([[112,130,104,110]]);A.equal(q.why,'both');A.equal(q.price,105);
 // Открытие выше цели не улучшает исполнение, даже если потом был стоп.
 q=at([[112,113,111,112],[140,141,90,100]]);A.equal(q.why,'target');A.equal(q.price,126);
});
test('отказы: открытие за стопом, нет тренда, дорого, занято',()=>{
 A.equal(run([...up,[104,106,103,105]]).e.at(-1).why,'gap');
 // Последний максимум ниже предыдущего.
 const flat=up.map(r=>[...r]);flat[3]=[106,109,106,108];flat[4]=[108,108.5,105,106];flat[5]=[106,108,106,107];
 A.deepEqual(kinds(run(flat).e).at(-1),'skip:trend');
 const c=run(up,{}, {...cfg,maxCost:.01}).e.at(-1);A.equal(c.why,'cost');near(c.share,.0014*112/7);
 const long=[...up,[112,118,111,117],[117,119,110,116],[116,118,111,117]];
 A.ok(kinds(run(long).e).includes('skip:busy')||run(long).s.pos);
});
test('финансирование: лонг платит, шорт получает, только пока позиция открыта',()=>{
 const tail=[[112,114,111,113],[113,120,112,118],[118,127,112,126]];
 const rate=[[6*H,.01],[7*H+3,.01],[8*H,.01],[9*H,.01]];
 const a=run([...up,...tail],{funding:rate}).e.at(-1);near(a.funding,a.qty*(113+118)*.01);near(a.net,a.gross-a.costs-a.funding);
 const b=run(mirror([...up,...tail]),{funding:rate}).e.at(-1);near(b.funding,-b.qty*(187+182)*.01);
 A.equal(run([...up,...tail]).e.at(-1).funding,null);
});
const real=()=>require('./history.json')['1h'];
test('будущее не меняет прошлых решений, все ширины, настоящие свечи',()=>{
 for(const width of [1,2,3]){
  const rows=real(),c={...T.base,width},all=T.advance(T.create(),rows,'1h',c);
  A.ok(all.some(e=>e.type==='exit'),String(width));
  for(let n=20;n<rows.length;n+=9){
   const cut=rows.slice(0,n),edge=M.next(cut.at(-1)[0],'1h'),got=T.advance(T.create(),cut,'1h',c);
   A.deepEqual(got,all.slice(0,got.length));
   A.ok(all.slice(got.length).every(e=>e.t>=edge));
  }
 }
});
test('по одной свече, с сохранением в JSON и с укороченной историей — то же самое',()=>{
 const rows=real(),all=T.advance(T.create(),rows,'1h');
 let s=T.create(),out=[];
 for(let n=1;n<=rows.length;n++){out.push(...T.advance(s,rows.slice(0,n),'1h'));s=JSON.parse(JSON.stringify(s))}
 A.deepEqual(out,all);
 s=T.create();out=T.advance(s,rows.slice(0,300),'1h');out.push(...T.advance(s,rows.slice(200),'1h'));
 A.deepEqual(out,all);
});
test('у каждой позиции есть стоп с нужной стороны, позиции не пересекаются, счёт сходится',()=>{
 for(const f of ['1m','15m','1h','4h','1d']){
  const s=T.create(),e=T.advance(s,require('./history.json')[f],f,{...T.base,maxCost:9});let open=null,sum=1000;
  for(const x of e){
   if(x.type==='enter'){A.equal(open,null);A.ok(x.d*(x.entry-x.stop)>0&&x.d*(x.target-x.entry)>0);open=x}
   if(x.type==='exit'){A.equal(x.opened,open.t);A.equal(x.stop,open.stop);open=null;sum+=x.net}
  }
  near(s.equity,sum);
 }
});
