'use strict';
// Public, read-only endpoints. Keep the observed timestamp per source. No orders.
const FlowFeed=(()=>{
  const M=60000,host='https://fapi.binance.com',spot='https://api.binance.com';
  let pause=0;
  const tapeRequests=[];
  function assert(x,msg='Неверный ответ'){if(!x)throw Error(msg)}
  async function snapshot(coin,T,reference,signal){
    assert(Workspace.validSymbol(coin)&&Number.isSafeInteger(T)&&T%300000===0&&T>0);
    const sym=encodeURIComponent(coin),clock=window.planContext();
    assert(Date.now()>=pause,'Пауза после ограничения запросов');
    const now=await clock.clock(signal),t0=performance.now();
    assert(T+SETTLE_MS<=now,'Свечи ещё уточняются');
    const received=()=>now+Math.ceil(performance.now()-t0);
    const out={version:1,coin,T,requested:now,arrived:{},errors:{}};
    async function get(url,empty=false){
      if(pause>Date.now())throw Error('Пауза API');
      const r=await fetch(url,{cache:'no-store',credentials:'omit',signal});
      if([418,429].includes(r.status))pause=Date.now()+1000*Math.max(60,Number(r.headers.get('Retry-After'))||60);
      assert(r.ok,'HTTP '+r.status);
      const a=await r.json();assert(Array.isArray(a)&&(empty||a.length),'Нет данных');return a;
    }
    // Split saturated time intervals. At most seven requests per snapshot, no partial totals.
    let pages=0;
    async function segment(lo,hi){
      while(tapeRequests.length&&Date.now()-tapeRequests[0]>=60000)tapeRequests.shift();
      assert(++pages<=7&&tapeRequests.length<12,'Лимит запросов ленты');
      tapeRequests.push(Date.now());
      const a=await get(host+'/fapi/v1/aggTrades?symbol='+sym+'&startTime='+lo+'&endTime='+(hi-1)+'&limit=1000',true);
      assert(a.every(r=>Number.isSafeInteger(r.T)&&r.T>=lo&&r.T<hi),'Ответ за пределами интервала');
      if(a.length<1000)return a;
      assert(hi-lo>1,'Слишком много сделок за миллисекунду');
      const mid=Math.floor((lo+hi)/2);
      const left=await segment(lo,mid);
      return left.concat(await segment(mid,hi));
    }
    const jobs={
      cvd:()=>get(host+'/fapi/v1/klines?symbol='+sym+'&interval=1m&startTime='+(T-15*M)+'&endTime='+(T-1)+'&limit=15'),
      tape:()=>segment(T-M,T),
      spot:()=>get(spot+'/api/v3/klines?symbol='+sym+'&interval=5m&startTime='+(T-5*M)+'&endTime='+(T-1)+'&limit=1'),
      oi:()=>get(host+'/futures/data/openInterestHist?symbol='+sym+'&period=5m&startTime='+(T-20*M)+'&endTime='+(T-5*M)+'&limit=5')
    };
    const raw={};
    await Promise.all(Flow.keys.map(async k=>{
      try{raw[k]=await jobs[k]()}catch(e){out.errors[k]=signal.aborted?'Таймаут':e.message}
      out.arrived[k]=received();
    }));
    function calc(k,fn){
      out[k]=null;
      if(!raw[k])return;
      try{const a=fn();assert(Flow.ratio(a,k)!==null);out[k]=a}
      catch(e){out.errors[k]=e.message}
    }
    calc('cvd',()=>{
      const v=Flow.cvd(raw.cvd,T);
      if(reference){
        const b=raw.cvd.at(-1);
        assert(reference[0]===T-M&&[1,2,3,4,7].every((j,i)=>+b[j]===reference[i+1]),'Свеча изменилась');
      }
      return v;
    });
    calc('spot',()=>{
      const a=raw.spot,b=a[0];assert(a.length===1&&b[0]===T-5*M&&b[6]===T-1);
      return Flow.delta(b[7],b[10]);
    });
    calc('oi',()=>Flow.oi(raw.oi,T,coin));
    calc('tape',()=>{
      assert(out.cvd,'Нет сверки с M1');
      const a=raw.tape;
      out.tapeRequests=pages;
      const v=Flow.tape(a,T);
      const ids=new Set();let q=0,b=0,prev=null;
      for(const r of a){
        assert(Number.isSafeInteger(r.T)&&r.T>=T-M&&r.T<T&&Number.isSafeInteger(r.a)&&typeof r.m==='boolean');
        if(ids.has(r.a))continue;
        assert(prev===null||r.a===prev+1,'Разрыв ленты');
        const val=+r.p*+r.q;assert(Number.isFinite(val)&&val>0);
        q+=val;if(!r.m)b+=val;
        ids.add(r.a);prev=r.a;
      }
      const last=raw.cvd.at(-1),same=(x,y)=>Math.abs(x-y)<=.01+.00001*Math.abs(y);
      assert(same(q,+last[7])&&same(b,+last[10]),'Расхождение с M1');
      out.arrived.tape=Math.max(out.arrived.tape,out.arrived.cvd);
      return v;
    });
    return out;
  }
  return {snapshot};
})();
