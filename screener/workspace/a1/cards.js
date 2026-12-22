'use strict';
// Archive is read-only. Practice is a separate event log; no executions or exchange calls.
const Cards=(()=>{
  const format='hq.practice.v1';
  const decisions=['wait','skip','cancel'];
  function check(ok,msg='Некорректный файл практики'){if(!ok)throw Error(msg)}
  function exact(obj,keys){
    check(obj&&typeof obj==='object'&&!Array.isArray(obj)&&
      Object.keys(obj).sort().join('|')===keys.split(' ').sort().join('|'));
  }
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const key=({caseId,stageIndex,asOf,rules})=>[caseId,stageIndex,asOf,rules].join('/');
  function link({caseId,stageIndex,asOf,rules}){return {caseId,rules,stageIndex,asOf}}
  async function digest(context){
    check(globalThis.crypto?.subtle,'Для проверки файла откройте HTML в современном браузере.');
    const bytes=new TextEncoder().encode(JSON.stringify(context,null,2));
    return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
  }
  async function archive(context,signal){
    check(context.mode==='archive'&&context.schema==='hq.context.v1');
    return {schema:'hq.card.v1',mode:'archive',symbol:context.symbol,side:context.side>0?'long':'short',
      link:link(context),contextSha256:await digest(context),signal,plan:null,events:[],
      missing:{plan:'Архив без решения пользователя',receivedAt:'Нет времени получения'}};
  }
  function positive(v){
    return typeof v==='string'&&/^(?:0|[1-9]\d{0,11})(?:\.\d{1,12})?$/.test(v)&&+v>0;
  }
  function note(v){return typeof v==='string'&&v.length<=500&&v.trim().length>0}
  function validatePlan(p,side){
    exact(p,'entry stop target target2 share risk reason invalidation minutes');
    check([p.entry,p.stop,p.target,p.risk].every(positive),'Цена и риск должны быть положительными числами.');
    const dir=side==='long'?1:-1;
    check((p.entry-p.stop)*dir>0&&(p.target-p.entry)*dir>0,'Проверьте расположение стопа и цели относительно входа.');
    check(Number.isInteger(p.share)&&p.share>=1&&p.share<=100,'Доля первой цели — от 1 до 100%.');
    check(p.share===100?p.target2===null:positive(p.target2)&&(p.target2-p.target)*dir>0,'Для частичного выхода нужна более дальняя вторая цель. Для 100% оставьте её пустой.');
    check(Number.isSafeInteger(p.minutes)&&p.minutes>0,'Укажите срок в целых минутах.');
    check(note(p.reason)&&note(p.invalidation),'Укажите основание и условие отмены (до 500 символов).');
  }
  function replay(row){
    exact(row,'mode outcomeVisible context card events');
    check(row.mode==='practice'&&row.outcomeVisible===true);
    const {card,events}=row;
    check(card.mode==='archive'&&card.events.length===0&&card.plan===null&&same(card.link,link(row.context)));
    check(Array.isArray(events)&&events.length<=500);
    let state='none',plan=null,at=0,lockedAt=null;
    for(let i=0;i<events.length;i++){
      const e=events[i];
      exact(e,'seq at by type data');
      check(e.seq===i+1&&Number.isSafeInteger(e.at)&&e.at>=at&&e.at>0&&e.at<=8640000000000000&&e.by==='user','Нарушен порядок записей.');
      at=e.at;
      const closed=state==='skip'||state==='cancel';
      if(e.type==='decision'){
        exact(e.data,'choice reason');
        check(!closed&&decisions.includes(e.data.choice)&&note(e.data.reason),'Для решения нужна причина. Завершённый разбор нельзя открыть заново.');
        check(e.data.choice!=='wait'||card.signal.kind!=='cancel','Сценарий уже отменён.');
        check(e.data.choice!=='cancel'||!!plan,'Отмена доступна после фиксации плана.');
        check(e.data.choice!=='skip'||!plan,'Для плана используйте отмену.');
        state=e.data.choice;
      }else if(e.type==='plan'){
        check(!closed&&!plan&&card.signal.kind!=='cancel','Нельзя перезаписать план или открыть отменённый сценарий.');
        validatePlan(e.data,card.side);plan=e.data;lockedAt=at;state='planned';
      }else{
        check(e.type==='note'||e.type==='correction');
        exact(e.data,e.type==='note'?'text':'text ref');
        check(note(e.data.text),'Добавьте текст до 500 символов.');
        if(e.type==='correction')check(Number.isInteger(e.data.ref)&&e.data.ref>0&&e.data.ref<e.seq,'Укажите номер предыдущей записи.');
      }
    }
    return {state,plan,lockedAt};
  }
  function append(row,type,data,at=Date.now()){
    const result={...row,events:[...row.events,{seq:row.events.length+1,at,by:'user',type,data}]};
    replay(result);return result;
  }
  async function validate(book,resolve){
    exact(book,'format rows');
    check(book.format===format&&Array.isArray(book.rows)&&book.rows.length<=1500);
    const keys=new Set();
    for(const row of book.rows){
      replay(row);
      const id=key(row.context);
      check(!keys.has(id)&&row.events.length>0,'Пустая или повторная запись.');
      keys.add(id);
      const expected=resolve(row.context);
      check(expected&&same(expected.context,row.context),'Снимок не совпадает с архивом этой версии.');
      check(same(await archive(expected.context,expected.signal),row.card),'Карточка или контрольная сумма не совпадает.');
    }
    return book;
  }
  function merge(book,other){
    const rows=new Map(book.rows.map(r=>[key(r.context),r]));
    for(const r of other.rows){
      const k=key(r.context),old=rows.get(k);
      check(!old||same(old,r),'В журнале уже есть другая версия этой записи. Импорт остановлен.');
      rows.set(k,r);
    }
    return {format,rows:[...rows.values()]};
  }
  function save(storage,id,previous,book){
    const value=JSON.stringify(book);
    check(value.length<=2000000&&book.rows.length<=1500,'Журнал заполнен. Выгрузите копию.');
    check(storage.getItem(id)===previous,'Журнал изменился в другом окне. Откройте карточку заново.');
    storage.setItem(id,value);
    check(storage.getItem(id)===value,'Не удалось подтвердить запись.');
    return value;
  }
  return {key,format,digest,archive,replay,append,validate,merge,save};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=Cards;
