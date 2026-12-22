'use strict';
// Shared chronological clock. No future label, timestamp or price leaves frame().
const Blind=(()=>{
  const M=900000,H=4*M,origin=Date.UTC(2000,0,3,12);
  const start=Date.UTC(2025,2,1),limit=Date.UTC(2025,5,1)-16*H;
  const fmt='hq.blind.3',round=n=>+n.toFixed(6);
  const assert=(v,msg='Не удалось проверить журнал')=>{if(!v)throw Error(msg)};
  const exact=(o,fields)=>assert(o&&typeof o==='object'&&!Array.isArray(o)&&JSON.stringify(Object.keys(o).sort())===JSON.stringify(fields.split(' ').sort()));
  const endLabels={reaction:'Ретест подтвердился',weak:'Закрытие не подтвердило реакцию',jump15:'Цена перескочила зону M15',broken1:'Час закрылся за экстремумом свипа',broken4:'Цена пробила зону H4',timeout1:'За 12 часов слома не было',timeout15:'За 4 часа ретеста не было',used:'Зону уже прошли до подтверждения',nozone:'Новая зона M15 не возникла'};
  function make(raw,detector=A1,flow=Flow,minutes={},sim=typeof MinutePlan==='undefined'?require('./execution'):MinutePlan){
    const data={},maps={},deck=[];
    for(const coin of ['BTC','ETH','SOL','XRP','DOGE','LINK']){
      if(!raw[coin])continue;
      const rows=raw[coin].map(r=>r.slice(0,6));
      maps[coin]=flow.index(raw[coin]);data[coin]=detector.series(rows);
      for(const e of detector.detect(rows)){
        if(!(e.sweep>=start&&e.sweep<=limit))continue;
        deck.push({...e,coin});
      }
    }
    deck.sort((a,b)=>a.sweep-b.sweep||a.coin.localeCompare(b.coin)||b.side-a.side);
    assert(deck.length>0);
    const events=[];
    deck.forEach((e,i)=>{
      const push=(t,stage,order)=>events.push({t,stage,order,id:i+1});
      push(e.sweep,'sweep',0);
      if(e.confirm&&(e.confirm<e.at||e.code==='pending'))push(e.confirm,'confirm',1);
      if(e.confirm&&(e.confirm<e.at||e.code==='pending')){
        for(let n=1;n<16;n++)push(e.confirm+n*M,'manage',2);
        push(e.confirm+16*M,'review',4);
      }
      if(e.code!=='pending')push(e.at,'end',3);
    });
    events.sort((a,b)=>a.t-b.t||a.order-b.order||a.id-b.id);
    const fresh=()=>({i:0,t:events[0].t,answers:[],closed:[],exposed:false});
    const terminal=e=>e.stage==='end'||e.stage==='review';
    const minute=ev=>(ev.t-deck[ev.id-1].confirm)/60000;
    const actionsOf=ans=>ans.filter(a=>a.stage==='manage');
    function replay(id,plan,t,actions=[]){
      const e=deck[id-1],base=maps[e.coin].get(e.sweep-M)[4];
      const elapsed=Math.min(240,(t-e.confirm)/60000);
      // Expiry cannot affect entry until A1 has ended.
      const expiry=e.code==='pending'||e.at>t?240:(e.at-e.confirm)/60000;
      return sim.run(plan,e.side,base,minutes[e.coin+':'+e.confirm],expiry,elapsed,actions);
    }
    function nextIndex(s){
      for(let i=s.i+1;i<events.length;i++){
        const ev=events[i];
        if(ev.stage!=='manage'&&ev.stage!=='review')return i;
        const ans=s.answers.filter(a=>a.id===ev.id);
        const p=ans.find(a=>a.choice==='plan')?.plan;
        if(!p?.policy)continue;
        const acts=actionsOf(ans);
        if(ev.stage==='review'){
          const x=deck[ev.id-1];
          if(x.at<ev.t&&(acts.length||replay(ev.id,p,x.at).state==='open'))return i;
        }else if(!acts.some(a=>a.choice==='auto'||a.choice==='exit')&&replay(ev.id,p,ev.t,acts).state==='open')return i;
      }
      return -1;
    }
    function status(s){
      const ev=events[s.i];
      const ans=s.answers.filter(a=>a.id===ev.id);
      const latest=ans[ans.length-1];
      const other=s.t>ev.t;
      const answered=latest?.stage===ev.stage&&(ev.stage!=='manage'||latest.minute===minute(ev));
      const needs=!other&&!terminal(ev)&&!answered&&latest?.choice!=='skip';
      return {ev,ans,needs,other};
    }
    function advance(s,op){
      const {ev,ans,needs}=status(s);
      if(op.type==='exposed'){
        exact(op,'type');assert(!s.exposed);return {...s,exposed:true};
      }
      if(op.type==='manage'){
        exact(op,'type stage id minute tf choice why known at');
        assert(ev.stage==='manage'&&needs&&op.id===ev.id&&op.stage===ev.stage&&op.minute===minute(ev),'Это решение уже закрыто');
        assert(['keep','exit','reduce','auto'].includes(op.choice)&&[15,60,240].includes(op.tf));
        assert(typeof op.why==='string'&&op.why.length<=400,'Сократи причину до 400 символов');
        if(op.choice==='exit'||op.choice==='reduce')assert(op.why.trim(),'Запиши причину выхода');
        assert(typeof op.known==='boolean'&&Number.isSafeInteger(op.at)&&op.at>0&&op.at<8640000000000000);
        const p=ans.find(a=>a.choice==='plan').plan,r=replay(ev.id,p,ev.t,actionsOf(ans));
        assert(r.state==='open'&&(op.choice!=='reduce'||r.events.length===1),'Закрыть половину второй раз нельзя');
        return {...s,answers:s.answers.concat({...op,known:op.known||s.exposed||ans.some(a=>a.known)})};
      }
      if(op.type==='answer'){
        exact(op,'type choice why known plan at tf id stage');
        assert(ev.stage!=='manage'&&needs&&op.id===ev.id&&op.stage===ev.stage,'Этап уже пройден');
        assert(typeof op.why==='string'&&op.why.trim()&&op.why.length<=400,'Укажите причину решения');
        assert(typeof op.known==='boolean'&&Number.isSafeInteger(op.at)&&op.at>0&&op.at<8640000000000000);
        assert([15,60,240].includes(op.tf)&&['watch','skip','plan'].includes(op.choice));
        if(op.choice==='plan'){
          assert(ev.stage==='confirm'&&op.plan);
          const modern=Object.prototype.hasOwnProperty.call(op.plan,'fee');
          if(Object.prototype.hasOwnProperty.call(op.plan,'policy')){
            exact(op.plan,'entry stop target half fee policy');
            assert(['fixed','partial','free','unset'].includes(op.plan.policy));
          }else exact(op.plan,modern?'entry stop target half fee':'entry stop target');
          if(modern){
            const x=deck[ev.id-1],index=maps[x.coin];
            const close=100*index.get(ev.t-M)[4]/index.get(x.sweep-M)[4];
            sim.validate(op.plan,x.side,+close.toFixed(3));
          }
          const {entry,stop,target}=op.plan,dir=deck[ev.id-1].side;
          assert([entry,stop,target].every(n=>Number.isFinite(n)&&n>0&&n<1e6)&&dir*(entry-stop)>0&&dir*(target-entry)>0,'Проверьте цены входа, стопа и цели с учётом направления');
        }else assert(op.plan===null);
        const known=op.known||s.exposed||ans.some(a=>a.known);
        return {...s,answers:s.answers.concat({...op,known})};
      }
      exact(op,'type');assert(['step','next'].includes(op.type)&&!needs,'Сначала запишите решение');
      const i=nextIndex(s),next=events[i];assert(next,'Серия завершена');
      if(op.type==='step'&&s.t+M<next.t&&!terminal(ev))return {...s,t:s.t+M};
      return {...s,i,t:next.t,closed:ev.stage==='end'?s.closed.concat(ev.id):s.closed};
    }
    function frame(s,tf){
      assert([15,60,240].includes(tf));
      const {ev,ans,needs,other}=status(s),x=deck[ev.id-1],T=s.t;
      const final=terminal(ev),confirmed=x.confirm&&x.confirm<=T;
      const base=maps[x.coin].get(x.sweep-M)[4],price=v=>round(100*Math.abs(v)/base);
      const band=z=>[price(z.near),price(z.far)].sort((a,b)=>a-b);
      const interval=tf*60000,cut=Math.floor(T/interval)*interval;
      const rows=data[x.coin][tf].filter(r=>r[0]+interval<=T).slice(-180);
      const ref=rows.reduce((a,r)=>a+r[5],0)/rows.length||1;
      const bars=rows.map(([t,o,h,l,c,v])=>({t:origin+t-x.sweep,o:price(o),h:price(h),l:price(l),c:price(c),v:round(v/ref)}));
      const stats=flow.snapshot(maps[x.coin],maps.BTC,T);
      const {change,delta,turnover,vwap}=stats.coin;
      const rel=n=>n==null?null:round(n);
      const finished=final&&nextIndex(s)<0;
      // Do not show another plan's new outcomes while choices at T are pending.
      const horizon=finished?Infinity:final?T:T-M;
      function execution(id,answers){
        const plan=answers.find(a=>a.choice==='plan')?.plan;
        if(!plan||plan.fee===undefined)return null;
        const cutoff=id===ev.id&&ev.stage==='manage'?T:horizon;
        const calculate=p=>replay(id,p,cutoff);
        const r=calculate(plan);
        if(plan.half!==null&&r.state==='done'){
          const full=calculate({...plan,half:null});
          if(full.state==='done')r.fullR=full.netR;
        }
        if(plan.policy){
          const acts=actionsOf(answers);
          const changed=acts.filter(a=>a.choice==='reduce'||a.choice==='exit');
          const actual=replay(id,plan,cutoff,acts);
          const conflict=changed.some(a=>plan.policy==='fixed'||(plan.policy==='partial'&&a.choice==='exit'));
          const compliance=!acts.length?'none':!changed.length?'same':plan.policy==='unset'?'unknown':conflict?'outside':'allowed';
          const diff=r.netR!==null&&actual.netR!==null?actual.netR-r.netR:null;
          r.control={actual,compliance,diff,known:answers.some(a=>a.known)};
        }
        return r;
      }
      const history=s.closed.filter(id=>id!==ev.id).map(id=>{
        const answers=s.answers.filter(a=>a.id===id);
        return {id,result:endLabels[deck[id-1].code],answers,execution:execution(id,answers)};
      });
      return {id:ev.id,stage:ev.stage,needs,other,final,finished,exposed:s.exposed,answers:ans,history,
        manageMinute:ev.stage==='manage'?minute(ev):null,execution:final||ev.stage==='manage'?execution(ev.id,ans):null,result:final?endLabels[x.code]:null,side:x.side,elapsed:(T-x.sweep)/60000,lag:(T-cut)/60000,
        zone:band(x.zone),level:price(x.level.hi),extreme:price(x.low),local:confirmed&&x.fvg?band(x.fvg):null,
        bars,close:price(maps[x.coin].get(T-M)[4]),change:rel(change),btc:rel(stats.btc.change),
        delta:turnover&&delta!==null?round(delta/turnover*100):null,vwap:vwap===null?null:price(vwap),
        point:origin,confirmedAt:confirmed?origin+x.confirm-x.sweep:null};
    }
    function restore(book){
      exact(book,'format ops');assert(book.format===fmt&&Array.isArray(book.ops)&&book.ops.length<=10000);
      return book.ops.reduce(advance,fresh());
    }
    function extend(prev,book){
      const s=restore(book);
      assert(prev.ops.length<=book.ops.length&&JSON.stringify(book.ops.slice(0,prev.ops.length))===JSON.stringify(prev.ops),
        'Эта копия откатывает или заменяет решения. Текущий журнал сохранён.');
      return s;
    }
    return {fresh,advance,frame,restore,extend};
  }
  return {make,fmt,origin};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=Blind;
