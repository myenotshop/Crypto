'use strict';
const test=require('node:test'),A=require('node:assert/strict'),crypto=require('node:crypto'),{execFileSync}=require('node:child_process');
const T=require('./trade.js'),V=require('./account.js'),M=require('./market.js');
const H=3600000,near=(a,b,e=1e-9)=>A.ok(Math.abs(a-b)<e,a+' ≠ '+b),cfg={...T.base,atr:2,buffer:0,maxCost:9};
const up=[[104,106,102,105],[106,110,105,107],[106,107,100,102],[106,120,106,118],[116,117,105,108],[108,113,107,112]];
const make=list=>list.map(([o,h,l,c],i)=>[i*H,o,h,l,c,1]);
const run=(list,money=1000,c=cfg)=>{const s=T.create(money,-1,1000);return {s,e:T.advance(s,make(list),'1h',c),rows:make(list)}};
const exit=(net,x={})=>({type:'exit',net,costs:1,funding:null,...x}),fill=amount=>({type:'refill',amount});
// План в примере: цена 112, стоп 105. На единицу риска 7 + 0,0007 × 217 = 7,1519, при 1% заявка равна 0,1566 счёта.
const need=5*7.1519/(.01*112);
test('пополнение ровно тогда, когда заявка меньше 5 USDT, и отдельной записью перед планом',()=>{
 let x=run(up,need+1e-6);A.ok(!x.e.some(e=>e.type==='refill'));A.equal(x.e.at(-1).type,'plan');
 x=run(up,need-1e-6);A.deepEqual(x.e.slice(-2).map(e=>e.type),['refill','plan']);
 const r=x.e.at(-2);near(r.equity,1000+need,1e-5);near(r.deposited,1000+need,1e-5);A.equal(r.count,1);A.equal(r.t,6*H);
 near(x.s.equity,1000+need,1e-5);A.equal(x.s.refills,1);
 x=run(up,need-1e-6,{...cfg,refill:false});A.deepEqual([x.e.at(-1).type,x.e.at(-1).why],['skip','money']);A.equal(x.s.deposited,need-1e-6);
 // Пополнение равно начальной сумме. При глубоком минусе вносится столько раз, сколько нужно, а бесполезное не вносится.
 const small=T.create(20);A.equal(T.advance(small,make(up),'1h',cfg).at(-2).amount,20);A.equal(small.equity,40);
 x=run(up,-2500);A.deepEqual(x.e.slice(-4).map(e=>e.type),['refill','refill','refill','plan']);A.equal(x.s.equity,500);A.equal(x.s.deposited,500);
 x=run(up,-50000);A.equal(x.e.at(-1).why,'money');A.equal(x.s.equity,-50000);A.equal(x.s.refills,0);
});
test('риск 2% вдвое больше риска 1%, но заявка не больше счёта',()=>{
 const tail=[...up,[112,114,111,113]],q=r=>run(tail,1000,{...cfg,risk:r}).e.at(-1).qty;
 near(q(.02),2*q(.01));near(q(.5)*112,1000);
});
test('постоянный риск: от начальной суммы, пополнение при счёте меньше риска',()=>{
 const c={...cfg,stake:1000,leverage:10},tail=[...up,[112,114,111,113]];
 near(run(tail,500,c).e.at(-1).qty,10/7.1519);
 A.ok(!run(up,10,c).e.some(e=>e.type==='refill'));A.ok(run(up,9.99,c).e.some(e=>e.type==='refill'));
});
test('пополнение не заработок: итог, проценты и просадка по ручному счёту',()=>{
 const s=V.summary([exit(200),exit(-700),fill(1000),exit(-300),exit(50)]);
 A.equal(s.deposited,2000);A.equal(s.refills,1);A.equal(s.equity,1250);A.equal(s.net,-750);near(s.netShare,-.375);
 A.equal(s.earned,250);near(s.earnedShare,.125);A.equal(s.lost,1000);near(s.lostShare,.5);A.equal(s.trades,4);A.equal(s.wins,2);
 // Пик 1200, после пополнения 2200. Внизу 1200: падение 1000, а доля наибольшая до пополнения, 700 из 1200.
 A.equal(s.drop,1000);near(s.dropShare,700/1200);
 const only=V.summary([fill(1000),fill(1000)]);A.equal(only.net,0);A.equal(only.earned,0);A.equal(only.drop,0);A.equal(only.netShare,0);
 const t=V.total([s,V.summary([exit(100)])]);
 A.equal(t.runs,2);A.equal(t.broke,1);A.equal(t.deposited,3000);A.equal(t.equity,2350);A.equal(t.net,-650);near(t.netShare,-650/3000);A.equal(t.drop,1000);A.equal(t.start,2000);
});
test('монету сняли с торгов: последняя цена, плохой исход, план отменён',()=>{
 const list=[...up,[112,114,111,113],[113,120,106,118]],a=run(list),b=run(list),p={...a.s.pos};A.ok(p.qty>0);
 const [x]=T.finish(a.s,a.rows,'1h',cfg);A.equal(x.why,'delisted');A.equal(x.price,118);near(x.net,(118-112)*p.qty-.0007*230*p.qty);A.equal(a.s.pos,null);near(a.s.equity,1000+x.net);
 const [y]=T.finish(b.s,b.rows,'1h',cfg,{},'delisted',true);A.equal(y.price,100);A.ok(y.net<x.net);
 // Худшая цена суток берётся и до входа, она может быть хуже стопа.
 const deep=run(list);deep.s.pos.stop=99;A.equal(T.finish(deep.s,deep.rows,'1h',cfg,{},'delisted',true)[0].price,99);
 const flip=list.map(([o,h,l,c])=>[300-o,300-l,300-h,300-c]),c=run(flip);A.equal(c.s.pos.d,-1);A.equal(T.finish(c.s,c.rows,'1h',cfg,{},'delisted',true)[0].price,200);
 // Пустые свечи после снятия не дают цену.
 const dead=run([...list,[99,99,99,99]]);dead.rows.at(-1)[5]=0;const again=run(list),z=T.finish(again.s,dead.rows,'1h',cfg)[0];A.equal(z.price,118);A.equal(z.bar,7*H);
 const none=run(up);A.ok(none.s.plan);A.deepEqual(T.finish(none.s,none.rows,'1h',cfg),[]);A.equal(none.s.plan,null);A.equal(none.s.equity,1000);
 // Больше суток назад не смотрим.
 const old=run([...list,...Array.from({length:30},()=>[118,119,117,118])]);old.s.pos.stop=200;old.s.pos.d=1;old.s.pos.stop=118;
 A.equal(T.finish(old.s,old.rows,'1h',cfg,{},'delisted',true)[0].price,117);
});
test('сохранение в JSON между свечами не меняет пополнений',()=>{
 const rows=require('./history.json')['15m'],c={...T.base,risk:.02},s0=T.create(3,-1,1000),all=T.advance(s0,rows,'15m',c);
 A.ok(all.some(e=>e.type==='refill'));
 let s=T.create(3,-1,1000),out=[];for(let n=1;n<=rows.length;n++){out.push(...T.advance(s,rows.slice(0,n),'15m',c));s=JSON.parse(JSON.stringify(s))}
 A.deepEqual(out,all);A.deepEqual(s,s0);near(V.summary(all,3).equity,s0.equity);A.equal(V.summary(all,3).deposited,s0.deposited);
});
// Тот же рынок и те же строки, что в verify.py --selftest.
function market(seed,n,tf,wild){
 const [jump,body,wick]=wild?[3000,300,1500]:[120,200,90],size=M.next(0,tf),rows=[];let x=seed,price=50000;
 const rnd=k=>{x=x*48271%2147483647;return x%k};
 for(let i=0;i<n;i++){const o=price+(rnd(20)===0?rnd(2*jump+1)-jump:0),c=o+rnd(2*body+1)-body,h=Math.max(o,c)+rnd(wick),l=Math.min(o,c)-rnd(wick);rows.push([1700006400000+i*size,o,h,l,c,1]);price=20000<c&&c<90000?c:50000}
 return rows;
}
const F=['stop','entry','target','price','qty','net','equity'];
const line=e=>e.type==='refill'?['refill',e.t,...[e.amount,e.equity,e.deposited].map(v=>v.toFixed(5))].join(' '):[e.type,e.t,e.d,e.why||'-',...F.map(k=>e[k]===undefined||e[k]===null?'-':e[k].toFixed(5))].join(' ');
const sum=events=>crypto.createHash('sha256').update(events.map(line).join('\n')).digest('hex').slice(0,16);
test('независимый расчёт на Python совпал с Енотом, включая пополнения',()=>{
 const lines=execFileSync(process.platform==='win32'?'python':'python3',['-B',require('node:path').join(__dirname,'verify.py'),'--selftest'],{encoding:'utf8',env:{...process.env,PYTHONIOENCODING:'utf8'}}).trim().split(/\r?\n/).slice(0,-1).map(s=>s.split(' '));
 let refills=0;A.equal(lines.length,51);
 for(const x of lines){
  if(x[0]==='поздно'){
   const rows=market(+x[1],3000,'1h',false),size=36e5,at=T.decisions(rows,1),s=T.create(1000,rows[249][0]),e=[];
   for(let n=251;n<=rows.length;n++){const known=rows[n-1][0]+size;e.push(...T.advance(s,rows.slice(0,n),'1h',T.base,{at,now:known+T.base.late+(rows[n-1][0]/size%3?0:1)}))}
   A.ok(+x[2]>5);A.equal(e.filter(v=>v.why==='late').length,+x[2]);A.equal(sum(e),x[4],x.join(' '));A.ok(V.agree(e,s));
  }else if(x[0]==='пополнение'){
   const rows=market(+x[2],3000,'15m',true),e=T.advance(T.create(6,rows[249][0],1000),rows,'15m',{...T.base,risk:+x[1]});
   refills+=e.filter(v=>v.type==='refill').length;A.equal(e.filter(v=>v.type==='refill').length,+x[3]);A.equal(sum(e),x[5],x.join(' '));
  }else{
   const [tf,width,seed,kind,,want]=x,rows=market(+seed,3000,tf,kind==='скачки'),fund=[];for(let t=rows[0][0];t<rows.at(-1)[0];t+=28800000)fund.push([t,(Math.floor(t/28800000)%7-3)/10000]);
   A.equal(sum(T.advance(T.create(1000,rows[249][0]),rows,tf,{...T.base,width:+width},{funding:fund})),want,x.join(' '));
  }
 }
 A.ok(refills>=4);
});
test('журнал сам объясняет счёт: любая подмена и пропажа записи видна',()=>{
 const rows=market(77,1500,'15m',true),s=T.create(6,rows[249][0],1000),first={type:'refill',amount:0};let e=T.advance(s,rows,'15m',{...T.base,risk:.02});
 // Начало с почти пустого счёта: сводим к обычному началу 1000 записью о прошлом убытке.
 const past=[{type:'plan',t:1,d:1,stop:9},{type:'enter',d:1,t:1,entry:10,stop:9,target:12,qty:1},{type:'exit',opened:1,entry:10,qty:1,net:-994,costs:0}];e=[...past,...e];s.deposited=1000+s.refills*1000;
 A.ok(V.agree(e,s));A.ok(first&&e.some(x=>x.type==='refill')&&e.filter(x=>x.type==='exit').length>10);
 for(let i=0;i<e.length;i++)if(e[i].type!=='skip')A.equal(V.agree(e.filter((_,k)=>k!==i),s),false,i+' '+e[i].type);
 for(const [k,v] of [['equity',s.equity+.01],['deposited',s.deposited+1000],['refills',s.refills+1],['pos',s.pos?null:{d:1,t:1,qty:1,entry:1,stop:.5,target:2,risk:.5}],['plan',s.plan?null:{d:1,stop:1,bar:1}]])A.equal(V.agree(e,{...s,[k]:v}),false,k);
 // На каждой свече журнал сходится, и любое поле открытой позиции проверяется.
 const q=T.create(1000,rows[249][0]),log=[],at=T.decisions(rows,1);let open=0,plans=0;
 for(let n=251;n<900;n++){log.push(...T.advance(q,rows.slice(0,n),'15m',T.base,{at}));A.ok(V.agree(log,q),String(n));
  if(q.pos){open++;for(const k of ['d','t','qty','entry','stop','target'])A.equal(V.agree(log,{...q,pos:{...q.pos,[k]:q.pos[k]+1}}),false,k);A.equal(V.agree(log,{...q,pos:null}),false)}
  if(q.plan){plans++;for(const k of ['d','stop','bar'])A.equal(V.agree(log,{...q,plan:{...q.plan,[k]:q.plan[k]+1}}),false,k)}}
 A.ok(open>10&&plans>3);
});
test('пропуск свечи входа не съедает план, граница 5 USDT без ошибки округления, пустой список',()=>{
 const s=T.create(1000),rows=make([...up,[112,114,111,113],[113,120,106,118]]);T.advance(s,rows.slice(0,6),'1h',cfg);const plan={...s.plan},hole=rows.filter((_,i)=>i!==6);
 for(let k=0;k<2;k++)A.throws(()=>T.advance(s,hole,'1h',cfg),/Пропущена свеча/);A.deepEqual(s.plan,plan);A.equal(T.advance(s,rows,'1h',cfg)[0].type,'enter');
 // При риске 50% заявка равна счёту: ровно 5 USDT хватает при любой цене.
 for(let k=.01;k<3;k+=.01){const r=make(up.map(b=>b.map(v=>v*k))),q=T.create(5,-1,1000);A.equal(T.advance(q,r,'1h',{...cfg,risk:.5}).at(-1).type,'plan');A.equal(q.refills,0,String(k))}
 A.ok(Array.from({length:299},(_,i)=>112*(i+1)/100).some(p=>5/p*p<5));
 const low=T.create(need*1.001,-1,1000),wide=T.advance(low,make([...up,[118,119,117,118]]),'1h',cfg);A.equal(wide.at(-1).why,'money');A.equal(low.pos,null);
 A.equal(V.total([]).netShare,0);
});
