'use strict';
// Research template only. Work in integer ticks. No close after T is an input.
const Scenario=(()=>{
  const M=60000,version='range-demo-1',venue='Binance USD-M';
  function assert(ok,msg='Повреждены данные события.'){if(!ok)throw Error(msg)}
  function inspect(src){
    const {T,coin,rows,tick,at,id}=src;
    assert(src.version===version&&src.venue===venue&&typeof id==='string'&&id.length>0&&id.length<200);
    assert(Workspace.validSymbol(coin)&&Number.isSafeInteger(T)&&T>0&&T%300000===0&&
      Number.isSafeInteger(at)&&at>=T&&at<T+5*M);
    assert(Array.isArray(rows)&&rows.length===65,'Нужно 65 закрытых M1.');
    assert(Number.isFinite(tick)&&tick>=1e-12&&tick<1e8,'Шаг цены неизвестен.');
    const units=x=>Math.round(x/tick),px=u=>+(u*tick).toPrecision(14);
    rows.forEach((b,i)=>{
      assert(Array.isArray(b)&&b.length===6&&b.every(Number.isFinite)&&b[0]===T+(i-65)*M);
      const [,o,h,l,c,v]=b;
      assert(l>0&&l<=Math.min(o,c)&&h>=Math.max(o,c)&&v>=0);
      assert([o,h,l,c].every(x=>units(x)>0&&units(x)<1e12&&Math.abs(x/tick-units(x))<0.001),'Цена не соответствует шагу.');
    });
    const bars=[];
    for(let i=0;i<65;i+=5){
      const group=rows.slice(i,i+5);
      bars.push({h:Math.max(...group.map(b=>units(b[2]))),l:Math.min(...group.map(b=>units(b[3]))),v:group.reduce((s,b)=>s+b[5],0)});
    }
    const prior=bars.slice(0,-1),last=bars.at(-1),recent=bars.slice(-3);
    const median=a=>{a.sort((a,b)=>a-b);return (a[5]+a[6])/2};
    const base=median(prior.map(b=>b.v)),m=median(prior.map(b=>b.h-b.l));
    assert(base>0&&m>0&&last.h>last.l,'Недостаточно разброса цен или данных об обороте.');
    const ratio=last.v/base,range=100*px(last.h-last.l)/rows[60][1];
    assert(last.v>=100000-1e-6&&ratio>=2-1e-8&&range>=1-1e-8,'Снимок не проходит пороги M5.');
    function build(side){
      const long=side===1,t=long?last.h:last.l,w=Math.max(1,Math.ceil(m/4));
      const s=long?Math.min(...recent.map(b=>b.l))-1:Math.max(...recent.map(b=>b.h))+1;
      const risk=Math.abs(t-s);
      const p={side,trigger:px(t),low:px(long?t-w:t),high:px(long?t:t+w),stop:px(s),
        t1:px(t+side*2*risk),t2:px(t+side*3*risk),ttl:60,fee:0.1,start:T};
      try{
        PlanEngine.validate(p);
        assert(risk>=m,'До отмены меньше типичного размаха M5.');
        const r=PlanEngine.ratio(p,p.trigger,p.t1);
        assert(r>=1.5,'После расходов первая цель ближе 1,5R.');
        return {side,p,r};
      }catch(e){return {side,reason:e.message}}
    }
    return {ratio,range,m:px(m),choices:[build(1),build(-1)]};
  }
  function make(x,market){
    const coin=x.symbol,T=market?x.T:x.detectedAt;
    const rows=market?x.frame.asset.map((b,i)=>[T+(i-65)*M,...b]):
      historyData[coin]['1m'].filter(b=>b[0]>=T-65*M&&b[0]<T).map(b=>b.slice());
    // Offline precision is a numerical grid only, not historical contract metadata.
    const tick=market?x.priceTick:10**(-Math.max(...rows.flatMap(b=>b.slice(1,5).map(x=>
      Number(x).toFixed(10).replace(/0+$/,'').split('.')[1]?.length||0))));
    const src={coin,T,rows,tick,version,venue,at:x.detectedAt,id:x.id,market,rules:market?x.rulesVersion:'archive-5m'};
    inspect(src);return src;
  }
  function choose(src,side,start){
    const c=inspect(src).choices.find(a=>a.side===side);
    assert(c?.p,c?.reason||'Выбери направление.');
    return {...c.p,start};
  }
  function gate(src,now){
    assert(src.market===true&&src.id.startsWith(src.coin+'-'+src.at+'-')&&src.rules===SCR.DEFAULT_CFG.version,'Нужен текущий рыночный отбор.');
    assert(Number.isSafeInteger(now)&&now>=src.at&&now<src.T+5*M,'Событие устарело. Доступен только разбор.');
  }
  function guard(p,rows){
    return rows.some(([,o,h,l])=>p.side===1?l<=p.stop||h>=p.t1:h>=p.stop||l<=p.t1);
  }
  function validate(src,p,coin){
    assert(src.coin===coin);
    gate(src,src.fixed);
    assert(src.compiled>=src.at&&src.compiled<=src.fixed&&Number.isSafeInteger(src.compiled));
    assert(p.start===(Math.floor(src.fixed/M)+1)*M);
    const expected=choose(src,p.side,p.start);
    assert(Object.keys(expected).every(k=>expected[k]===p[k]),'Условия отличаются от версии события.');
  }
  return {inspect,choose,make,guard,gate,validate};
})();
