'use strict';
const $=id=>document.getElementById(id), all=window.SM_DATA||[];
if(!all.length)$('empty').textContent='Нет локальных данных. Подключи archive.js из личного архива.';
const money=n=>n>=1e9?+(n/1e9).toFixed(1)+'B$':+(n/1e6).toFixed(1)+'M$';
const dt=r=>r.date.slice(0,5)+' · '+r.date.slice(-5);
const tfName=t=>({'5m':'M5','15m':'M15','1h':'H1'}[t]);
const button=(p,s,fn)=>{const b=document.createElement('button');b.textContent=s;b.onclick=fn;p.append(b);return b};
const put=(id,v)=>$(id).textContent=v;
let tf='15m',symbol='INIT',current=null,list=[],coins=[],idx=0,sort='t',dir=-1,only=false,notes={},favorites=new Set(),reveal=false;
try{notes=JSON.parse(localStorage.getItem('sm.notes.v1')||'{}');favorites=new Set(JSON.parse(localStorage.getItem('sm.favs.v1')||'[]'))}catch{}
function save(){
 try{localStorage.setItem('sm.notes.v1',JSON.stringify(notes));localStorage.setItem('sm.favs.v1',JSON.stringify([...favorites]));put('saved','Сохранено в этом браузере')}
 catch{put('saved','Хранение недоступно. Скачай заметки.')}
}
for(const k of [...new Set(all.map(x=>x.k))].sort())$('kind').add(new Option(k,k));
function outcome(){
 $('result').className='';
 if(!current||!reveal){put('result','Показать исход');return}
 put('result',current.out||'Нет оценки');
 $('result').className=current.y===1?'up':current.y===0?'down':'';
}
function paint(a,r){
 a.title=r.s+' · '+r.date+' · '+r.k;
 a.replaceChildren();
 for(const [s,cl] of [[(favorites.has(r.s)?'★ ':'')+r.s,''],[money(r.v),'gold'],[(r.d>0?'+':'')+r.d.toFixed(2)+'%',r.d<0?'down':r.d>0?'up':''],[r.date.slice(0,5),'date']]){
   const e=document.createElement(cl==='date'?'time':'span');e.textContent=s;e.className=cl;a.append(e);
 }
}
function show(){
 current=list[idx]||null;reveal=false;outcome();
 for(let key of ['star','result','detail'])$(key).disabled=!current;
 $('prev').disabled=idx<=0;$('next').disabled=idx>=list.length-1;
 $('full').hidden=!current;$('empty').hidden=!!current;
 let fav=current&&favorites.has(symbol);$('star').classList.toggle('on',!!fav);put('star',fav?'★':'☆');
 put('ticker',current?symbol+'.F':'—');put('what',current?.k||'');put('when',current?.date||'');
 put('place',current?'Снимок '+(idx+1)+' / '+list.length:'0 / 0');
 if(!current)return;
 const row=$('rows').querySelector('.active');if(row)paint(row,current);
 $('pic').src=$('full').href=current.img;$('pic').alt=symbol+' '+tfName(tf)+' · '+current.date;
}
function renderRows(){
 const rows=$('rows');rows.replaceChildren();put('count',coins.length);
 for(let r of coins){
  const a=button(rows,'',()=>{symbol=r.s;select(null,false)});a.className='row';a.dataset.s=r.s;
  paint(a,r);
 }
 for(let e of $('order').children){e.classList.toggle('active',e.dataset.sort===sort);e.textContent=e.textContent.replace(/[↓↑]/g,'')+(e.dataset.sort===sort?(dir>0?'↑':'↓'):'')}
}
function select(near,scroll=true){
 list=filtered.filter(x=>x.s===symbol);idx=list.length-1;
 if(near!=null&&list.length)idx=list.reduce((best,r,i)=>Math.abs(r.t-near)<Math.abs(list[best].t-near)?i:best,0);
 for(let row of $('rows').children){
 if(row.classList.contains('active')&&row.dataset.s!==symbol)paint(row,coins.find(x=>x.s===row.dataset.s));
 row.classList.toggle('active',row.dataset.s===symbol);
 if(scroll&&row.dataset.s===symbol){const box=$('rows');box.scrollTop=row.offsetTop-box.offsetTop-box.clientHeight/2}}
 show()
}
let filtered=[];
function draw(near=null){
 const q=$('search').value.trim().toUpperCase().replace(/USDT(\.P)?$/,'');
 filtered=all.filter(r=>r.tf===tf&&r.s.includes(q)&&(!$('kind').value||r.k===$('kind').value)&&(!only||favorites.has(r.s)));
 coins=[...new Map(filtered.map(r=>[r.s,r])).values()].sort((a,b)=>dir*(sort==='s'?a.s.localeCompare(b.s):a[sort]-b[sort])||a.s.localeCompare(b.s));
 if(!coins.some(r=>r.s===symbol)){symbol=coins[0]?.s||'';near=null}
 for(let e of $('intervals').children)e.classList.toggle('active',e.dataset.t===tf);
 $('only').classList.toggle('on',only);put('only',only?'★':'☆');renderRows();select(near)
}
for(let e of $('intervals').children)e.onclick=()=>{tf=e.dataset.t;draw(current?.t)};
for(let e of $('order').children)e.onclick=()=>{const k=e.dataset.sort;dir=k===sort?-dir:k==='s'?1:-1;sort=k;draw(current?.t);$('rows').scrollTop=0};
$('search').oninput=()=>draw();$('kind').onchange=()=>draw();
$('reset').onclick=()=>{tf='15m';symbol='INIT';only=false;sort='t';dir=-1;$('search').value=$('kind').value='';draw()};
$('prev').onclick=()=>{idx--;show()};$('next').onclick=()=>{idx++;show()};
$('star').onclick=()=>{favorites.has(symbol)?favorites.delete(symbol):favorites.add(symbol);save();draw(current?.t)};
$('only').onclick=()=>{only=!only;draw()};$('result').onclick=()=>{reveal=!reveal;outcome()};
$('detail').onclick=()=>{
 const r=current;put('ptitle',symbol+' · '+tfName(tf)+' · '+dt(r));put('facts',r.k+' · '+r.info);
 const prior=all.filter(x=>x.s===r.s&&x.t<r.t&&r.t-x.t<=21600000).reverse();
 $('recent').replaceChildren();
 for(const x of prior)button($('recent'),dt(x)+'  ·  '+tfName(x.tf)+'  ·  '+x.k,()=>{
  $('panel').close();tf=x.tf;$('kind').value='';draw(x.t);idx=list.indexOf(x);show()
 });
 if(!prior.length)put('recent','Других карточек в архиве за это окно нет.');
 $('note').value=notes[r.id]?.text||'';put('saved','Заметки локальные');$('panel').showModal()
};
$('note').oninput=()=>{if($('note').value.trim())notes[current.id]={symbol,tf,time:current.date,kind:current.k,text:$('note').value};else delete notes[current.id];save()};
$('close').onclick=()=>$('panel').close();
$('export').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({notes,favorites:[...favorites]},null,2)],{type:'application/json'}));a.download='SmartMoney_notes.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2500)};
document.addEventListener('keydown',e=>{if($('panel').open||/INPUT|SELECT|TEXTAREA/.test(e.target.tagName))return;
 if(e.key==='ArrowLeft')$('prev').click();if(e.key==='ArrowRight')$('next').click();
 if(['ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();let i=coins.findIndex(x=>x.s===symbol)+(e.key==='ArrowUp'?-1:1);if(coins[i]){symbol=coins[i].s;select(null)}}});
draw();
