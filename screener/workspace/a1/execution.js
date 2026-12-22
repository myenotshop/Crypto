'use strict';
// An educational OHLC touch model, never a broker or a feed.
const MinutePlan=(()=>{
  function validate(p,d,close){
    if(![p.entry,p.stop,p.target].every(x=>Number.isFinite(x)&&x>0&&x<1e6&&Number(x.toFixed(6))===x))
      throw Error('В ценах укажи до 6 знаков после запятой.');
    if(d*(p.entry-close)>0)throw Error(d===1?'Вход на откате должен быть не выше текущей цены.':'Вход на откате должен быть не ниже текущей цены.');
    if(p.half!==null&&!(Number.isFinite(p.half)&&Number(p.half.toFixed(6))===p.half&&d*(p.half-p.entry)>0&&d*(p.target-p.half)>0))
      throw Error('Цена выхода половины должна быть между входом и целью.');
    if(!(Number.isFinite(p.fee)&&p.fee>=0&&p.fee<=100))throw Error('Укажи расходы на сторону в процентах. Если не учитываешь, введи 0.');
    if(!(d*(p.entry-p.stop)>0&&d*(p.target-p.entry)>0))throw Error('Проверь направление цен.');
  }
  // start is the first instant after the confirmation bar. Window is [T,T+4h).
  // Row 0 is deliberately unavailable for entry. Index i is the opening minute.
  function run(p,d,base,rows,expiry,elapsed,actions=[]){
    const events=[],risk=Math.abs(p.entry-p.stop);
    const finish=state=>({state,events,netR:state==='done'?(gross-cost)/risk:null});
    let left=0,gross=0,cost=0;
    if(!rows||!(expiry>=1&&expiry<=240&&Number.isInteger(expiry)))return finish('missing');
    function exit(i,kind,price,part){
      events.push({i,kind,price,part});left-=part;
      gross+=part*d*(price-p.entry);cost+=price*part*p.fee/100;
    }
    for(let i=1;i<Math.min(240,Math.floor(elapsed));i++){
      if(!left&&i>=expiry)return finish('miss');
      const r=rows[i];
      if(!r||r.length!==4||!r.every(n=>Number.isFinite(n)&&n>0))return finish('missing');
      const [o,h,l,c]=r.map(n=>+(100*n/base).toFixed(6));
      const adverse=d>0?l:h,fav=d>0?h:l;
      let justTouched=false;
      if(!left){
        if(d*(adverse-p.entry)>0)continue;
        if(d*(o-p.stop)<=0){events.push({i,kind:'gap'});return finish('unclear')}
        left=1;cost=p.entry*p.fee/100;events.push({i,kind:'entry',price:p.entry,part:1});
        justTouched=d*(o-p.entry)>0;
      }
      if(d*(o-p.stop)<=0){exit(i,'stop',o,left);return finish('done')}
      const reached=(v,level)=>d*(v-level)>=0;
      const part=()=>left===1&&p.half!==null;
      // A known opening print precedes the intraminute extremes.
      if(!justTouched){
        if(part()&&reached(o,p.half))exit(i,'half',p.half,0.5);
        if(reached(o,p.target)){exit(i,'target',p.target,left);return finish('done')}
      }
      // Resting orders at the opening print have priority. Never use an
      // extreme or close of this minute to choose the manual execution price.
      const action=actions.find(a=>a.minute===i);
      if(action&&action.choice==='exit'){
        exit(i,'manual',o,left);return finish('done');
      }
      if(action&&action.choice==='reduce'&&left===1)exit(i,'reduce',o,0.5);
      const stop=d*(adverse-p.stop)<=0;
      if(reached(fav,part()?p.half:p.target)&&(justTouched||stop)){
        events.push({i,kind:'order'});return finish('unclear');
      }
      if(stop){exit(i,'stop',p.stop,left);return finish('done')}
      if(part()&&reached(fav,p.half))exit(i,'half',p.half,0.5);
      if(reached(fav,p.target)){exit(i,'target',p.target,left);return finish('done')}
      if(i===239){exit(i,'time',c,left);return finish('done')}
    }
    return finish(left?'open':elapsed>=expiry?'miss':'waiting');
  }
  return {validate,run};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=MinutePlan;
