'use strict';
// Вкладка «Проверка», учебные сбои. Считает guard.js прямо здесь, на имитации биржи. Правила в GUARD.md.
(()=>{
const R=/* GUARD */null,$=id=>document.getElementById(id),whole=x=>x.toLocaleString('ru-RU');
class Off extends Error{}
const err=k=>Object.assign(Error(k),{[k]:true});
function world(set={}){
 const v=Guard.venue(1000);Object.assign(v,set);for(const k of ['share','refuse','after'])v[k]||={};
 // trap: одна заранее заданная неприятность на ближайшую запись или отправку.
 const w={v,text:'',trap:'',net:true,off:false};
 const io={now:()=>v.now,read:()=>w.text,cut:n=>{w.text=w.text.slice(0,n)},
  append:l=>{if(w.trap==='half'){w.text+=l.slice(0,l.length>>1);throw new Off()}w.text+=l},
  look:()=>{v.now+=10;if(!w.net)throw err('lost');return v.look()},
  send:c=>{const trap=w.trap,a=v.take(c);w.trap='';if(trap==='off')throw new Off();if(trap==='answer')throw err('lost');return a}};
 const live=f=>{try{return f()}catch(e){if(!(e instanceof Off))throw e;w.trap='';w.off=true}};
 w.boot=()=>{w.off=false;w.g=Guard.start(io)};
 w.go=()=>live(()=>{for(let i=0;i<20&&w.g.tick();i++);});
 w.enter=(idea,x)=>live(()=>w.g.enter(idea,{side:1,qty:100,stop:950,...x}));
 w.stas=a=>live(()=>{const x=w.g.view();return w.g.command('stas',a,{version:a==='resume'?x.modeVersion:x.version})});
 w.wait=ms=>{v.now+=ms};w.boot();return w;
}
const open=w=>{w.enter('A');w.go()};
const scenes=[
 ['Программа упала сразу после входа',{},[
  ['Енот отправил вход на 100. Биржа исполнила, но программа упала раньше ответа.',w=>{w.trap='off';w.enter('A')}],
  ['Программу открыли снова.',w=>w.boot()],
  ['Енот хочет повторить тот же вход. Сначала сверяется, потом отказ.',w=>{w.note=w.stub(()=>w.enter('A'))}],
  ['Сверился: вход нашёлся на бирже. Второго нет, стоп поставлен.',w=>w.go()]]],
 ['Связь пропала, стоп сработал без Енота',{},[
  ['Позиция 100, стоп 950.',open],
  ['Связь пропала.',w=>{w.net=false;w.go()}],
  ['Цена упала до 940, биржа закрыла позицию сама.',w=>{w.v.move(940);w.go()}],
  ['Связь вернулась, Енот сверился. Убыток учтён один раз.',w=>{w.net=true;w.go()}]]],
 ['Биржа сняла стоп',{},[
  ['Позиция 100, стоп 950.',open],
  ['Биржа сняла стоп по технической причине. Енот ещё не знает.',w=>{w.v.cancel('stop','system');w.net=false;w.go()}],
  ['Енот сверился и поставил стоп заново.',w=>{w.net=true;w.go()}]]],
 ['Стоп не ставится',{refuse:{stop:['system','system']}},[
  ['Вход на 100 исполнен.',w=>w.enter('A')],
  ['Биржа дважды отклонила стоп. Енот закрыл остаток.',w=>w.go()],
  ['Новых сделок нет, пока Стас не разрешит.',w=>{w.note=w.stub(()=>w.enter('B'))}],
  ['Стас разрешил.',w=>{w.stas('resume');w.go()}]]],
 ['Стоп пропал неизвестно почему',{},[
  ['Позиция 100, стоп 950.',open],
  ['Стоп исчез, причина неизвестна. Енот сам ничего не повторяет.',w=>{w.v.cancel('stop','unknown');w.go()}],
  ['Стас нажал «Закрыть сделку».',w=>{w.stas('close');w.go()}]]],
 ['Стас взял управление, потом пропал стоп',{},[
  ['Позиция 100, стоп 950.',open],
  ['Стас нажал «Беру управление».',w=>{w.stas('manual');w.go()}],
  ['Биржа сняла стоп. Енот молчит и показывает тревогу.',w=>{w.v.cancel('stop','system');w.go()}],
  ['Программу перезапустили. Права не вернулись.',w=>{w.boot();w.go()}]]],
 ['Ответ на закрытие потерялся',{},[
  ['Позиция 100, стоп 950.',open],
  ['Стас нажал «Закрыть». Биржа закрыла, но ответ не дошёл.',w=>{w.stas('close');w.trap='answer';w.net=true;w.g.tick()}],
  ['Стас нажал ещё раз. Второй заявки нет.',w=>{w.stas('close')}],
  ['Енот сверился: закрыто, лишний стоп снят.',w=>w.go()]]],
 ['Запись оборвалась на середине',{},[
  ['Запись намерения оборвалась. По ней ничего не отправлено.',w=>{w.trap='half';w.enter('A')}],
  ['Программу открыли снова, оборванный кусок отброшен.',w=>w.boot()],
  ['Енот сверился: на бирже пусто, можно работать дальше.',w=>w.go()]]],
];
const guard={none:'Не нужна',ok:'Стоит',partial:'Не хватает',lost:'Потеряна',unknown:'Неизвестна'},some=(n,s)=>n?(n>0?'лонг ':'шорт ')+Math.abs(n)+(s?', стоп на '+s:', стопа нет'):'позиции нет'+(s?', лишний стоп':'');
function play(k){
 const [,set,steps]=scenes[k],w=world(JSON.parse(JSON.stringify(set))),rows=[];
 w.stub=f=>{const r=f();return r&&!r.ok?'Отказ':''};
 for(const [text,act] of steps){
  w.note='';act(w);w.wait(300);const x=w.g.view(),v=w.v;
  rows.push([text,w.off?'unknown':x.protection,some(v.qty,v.covered()),w.off?'программа не работает':x.sync?some(x.qty,x.covered):'не сверено'+(x.qty?', последнее: '+Math.abs(x.qty):''),w.off?'Нет':x.canEnter?'Можно':(w.note?w.note+'. ':'Нет. ')+(x.why||x.alarm)]);
 }
 return {rows,x:w.g.view(),v:w.v};
}
function show(k){
 const {rows,x,v}=play(k),entries=v.orders.filter(o=>o.kind==='entry').length;
 $('gdRows').replaceChildren(...rows.map(r=>{const tr=document.createElement('tr');r.forEach((c,i)=>{const td=document.createElement('td');td.textContent=i===1?guard[c]:c;if(i===1)td.dataset.state=c;tr.append(td)});return tr}));
 const equal=x.qty===v.qty&&x.cash===v.cash;
 $('gdEnd').textContent='Итог: заявок входа '+entries+', исполнений '+v.fills.length+'. Остаток и деньги Енота '+(equal?'равны бирже.':'НЕ равны бирже.')+(x.alarm?' Тревога: '+x.alarm:'');
 $('guard').dataset.equal=equal;
}
$('gdVerdict').textContent=R.broken?'Проверка обрывами не пройдена':'После сбоев сделка одна, деньги сходятся';
$('gdWhy').textContent='Программу обрывали в каждой точке '+R.scenes+' сценариев: '+whole(R.one)+' историй с одним сбоем, '+whole(R.two)+' с двумя подряд и '+whole(R.random)+' случайных. Нарушений '+R.broken+'. Биржа учебная, это не проверка на Binance.';
for(const [i,[name]] of scenes.entries()){const o=document.createElement('option');o.value=i;o.textContent=name;$('gdScene').append(o)}
$('gdScene').onchange=()=>show($('gdScene').value);show(0);
})();
