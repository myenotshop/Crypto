'use strict';
const test=require('node:test'),A=require('node:assert/strict'),G=require('./guard.js'),S=require('./storm.cjs');
// Простой мир без сбоев: журнал в строке, биржа рядом.
function world(set={}){
 const v=G.venue(1000);Object.assign(v,set);for(const k of ['share','refuse','after'])v[k]||={};
 const w={v,text:'',sent:[],net:true,disk:true};
 w.io={now:()=>v.now,read:()=>w.text,cut:n=>{w.text=w.text.slice(0,n)},append:l=>{if(!w.disk)throw Object.assign(Error('диск'),{full:true});w.text+=l},
  look:()=>{v.now+=10;if(!w.net)throw Object.assign(Error('сеть'),{lost:true});return v.look()},
  send:c=>{w.sent.push(c);const a=v.take(c);if(!w.net)throw Object.assign(Error('сеть'),{lost:true});return a}};
 w.go=(n=12)=>{for(let i=0;i<n&&w.g.tick();i++);return w.g.view()};
 w.boot=()=>{w.g=G.start(w.io);return w.g.view()};w.boot();
 w.enter=(idea='A',x={})=>w.g.enter(idea,{side:1,qty:100,stop:950,...x});
 return w;
}
test('вход, стоп, счёт',()=>{
 const w=world();A.equal(w.g.view().canEnter,false);A.deepEqual(w.enter(),{ok:true,why:''});
 let x=w.g.view();A.equal(x.protection,'unknown');
 x=w.go();A.equal(x.qty,100);A.equal(x.protection,'ok');A.equal(x.covered,100);A.equal(x.canEnter,false);A.equal(x.cash,-100050);
 w.v.move(940);x=w.go();A.equal(x.qty,0);A.equal(x.protection,'none');A.equal(x.canEnter,true);A.equal(x.cash,-100050+94000-47);A.equal(x.cash,w.v.cash);
 A.equal(w.enter('A').why,'По этой идее уже входили.');A.ok(w.enter('B',{side:-1,stop:990}).ok);
});
test('неполный план не отправляется',()=>{
 const w=world();for(const x of [{side:0},{qty:0},{qty:1.5},{qty:NaN},{stop:-1},{stop:null}])A.equal(w.enter('A',x).ok,false);
 A.equal(w.enter('').ok,false);A.equal(w.sent.length,0);A.equal(w.text,'');
});
test('таблица прав по ролям и режимам',()=>{
 // Строка: действие, роль, режим, можно ли, можно ли с устаревшей версией.
 const yes=true,no=false,table=[
  ['pause','stas','auto',yes,yes],['pause','stas','pause',yes,yes],['pause','stas','manual',yes,yes],['manual','stas','auto',yes,yes],['manual','stas','pause',yes,yes],['manual','stas','manual',yes,yes],
  ['resume','stas','auto',yes,no],['resume','stas','pause',yes,no],['resume','stas','manual',no,no],['close','stas','auto',yes,no],['close','stas','pause',yes,no],['close','stas','manual',yes,no],
  ['close','enot','auto',yes,no],['close','enot','pause',yes,no],['close','enot','manual',no,no],
  ...['pause','manual','resume'].flatMap(a=>['auto','pause','manual'].map(m=>[a,'enot',m,no,no])),
  ...['pause','manual','resume','close'].flatMap(a=>['auto','pause','manual'].flatMap(m=>[[a,'svetochka',m,no,no],[a,undefined,m,no,no]])),
  ['удвоить','stas','auto',no,no]];
 for(const [action,role,mode,fine,old] of table)for(const stale of [0,1]){
  const w=world();w.enter();w.go();if(mode!=='auto')w.g.command('stas',mode);
  const x=w.g.view(),before=w.text,r=w.g.command(role,action,{version:(action==='resume'?x.modeVersion:x.version)-stale});
  A.equal(r.ok,stale?old:fine,[action,role,mode,stale,r.why].join());
  if(!r.ok)A.equal(w.text,before);
  // Запоздалая пауза не ослабляет «Беру управление».
  if(mode==='manual')A.equal(w.g.view().mode,'manual');
 }
});
test('что делает Енот в каждом режиме, когда стоп сняли',()=>{
 for(const [mode,protection,sent] of [['auto','ok',3],['pause','ok',3],['manual','lost',2]]){
  const w=world();w.enter();w.go();if(mode!=='auto')w.g.command('stas',mode);w.v.cancel('stop','system');
  const x=w.go();A.equal(x.protection,protection,mode);A.equal(w.sent.length,sent,mode);A.equal(!!x.alarm,mode==='manual');A.equal(x.canEnter,false);
 }
});
test('стоп не встал: одна новая попытка, аварийный выход, вторая попытка выхода и тревога',()=>{
 let w=world({refuse:{stop:['system']}});w.enter();A.equal(w.go().protection,'ok');A.deepEqual(w.sent.map(c=>c.kind),['entry','stop','stop']);
 w=world({refuse:{stop:['system','system']}});w.enter();let x=w.go();A.deepEqual(w.sent.map(c=>c.kind),['entry','stop','stop','exit']);A.equal(x.qty,0);A.equal(x.canEnter,false);A.match(x.alarm,/аварийный выход/);
 const v=x.modeVersion;A.ok(w.g.command('stas','resume',{version:v}).ok);A.equal(w.go().canEnter,true);
 w=world({refuse:{stop:['system','system']},share:{exit:[.4,.5]}});w.enter();x=w.go(30);A.deepEqual(w.sent.map(c=>c.kind+c.qty),['entry100','stop100','stop100','exit100','exit60']);A.equal(x.qty,30);A.equal(x.protection,'lost');A.ok(x.alarm);
 A.equal(w.g.command('stas','resume',{version:x.modeVersion}).ok,false);
 // Цена уже за стопом: стоп не примут, сразу выход.
 w=world();w.enter();w.go();w.v.cancel('stop','system');w.v.move(930);x=w.go();A.deepEqual(w.sent.map(c=>c.kind),['entry','stop','stop','exit']);A.equal(x.qty,0);
});
test('неизвестная причина: ничего не повторяем, ждём Стаса',()=>{
 for(const reason of ['unknown','user']){
  const w=world();w.enter();w.go();w.v.cancel('stop',reason);let x=w.go(30);A.equal(w.sent.length,2);A.equal(x.protection,'lost');A.match(x.alarm,/неизвестна/);
  A.ok(w.g.command('stas','close',{version:x.version}).ok);x=w.go();A.equal(x.qty,0);A.equal(x.canEnter,false);
  A.ok(w.g.command('stas','resume',{version:x.modeVersion}).ok);A.equal(w.go().canEnter,true);
 }
 const w=world({share:{exit:[.4]},after:{exit:['unknown']}});w.enter();w.go();w.g.command('stas','close',{version:w.g.view().version});const x=w.go(30);
 A.equal(w.sent.filter(c=>c.kind==='exit').length,1);A.equal(x.qty,60);A.equal(x.protection,'ok');A.match(x.alarm,/Выход снят/);
});
test('Стас закрывает: второе нажатие, «Беру управление» посреди закрытия Енота',()=>{
 let w=world();w.enter();w.go();const n=w.g.view().version;A.ok(w.g.command('stas','close',{version:n}).ok);A.equal(w.g.command('stas','close',{version:n}).why,'Уже закрывается.');
 let x=w.go();A.equal(x.qty,0);A.equal(w.v.covered(),0);A.equal(w.sent.filter(c=>c.kind==='exit').length,1);A.equal(w.g.command('stas','close',{version:x.version}).ok,false);
 w=world();w.enter();w.go();w.g.command('enot','close',{version:w.g.view().version});w.g.command('stas','manual');x=w.go();A.equal(x.qty,100);A.equal(x.closing,'');
 A.equal(w.g.command('stas','close',{version:x.version}).why,'');A.equal(w.go().qty,0);
});
test('потерянный ответ: ждём окно, вслепую не повторяем',()=>{
 const w=world();w.enter();w.go();w.v.cancel('stop','system');
 const look=w.io.look,send=w.io.send;w.io.send=c=>{w.sent.push(c);throw Object.assign(Error('сеть'),{lost:true})};
 let x=w.go();A.equal(w.sent.length,3);A.equal(x.protection,'unknown');A.match(x.why,/Жду, дойдёт/);w.io.send=send;
 w.v.now+=4900;x=w.go();A.equal(w.sent.length,3);w.v.now+=200;x=w.go();
 // Недошедшая попытка потрачена, дальше аварийный выход.
 A.deepEqual(w.sent.slice(3).map(c=>c.kind),['exit']);A.equal(x.qty,0);
 // Вход исполнился, ответа нет, программа перезапущена: второго входа нет, стоп ставится.
 const z=world();z.io.send=c=>{z.v.take(c);throw Object.assign(Error('сеть'),{lost:true})};A.ok(z.enter().ok);z.io.send=c=>{z.sent.push(c);return z.v.take(c)};
 A.equal(z.boot().protection,'unknown');A.equal(z.enter().ok,false);x=z.go();A.equal(x.qty,100);A.equal(x.protection,'ok');A.equal(z.v.fills.length,1);A.equal(look instanceof Function,true);
});
test('нет связи: последняя сверка видна, защита неизвестна, вход закрыт',()=>{
 const w=world();w.enter();const at=w.go().checkedAt;w.net=false;const x=w.go();
 A.equal(x.protection,'unknown');A.equal(x.checkedAt,at);A.equal(x.canEnter,false);A.equal(x.qty,100);
});
test('исполнения дважды, с пропуском, подменой и задним числом',()=>{
 const mk=()=>{const w=world({share:{entry:[.3]}});w.enter();w.v.more('entry',30);w.v.more('entry',40);return w};
 let w=mk();for(const i of [0,2,2,1,0,1])w.g.receive({...w.v.fills[i]});A.equal(w.go().qty,100);A.equal(w.g.view().cash,w.v.cash);
 w=mk();w.go();w.g.receive({...w.v.fills[1],qty:31});A.match(w.go().alarm,/под одним номером/);A.equal(w.g.view().canEnter,false);
 const sent=w.sent.length;w.v.cancel('stop','system');w.go();A.equal(w.sent.length,sent);
 w=mk();w.go();w.g.receive({...w.v.fills[1],id:'другой'});A.match(w.go().alarm,/задним числом/);
 A.equal(w.boot().sync,false);A.match(w.go().alarm,/задним числом/);
});
test('снимок биржи: неполный, старый, спорный',()=>{
 const change=(fn,re,conflict)=>{const w=world();w.enter();w.go();const look=w.io.look;w.io.look=()=>fn(look());const x=w.go();A.equal(x.sync,false);A.equal(x.protection,'unknown');A.match(x.why,re);A.equal(!!x.alarm,conflict);A.equal(w.sent.length,2)};
 change(x=>({...x,complete:false}),/неполный/,false);change(x=>({...x,seq:0,fills:[],qty:0}),/неполный/,false);change(x=>({...x,at:x.at-1500}),/старый/,false);change(x=>({...x,at:x.at+1500}),/старый/,false);
 change(x=>({...x,qty:99}),/Остаток/,true);change(x=>({...x,fills:[]}),/не хватает/,true);change(x=>({...x,fills:x.fills.map(f=>({...f,price:1}))}),/задним числом/,true);
 change(x=>({...x,seq:2,fills:[...x.fills,{...x.fills[0],n:2}]}),/под одним номером/,true);
});
test('чужая сделка: объём учтён, Енот не вмешивается',()=>{
 const w=world();w.enter();w.go();w.v.alien(-1,30);w.v.cancel('stop','system');let x=w.go();A.equal(x.qty,70);A.equal(w.sent.length,2);A.match(x.alarm,/чужая/);A.equal(w.g.command('stas','close',{version:x.version}).ok,false);
 A.equal(w.g.command('stas','resume',{version:x.modeVersion}).ok,false);w.v.alien(-1,70);x=w.go();A.equal(x.qty,0);A.equal(x.canEnter,false);
 A.ok(w.g.command('stas','resume',{version:x.modeVersion}).ok);A.equal(w.go().canEnter,true);
 // Журнал пропал целиком, а позиция на бирже есть: не наша, пока не разберёмся.
 const z=world();z.enter();z.go();z.text='';z.boot();x=z.go();A.equal(x.qty,100);A.match(x.alarm,/чужая/);A.equal(x.canEnter,false);A.equal(z.sent.length,2);
});
test('журнал: оборванный конец, порча в середине, перестановка, полный диск',()=>{
 const w=world();w.enter();w.go();const text=w.text,rows=text.trimEnd().split('\n');
 const boot=t=>{const z=world();z.v=w.v;const y={...w,text:t};y.io={...w.io,read:()=>y.text,cut:n=>{y.text=y.text.slice(0,n)},append:l=>{y.text+=l}};y.g=G.start(y.io);return y};
 for(let cut=1;cut<rows.at(-1).length+1;cut++){const y=boot(text.slice(0,-cut));A.equal(y.text,rows.slice(0,-1).join('\n')+'\n');A.notEqual(y.g.view().why,'Журнал повреждён.')}
 for(const t of [rows.slice(1),[rows[0],...rows.slice(2)],[rows[1],rows[0],...rows.slice(2)],rows.map((r,i)=>i===2?r.replace('"n":3','"n":4'):r),[...rows.slice(0,-1),rows.at(-1)+' ']]){
  const y=boot(t.join('\n')+'\n'),n=w.sent.length;y.g.tick();A.equal(y.g.view().why,'Журнал повреждён.');A.equal(y.g.view().protection,'unknown');A.equal(y.g.enter('Z',{side:1,qty:1,stop:900}).ok,false);A.equal(y.g.command('stas','pause').ok,false);A.equal(w.sent.length,n);
 }
 const z=world();z.disk=false;A.equal(z.enter().ok,false);A.equal(z.sent.length,0);A.equal(z.g.view().why,'Журнал не пишется.');z.disk=true;A.equal(z.enter().ok,false);z.boot();A.ok(z.enter().ok);
});
test('остаток входа: отмена по времени, на паузе и после перезапуска',()=>{
 for(const act of [w=>{w.v.now+=5100},w=>w.g.command('stas','pause'),w=>w.boot()]){
  const w=world({share:{entry:[.4]}});w.enter();w.go();A.ok(w.v.orders[0].status==='live');act(w);const x=w.go();
  A.equal(w.v.orders[0].status,'cancelled');A.equal(x.qty,40);A.equal(x.protection,'ok');A.equal(x.alarm,'');
 }
});
test('стоп ставится только на недостающий объём, на паузе входа нет, попытки считаются по сделке',()=>{
 let w=world({share:{entry:[.4]}});w.enter();w.go();w.v.more('entry',30);w.go();w.v.more('entry',30);let x=w.go();A.deepEqual(w.sent.map(c=>c.qty),[100,40,30,30]);A.equal(x.covered,100);A.equal(x.protection,'ok');
 w=world();w.go();w.g.command('stas','pause');x=w.go();A.equal(x.canEnter,false);A.equal(x.why,'Пауза.');A.equal(w.enter().ok,false);A.equal(w.sent.length,0);
 // Цена ушла за стоп раньше, чем он поставлен: второй раз стоп не пробуем.
 w=world();w.enter();w.v.move(930);w.go();A.deepEqual(w.sent.map(c=>c.kind),['entry','stop','exit']);
 w=world({refuse:{stop:['system',undefined,'system']}});for(const idea of ['A','B']){A.ok(w.enter(idea).ok);x=w.go();A.equal(x.protection,'ok');A.equal(x.alarm,'');w.g.command('enot','close',{version:x.version});A.equal(w.go().qty,0)}
 // Перед второй попыткой выхода остаток изменился: старый объём не отправляем.
 w=world({share:{exit:[.4]}});w.enter();w.go();w.g.command('stas','close',{version:w.g.view().version});w.g.tick();A.equal(w.v.qty,60);
 const look=w.io.look;let n=0;w.io.look=()=>{if(++n===2)w.v.move(940);return look()};x=w.go();A.equal(w.sent.filter(c=>c.kind==='exit').length,1);A.equal(x.qty,0);
});
test('не закрылось: Стас нажимает ещё раз, при его управлении сам не повторяет',()=>{
 for(const [mode,exits] of [['auto',2],['manual',1]]){
  const w=world({share:{exit:[.4,.5]}});w.enter();w.go();if(mode==='manual')w.g.command('stas','manual');
  w.g.command('stas','close',{version:w.g.view().version});let x=w.go(30);A.equal(w.sent.filter(c=>c.kind==='exit').length,exits,mode);A.equal(x.closing,'');A.match(x.alarm,/Выход не прошёл/);A.ok(x.qty>0);A.equal(x.canEnter,false);
  w.v.share.exit=[];const r=w.g.command('stas','close',{version:x.version});A.ok(r.ok&&!r.why,mode);x=w.go();A.equal(x.qty,0);A.equal(w.sent.filter(c=>c.kind==='exit').length,exits+1);
 }
 // Причина снятия неизвестна: сам не повторяет, но новое нажатие Стаса исполняет.
 const w=world({share:{exit:[.4]},after:{exit:['unknown']}});w.enter();w.go();w.g.command('stas','close',{version:w.g.view().version});let x=w.go(30);A.equal(x.closing,'');A.ok(w.g.command('stas','close',{version:x.version}).ok);A.equal(w.go().qty,0);
});
test('новый вход не наследует неудачи прошлой сделки',()=>{
 const w=world({refuse:{stop:['system','system']}});w.enter();while(w.g.tick()&&w.v.qty);w.g.tick();
 const y=w.g.view();if(y.canEnter)A.fail('вход открыт до разрешения');w.go();A.ok(w.g.command('stas','resume',{version:w.g.view().modeVersion}).ok);
 A.ok(w.enter('B').ok);const x=w.go();A.equal(x.protection,'ok');A.equal(x.qty,100);
 // Разрешение и вход сразу после закрытия, до уборки счётчиков.
 const z=world({refuse:{stop:['system','system']}});z.enter();while(z.v.qty)z.g.tick();z.g.command('stas','resume',{version:z.g.view().modeVersion});const r=z.enter('B');if(!r.ok)A.match(r.why,/Завершаю прошлую/);z.go();
 if(!r.ok)A.ok(z.enter('B').ok);A.equal(z.go().protection,'ok');
});
test('отмена не проходит: стоп всё равно стоит, видна тревога, выход не ждёт отмены',()=>{
 const w=world({share:{entry:[.4]},stuck:99});w.enter();w.g.command('stas','pause');let x=w.go(30);A.equal(w.sent[1].kind,'stop');A.equal(w.v.covered(),40);A.match(x.alarm,/не отменяется/);
 A.ok(w.g.command('stas','close',{version:x.version}).ok);w.go(30);A.equal(w.v.qty,0);
});
test('команда не уходит, если журнал перестал писаться',()=>{
 const w=world({share:{entry:[.4]},stuck:99});w.enter();w.go();w.g.command('stas','pause');w.go(10);w.disk=false;A.equal(w.g.command('stas','close',{version:w.g.view().version}).ok,false);
 const n=w.sent.length;w.disk=true;w.go(5);A.equal(w.sent.length,n);A.equal(w.g.view().protection,'unknown');
});
test('стоп не той стороны, изменённый стоп, исполнение по неизвестной заявке',()=>{
 let w=world();w.enter();w.go();w.v.alien(-1,150);let x=w.go();A.equal(x.qty,-50);A.equal(x.covered,0);A.equal(x.protection,'lost');
 for(const [k,v] of [['qty',10],['price',10],['side',1],['reduce',false]]){
  w=world();w.enter();w.go();w.v.orders[1][k]=v;x=w.go();A.equal(x.protection,'lost',k);A.match(x.alarm,/изменённая/);A.equal(w.sent.length,2);
  // Остаток при этом наш, закрыть его Стас может.
  A.ok(w.g.command('stas','close',{version:x.version}).ok);
 }
 w=world();w.g.tick();w.v.alien(1,5);w.v.orders=[];x=w.go();A.equal(x.qty,5);A.match(x.alarm,/чужая/);A.equal(w.sent.length,0);
});
test('Стас нажал «Закрыть», и в ту же секунду пришла чужая сделка: спорный остаток не трогаем',()=>{
 const w=world();w.enter();w.go();A.ok(w.g.command('stas','close',{version:w.g.view().version}).ok);w.v.alien(1,30);const x=w.go();A.equal(x.qty,130);A.equal(w.sent.length,2);A.match(x.alarm,/чужая/);
});
test('Стас закрыл на бирже сам: после разрешения лишний стоп снимается, причина прошлой сделки не переходит',()=>{
 let w=world();w.enter();w.go();w.v.alien(-1,100);let x=w.go();A.equal(w.v.covered(),100);A.ok(w.g.command('stas','resume',{version:x.modeVersion}).ok);w.go();A.equal(w.v.covered(),0);A.equal(w.g.view().canEnter,true);
 w=world();w.enter();w.go();w.v.cancel('stop','user');w.go();w.v.alien(-1,100);x=w.go();A.ok(w.g.command('stas','resume',{version:x.modeVersion}).ok);w.go();A.ok(w.enter('B').ok);A.equal(w.go().protection,'ok');
});
test('нажатие Стаса сильнее закрытия Енота и переживает «Беру управление»',()=>{
 const w=world();w.enter();w.go();const version=w.g.view().version;w.g.command('enot','close',{version});A.equal(w.g.command('stas','close',{version}).why,'');w.g.command('stas','manual');A.equal(w.go().qty,0);
});
test('старый снимок после перезапуска не создаёт противоречия, тот же снимок дважды не годится',()=>{
 const w=world();w.enter();w.go();const old=w.v.look();w.v.cancel('stop','system');w.go();w.boot();const look=w.io.look;
 w.io.look=()=>({...old,at:old.at});let x=w.go();A.equal(x.alarm,'');A.match(x.why,/старый/);w.io.look=look;x=w.go();A.equal(x.protection,'ok');
 const same=w.v.look();w.io.look=()=>same;w.g.tick();w.g.tick();A.match(w.g.view().why,/старый/);
});
test('раннее исполнение запоминается и сверяется, живая заявка не пропадает молча, долгая неизвестность видна',()=>{
 let w=world({share:{entry:[.3]}});w.enter();w.v.more('entry',30);w.g.receive({...w.v.fills[1],price:5});A.match(w.go().alarm,/под одним номером/);
 w=world();w.enter();w.go();const look=w.io.look;w.io.look=()=>{const x=look();return {...x,orders:x.orders.filter(o=>o.kind!=='stop')}};let x=w.go();A.match(x.why,/пропала/);A.equal(w.sent.length,2);
 w.v.now+=9000;A.equal(w.go().alarm,'');w.v.now+=2000;A.match(w.go().alarm,/больше 10 секунд/);A.equal(w.sent.length,2);
 const z=world();z.v.now+=60000;A.equal(z.g.view().alarm,'');A.equal(z.g.view().protection,'unknown');
});
test('«нечего уменьшать» при живой позиции не повторяется вечно',()=>{
 let w=world({refuse:{stop:Array(50).fill('reduce')}});w.enter();w.go(60);A.equal(w.v.qty,0);A.equal(w.sent.filter(c=>c.kind==='stop').length,4);
 w=world({refuse:{exit:Array(50).fill('reduce')}});w.enter();w.go();w.g.command('enot','close',{version:w.g.view().version});const x=w.go(60);A.equal(w.sent.filter(c=>c.kind==='exit').length,4);A.match(x.alarm,/Выход не прошёл/);A.equal(x.protection,'ok');
});
test('неверные вызовы и отказ входа',()=>{
 const w=world({refuse:{entry:['system']}});for(const [i,x] of [['A'],['A',null],[{},{side:1,qty:1,stop:1}],[5,{side:1,qty:1,stop:1}]])A.equal(w.g.enter(i,x).ok,false);w.g.receive();w.g.receive(null);
 const r=w.enter('toString');A.equal(r.ok,false);A.match(r.why,/отклонила/);A.ok(w.go().canEnter);A.ok(w.enter('constructor').ok);
 const z=world();z.enter();z.go();z.text+='обрывок';z.io.cut=()=>{throw Object.assign(Error('диск'),{full:true})};A.equal(z.boot().why,'Журнал не пишется.');
});
test('обрыв в каждой точке каждого сценария и две тысячи случайных историй',()=>{
 let n=0;for(const s of S.SCENES)for(const side of [1,-1])for(const k of S.cases(s,side,0))n+=k;A.ok(n>5000,n);
 for(let i=1;i<=2000;i++)S.random(1e6+i);
});
test('проверка обрывами сама замечает поломку',()=>{
 const start=G.start;
 try{G.start=io=>{const g=start(io);return {...g,view:()=>({...g.view(),protection:'ok'})}};A.throws(()=>S.run(S.SCENES[0],1),/уверенность без сверки/)}finally{G.start=start}
});
