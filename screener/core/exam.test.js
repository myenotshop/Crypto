'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),{execFileSync}=require('node:child_process');
const E=require('./exam.js'),X=require('./exam.cjs'),World=require('./world.js'),Trade=require('./trade.js'),B=require('./backtest.js');
const DAY=E.DAY,NOW=Date.UTC(2026,11,31),START=Date.UTC(2027,0,1),NAMES=['TESTBUSDT','TESTAUSDT'];
const some=B.versions.map(v=>({tf:v.tf,width:v.width,trades:90,netR:-.1,interval:[-.2,.01],coin:{beaten:.3}}));
const good={tf:'1h',width:1,trades:900,netR:.3,interval:[.22,.4],coin:{beaten:1}},poor=some.find(v=>v.tf==='4h'),full=(...own)=>some.map(v=>own.find(x=>x.tf===v.tf&&x.width===v.width)??v);
const TERMS=[.4,.2,.1,.05].map(mu=>({mu,years:[.25,.5,1]})),history=(more={})=>({...X.past(full(good)),symbols:NAMES,to:NOW,...more});
// Прежний вид вызова для тестов: журнал в памяти, наружу и отчёт, и журнал.
const open=(log,id,sets,now)=>{const b=X.memory(log),report=E.open(b,id,sets,now);return {log:b.read(),report}};
const plan={kind:'rehearsal',history:history(),pick:good,terms:TERMS,start:START,coins:5},span=years=>TERMS.map(x=>({...x,years:[years,years,years]}));
const make=(more={},now=NOW,log=[])=>E.freeze(log,{...plan,...more},now);
const base=make(),P=base[0],p=P.body,END=p.end;
const fresh=(how={pull:.1},seed=7)=>World.market(NAMES,seed,START,END,how);
const sets=fresh(),first=open(base,P.id,sets,END);
const clone=x=>JSON.parse(JSON.stringify(x));
// Отпечатки пересчитаны заново: подделать одну запись мало, надо пройти и остальные проверки.
const reseal=log=>{let prev='';return log.map(e=>{const {id,...rest}=e;rest.prev=prev;prev=E.sha(rest);return {...rest,id:prev}})};
const refuse=(f,why)=>assert.throws(f,e=>why.test(e.message)||assert.fail('Другая причина: '+e.message));

test('сегодняшний Енот: проверять нечего',()=>{
 const progress=JSON.parse(fs.readFileSync(path.join(__dirname,'progress.json'),'utf8'));
 assert.equal(progress.versions.length,9);assert.equal(progress.versions.filter(E.able).length,0);
 for(const pick of progress.versions)refuse(()=>make({kind:'real',coins:200,history:progress,pick}),/Проверять нечего/);
});
test('допуск: весь диапазон выше нуля и 95% монеток, границы точные',()=>{
 assert.equal(E.able({interval:[0,1],coin:{beaten:1}}),false);assert.equal(E.able({interval:[1e-9,1],coin:{beaten:.95}}),true);assert.equal(E.able({interval:[.1,1],coin:{beaten:.945}}),false);
 for(const [low,mu] of [[.049,null],[.05,.05],[.0999,.05],[.1,.1],[.2,.2],[.39,.2],[.4,.4],[3,.4]])assert.equal(E.claim({interval:[low,9]}),mu,String(low));
 refuse(()=>make({pick:poor}),/не допущена/);
 refuse(()=>make({history:history({versions:full({...good,interval:[.04,.4]})})}),/слишком мала/);
});
test('начало, срок и монеты',()=>{
 refuse(()=>make({start:START+1}),/Начало/);refuse(()=>make({},START),/Начало/);refuse(()=>make({history:history({to:START+1})}),/Начало/);
 assert.equal(make({history:history({to:START})})[0].body.start,START);
 const real={kind:'real',coins:200,history:history({symbols:['BTCUSDT'],to:START-9*DAY})};refuse(()=>make({...real,start:START-DAY},START-2*DAY),/Начало/);assert.equal(make({history:history({to:0}),start:START-DAY},START-2*DAY).length,1);
 for(const years of [0,-1,.2,10.5,null,NaN,undefined])refuse(()=>make({terms:span(years)}),/За десять лет/);refuse(()=>make({terms:TERMS.filter(x=>x.mu!==.2)}),/За десять лет/);refuse(()=>make({terms:span('1')}),/За десять лет/);refuse(()=>make({terms:undefined}),/Нет сроков/);
 assert.equal(make({terms:span(10)})[0].body.end,START+3650*DAY);
 refuse(()=>make({kind:'other'}),/Непонятный вид/);
 refuse(()=>make({history:history({symbols:['TESTAUSDT','BTCUSDT']})}),/Монеты/);refuse(()=>make({...real,history:history()}),/Монеты/);
 assert.equal(make(real)[0].body.kind,'real');refuse(()=>make({},NOW,make(real)),/разных журналах/);refuse(()=>make(real,NOW,base),/разных журналах/);
 refuse(()=>make({...real,coins:5}),/Монеток/);refuse(()=>make({coins:0}),/Монеток/);
});
test('история проверяется целиком',()=>{
 for(const x of [{symbols:['TESTAUSDT','TESTAUSDT']},{symbols:[]},{symbols:'TESTAUSDT'},{symbols:[null]},{symbols:['testausdt']},{to:null},{to:'5'},{versions:null}])refuse(()=>make({history:history(x)}),/Непонятный отчёт/);
 refuse(()=>make({history:null}),/Непонятный отчёт/);for(const x of [{engine:'0'},{marks:'0'}])refuse(()=>make({history:history(x)}),/другим движком/);
 for(const x of [{tf:'2h'},{width:7},{netR:-.3},{netR:.5},{trades:0},{netR:NaN},{netR:undefined},{trades:undefined},{trades:-1},{interval:[5,-1]},{interval:[.2]},{interval:['-1','0']},{interval:undefined},{coin:{beaten:95}},{coin:{beaten:-1}},{coin:undefined}])refuse(()=>make({history:history({versions:[...full(good).filter(v=>v!==poor),{...poor,...x}]})}),/Непонятная версия/);
 refuse(()=>make({history:history({versions:[...full(good),good]})}),/Непонятная версия/);refuse(()=>make({history:history({versions:full(good).slice(0,8)})}),/не все/);
});
test('в протоколе всё, что решает ответ',()=>{
 assert.deepEqual(p.symbols,['TESTAUSDT','TESTBUSDT']);assert.deepEqual(p.cfg,{...Trade.base,width:1});assert.equal(p.cfg.fee,.0005);assert.equal(p.cfg.slip,.0002);
 assert.equal(p.mu,.2);assert.equal(p.need,40);assert.equal(p.against,20);assert.equal(p.tried,9);assert.deepEqual(p.terms,TERMS);assert.equal(p.history.report,E.sha(history()));assert.equal(p.history.to,NOW);assert.equal(p.end,START+91*DAY);
 assert.deepEqual(Object.keys(p.code),['market.js','trade.js','drift.js','backtest.js','exam.js']);assert.equal(p.code['trade.js'],E.sha(fs.readFileSync(path.join(__dirname,'trade.js'),'utf8')));
});
test('каждый протокол — попытка, порог растёт, и брошенный считается',()=>{
 let log=[];for(let i=1;i<=3;i++){log=make({},NOW+i,log);assert.equal(log.at(-1).body.attempt,i);assert.equal(log.at(-1).body.end,START+[91,183,365][i-1]*DAY);assert.equal(log.at(-1).body.need,[40,120,240][i-1])}
 refuse(()=>make({},NOW+9,log),/попытки 4/);
 let s=0;for(let i=1;i<1e5;i++)s+=1/E.need(i);assert.ok(s<=.05&&s>.0499);
});
test('смену любого поля протокола репетиция отвергает',()=>{
 const other={kind:'real',attempt:2,need:20,against:10,coins:6,mu:.1,tf:'4h',width:2,cfg:{...p.cfg,fee:0},symbols:['TESTAUSDT'],start:START+DAY,end:END-DAY,tried:1,history:{},terms:'',code:{}};
 assert.deepEqual(Object.keys(other).sort(),Object.keys(p).sort());
 for(const [k,v] of Object.entries(other)){const log=clone(first.log);log[0].body[k]=v;refuse(()=>open(log,P.id,sets,END),/Журнал проверок изменён, запись 0/)}
 // Отпечатки переписаны под новый критерий, открытие уже записано на старый: такого протокола больше нет или ответ другой.
 const log=clone(first.log);log[0].body.need=20;const forged=reseal(log);refuse(()=>open(forged,P.id,sets,END),/нет/);
 // Честно записать новый критерий после начала можно только на будущие данные, и это вторая попытка.
 refuse(()=>make({pick:good},START+DAY,base),/Начало/);const next=make({start:START+2*DAY},START+DAY,base);assert.equal(next[1].body.attempt,2);assert.equal(next[1].body.need,120);
});
test('журнал: правка, вырезка, перестановка, время назад',()=>{
 const log=make({},NOW+5,first.log.slice(0,1));
 refuse(()=>E.check([log[1]]),/запись 0/);refuse(()=>E.check([log[1],log[0]]),/запись 0/);refuse(()=>E.check([log[0],log[0]]),/запись 1/);
 const cut=[first.log[0],first.log[2]];refuse(()=>E.check(cut),/запись 1/);
 refuse(()=>E.add(log,'x',NOW,{}),/время/);refuse(()=>E.add([],'x',1.5,{}),/время/);
 const back=clone(log);back[1].t=NOW-1;refuse(()=>E.check(reseal(back)),/запись 1/);
 const gap=clone(log);gap[1].n=2;refuse(()=>E.check(reseal(gap)),/запись 1/);
 // Каждая запись цела сама по себе, но прошлая заменена.
 const alien=make({terms:span(1)},NOW)[0],swap=[alien,log[1]];refuse(()=>E.check(swap),/запись 1/);
 const spoilt=clone(log);spoilt[0].body.mu=.4;refuse(()=>E.add(spoilt,'x',END,{}),/запись 0/);refuse(()=>make({},NOW+9,spoilt),/запись 0/);
 assert.equal(E.check(log),log);assert.equal(base.length,1);
});
test('протокол мимо правил не открывается, даже с верными отпечатками',()=>{
 const put=(body,t=NOW,log=[])=>E.add(log,'protocol',t,{...p,...body}),go=log=>open(log,log.at(-1).id,sets,END+DAY);
 assert.equal(go(put({})).report.answer,first.report.answer);
 for(const x of [{need:20},{need:.5},{against:1e9},{attempt:2},{attempt:2,need:120},{mu:.3},{cfg:{...p.cfg,fee:0}},{width:2},{symbols:['TESTAUSDT','BTCUSDT']},{end:START},{end:START+90*DAY},{end:START+3651*DAY},{end:END+1},{start:START+1},{start:START+1,end:END+1},{kind:'other'},{coins:-5},{coins:.5},{tf:'2h'},{symbols:[]},{symbols:['TESTAUSDT','TESTAUSDT']},{mu:.4},{history:undefined},{history:{...p.history,beaten:.5}},{history:{...p.history,interval:[-.1,.2]}},{history:{...p.history,to:START+DAY}}])refuse(()=>go(put(x)),/не по правилам/);
 refuse(()=>go(put({},START)),/не по правилам/);refuse(()=>go(put({},START+DAY)),/не по правилам/);refuse(()=>go(put({},NOW,base)),/не по правилам/);
 assert.equal(go(put({attempt:2,need:120},NOW,base)).report.need,120);
});
test('открыть можно один раз, после конца и только на тех же данных',()=>{
 refuse(()=>open(base,P.id,sets,END-1),/Срок/);refuse(()=>open(base,P.id,sets,NaN),/Срок/);refuse(()=>open(base,'нет',sets,END),/нет/);refuse(()=>open(first.log,first.log[1].id,sets,END),/нет/);
 assert.deepEqual(first.log.map(e=>e.type),['protocol','open','result']);
 const wrong=open(base,P.id,fresh({}),END);assert.ok(['loss','no'].includes(wrong.report.answer));for(const x of [first,wrong])assert.equal(x.log[2].body.answer,x.report.answer);
 const again=open(first.log,P.id,[...sets].reverse(),END+DAY);assert.deepEqual(again.log,first.log);assert.equal(E.canon(again.report),E.canon(first.report));
 const other=clone(sets);other[0].rows[5][5]++;refuse(()=>open(first.log,P.id,other,END),/уже открыта/);
 // Без записи ответа нет: пустая и отложенная запись не принимаются.
 const lazy=()=>{let log=base;return {read:()=>log,write(x){setTimeout(()=>{log=x},0)}}};refuse(()=>E.open({read:()=>base,write(){}},P.id,sets,END),/не сохранился/);refuse(()=>E.open(lazy(),P.id,sets,END),/не сохранился/);
 // Обрыв после записи об открытии.
 let kept=base,times=0;assert.throws(()=>E.open({read:()=>kept,write(x){if(times++)throw Error('обрыв');kept=x}},P.id,sets,END),/обрыв/);assert.equal(kept.length,2);assert.equal(kept[1].type,'open');
 refuse(()=>open(kept,P.id,other,END),/уже открыта/);const later=open(kept,P.id,sets,END);assert.equal(later.log.length,3);assert.equal(later.report.answer,first.report.answer);
 const lie=clone(first.log);lie[2].body.report='0';refuse(()=>open(reseal(lie),P.id,sets,END),/другой ответ/);
});
test('журнал в файле',()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'exam-')),file=path.join(dir,'log.json');
 try{const b=E.book(file);assert.deepEqual(b.read(),[]);b.write(base);const r=E.open(b,P.id,sets,END);assert.equal(r.answer,first.report.answer);assert.deepEqual(b.read(),first.log);assert.deepEqual(fs.readdirSync(dir),['log.json']);fs.writeFileSync(file,'{');assert.throws(()=>b.read())}
 finally{fs.rmSync(dir,{recursive:true,force:true})}
});
test('настоящую проверку этот код не открывает',()=>{
 const log=make({kind:'real',coins:200,history:history({symbols:['BTCUSDT']})});refuse(()=>open(log,log[0].id,sets,END),/Стас/);refuse(()=>E.judge(log[0].body,sets),/Стас/);refuse(()=>E.judge({...p,kind:'real'},sets),/Стас/);refuse(()=>E.judge({...log[0].body,kind:'rehearsal'},sets),/Стас/);assert.equal(first.report.kind,'rehearsal');assert.equal(first.report.start,START);assert.equal(first.report.end,END);
});
test('изменившийся расчёт не допускается',()=>{
 const log=clone(base);log[0].body.code['trade.js']='0';const l=reseal(log);refuse(()=>open(l,l[0].id,sets,END),/Расчёт изменился/);
});
test('неполные данные — отказ, а не ноль',()=>{
 const bad=(f,why)=>{const s=clone(sets);f(s);refuse(()=>E.whole(p,s),why)};
 bad(s=>s.pop(),/Набор монет/);bad(s=>{s[1].symbol='TESTBUSDT'},/Набор монет/);bad(s=>s.push({...s[0],symbol:'CCC'}),/Набор монет/);
 bad(s=>s[0].rows.splice(50,1),/Разрыв/);bad(s=>s[0].rows.pop(),/весь срок/);bad(s=>s[0].rows.shift(),/весь срок/);
 bad(s=>s[0].rows.push([END,...s[0].rows.at(-1).slice(1)]),/весь срок/);bad(s=>{s[0].rows=[]},/весь срок/);bad(s=>{s[0].rows=null},/весь срок/);
 bad(s=>{s[1].rows=clone(s[0].rows)},/одни и те же/);bad(s=>{s[1].rows=clone(s[0].rows);s[1].rows[0][5]++},/одни и те же/);bad(s=>{s[0].rows[7][5]=null},/оборот/);bad(s=>{s[0].rows[7][5]=-1},/оборот/);bad(s=>{for(const x of s[0].rows)x[5]=0},/оборот/);bad(s=>{s[0].funding[2][1]=.06},/Пропуск/);bad(s=>{s[0].funding[2][1]=-5},/Пропуск/);
 bad(s=>{s[0].funding=null},/Нет ставок/);bad(s=>s[0].funding.splice(9,1),/Пропуск/);bad(s=>s[0].funding.shift(),/Пропуск/);bad(s=>s[0].funding.pop(),/Пропуск/);bad(s=>{s[0].funding=[]},/Пропуск/);
 bad(s=>{s[0].funding[3][1]=null},/Пропуск/);bad(s=>s[0].funding.push([END,0]),/Пропуск/);bad(s=>s[0].funding.unshift([START-1,0]),/Пропуск/);bad(s=>s[0].funding.splice(4,0,s[0].funding[3]),/Пропуск/);
 const late=clone(sets);for(const x of late[0].funding)x[0]+=20;assert.equal(E.whole(p,late).length,2);
});
test('снятая с торгов монета: конец точный, открытая сделка — худший проигрыш, ответ не запрещён',()=>{
 const s=clone(sets),n=s[0].rows.length-40*96-1;s[0].rows.length=n;const last=s[0].rows.at(-1)[0]+9e5;s[0].funding=s[0].funding.filter(x=>x[0]<last);
 refuse(()=>E.whole(p,s),/весь срок/);
 for(const [ended,ok] of [[last,true],[last-9e5+1,true],[last-9e5,false],[last+1,false]]){s[0].ended=ended;if(ok)E.whole(p,s);else refuse(()=>E.whole(p,s),/весь срок/)}
 let seen=0;for(let cut=0;cut<60&&!seen;cut++){s[0].rows.pop();const end=s[0].rows.at(-1)[0]+9e5;s[0].ended=end;s[0].funding=s[0].funding.filter(x=>x[0]<end);const r=E.judge({...p,coins:1},s);assert.deepEqual(r.ended,{[s[0].symbol]:end});if(r.delisted){seen++;
  const x=r.list.find(x=>x.why==='delisted');assert.equal(x.r,null);assert.equal(x.closed,null);assert.ok(x.id.startsWith(s[0].symbol));assert.equal(r.low,false);assert.ok(r.open>=1)}}
 assert.equal(seen,1);assert.deepEqual(first.report.ended,{});assert.equal(first.report.delisted,0);
});
// Сделки по одной, с промежутком, +2 или −1: итог известен точно, та же формула в tools/eval03/known.py.
const run=list=>list.map((r,i)=>({id:'t'+i,opened:i*10,closed:i*10+5,r}));
const exact=(k,n,side,m)=>{const w=side<0?m+3:3-m;return [.005,.01,.02,.05,.1,.2].reduce((s,a)=>{a=Math.min(a,1/w);return s+(1+a*side*(m-2))**k*(1+a*side*(m+1))**(n-k)/6},0)};
test('спорщик совпадает с точной формулой',()=>{
 for(const [k,n] of [[0,5],[5,5],[40,100],[200,500],[736,2000]])for(const [side,m] of [[-1,0],[1,0],[1,.1],[1,.4]]){
  const u=B.random(k+n),list=Array.from({length:n},(_,i)=>i<k?2:-1).sort(()=>u()-.5),got=E.worth(run(list),side,m),want=exact(k,n,side,m);assert.ok(Math.abs(got/want-1)<1e-9,[k,n,side,m,got,want].join());
 }
 assert.ok(exact(736,2000,-1,0)>=40&&exact(735,2000,-1,0)<40);
});
test('ответы и их границы',()=>{
 const say=(k,n,mu,bar=40)=>E.verdict(run(Array.from({length:n},(_,i)=>i<k?2:-1)),mu,bar).answer;
 assert.equal(say(736,2000,.05),'yes');assert.equal(say(735,2000,.05),'unknown');assert.equal(say(736,2000,.05,120),'unknown');
 assert.equal(say(736,2000,.4),'less');assert.equal(say(690,2000,.4),'no');assert.equal(say(500,2000,.4),'loss');assert.equal(say(690,2000,.05),'unknown');assert.equal(say(0,0,.1),'unknown');
 const win=run(Array.from({length:900},(_,i)=>i%2?2:-1)),lose=run(Array.from({length:900},(_,i)=>i%5?-1:2)),put=(l,r)=>[{id:'x',opened:-10,closed:0,r},...l];
 assert.equal(E.verdict(win,.1,40).answer,'yes');assert.equal(E.verdict(put(win,-3),.1,40).answer,'yes');assert.equal(E.verdict(put(win,-3.01),.1,40).answer,'unknown');
 assert.equal(E.verdict(lose,.1,40).answer,'loss');refuse(()=>E.verdict([...win,win[0]],.1,40),/дважды/);refuse(()=>E.verdict(run([NaN]),.1,40),/без результата/);assert.equal(E.verdict(put(lose,3),.1,40).answer,'loss');assert.equal(E.verdict(put(lose,3.01),.1,40).answer,'unknown');
 const no=run(Array.from({length:2000},(_,i)=>i<690?2:-1));assert.equal(E.verdict(put(no,3.01),.4,40).answer,'unknown');
 // Порог 20 точный: чуть меньше — молчит.
 const edge=(n,k,mu)=>E.verdict(run(Array.from({length:n},(_,i)=>i<k?2:-1)),mu,Infinity);
 for(const [mu,key,word] of [[.4,'below','no'],[.05,'loss','loss']]){let k=500;while(edge(2000,k,mu)[key]>=20)k++;const a=edge(2000,k-1,mu),b=edge(2000,k,mu);assert.equal(a.answer,key==='loss'?'loss':word);assert.ok(b[key]>10);assert.equal(b.answer,key==='loss'?(b.below>=20?'no':'unknown'):'unknown')}
 const v=E.verdict(win,.1,40);assert.equal(E.verdict(win,.1,v.up).answer,'yes');assert.equal(E.verdict(win,.1,v.up*(1+1e-12)).answer,'unknown');
});
test('ответ сверху вниз: границы, сумма, причина',()=>{
 const V=(list,mu=.4,bar=40)=>{const v=E.verdict(list,mu,bar);return v.answer+(v.why?' '+v.why:'')},put=(l,...r)=>[...r.map((r,i)=>({id:'x'+i,opened:-10-i*10,closed:-5-i*10,r})),...l],flat=run(Array(1000).fill(.1));
 assert.equal(V(flat),'less');assert.equal(V(put(flat,3.01)),'less');assert.equal(V(put(flat,-3.01)),'unknown floor');assert.equal(V(flat,.1),'yes');assert.equal(V([]),'unknown few');
 const poor=run(Array(400).fill(-.5));assert.equal(V(poor),'loss');assert.equal(V(put(poor,3.01)),'unknown top');assert.equal(V(put(poor,-300)),'loss');
 assert.equal(V(run([-300])),'unknown few');assert.equal(V(run([9]),.05),'unknown top');assert.equal(E.worth(run([-300]),1,0),E.worth(run([-3]),1,0));assert.equal(E.worth(run([300]),-1,0),E.worth(run([3]),-1,0));
 // Пачки: по одной сделке выигрыш, разом по шесть — проигрыш. Спорщик богатеет, а сумма убыточна.
 const mix=(one,pack)=>{const l=[];for(let i=0;i<one;i++)l.push({id:'a'+i,opened:i*20,closed:i*20+5,r:1});for(let i=0;i<pack;i++)for(let k=0;k<6;k++)l.push({id:'b'+i+k,opened:i*20+10,closed:i*20+15,r:-1});return l};
 const v=E.verdict(mix(100,25),.1,40);assert.ok(v.up>=40);assert.equal(v.total,-50);assert.equal(v.answer,'unknown');assert.equal(v.why,'sum');assert.equal(V(mix(151,25),.1),'yes');assert.equal(V(mix(150,25),.1),'unknown sum');
 // Незакрытые входят в сумму по −3 R.
 const open=[...mix(400,66),{id:'o',opened:9e6,closed:null,r:null}];assert.equal(V(open,.1),'yes');open.push({id:'p',opened:9e6,closed:null,r:null});assert.equal(V(open,.1),'unknown sum');
 const both=E.verdict(mix(150,50).map(x=>x),.1,40);assert.ok(both.up>=40&&both.loss>=20);assert.equal(both.answer,'loss');
 // Зеркально: пачки прибыльны, поодиночке убыток.
 const turn=mix(100,25).map(x=>({...x,r:-x.r})),t=E.verdict(turn,.1,40);assert.ok(t.loss>=20&&t.total===50);assert.equal(t.answer,'unknown');assert.equal(t.why,'sum');
 // Одна огромная прибыль сумму не спасает, выше +3 R она не считается.
 assert.equal(V(put(mix(100,25),60),.1),'unknown top');assert.equal(E.verdict(put(mix(100,25),60),.1,40).total,-47);
 const w=E.verdict(run([.5,...Array(60).fill(-.2),13]),.05,40);assert.ok(w.total<0);
});
test('сумма не выше нуля — «есть» невозможно, незакрытая сделка стоит дорого',()=>{
 for(let s=1;s<200;s++){const u=B.random(s),list=Array.from({length:300},()=>u()*6-3),d=Math.max(0,list.reduce((a,b)=>a+b,0));list.push(...Array(Math.ceil(d/3)).fill(-3));assert.ok(E.worth(run(list),-1,0)<=1+1e-9)}
 const old=[{id:'o',opened:-10,closed:null,r:null}];assert.ok(Math.abs(E.worth(old,-1,0)-E.worth([{...old[0],closed:-5,r:-3}],-1,0))<1e-12);
 const win=run(Array(50).fill(2)),open=[...win,{id:'o',opened:5e3,closed:null,r:null}],lost=[...win,{id:'o',opened:5e3,closed:5e3+1,r:-3}];
 assert.ok(E.worth(open,-1,0)<E.worth(win,-1,0));assert.ok(Math.abs(E.worth(open,-1,0)-E.worth(lost,-1,0))<1e-9);
});
test('полный отчёт сходится со вторым счётом на Python',()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'exam-')),file=path.join(dir,'r.json');
 try{
  const ask=(body,report)=>{fs.writeFileSync(file,JSON.stringify({protocol:body,report}));try{return execFileSync(process.platform==='win32'?'python':'python3',[path.join(__dirname,'exam_recount.py'),file],{encoding:'utf8',env:{...process.env,PYTHONIOENCODING:'utf8'}})}catch(e){return e.stdout}};
  for(const [how,mu] of [[{pull:.2},.2],[{pull:.2},.4],[{},.05],[{pull:.1},.4],[{pull:.05},.1]]){const q={...p,mu},r=E.judge(q,fresh(how,3));assert.match(ask(q,r),new RegExp('^'+r.answer+' · сошлось'));}
  const r=first.report;for(const [f,why] of [[x=>{x.answer='less'},/ответ/],[x=>{x.list.pop()},/НЕ/],[x=>{x.list[3].costs=0},/расходы/],[x=>{x.net+=.01},/среднее/],[x=>{const y=x.list[3];y.costs=0;y.gross=y.r+y.funding},/расходы/],[x=>{x.list[3].opened=p.start-1},/вне срока/],[x=>{x.delisted=1},/снятая/],[x=>{x.worst+=.1},/с открытыми/],[x=>{x.upClosed*=2},/без открытых/],[x=>{x.up*=2},/ответ/]]){const x=clone(r);f(x);assert.match(ask(p,x),why)}
  assert.match(ask({...p,need:20},r),/порог/);
 }finally{fs.rmSync(dir,{recursive:true,force:true})}
});
test('отчёт: расходы, монетка, проскальзывание, деньги',()=>{
 const r=first.report,done=r.list.filter(x=>x.r!==null),m=a=>a.reduce((s,x)=>s+x,0)/a.length,near=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,a+' '+b);
 assert.ok(r.trades>100);assert.equal(r.protocol,E.sha(p));assert.equal(r.attempt,1);assert.equal(r.tried,9);assert.equal(r.need,40);assert.equal(r.mu,.2);assert.equal(r.trades+r.open,r.list.length);
 near(r.gross-r.costs-r.funding,r.net);near(r.upClosed,E.worth(done,-1,0));near(r.worst,m(r.list.map(x=>x.r??-3)));near(r.total,done.reduce((s,x)=>s+x.r,0)-3*r.open);assert.notEqual(r.funding,0);near(r.hard.net,m(done.map(x=>x.r-x.costs*2/7)));assert.ok(r.hard.net<r.net);
 assert.ok(r.interval[0]<r.net&&r.net<r.interval[1]);assert.equal(r.money.put,2000);assert.ok(r.money.left>2000);assert.equal(r.coin.beaten,1);assert.ok(Math.abs(r.coin.mean+.11)<.25);
 assert.ok(r.refused.trend>0);assert.ok(done.every(x=>x.opened>=START&&x.closed<=END));assert.ok(first.report.list.every((x,i,a)=>!i||a[i-1].opened<=x.opened));
 const free=clone(sets);for(const s of free)for(const x of s.funding)x[1]=0;assert.equal(E.judge(p,free).funding,0);
 let left=0;for(let k=0;k<4;k++){const x=E.judge({...p,coins:1},fresh({pull:.1},40+k));left+=x.open;for(const y of x.list)if(y.r===null)assert.equal(y.why,'end');if(x.open)assert.ok(x.upClosed>x.up);assert.equal(x.list.filter(y=>y.r===null).length,x.open)}assert.ok(left>0);
 // Снаружи срока ничего не нужно: будущие свечи не принимаются, прошлые не просят.
 const h=E.judge({...p,cfg:{...p.cfg,slip:.0004}},sets);assert.ok(h.costs>r.costs);
});
test('точные границы биномиальной доли',()=>{
 const near=(a,b,d=1e-6)=>assert.ok(Math.abs(a-b)<d,a+' '+b);
 near(X.atMost(0,200,.05),1-.05**(1/200));near(X.atLeast(200,200,.05),.05**(1/200));assert.equal(X.atMost(9,9,.05),1);assert.equal(X.atLeast(0,9,.05),0);
 // Таблица Клоппера — Пирсона: 5 из 20, двусторонние 95% — 0,0866 и 0,4910.
 near(X.atLeast(5,20,.025),.0866,1e-4);near(X.atMost(5,20,.025),.4910,1e-4);
});
test('срок читается так же, как закрывается проверка',()=>{
 const u=B.random(5),list=[];for(let i=0;i<400;i++){const opened=Math.floor(u()*200)*10;list.push({id:String(i).padStart(4,'0'),opened,closed:opened+10+Math.floor(u()*9)*10,r:u()<.4?2:-1})}
 const ends=[0,500,1000,1500,3000],got=X.track(list,ends,[[-1,0],[1,.1]]);
 ends.forEach((end,k)=>{const cut=list.filter(x=>x.opened<end).map(x=>x.closed<=end?x:{...x,closed:null,r:null});for(const [i,[s,m]] of [[-1,0],[1,.1]].entries())assert.ok(Math.abs(got[k].end[i]-E.worth(cut,s,m))<1e-9,end+' '+i);assert.ok(got[k].top[0]>=got[k].end[0]-1e-12);const v=E.verdict(cut,.1,1.2);assert.ok(Math.abs(got[k].total-v.total)<1e-9,end+' сумма');assert.equal(X.said(got[k],1.2),['yes','less'].includes(v.answer))});
 const deep=X.track([{id:'a',opened:1,closed:2,r:2},{id:'b',opened:5,closed:6,r:-3.1}],[4,8],[[-1,0]]);assert.deepEqual(deep.map(x=>x.low),[false,true]);assert.equal(X.said(deep[0],1),true);assert.equal(X.said({...deep[0],low:true},1),false);assert.equal(X.said({...deep[0],total:0},1),false);assert.equal(X.track([{id:'a',opened:1,closed:2,r:9}],[4],[[-1,0]])[0].total,3);
});
test('подмена средней пользы точна, срок берётся по нижней границе',()=>{
 const u=B.random(1),pool=[Array.from({length:4000},(_,i)=>({id:'a'+i,opened:i,closed:i+1,r:u()<.34?1.9:-1.1}))];
 for(const to of [-.3,0,.1,.4]){const f=X.better(pool,to),v=B.random(2);let s=0;for(let k=0;k<50;k++)for(const x of pool[0])s+=f(x.r,v);assert.ok(Math.abs(s/2e5-to)<.015,to+' '+s/2e5)}
 assert.throws(()=>X.better(pool,5),/не сделать/);
 const got=(...n)=>Array.from({length:100},(_,i)=>({got:X.GRID.map((_,k)=>({end:[i<(n[k]??n.at(-1))?40:39.9],total:1,low:false}))}));
 assert.equal(X.term(got(10,86,87),40,.05),1.5);assert.equal(X.term(got(10,86),40,.05),null);assert.equal(X.term(got(100),41,.05),null);
});
test('миры без пользы: среднее и правда ноль',()=>{
 const u=B.random(3),pool=Array.from({length:6},()=>Array.from({length:40},(_,i)=>({id:'a'+i,opened:i*6e7,closed:i*6e7+1e6,r:u()<.34?1.9:-1.1})));
 for(const world of ['same','single','fades','rare']){const got=X.piece({world,pool,to:0,claims:[],ends:[5*E.YEAR],seeds:Array.from({length:150},(_,k)=>k+1)}),m=got.reduce((s,x)=>s+x.got[0].total,0)/150/2640,far=world==='rare'?.06:.012;assert.ok(Math.abs(m)<far,world+' '+m)}
});
test('придуманный рынок: без пользы до расходов ноль, повтор побайтный',()=>{
 const a=World.market(['A','B'],1,START,START+2*DAY),b=World.market(['A','B'],1,START,START+2*DAY);assert.deepEqual(a,b);assert.notDeepEqual(a[0].rows,a[1].rows);assert.equal(a[0].rows.length,192);assert.deepEqual(a[0].funding.map(x=>x[0]%288e5),[0,0,0,0,0,0]);
 let n=0,s=0,q=0,way=0,bars=0;for(let k=0;k<30;k++){const c=World.coin('A',4000+k,START,START+365*DAY),rows=B.group(c.rows,'1h');way+=Math.log(c.rows.at(-1)[4]/100);bars+=c.rows.length;for(const e of Trade.advance(Trade.create(),rows,'1h',{...Trade.base,width:1},{funding:c.funding}))if(e.type==='exit'){n++;s+=e.r;q+=e.r*e.r}}
 assert.ok(Math.abs(way)<3.5*.004*Math.sqrt(bars),'снос '+way);assert.ok(Math.abs(s/n)<3*Math.sqrt(q/n/n),s/n);
});
test('скачки: цена рвётся между свечами',()=>{
 const c=World.coin('A',5,START,START+365*DAY,{jump:.02}),far=c.rows.filter((x,i)=>i&&Math.abs(x[1]/c.rows[i-1][4]-1)>.01);assert.ok(far.length>2&&far.length<16,far.length);assert.ok(World.coin('A',5,START,START+365*DAY).rows.every((x,i,a)=>!i||x[1]===a[i-1][4]));
});
test('полный путь на рынках с известным ответом',()=>{
 for(const [name,ok] of [['none',['nothing']],['fooled',['loss','no']],['useful',['yes','less']],['rough',['yes','less']],['gone',['loss','no','unknown']]])for(const x of X.route({name,seeds:[11]}))assert.ok(ok.includes(x.answer),name+' '+x.answer);
});
