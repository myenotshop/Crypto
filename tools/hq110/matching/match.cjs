'use strict';
// Одна оценка = один рисунок, ориентация, шкала индексов и срез. Никакой зависимости от ученика.
const validTime=t=>Number.isSafeInteger(t)&&Math.abs(t)<=8640000000000000;
const named=s=>typeof s==='string'&&s.length>0&&s.trim()===s;
const roles=['HH','HL','LH','LL'];
const cmp=(a,b)=>a<b?-1:a>b?1:0;
const order=(a,b)=>a.k-b.k||cmp(a.id,b.id);

// Не удаляем строки. На выходе у каждого исходного индекса останется статус.
function inventory(input,asOf,answers){
 const log=Array.from(input,(p,index)=>({index,id:p?.id??null,k:p?.k??null,status:'unresolved'}));
 const ready=[];
 for(const row of log){
  const p=input[row.index];
  if(!named(p?.id))row.reason='id';
  else if(!Number.isSafeInteger(p.k)||p.k<0)row.reason='index';
  else if(!roles.includes(p.role))row.reason='role';
  else if(!Number.isFinite(p.price)||p.price<=0)row.reason='price';
  else if(!validTime(p.knownAt))row.reason='knownAt';
  else if(answers&&!validTime(p.at))row.reason='at';
  else if(answers&&p.at>asOf)row.status='afterCut';
  else if(!answers&&p.knownAt>asOf)row.status='afterCut';
  else ready.push({...p,row});
 }
 // События после среза не могут задним числом изменить судьбу старой записи.
 const ids=new Map(),addresses=new Map(),unique=[];
 for(const p of ready)ids.set(p.id,(ids.get(p.id)||0)+1);
 for(const p of ready.sort((a,b)=>(answers?a.at-b.at:a.knownAt-b.knownAt)||order(a,b))){
  if(ids.get(p.id)>1){p.row.reason='ambiguous-id';continue}
  const key=JSON.stringify([p.k,p.role,p.price]);
  if(addresses.has(key)){
   Object.assign(p.row,{status:'duplicate',of:addresses.get(key)});continue;
  }
  addresses.set(key,p.id);
  if(answers&&p.at<p.knownAt){p.row.status='early';continue}
  unique.push(p);
  p.row.status=answers?'extra':'miss';
  p.row.reasons=[];
 }
 return {log,items:unique.sort(order)};
}

// Последовательно наращиваем поток единичной ёмкости. Обратные рёбра допускают
// переназначение уже занятых точек. Кратчайший путь минимизирует сумму |Δk|
// при текущем числе пар. Отрицательные обратные стоимости учитывает Беллман — Форд.
function optimal(n,m,candidates){
 const start=n+m,end=start+1,N=end+1,edges=[];
 function edge(a,b,cost){
  const f={a,b,cost,free:true},r={a:b,b:a,cost:-cost,free:false};
  f.rev=r;r.rev=f;edges.push(f,r);return f;
 }
 for(let i=0;i<n;i++)edge(start,i,0);
 for(const e of candidates)e.link=edge(e.i,n+e.j,Math.abs(e.delta));
 for(let j=0;j<m;j++)edge(n+j,end,0);
 for(;;){
  const dist=Array(N).fill(Infinity),prev=Array(N);dist[start]=0;
  for(let pass=1;pass<N;pass++){
   let changed=false;
   for(const e of edges)if(e.free&&dist[e.a]+e.cost<dist[e.b]){
    dist[e.b]=dist[e.a]+e.cost;prev[e.b]=e;changed=true;
   }
   if(!changed)break;
  }
  if(!prev[end])break;
  for(let v=end;v!==start;){
   const e=prev[v];e.free=false;e.rev.free=true;v=e.a;
  }
 }
 return candidates.filter(e=>!e.link.free);
}

function match(want,got,{asOf,bars=1}={}){
 if(!Array.isArray(want)||!Array.isArray(got)||!validTime(asOf)||!Number.isSafeInteger(bars)||bars<0)throw TypeError('Нужны два массива, срез UTC в мс и неотрицательный целый допуск.');
 const w=inventory(want,asOf,false),g=inventory(got,asOf,true),edges=[];
 const note=(a,b,reason)=>{
  for(const p of [a,b])if(!p.row.reasons.includes(reason))p.row.reasons.push(reason);
 };
 for(const [i,a] of w.items.entries())for(const [j,b] of g.items.entries()){
  const delta=b.k-a.k;
  if(Math.abs(delta)>bars)continue;
  if(a.role!==b.role)note(a,b,'role');
  if(a.price!==b.price)note(a,b,'price');
  if(a.role!==b.role||a.price!==b.price)continue;
  if(b.at<a.knownAt){note(a,b,'early');continue}
  edges.push({i,j,delta});note(a,b,'competing');
 }
 const pairs=optimal(w.items.length,g.items.length,edges).map(({i,j,delta})=>{
  const a=w.items[i],b=g.items[j];
  for(const [p,q] of [[a,b],[b,a]]){
   p.row.status='matched';p.row.peer=q.id;delete p.row.reasons;
  }
  return {want:a.id,got:b.id,delta};
 });
 for(const p of [...w.items,...g.items])if(p.row.reasons){
  if(!p.row.reasons.length)p.row.reasons.push('distance');
  if(p.row.status==='extra'&&p.row.reasons.includes('early')&&!p.row.reasons.includes('competing'))p.row.status='early';
 }
 const tally=rows=>rows.reduce((sum,r)=>{sum[r.status]=(sum[r.status]||0)+1;return sum},{});
 return {pairs,targets:w.log,answers:g.log,summary:{targets:tally(w.log),answers:tally(g.log)}};
}

// Группы связности закрытых интервалов. Один актив здесь означает один заранее установленный ключ.
function families(windows){
 if(!Array.isArray(windows))throw TypeError('Нужен список окон.');
 const ids=new Set();
 for(const w of windows){
  if(!named(w?.id)||ids.has(w.id)||!named(w.asset)||!validTime(w.start)||!validTime(w.end)||w.end<w.start)
   throw TypeError('Неоднозначный идентификатор, актив или время окна.');
  ids.add(w.id);
 }
 const groups=[];
 for(const w of [...windows].sort((a,b)=>cmp(a.asset,b.asset)||a.start-b.start||cmp(a.id,b.id))){
  const last=groups.at(-1);
  if(!last||w.asset!==last.asset||w.start>last.end)groups.push({asset:w.asset,start:w.start,end:w.end,ids:[w.id]});
  else{last.end=Math.max(last.end,w.end);last.ids.push(w.id)}
 }
 return groups;
}
module.exports={match,families};
