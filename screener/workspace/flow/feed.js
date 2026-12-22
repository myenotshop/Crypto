'use strict';
// Foreground-only, public data. No credentials, order APIs, or background service.
function startFlow(symbol,io,model=Tape){
  const state=model.session(symbol);
  let alive=true,socket,timer,pending,timeout,tapeError='',oiError='';
  let polling=false,restTimer,restAbort,restTimeout,watch,lastID=-1;
  async function batch(){
    if(!alive||restAbort)return;
    restAbort=new AbortController();
    restTimeout=setTimeout(()=>restAbort?.abort(),9000);
    try{
      const res=await io.fetch('https://fapi.binance.com/fapi/v1/aggTrades?symbol='+symbol+'&limit=1000',
        {cache:'no-store',credentials:'omit',signal:restAbort.signal});
      if(!res.ok){if([403,418,429,451].includes(res.status))clearInterval(restTimer);throw Error('HTTP '+res.status)}
      const data=await res.json();if(!alive)return;
      if(!Array.isArray(data)||!data.length)throw Error('Нет данных');
      const now=Date.now();
      for(const row of data){
        if(row.a<=lastID)continue;
        if(state.trade({...row,e:'aggTrade',s:symbol,rest:true},now))lastID=row.a;
      }
      tapeError='';
    }catch(e){if(alive)tapeError='Нет снимка ленты'+(e.message.startsWith('HTTP')?' · '+e.message:'')}
    finally{clearTimeout(restTimeout);restAbort=null}
  }
  function fallback(){
    if(!alive||polling)return;
    polling=true;clearTimeout(watch);
    if(socket)socket.close();
    restTimer=setInterval(batch,10000);batch();
  }
  function close(){
    alive=false;
    clearInterval(restTimer);clearTimeout(restTimeout);clearTimeout(watch);restAbort?.abort();
    clearInterval(timer);clearTimeout(timeout);
    if(pending)pending.abort();
    if(socket)socket.close();
  }
  async function sample(){
    if(!alive||pending)return;
    pending=new AbortController();
    timeout=setTimeout(()=>pending?.abort(),9000);
    try{
      const res=await io.fetch('https://fapi.binance.com/fapi/v1/openInterest?symbol='+symbol,{cache:'no-store',credentials:'omit',signal:pending.signal});
      if(!res.ok){if([403,418,429,451].includes(res.status))clearInterval(timer);throw Error('HTTP '+res.status)};
      const value=await res.json();
      if(!alive)return;
      state.interest(value,Date.now());oiError='';
    }catch(e){if(alive)oiError='OI недоступен'+(e.message.startsWith('HTTP')?' · '+e.message:'')}
    finally{clearTimeout(timeout);pending=null}
  }
  try{
    socket=new io.WebSocket('wss://fstream.binance.com/market/ws/'+symbol.toLowerCase()+'@aggTrade');
    watch=setTimeout(fallback,12000);
    socket.onmessage=e=>{
      if(!alive||polling)return;
      const now=Date.now();
      try{
        const message=JSON.parse(e.data);
        if(state.trade(message,now))lastID=message.a;
        clearTimeout(watch);watch=setTimeout(fallback,25000);
      }catch(_){tapeError='Пропуск данных в ленте'}
    };
    socket.onerror=fallback;
    socket.onclose=fallback;
  }catch(_){fallback()}
  sample();timer=setInterval(sample,15000);
  return {close,frame(now=Date.now()){
    const view=state.frame(now);
    return {...view,tapeError,oiError,polling,complete:view.complete&&!tapeError&&!polling,stale:view.stale||!!tapeError,staleOI:view.staleOI||!!oiError};
  }};
}
if(typeof module!=='undefined'&&module.exports)module.exports=startFlow;
