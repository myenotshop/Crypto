'use strict';
// Экран программы service.cjs: смотрит и посылает команды. Сам ничего не решает. С файла не включается.
(()=>{
if(location.protocol!=='http:'||!['127.0.0.1','localhost'].includes(location.hostname))return;
const $=id=>document.getElementById('kp'+id),box=document.getElementById('keep'),KEY='enot-keeper-v1',{clock,stamp,money}=EnotChart,{way,num,stats,rows}=EnotTrial;
let me={},view=null,at=0,pending=null,sending=false,timer=0,busy=false,known=null,paired=0;
try{me=JSON.parse(localStorage.getItem(KEY))||{}}catch{}
known=me.known||null;
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify({token:me.token,known}))}catch{}};
async function ask(path,body){
 const r=await fetch('/api/'+path,{method:'POST',cache:'no-store',headers:{'content-type':'application/json',...(me.token?{authorization:'Bearer '+me.token}:{})},body:JSON.stringify(body||{}),signal:AbortSignal.timeout(5000)});
 return {status:r.status,x:await r.json()};
}
const reasons={source:'не было связи с источником цен',stopped:'программу остановили',crashed:'программа оборвалась',asleep:'программа не отвечала: компьютер спал или был занят',disk:'журнал не писался',restored:'журнал поднят из копии'};
const span=ms=>{const m=Math.round(ms/60000),h=Math.floor(m/60);return ms<60000?Math.round(ms/1000)+' с':h?h+' ч '+m%60+' мин':m+' мин'};
const pair=([k,x,state])=>{const d=document.createElement('div'),a=document.createElement('small'),b=document.createElement('b');a.textContent=k+' ';b.textContent=x;if(state)b.dataset.state=state;d.append(a,b);return d};
const row=cells=>{const tr=document.createElement('tr');for(const c of cells){const td=document.createElement('td');td.append(c);tr.append(td)}return tr};
const say=(id,text,state='')=>{$(id).textContent=text;$(id).dataset.state=state};
function paint(){
 const v=view,ok=!!v,off=()=>{for(const b of box.querySelectorAll('[data-act]'))b.disabled=true};
 if(!ok){off();say('Guard',at?'Защита неизвестна. Программа последний раз отвечала в '+clock(at)+'.':'','bad');if(at)say('Now','Программа не отвечает. Что со сделкой, неизвестно.');return}
 if(!v.open){off();say('Now',v.dead||v.trouble||'Наблюдение ещё не началось.');say('Guard','');return}
 const p=v.holding,dig=Math.max(2,Market.decimals([[0,...(p?[p.entry]:[v.plan?.stop||1])]])),owner=v.me.role==='owner';
 $('Where').textContent=(v.requireVerified?'Виртуальные входы по наблюдению':'Архив реконструкции')+' · '+v.symbol.slice(0,-4)+' · '+Market.frames[v.tf]+' · риск '+Math.round(v.risk*100)+'%'+(v.refill?'':' · без пополнений')+' · с '+stamp(v.since)+(v.source==='binance'?'':' · учебный поток');
 const eligible=v.fundingVerified===true&&v.requireVerified===true&&v.source==='binance'&&!v.dead;
 say('Calendar',v.fundingVerified===true?'':'Полнота списаний за финансирование не подтверждена. Финансовый итог неизвестен.','bad');
 const mode={auto:'',pause:' Новые входы на паузе.',manual:' Управляет Стас, новых входов нет.'}[v.mode];
 say('Now',(v.dead?v.dead+' ':'')+(p?way(p.d)+' от '+money(p.entry,dig)+' · стоп '+money(p.stop,dig)+' · цель '+money(p.target,dig)+(v.price===null?'':' · цена '+money(v.price,dig)):v.plan?.started?'Свеча входа уже открылась: '+way(v.plan.d).toLowerCase()+', стоп '+money(v.plan.stop,dig)+'. Цена входа пока неизвестна.':v.plan?'План: '+way(v.plan.d).toLowerCase()+' по открытию свечи.':'Сделки нет.')+(v.closing?' Закрываю по первой цене.':'')+mode);
 const last=' Последняя сверка в '+clock(v.seen)+'.';
 if(v.protection==='unknown')say('Guard','Защита неизвестна.'+(v.trouble?' '+v.trouble:'')+last,'bad');
 else if(v.protection==='none')say('Guard','Защищать нечего.'+last);
 else say('Guard',(v.protection==='hit'?'Стоп задет, запишу после закрытия свечи: ':'Защита стоит: виртуальный стоп ')+money(p.stop,dig)+'.'+last,v.protection==='hit'?'bad':'ok');
 for(const b of box.querySelectorAll('[data-act]')){
  const a=b.dataset.act;b.hidden=a==='resume'?v.mode!=='pause':a==='pause'?v.mode!=='auto':a==='manual'?v.mode==='manual':false;
  b.disabled=!owner||!!v.dead||!!pending||a==='close'&&(v.deal===null||v.closing)||a==='resume'&&!v.alive;
 }
 $('Facts').replaceChildren(...[['Наблюдение',v.steady?'без пропусков':'пропусков '+v.gapCount+', всего '+span(v.away),v.steady?'ok':'bad'],...(v.gapCount?[['Во время сделки',String(v.gapTrade),v.gapTrade?'bad':'ok']]:[]),
  ['Обрывов',String(v.crashes),v.crashes?'bad':'ok'],['Штатных остановок',String(v.stops)],['Свечей досчитано позже',String(v.late)],['Опозданий со входом',String(v.missed)],['Открытий без подтверждения',String(v.unverified||0),v.unverified?'bad':''],
  ['Копия',v.copy.at?'от '+stamp(v.copy.at):'нет',v.copy.error||!v.copy.at?'bad':'ok']].map(pair));
 $('Holes').hidden=!v.gapCount;
 $('Gaps').replaceChildren(...v.gaps.slice().reverse().map(g=>row([stamp(g.from),g.to===null?span(v.now-g.from)+', ещё идёт':span(g.to-g.from),g.trade?'Да':'Нет',g.why.map(x=>reasons[x]||x).join(', ')])));
 $('Stats').replaceChildren(...stats(v.summary,v.skips,v.meanR,eligible).map(pair));
 $('Rows').replaceChildren(...rows(v.events,dig,eligible));
 $('Users').hidden=!owner;if(v.devices.length>paired)$('New').textContent='';paired=v.devices.length;
 $('List').replaceChildren(...v.devices.map(d=>{const b=document.createElement('button');b.type='button';b.textContent='Отозвать';b.onclick=()=>drop(d);return row([d.name+(d.id===v.me.id?' · это устройство':''),d.role==='owner'?'Управление':'Просмотр',stamp(d.until),b])}));
 say('Link',(v.dead&&v.stuck?'Для нового наблюдения укажи новую папку. Прежний журнал оставь для просмотра. ':'')+(v.same?'':'Этот экран видел другую, более новую историю. Прежние ответы на команды больше не действуют. ')+(v.restored?'Поднято из копии до '+stamp(v.restored.seen)+', что было после неё, неизвестно. ':'')+(v.copy.error?'Свежая копия не создана: '+v.copy.error+' ':''),'bad');
}
// Один запрос за раз, поэтому старый ответ не может прийти после нового.
async function poll(){
 clearTimeout(timer);if(busy)return;busy=true;
 try{
  const {status,x}=await ask('state',{known});
  if(status===401){say('Answer','');box.hidden=false;$('Body').hidden=true;$('Pair').hidden=false;view=null}
  else if(status===200){
   box.hidden=false;$('Body').hidden=false;$('Pair').hidden=true;view=x;at=x.now;
   $('Seen').hidden=!x.open||x.same;if(x.open&&!x.same)say('Answer','');
   if(x.open&&x.same){known={...x.mark,account:x.account};save()}
   document.getElementById('trial').hidden=!EnotTrial.hasJournal();paint();
  }else throw 0;
 }catch{if(!box.hidden){view=null;paint()}else if(!me.token){busy=false;return}}
 busy=false;clearTimeout(timer);timer=setTimeout(poll,3000);
}
// Сделки службы для вкладки «Проверка», в том же виде, что журнал пробной сделки. null — службы нет или устройство не подключено.
// Учебный поток не рынок: без номера правил его результат ни с чем не сравнивают.
window.EnotKeep=async()=>{
 if(!me.token||box.hidden)return null;
 const {status,x}=await ask('deals');if(status!==200)throw Error(x.why);
 if(x.source!=='binance'||x.requireVerified!==true||x.fundingVerified!==true)throw Error('Для этой истории нет подтверждённого результата.');
 return {...x,name:'Енот без экрана'};
};
// Ответ мог потеряться после исполнения, поэтому повторяем с тем же номером.
async function send(){
 if(sending)return;sending=true;
 for(let n=1;pending;n++){
  try{const {status,x}=await ask('command',pending);if(status>=500)throw 0;const c=pending;pending=null;say('Answer',x.ok?x.why||{pause:'Новые входы закрыты.',manual:'Енот больше не входит. Стоп и цель остались.',resume:'Входы снова разрешены.'}[c.action]||'Принято.':'Отказ: '+x.why,x.ok?'ok':'bad')}
  catch{if(n>=5){pending=null;say('Answer','Ответа нет. Дошла ли команда, неизвестно, смотри состояние сделки.','bad');break}say('Answer','Ответа нет, повторяю ту же команду.','bad');await new Promise(ok=>setTimeout(ok,1000*n))}
 }
 sending=false;poll();
}
box.addEventListener('click',e=>{
 const action=e.target.closest('[data-act]')?.dataset.act,v=view;if(!action||!v?.open||pending)return;
 if(action==='manual'&&!confirm('Енот перестанет входить в новые сделки. Обратного пути пока нет. Продолжить?'))return;
 pending={id:Array.from(crypto.getRandomValues(new Uint8Array(12)),b=>b.toString(16).padStart(2,'0')).join(''),account:v.account,action,at:v.now,...(action==='close'?{deal:v.deal,version:v.version}:action==='resume'?{version:v.modeVersion}:{})};
 say('Answer','Отправляю…');paint();send();
});
async function drop(d){try{const {x}=await ask('revoke',{id:d.id});say('Answer',x.ok?'Доступ отозван: '+d.name+'.':x.why,x.ok?'ok':'bad')}catch{say('Answer','Ответа нет.','bad')}poll()}
for(const [id,role] of [['Owner','owner'],['View','view']])$(id).onclick=async()=>{try{const {x}=await ask('code',{role});$('New').textContent=x.code?x.code+' · 10 минут':x.why}catch{$('New').textContent='Ответа нет.'}};
async function join(code){
 const name=(/Android|iPhone|iPad/.test(navigator.userAgent)?'Телефон':'Компьютер')+' · '+stamp(Date.now());
 try{const {x}=await ask('pair',{code,name});if(!x.ok){say('Link',x.why,'bad');return}me={token:x.token};save();say('Link','')}catch{say('Link','Ответа нет.','bad');return}
 poll();
}
$('Pair').onsubmit=e=>{e.preventDefault();join($('Code').value);$('Code').value=''};
$('Seen').onclick=()=>{if(view?.open){known={...view.mark,account:view.account};save();poll()}};
addEventListener('pagehide',()=>{if(me.token)fetch('/api/leave',{method:'POST',keepalive:true,headers:{'content-type':'application/json',authorization:'Bearer '+me.token},body:'{}'}).catch(()=>{})});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)poll()});
const code=/^#code=(\w+)$/.exec(location.hash)?.[1];
if(code){history.replaceState(null,'',location.pathname);join(code)}
poll();
})();
