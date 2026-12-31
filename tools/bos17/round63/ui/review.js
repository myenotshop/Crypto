'use strict';
// Only CLOSED rows, same indexing as StructureL1.scan. No change to the trade engine.
function reviewReverse(rows,state){
 const notes=[],byBar=new Map(),roles=new Map();
 for(const m of state.marks)if(m.tag==='HH'||m.tag==='LL')roles.set(m,'Ранее отмеченная точка');
 if(state.level!=null)roles.set(state.marks.findLast(m=>m.tag===(state.d>0?'HH':'LL')),'Ждёт CONF');
 for(const [k,e] of state.events.entries()){
  if(e.type==='CONF'){
   const m=state.marks.find(m=>m.i===e.extreme&&m.tag===(e.d>0?'HH':'LL'));
   if(m)roles.set(m,'Уровень отработан CONF');
  }
  if(e.type!=='BOS')continue;
  const prev=state.events[k-1],next=state.events[k+1];
  if(!prev)throw Error('BOS without history');
  const d=-e.d,tag=d>0?'HH':'LL';
  // A mark consumed by any intervening CONF is not a second target.
  const named=state.marks.findLast(m=>m.tag===tag&&m.i>e.from&&m.confirm>prev.at&&m.confirm<e.at);
  const end=next?.at??rows.length-1;
  let wick=rows[e.at][d>0?2:3];
  for(let i=e.from+1;i<e.at;i++)if(d*(rows[i][d>0?2:3]-wick)>0)wick=rows[i][d>0?2:3];
  const note={at:e.at,tag,named:named?.p,wick,active:!next,hits:0,status:!named?'unset':named.p===wick?'same':'different'};
  if(note.status==='different')for(let i=e.at+1;i<=end;i++){
   const [,o,,,c]=rows[i];
   if(o===c||Math.max(d*(o-named.p),d*(c-named.p))<=0)continue;
   if(++note.hits>=3&&d*(c-named.p)>0){
    if(next?.type!=='BOS'||i<end){note.question=i;byBar.set(i,note)}
    break;
   }
  }
  if(next?.type==='BOS'&&(!named||note.status==='different'&&note.question!=null))byBar.set(end,note);
  if(note.question!=null){
   // A break of the named level invalidates certainty for the wick-only continuation.
   for(let j=k+1;j<state.events.length;j++){
    const later=state.events[j];
    if(later.type==='start')break;
    byBar.set(later.at,note);
    if(later.type==='BOS')break;
   }
  }
  if(named)roles.set(named,note.question!=null?'Пробой по метке · требуется проверка':!next?'Обратная точка'+(note.status==='different'?' · спорная опора':''):
    next.type==='CONF'?'Снята новым CONF':note.status==='same'?'Отработана обратным BOS':'Снята после BOS по тени · проверить');
  notes.push(note);
 }
 for(const e of state.events)if(e.type==='CONF'&&byBar.has(e.at)){
  for(const m of state.marks)if(m.confirm===e.at||m.i===e.extreme&&m.tag===(e.d>0?'HH':'LL'))
    roles.set(m,'Только по расчёту от тени · CONF требует проверки');
 }
 return {notes,byBar,roles,active:notes.at(-1)?.active?notes.at(-1):null};
}
if(typeof module!=='undefined')module.exports=reviewReverse;
