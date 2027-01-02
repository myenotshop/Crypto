'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),M=require('./memory.js'),R=require('./memory.cjs'),D=require('./drift.js'),{random}=require('./backtest.js');
const DAY=864e5,HOUR=36e5,NOW=400*DAY;
// Случай: вход в день day, живёт полдня. Признаки рядом с нулём, если не сказано иначе.
const one=(id,day,r=1,x)=>({id,opened:day*DAY,closed:day*DAY+DAY/2,r,x:x||[.001*day,0,0,0]});
// 60 случаев по одному в неделю не хватает на год, поэтому каждые шесть дней. Разброс задают далёкие случаи.
const base=(r=1)=>Array.from({length:60},(_,k)=>one('b'+k,37+k*6,r,k%4===3?[1,1,1,1].map(v=>v*(k%8===3?9:-9)+k*.001):[.001*k,.001,0,0]));
const flat30=r=>Array.from({length:30},(_,k)=>one('e'+k,40+k*9,r(k),[k*1e-6,0,0,0]));
const ask={id:'q',opened:NOW,x:[0,0,0,0]};
const say=(cases,q=ask)=>M.recall(M.store(cases),q,true);
test('похожие случаи голосуют, у каждого известна судьба',()=>{
 const y=say(base(1)),n=say(base(-1));
 assert.equal(y.answer,'yes');assert.equal(y.value,1);assert.equal(n.answer,'no');assert.equal(n.value,-1);
 assert.equal(Object.keys(y.fate).length,60);
 assert.equal(y.chosen.length+Object.values(y.left).reduce((a,b)=>a+b),60);assert.ok(y.left.far>0&&y.chosen.length>=10);
 for(const c of y.chosen)assert.equal(y.fate[c.id],'chosen');
 assert.deepEqual(y.chosen.map(c=>c.far),[...y.chosen.map(c=>c.far)].sort((a,b)=>a-b));
 assert.equal(say(base(0)).answer,'no');       // ровно ноль — не польза
 const third=flat30(k=>[.1,.2,-.3][k%3]);assert.ok(Math.abs(say(third,{...ask,x:[14.5e-6,0,0,0]}).value)<1e-9);assert.equal(say(third,{...ask,x:[14.5e-6,0,0,0]}).answer,'no');
});
test('свой исход, будущее и своё движение не попадают',()=>{
 const x=[0,0,.001,0],at=(id,opened,closed)=>({id,opened,closed,r:-50,x:x.map((v,k)=>v+k*1e-4+opened*1e-16)}),cut=NOW-M.NEAR;
 const bad={q:at('q',NOW,NOW+HOUR),later:at('later',NOW+HOUR,NOW+2*HOUR),still:at('still',NOW-20*DAY,NOW),wait:{...at('wait',NOW-30*DAY,0),r:null},near:at('near',cut-DAY,cut+1),old:at('old',NOW-M.OLD-1,NOW-M.OLD+DAY),blank:{...at('blank',NOW-50*DAY,NOW-49*DAY),x:null}};
 const y=say([...base(1),...Object.values(bad)]);
 assert.equal(y.value,1);assert.deepEqual(Object.keys(bad).map(id=>y.fate[id]),['self','open','open','open','near','old','blank']);
 // На границах: кончился ровно неделю назад и открыт ровно год назад — ещё берём.
 const edge=say([...base(1),at('week',cut-DAY,cut),at('year',NOW-M.OLD,NOW-M.OLD+DAY)]);
 assert.equal(edge.fate.week,'chosen');assert.equal(edge.fate.year,'chosen');assert.ok(edge.value<1);
});
test('подмена будущего ответа не меняет',()=>{
 const past=base(1),tail=r=>[one('f1',401,r),one('f2',395,r),{...one('f3',300,r),closed:NOW}];
 assert.deepEqual(say([...past,...tail(5)]),say([...past,...tail(-5)]));
});
test('копия под другим именем: вопроса — нет совсем, другого случая — один голос',()=>{
 const twin=one('чужое имя',200,-50,[...ask.x]),y=say([...base(1),twin]);
 assert.equal(y.fate['чужое имя'],'copy');assert.equal(y.value,1);
 assert.equal(say([...base(1),one('минус ноль',200,-50,[-1e-10,0,0,0])]).fate['минус ноль'],'copy');
 const src=base(1)[20],many=say([...base(1),...[1,2,3].map(k=>({...src,id:'копия'+k,opened:src.opened+k*7*DAY,closed:src.closed+k*7*DAY,r:-50}))]);
 assert.equal(many.value,1);assert.equal(many.left.copy,3);assert.equal(many.fate.b20,'chosen');
 // Имя раньше по алфавиту первенства не даёт: остаётся ранний по времени.
 assert.equal(say([...base(1),{...src,id:'a',opened:src.opened+DAY,closed:src.closed+DAY}]).fate.a,'copy');
});
test('одна неделя — один голос, сколько бы монет ни ходило вместе',()=>{
 const list=base(1),src=list[20],crowd=Array.from({length:40},(_,k)=>({...src,id:'m'+k,opened:src.opened+k*1000,closed:src.closed+k*1000,r:-3,x:[.02+k*1e-5,0,0,0]}));
 const y=say([...list,...crowd]),n=say(list).weeks;
 assert.equal(y.weeks,n);assert.ok(Math.abs(y.value-((n-1)+(1-3*40)/41)/n)<1e-9);assert.equal(y.answer,'yes');
 assert.equal(M.week(Date.UTC(2026,5,1)),M.week(Date.UTC(2026,5,7,23)));assert.equal(M.week(Date.UTC(2026,5,8)),M.week(Date.UTC(2026,5,7))+1);   // с понедельника
});
test('мало примеров или далеко — не знаю',()=>{
 assert.equal(say(base(1).slice(0,29)).answer,'unknown');assert.equal(say([]).answer,'unknown');
 assert.equal(say(base(1),{...ask,x:[50,50,50,50]}).answer,'unknown');assert.equal(say(base(1),{...ask,x:null}).why,'blank');
 // Ровно десять недель хватает, девяти нет.
 const near=base(1).filter(c=>Math.abs(c.x[0])<1),far=base(1).filter(c=>Math.abs(c.x[0])>1),fill=Array.from({length:40},(_,k)=>one('z'+k,40+k,1,[k%2?9:-9,k%2?9.1:-9,9,-9+k*.01]));
 const pick=(n)=>{const weeks=new Set(),out=[];for(const c of near)if(!weeks.has(M.week(c.opened))&&weeks.size<n){weeks.add(M.week(c.opened));out.push(c)}return say([...out,...far,...fill])};
 assert.equal(pick(10).answer,'yes');assert.equal(pick(9).answer,'unknown');assert.equal(pick(9).weeks,9);
});
test('порядок записей не важен, негодная запись — отказ',()=>{
 const list=base(1).concat(one('w',250,-2,[.5,0,0,0])),r=random(3),a=say(list);
 for(let k=0;k<5;k++)assert.deepEqual(say([...list].sort(()=>r()-.5)),a);
 for(const bad of [{...list[0]},{...one('n',5),id:7},{...one('n',5),opened:1.5},{...one('n',5),closed:5*DAY},{...one('n',5),closed:5.5*DAY+.5},{...one('n',5),id:''},{...one('n',5),r:NaN},{...one('n',5),x:[1,2,3]},{...one('n',5),x:[1,2,3,NaN]}])assert.throws(()=>M.store([...list,bad]));
});
// Случайная история с копиями, дырами, неизвестными исходами и общими неделями.
function mess(seed,n=700){
 const r=random(seed),out=[];
 for(let i=0;i<n;i++){
  const opened=Math.floor(r()*n*18)*HOUR,twin=r()<.08&&out.length?out[Math.floor(r()*out.length)].x:null;
  out.push({id:'c'+i,opened,closed:opened+(1+Math.floor(r()*200))*HOUR,r:r()<.05?null:r()<.4?2:-1,x:r()<.03?null:twin||[r(),r(),r(),r()].map((v,k)=>k<2?v:v*.3)});
 }
 return out;
}
test('быстрый поиск равен полному перебору',()=>{
 const seen={yes:0,no:0,unknown:0};
 for(const seed of [1,2,3]){
  const list=M.store(mess(seed)),fast=R.shadows(list);
  list.forEach((c,i)=>{const slow=M.recall(list,c);seen[slow.answer]++;assert.equal(fast[i].answer,slow.answer,seed+' '+c.id);if(slow.value!==null&&slow.answer!=='unknown')assert.ok(Math.abs(fast[i].value-slow.value)<1e-9)});
 }
 assert.ok(Object.values(seen).every(x=>x>100),JSON.stringify(seen));
});
test('признаки посчитаны руками и не видят будущего',()=>{
 const rows=Array.from({length:260},(_,i)=>[i*HOUR,100+i,102+i,99+i,101+i,i>=177&&i<=200?300:100]),x=M.features(rows,200,1,rows[200][4]-6);
 // Размах каждой свечи 3, стоп в 6, ход за сутки 24, за неделю 168, оборот втрое.
 [Math.log(2),24/(3*Math.sqrt(24)),168/(3*Math.sqrt(168)),Math.log(3)].forEach((v,k)=>assert.ok(Math.abs(x[k]-v)<1e-9,k+''));
 const down=M.features(rows,200,-1,rows[200][4]+6);assert.equal(down[0],x[0]);assert.equal(down[1],-x[1]);assert.equal(down[2],-x[2]);
 assert.deepEqual(M.features(rows.slice(0,201),200,1,rows[200][4]-6),x);assert.deepEqual(M.features(rows.map(r=>[r[0],...r.slice(1,5).map(v=>v*1000),r[5]*7]),200,1,(rows[200][4]-6)*1000).map(v=>v.toFixed(9)),x.map(v=>v.toFixed(9)));
 assert.equal(M.features(rows,167,1,1),null);assert.ok(M.features(rows,168,1,1));assert.equal(M.features(rows,200,1,rows[200][4]),null);
 assert.equal(M.features(rows.map(r=>[...r.slice(0,5),0]),200,1,1),null);
});
// Сделки каждые шесть часов: «да» с исходами rs, через час после каждой «нет» с исходом other.
const row=(rs,from=0,tag='t',other=i=>i%3?-1:2)=>rs.flatMap((r,i)=>{const o=from+i*DAY/4,x=(id,at,r,answer)=>({id,opened:o+at,closed:o+at+DAY/8,r,answer});return [x(tag+i,0,r,'yes'),x(tag+i+'н',HOUR,other(i),'no')]});
const luck=(seed,n,p)=>{const r=random(seed);return Array.from({length:n},()=>r()<p?2:-1)};
const states=(...a)=>M.gate(...a).turns.map(x=>x.state);
test('право говорить: польза открывает, смена поведения закрывает',()=>{
 const good=row(luck(1,400,.7)),bad=row(luck(2,400,.15),100*DAY,'b'),g=M.gate([...good,...bad],0);
 assert.deepEqual(g.turns.map(x=>x.state),['speaks','stopped']);assert.ok(g.turns[1].t>100*DAY);assert.equal(g.state,'stopped');assert.equal(g.tries,2);
 assert.ok(!g.spoken.has('t0')&&g.spoken.has('t399')&&g.spoken.has('t399н')&&!g.spoken.has('b399'));
 assert.equal(M.gate(good,0).state,'speaks');assert.deepEqual(states(bad,0),[]);
 const more=M.gate([...good,{id:'u',opened:101*DAY,closed:102*DAY,r:-1,answer:'unknown'}],0);assert.ok(!more.spoken.has('u'));
});
test('прибыльны все сделки, а память гадает: права нет; и наоборот',()=>{
 const r=random(8),same=row(luck(1,1500,.7),0,'t',()=>r()<.7?2:-1);assert.deepEqual(states(same,0),[]);
 // «Да» лучше, чем «нет», но и оно в убытке: права нет.
 assert.deepEqual(states(row(luck(2,1500,.3),0,'t',()=>-1),0),[]);
 // Стало хорошо и у «нет»: «да» прибыльно по-прежнему, но память уже не помогает.
 assert.deepEqual(states([...row(luck(1,400,.7)),...row(luck(3,1500,.7),100*DAY,'b',()=>2)],0).slice(0,2),['speaks','stopped']);
});
test('право говорить: неизвестный исход не помогает, прошлое не меняется',()=>{
 const good=row(luck(1,400,.7)),hidden=good.map(x=>x.answer==='yes'&&x.r<0?{...x,r:null}:x),t=M.gate(good,0).turns[0].t;
 assert.ok((M.gate(hidden,0).turns[0]?.t??Infinity)>t);
 assert.equal(M.gate(good,0,t-1).state,'silent');assert.equal(M.gate(good,0,t).state,'speaks');
 assert.deepEqual(M.gate(good.map(x=>x.closed>t?{...x,r:-1}:x),0,t),M.gate(good,0,t));
 const peer={id:'peer',opened:t,closed:t+1,r:1,answer:'yes'};assert.ok(!M.gate([...good,peer],0).spoken.has('peer'));
 const r=random(2);assert.deepEqual(M.gate([...good].sort(()=>r()-.5),0),M.gate(good,0));
});
test('право говорить: негодный вход — отказ',()=>{
 const x={id:'a',opened:0,closed:1,r:1,answer:'yes'};
 for(const bad of [[x,x],[{...x,r:'1'}],[{...x,r:NaN}],[{...x,closed:0}],[{...x,answer:'да'}],[{...x,id:''}]])assert.throws(()=>M.gate(bad,0));
 for(const [a,b] of [[.5],[0,NaN],[5,4],[0,'9']])assert.throws(()=>M.gate([x],a,b));
});
// Второй счёт: на каждый момент все спорщики пересчитываются с нуля.
function slow(list,from,now=Infinity){
 const mine=list.filter(x=>x.opened>=from&&x.opened<=now&&x.answer!=='unknown').sort((a,b)=>a.opened-b.opened||(a.id<b.id?-1:1)),known=x=>x.r!==null&&x.closed<=now,cut=r=>Math.max(-3,Math.min(3,r));
 const times=[...new Set([...list.filter(x=>x.opened>=from&&x.opened<=now).map(x=>x.opened),...mine.filter(known).map(x=>x.closed)])].sort((a,b)=>a-b);
 // Ожидание пары начинается заново после каждого поворота, поэтому пары считаются по отрезкам.
 const cuts=[-1],couples=t=>{const out=[];cuts.forEach((c,k)=>{let w=null;for(const x of mine.filter(x=>x.opened>c&&x.opened<=Math.min(t,cuts[k+1]??Infinity)))if(!w){w=[x];out.push(w)}else if(w[0].answer!==x.answer){w.push(x);w=null}});return out.map((w,i)=>{const y=w.find(x=>x.answer==='yes'),n=w.find(x=>x.answer==='no'),ok=w.length===2&&known(y)&&known(n);return {id:'p'+i,opened:w[0].opened,closed:ok?Math.max(y.closed,n.closed):Infinity,r:ok?(cut(y.r)-cut(n.r))/2:null}})};
 const bank=(set,side,m,p,t)=>{const b=D.bettor(side,m),own=set.filter(x=>(p.after?x.opened>p.at:x.opened>=p.at)&&x.opened<=t),done=x=>x.r!==null&&x.closed<=Math.min(t,now);let best=0;for(const u of times.filter(u=>u<=t)){b.open(own.filter(x=>x.opened===u).map(x=>x.id));for(const x of own.filter(x=>done(x)&&x.closed===u))b.close(x.id,cut(x.r));best=Math.max(best,b.worth())}const d=own.filter(done);return {worth:b.worth(),best,half:d.reduce((s,x)=>s+cut(x.r),0)/d.length/2}};
 const turns=[],spoken=new Set(),starts=[],yes=mine.filter(x=>x.answer==='yes');let tries=0,on=null,broken=false;
 const born=(at,after)=>starts.push({at,after,i:++tries});born(from,false);
 for(const t of times){
  if(on){while(t>=on.at(-1).at+M.OLD)on.push({at:on.at(-1).at+M.OLD,after:false})}else while(t>=starts.at(-1).at+M.OLD)born(starts.at(-1).at+M.OLD,false);
  if(on)for(const x of mine)if(x.opened===t)spoken.add(x.id);
  const duo=couples(t),paired=new Set();cuts.forEach((c,k)=>{let w=null;for(const x of mine.filter(x=>x.opened>c&&x.opened<=(cuts[k+1]??Infinity)))if(!w){w=x;paired.add(x)}else if(w.answer!==x.answer){paired.add(x);w=null}});
  if(mine.some(x=>known(x)&&x.closed===t&&(x.answer==='yes'?x.r<-3:x.r>3&&paired.has(x)))){broken=true;turns.push([t,'broken',undefined,undefined]);break}
  if(on){if(on.slice(-2).some(p=>bank(yes,1,on.a,p,t).worth>=5||bank(duo,1,on.b,p,t).worth>=5)){turns.push([t,'stopped',undefined,undefined]);on=null;starts.length=0;cuts.push(t);born(t,true)}}
  else for(const p of starts.slice(-2)){const a=bank(yes,-1,0,p,t),b=bank(duo,-1,0,p,t),need=20*p.i*(p.i+1);if(a.best>=need&&b.best>=need&&a.half>0&&b.half>0&&a.half>bank(mine.filter(x=>x.answer==='no'),-1,0,p,t).half){on=[{at:t,after:true}];on.a=a.half;on.b=b.half;cuts.push(t);turns.push([t,'speaks',a.half.toFixed(9),b.half.toFixed(9)]);break}}
 }
 if(now<Infinity&&!on&&!broken)while(now>=starts.at(-1).at+M.OLD)born(starts.at(-1).at+M.OLD,false);
 return {state:broken?'broken':on?'speaks':turns.length?'stopped':'silent',turns,spoken:[...spoken].sort(),tries};
}
test('право говорить: второй счёт с нуля на каждый момент',()=>{
 const seen={},big=[];let turns=0;
 for(let seed=0;seed<60;seed++){
  // Прибыль «да» и убыток «нет» меняются независимо и резко, поэтому поворотов много. Порядок записей случайный.
  const r=random(500+seed),out=[],n=300,step=[1,6,40][seed%3]*HOUR*4,flip=[.003,.008,.015][seed%5%3];let up=r()<.9,low=r()<.9;
  for(let i=0;i<n;i++){
   if(seed%2?i%150===110||i%150===149:r()<flip){if(r()<.5)up=!up;else low=!low}
   if(seed%2&&i%150===0)up=low=true;
   const opened=DAY+Math.floor(i*.7)*step,a=r(),answer=a<.45?'yes':a<.94?'no':'unknown',win=answer==='yes'?(up?.97:.2):(low?.1:.85);
   out.push({id:'g'+(i*37%n),opened,closed:opened+Math.ceil(r()**4*12)*step,r:r()<.01?null:seed%6===4&&r()<.008?(r()<.5?-3.2:3.4):r()<win?2.8:-2,answer});
  }
  for(const [from,now] of [[0,Infinity],[DAY*2,DAY+140*step]]){
   const a=M.gate(out.sort(()=>r()-.5),from,now),b=slow(out,from,now);seen[a.state]=(seen[a.state]||0)+1;big.push(a.tries);turns+=a.turns.length;
   assert.deepEqual({state:a.state,turns:a.turns.map(x=>[x.t,x.state,x.claim?.toFixed(9),x.edge?.toFixed(9)]),spoken:[...a.spoken].sort(),tries:a.tries},b,'ряд '+seed);
  }
 }
 assert.ok(['speaks','stopped','silent','broken'].every(k=>seen[k]>=3),JSON.stringify(seen));assert.ok(Math.max(...big)>=4&&turns>60,turns+'');
});
test('право говорить: оба доказательства нужны, набранное раз засчитано',()=>{
 // «Нет» всегда тонет, разница доказана сразу. Момент разрешения задаёт прибыль: считаем его одним спорщиком.
 const list=row(luck(4,900,.45),0,'t',()=>-3),b=D.bettor(-1,0);let at=null;
 for(const x of list.filter(x=>x.answer==='yes')){b.open([x.id]);b.close(x.id,x.r);if(at===null&&b.worth()>=40)at=x.closed}
 assert.ok(at>20*DAY);assert.equal(M.gate(list,0).turns[0].t,at);
 // Разница набрала своё и потом уменьшилась, прибыль дошла позже: разрешение всё равно есть.
 const late=row(luck(4,900,.45),0,'t',i=>i<40?-3:.4);assert.equal(M.gate(late,0).turns[0].t,at);
 // Победило второе поколение. Сделку, открытую до него, оно не видело, в обещание она не входит.
 const lost=row(luck(3,1400,.1)),over={id:'over',opened:M.OLD-DAY,closed:M.OLD+DAY,r:-1,answer:'yes'};
 assert.equal(M.gate([...lost,over,...row(Array(200).fill(2),M.OLD+2*DAY,'w',()=>-1)],0).turns[0].claim,1);
 // Удача «нет» выше +3, которая ни в какую пару не вошла, счёта не ломает.
 const no=(id,opened,r)=>({id,opened,closed:opened+1,r,answer:'no'});assert.equal(M.gate([no('a',0,1),no('b',5,3.5)],0).state,'silent');assert.equal(M.gate([no('a',0,3.5)],0).state,'broken');
});
test('пары говорят одно, все сделки другое: права нет',()=>{
 // По кругу: «да» +1,6, −0,5, −0,5 и «нет» +0,5. Пару составляет только первая, а в целом «да» хуже.
 const ring=no=>Array.from({length:1200},(_,i)=>({id:'r'+i,opened:i*DAY/4,closed:i*DAY/4+HOUR,r:[1.6,-.5,-.5,no][i%4],answer:i%4<3?'yes':'no'}));
 assert.deepEqual(states(ring(.5),0),[]);assert.deepEqual(states(ring(.1),0),['speaks']);
 // Сделки с ответом «не знаю» в сравнение не идут.
 assert.deepEqual(states([...ring(.1),...ring(0).map(x=>({...x,id:'u'+x.id,r:2.9,answer:'unknown'}))],0),['speaks']);
});
test('право говорить: после поворота пары начинаются заново',()=>{
 let turns=0;
 for(let seed=0;seed<14;seed++){
  const r=random(70+seed),out=Array.from({length:200},(_,i)=>{const good=i<50||i>=90,answer=r()<.5?'yes':'no';return {id:'z'+i,opened:i*DAY/2,closed:i*DAY/2+HOUR,r:(answer==='yes')===good?2.5+r()*.4:-2-r()*.4,answer}}),a=M.gate(out,0),b=slow(out,0);
  turns+=a.turns.length;assert.deepEqual(a.turns.map(x=>[x.t,x.state,x.claim?.toFixed(9),x.edge?.toFixed(9)]),b.turns,'ряд '+seed);
 }
 assert.ok(turns>=20,turns+'');
});
test('право говорить: редкие случаи руками',()=>{
 const g=M.gate([],0,3*M.OLD);assert.equal(g.tries,4);assert.equal(M.gate([],0,3*M.OLD-1).tries,3);
 const win=row(luck(1,400,.7)),t=M.gate(win,0).turns[0].t,deep=(answer,r)=>({id:'0',opened:0,closed:2,r,answer});
 // Граница ±3 R: провал «да» и удача «нет» из пары ломают счёт, удача «да» и провал «нет» — нет.
 for(const [a,r,s] of [['yes',-3.5,'broken'],['no',3.5,'broken'],['yes',3.5,'speaks'],['no',-3.5,'speaks']])assert.equal(M.gate([deep(a,r),...win.map(x=>({...x,opened:x.opened+DAY,closed:x.closed+DAY}))],0).state,s,a+r);
 const hurt=M.gate([...win,{...deep('yes',-3.5),opened:101*DAY,closed:102*DAY},...row([2,2],103*DAY,'y')],0);
 assert.deepEqual(hurt.turns.map(x=>x.state),['speaks','broken']);assert.ok(!hurt.spoken.has('y1'));
 // Первый спорщик почти набрал и ушёл на покой: через два с лишним года пара удач разрешения не даёт, через полтора — даёт.
 const almost=win.filter(x=>x.closed<t&&x.opened<t-DAY/2),more=at=>row([3,3,3,3,3,3],at,'late',()=>-3);
 assert.deepEqual(states([...almost,...more(2.2*M.OLD)],0),[]);assert.deepEqual(states([...almost,...more(1.5*M.OLD)],0),['speaks']);
 assert.equal(M.gate(win,200*DAY).state,'silent');
 // Одна сделка на много одинаковых в тот же час: деньги у спорщика есть, а в среднем убыток. Обещания нет — права нет.
 const crowd=Array.from({length:200},(_,i)=>i%2?Array.from({length:10},(_,k)=>({id:'k'+i+'-'+k,opened:i*DAY,closed:i*DAY+HOUR,r:-.3,answer:'yes'})):[{id:'k'+i,opened:i*DAY,closed:i*DAY+HOUR,r:1,answer:'yes'}]).flatMap((a,i)=>[...a,{id:'n'+i,opened:i*DAY+HOUR,closed:i*DAY+2*HOUR,r:-3,answer:'no'}]);
 assert.deepEqual(states(crowd,0),[]);
});
test('числа из правил',()=>{
 assert.deepEqual([M.NEAR,M.OLD,M.LIMIT,M.LEAST,M.WEEKS,M.SPEAK,M.STOP,M.HISTORY],[7*DAY,365*DAY,1,30,10,20,5,168]);
 // Ровно 30 подходящих хватает. При 29 все они записаны как далёкие.
 const flat=Array.from({length:30},(_,k)=>one('e'+k,40+k*9,1,[k*1e-6,0,0,0]));assert.equal(say(flat,{...ask,x:[14.5e-6,0,0,0]}).answer,'yes');
 const few=say(flat.slice(1));assert.equal(few.answer,'unknown');assert.equal(few.left.far,29);
 // Одинаковое у всех число: совпало — не мешает, не совпало — далеко.
 assert.equal(say(flat,{...ask,x:[0,.5,0,0]}).left.far,30);
 const d=say([...base(1),one('d',251,1,[.5,0,0,0])]).chosen.find(c=>c.id==='d'),g=say([...base(1),one('d',251,1,[1,0,0,0])]).chosen.find(c=>c.id==='d');assert.ok(Math.abs(g.far/d.far-2)<.05);
 // Размах посчитан по 14 свечам, не больше и не меньше.
 const rows=Array.from({length:200},(_,i)=>[i*HOUR,100,i===185?120:101,99,100,5]);assert.ok(Math.abs(M.features(rows,199,1,98)[0])<1e-9);assert.ok(M.features(rows,198,1,98)[0]<-.1);
});
test('ложное разрешение редко, простая проверка на тех же рядах ошибается',()=>{
 // «Да» и «нет» одинаковы. Сначала среднее ровно ноль, потом прибыльны все.
 for(const p of [1/3,.45]){
  let on=0,easy=0;for(let s=0;s<150;s++){const r=random(900+s),l=row(luck(100+s,1000,p),0,'t',()=>r()<p?2:-1);on+=states(l,0).length>0;easy+=R.naive(l)}
  assert.ok(on/150<=.05,p+' '+on);assert.ok(easy/150>.5,p+' '+easy);
 }
});
test('перемешанная память: недели и исходы те же, признаки другие',()=>{
 const list=M.store(mess(4)),s=R.shuffle(list,random(1));
 assert.deepEqual(s.map(c=>[c.id,c.r]),list.map(c=>[c.id,c.r]));assert.ok(s.filter((c,i)=>c.x!==list[i].x).length>300);
 const bag=l=>{const o={};for(const c of l)(o[M.week(c.opened)]??=[]).push(String(c.x));for(const k in o)o[k].sort();return o};assert.deepEqual(bag(s),bag(list));
});
test('записанный расчёт: честные миры молчат, утечка видна',()=>{
 const J=require('./memory.json'),w=n=>J.table.filter(x=>x.name===n);
 for(const x of [...w('own'),...w('even'),...w('lift')]){assert.ok(x.spoke<=.05+3*Math.sqrt(.05*.95/J.runs));assert.ok(x.naive>.5)}
 const gap=n=>w(n)[0].yesR-w(n)[0].noR;assert.ok(gap('replay')>.07&&['own','even','lift'].every(n=>Math.abs(gap(n))<.02&&w('replay')[0].spoke>w(n)[0].spoke));assert.ok(w('keep').at(-1).spoke>.9);assert.ok(w('keep').at(-1).yesR>w('keep').at(-1).noR);
 const bank=M.unpack(J);
 assert.ok(J.cases.length>1000&&J.cases.every(c=>(c[2]>=bank.from-M.OLD||c[3]>=bank.from)&&c[3]<=J.until));
});
