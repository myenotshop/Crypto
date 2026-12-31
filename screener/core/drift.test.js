'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),D=require('./drift.js'),{random}=require('./backtest.js');
const DAY=864e5,claim={mu:.5,low:.2,from:0};
// Сделки подряд, каждая длится полдня.
const row=(rs,from=0,tag='a')=>rs.map((r,i)=>({id:tag+i,opened:from+i*DAY,closed:from+i*DAY+DAY/2,r}));
const coin=(seed,n,p)=>{const r=random(seed);return Array.from({length:n},()=>r()<p?2:-1)};      // среднее 3p-1
test('пользы не было: ни «пропала», ни «держится»',()=>{
 for(const low of [0,-.1,NaN])for(const r of [2,-1])assert.equal(D.watch({mu:.5,low,from:0},row(Array(400).fill(r))).state,'none');
});
test('мало сделок — не знаю',()=>{
 assert.equal(D.watch(claim,[]).state,'unknown');
 assert.equal(D.watch(claim,row([-1,-1,-1])).state,'unknown');
 assert.equal(D.watch(claim,row([2,2,2])).state,'unknown');
});
test('пропажа и устойчивая польза различаются',()=>{
 assert.equal(D.watch(claim,row(coin(1,300,.2))).state,'lost');
 assert.equal(D.watch(claim,row(coin(1,300,.75))).state,'holds');
});
test('счёт одной ставки руками',()=>{
 const b=D.bettor(1,.5);b.open(['x']);
 const lay=D.SIZES.reduce((s,x)=>s+x/6,0);
 assert.ok(Math.abs(b.worth()-(1-2.5*lay))<1e-12);
 b.close('x',-1);assert.ok(Math.abs(b.worth()-(1+1.5*lay))<1e-12);
 const c=D.bettor(1,.5);c.open(['x']);c.close('x',2);assert.ok(Math.abs(c.worth()-(1-1.5*lay))<1e-12);
 const h=D.bettor(-1,.25);h.open(['x']);h.close('x',2);assert.ok(Math.abs(h.worth()-(1+1.75*lay))<1e-12);
});
// Все исходы дерева: средний итог неправого спорщика ровно 1, даже если сделки открыты вместе и связаны.
test('неправый спорщик в среднем остаётся при своём',()=>{
 for(const [side,m] of [[1,.5],[-1,.5]])for(const shape of ['подряд','вместе','внахлёст','одно движение']){
  let mean=0,least=1;
  for(let mask=0;mask<64;mask++){
   const b=D.bettor(side,m),r=i=>mask>>i&1?2:-1,ids=[0,1,2,3,4,5].map(String);     // шанс 1/2, среднее 0,5
   if(shape==='подряд')ids.forEach((id,i)=>{b.open([id]);least=Math.min(least,b.worth());b.close(id,r(i))});
   if(shape==='вместе'){b.open(ids);least=Math.min(least,b.worth());ids.forEach((id,i)=>b.close(id,r(i)))}
   if(shape==='внахлёст'){b.open(['0','1']);b.close('1',r(1));b.open(['2']);b.close('0',r(0));b.open(['3','4']);least=Math.min(least,b.worth());b.close('4',r(4));b.close('2',r(2));b.open(['5']);b.close('5',r(5));b.close('3',r(3))}
   // Все шесть монет сходили вместе: исход у них один.
   if(shape==='одно движение'){b.open(ids);ids.forEach(id=>b.close(id,r(0)))}
   mean+=b.worth()/64;
  }
  assert.ok(Math.abs(mean-1)<1e-12,shape);assert.ok(least>=0,shape);
 }
});
test('открытые вместе одинаковые сделки не разоряют и не удваивают',()=>{
 const b=D.bettor(1,.5),ids=Array.from({length:50},(_,i)=>'x'+i);b.open(ids);assert.ok(b.worth()>=0);
 for(const id of ids)b.close(id,2);assert.ok(b.worth()>=0&&b.worth()<1);
});
test('неизвестный исход не помогает ни тревоге, ни доверию',()=>{
 for(const p of [.2,.75]){
  const all=row(coin(3,300,p)),holes=all.map((x,i)=>i%4?x:{...x,r:null}),a=D.watch(claim,all),b=D.watch(claim,holes);
  assert.equal(b.waiting,75);assert.equal(b.seen,225);
  if(p<.5)assert.ok(!b.turns.length||b.turns[0].t>=a.turns[0].t);else assert.ok(b.holds<a.holds);
 }
 // Спрятаны все потери, но записи об открытии остались: доверия нет.
 const hidden=row(coin(5,600,.33)).map(x=>x.r<0?{...x,r:null}:x);
 assert.equal(D.watch(claim,hidden).state,'unknown');
});
test('видно только закрытое к этому времени, прошлое не меняется',()=>{
 const all=row(coin(1,300,.2)),end=D.watch(claim,all),t=end.turns[0].t;
 assert.equal(D.watch(claim,all,t-1).state,'unknown');assert.equal(D.watch(claim,all,t).state,'lost');
 const other=all.map(x=>x.closed>t?{...x,r:2}:x);
 assert.deepEqual(D.watch(claim,other,t),D.watch(claim,all,t));
 for(let n=0;n<300;n+=37)assert.deepEqual(D.watch(claim,all,n*DAY),D.watch(claim,all.slice(0,n+1),n*DAY));
});
test('порядок записей и закрытие в один момент не важны',()=>{
 const list=row(coin(4,200,.3)).concat(row(coin(6,200,.3),0,'b'),row(coin(7,200,.3),DAY/2,'c')),a=D.watch(claim,list),r=random(9);
 for(let k=0;k<5;k++)assert.deepEqual(D.watch(claim,[...list].sort(()=>r()-.5)),a);
});
test('решение не знает закрытия в тот же момент',()=>{
 const x=[{id:'a',opened:0,closed:10,r:-1},{id:'b',opened:10,closed:20,r:-1}],y=[{...x[0],closed:11},x[1]];
 assert.equal(D.watch(claim,x).against,D.watch(claim,y).against);
 assert.notEqual(D.watch(claim,x).against,D.watch(claim,[{...x[0],closed:9},x[1]]).against);
});
test('после тревоги доверие возвращают только новые сделки',()=>{
 const bad=row(coin(1,200,.2)),lost=D.watch(claim,bad),from=200*DAY;
 assert.equal(lost.state,'lost');
 assert.equal(D.watch(claim,bad.concat(row([2,2,2,2,2],from,'n'))).state,'lost');
 const back=D.watch(claim,bad.concat(row(coin(2,300,.75),from,'n')));
 assert.deepEqual(back.turns.map(x=>x.state),['lost','back']);assert.equal(back.need,40);assert.notEqual(back.state,'lost');
 // Старые удачи, дошедшие поздно, не в счёт.
 const late=row(Array(200).fill(2),0,'l').map(x=>({...x,closed:x.closed+400*DAY}));
 assert.equal(D.watch(claim,bad.concat(late)).turns.filter(x=>x.state==='back').length,0);
});
test('доверие стареет',()=>{
 const good=row(coin(1,300,.75)),then=row(coin(8,1100,.5),300*DAY,'n');      // 0,5 R: заявлено верно, но выше прежнего нет
 assert.equal(D.watch(claim,good).state,'holds');
 const idle=D.watch(claim,good.concat([{id:'z',opened:1200*DAY,closed:1201*DAY,r:2}]));
 assert.equal(idle.state,'unknown');
 assert.equal(D.watch(claim,good,1200*DAY).state,'unknown');assert.equal(D.watch(claim,good,300*DAY).state,'holds');assert.ok(D.watch(claim,good.concat(then)).seen===1400);
});
test('убыток хуже границы не даёт сказать «держится»',()=>{
 const x=D.watch(claim,row([-9,...coin(1,300,.75)]));assert.equal(x.broken,true);assert.notEqual(x.state,'holds');
 const y=D.watch(claim,row([...coin(1,200,.2),-9,...coin(1,300,.75)]));assert.deepEqual(y.turns.map(x=>x.state),['lost']);assert.equal(y.state,'lost');
});
test('негодные записи — отказ',()=>{
 const x=row([1,1]);
 for(const bad of [[x[0],x[0]],[{...x[0],r:Infinity}],[{...x[0],r:NaN}],[{...x[0],closed:x[0].opened}],[{...x[0],id:undefined}],[{...x[0],opened:.5}],[{...x[0],opened:NaN}],[{...x[0],opened:'1'}],[{...x[0],opened:-9.5}],[{...x[0],opened:-9},{...x[0],opened:-9}]])assert.throws(()=>D.watch(claim,bad));
 for(const from of [undefined,NaN,.5])assert.throws(()=>D.watch({...claim,from},x));
 assert.throws(()=>D.watch(claim,x,NaN));assert.throws(()=>D.watch(claim,x,null));assert.throws(()=>D.watch({...claim,low:0},[x[0],x[0]]));
});
// Второй счёт для сверки, написан иначе: каждое состояние считается с начала, без общих кошельков.
function slow(claim,trades,now){
 const {mu,from}=claim,seen=trades.filter(x=>x.opened>=from&&x.opened<=now),shut=x=>x.r!==null&&x.closed<=now;
 const times=[...new Set(seen.flatMap(x=>shut(x)?[x.opened,x.closed]:[x.opened]))].sort((a,b)=>a-b);
 // Состояние спорщика после каждого момента. Берёт сделки, открытые не раньше a.
 const path=(side,m,a)=>{
  const W=side>0?3-m:m+3,sum=times.map(()=>0);
  for(const s of [.005,.01,.02,.05,.1,.2]){
   let cash=1/6;const bet=new Map();
   times.forEach((t,i)=>{
    const now=seen.filter(x=>x.opened===t&&t>=a),part=now.length?Math.min(s,1/(W*now.length))*cash:0;
    for(const x of now)bet.set(x,part);
    cash-=part*W*now.length;
    for(const x of bet.keys())if(shut(x)&&x.closed===t)cash+=bet.get(x)*(W+(side>0?m-x.r:x.r-m));
    sum[i]+=cash;
   });
  }
  return sum;
 };
 const turns=[],bad=times.map(t=>seen.some(x=>shut(x)&&x.closed<=t&&Math.abs(x.r)>3));
 let a=from,need=20,i=0,start=from;
 for(;;){
  const p=path(1,mu,a);let k=i;while(k<times.length&&p[k]<need)k++;
  if(k===times.length)break;
  turns.push({t:times[k],state:'lost'});
  const q=path(-1,mu/2,times[k]+1);let j=k+1;while(j<times.length&&(bad[j]||q[j]<need))j++;
  if(j>=times.length)return {state:'lost',turns};
  turns.push({t:times[j],state:'back'});need*=2;i=j+1;start=times[j];a=start+1;
 }
 const last=now<Infinity?now:times.at(-1),years=Math.floor((last-start)/(365*DAY)),old=start+Math.max(0,years-1)*365*DAY,h=path(-1,mu/2,years>1?old:a).at(-1);
 return {state:!bad.at(-1)&&h>=20?'holds':'unknown',turns,against:path(1,mu,a).at(-1),holds:h};
}
test('второй счёт даёт то же',()=>{
 const count={};
 for(let seed=1;seed<=60;seed++){
  const r=random(seed),list=[];let t=-5;
  // Польза меняется кусками: пропадает, возвращается, пропадает снова. Сделки перекрываются и начинаются вместе.
  const p=[[.8,.05,.95,.05],[.5,.5,.5,.5],[.9,.9,.9,.9],[.05,.95,.95,.95],[.85,.9,.85,.05],[.05,.95,.05,.95]][seed%6];
  for(let k=0;k<560;k++){t+=Math.floor(r()*3)*(seed%2?1:4);list.push({id:'q'+k,opened:t*DAY,closed:(t+1+Math.floor(r()*6))*DAY,r:r()<.04?null:r()<p[Math.floor(k/140)]?2:-1})}
  if(seed%10===0)list[Math.floor(r()*560)].r=-4;
  for(const now of [Infinity,Math.floor(t*(.3+.7*r()))*DAY]){
   const a=D.watch(claim,list,now),b=slow(claim,list,now);
   assert.equal(a.state,b.state,seed+' '+now);assert.deepEqual(a.turns.map(({t,state})=>({t,state})),b.turns);
   if(b.against!==undefined){assert.ok(Math.abs(a.against-b.against)<1e-9*Math.max(1,b.against));if(a.broken)assert.equal(a.holds,null);else assert.ok(Math.abs(a.holds-b.holds)<1e-9*Math.max(1,b.holds))}
   count[a.state]=(count[a.state]||0)+1;for(const x of a.turns)count['turn '+x.state]=(count['turn '+x.state]||0)+1;if(a.turns.length>2)count.again=(count.again||0)+1;if(a.broken)count.broken=(count.broken||0)+1;
  }
 }
 for(const k of ['holds','unknown','lost','turn back','again','broken'])assert.ok(count[k]>2,k+' '+JSON.stringify(count));
});
test('когда впервые «держится»',()=>{
 const good=row(coin(1,300,.75)),{held}=D.watch(claim,good);
 assert.ok(held>0);assert.equal(D.watch(claim,good,held).state,'holds');assert.equal(D.watch(claim,good,held-1).state,'unknown');
 assert.equal(D.watch(claim,row([-9,...coin(1,300,.75)])).held,null);
});
test('нижняя граница выше самой пользы — непонятное обещание',()=>assert.equal(D.watch({mu:.1,low:.2,from:0},row([1,1])).state,'none'));
test('доход выше границы: тревоги больше нет, «держится» тоже, отказа нет',()=>{
 const x=D.watch(claim,row([3.2,...coin(1,300,.2)]));assert.equal(x.state,'unknown');assert.equal(x.over,true);assert.equal(x.against,null);
 assert.notEqual(D.watch(claim,row([3.2,...coin(1,300,.75)])).state,'holds');
 const y=D.watch(claim,row([2.26,...coin(1,300,.2)]));assert.equal(y.state,'lost');assert.equal(y.over,false);
});
// Предел обещания: половина историй плохая целиком, и это видно по прошлым сделкам. Среднее по всем историям равно заявленному, а тревог много.
test('плохая полоса, видная заранее, даёт тревогу чаще 5%',()=>{
 let n=0;for(let s=1;s<=200;s++)n+=D.watch({mu:.5,low:.5,from:0},row(coin(s,300,s%2?.3:.7))).turns.length>0;assert.ok(n>60,String(n));
 let m=0;for(let s=1;s<=400;s++)m+=D.watch({mu:.5,low:.5,from:0},row(coin(s,300,.5))).turns.length>0;assert.ok(m>0&&m/400<.05+3*Math.sqrt(.05*.95/400),String(m));
});
