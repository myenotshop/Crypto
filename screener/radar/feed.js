'use strict';
// Only final USD-M candles. No private channels. Missing or disputed closes go to REST.
const MinuteFeed=(()=>{
 const {N,MIN}=Radar;
 function append(prev,k,T){
   if(prev?.T!==T-MIN||prev.c.length!==N||prev.v.length!==N||!k||k.t!==T-MIN||
      k.T!==T-1||k.x!==true||k.i!=='1m')return null;
   const price=Radar.candleNumber(k.c),volume=Radar.candleNumber(k.q);
   if(!price||volume===null)return null;
   return {T,c:Radar.appendValue(prev.c,price,k.c),v:Radar.appendValue(prev.v,volume,k.q),
     r:prev.r.slice(1).concat(price/prev.c.at(-1)-1)};
 }
 function make(){
   let socket=null,signature='',symbols=new Set(),buckets=new Map(),next=0;
   function close(){
     const old=socket;socket=null;signature='';buckets.clear();symbols.clear();
     if(old){old.onopen=old.onclose=old.onerror=old.onmessage=null;try{old.close()}catch{}}
   }
   function start(list){
     if(typeof WebSocket==='undefined')return;
     const wanted=list.slice(0,900),key=wanted.join('|');
     if(socket&&signature===key&&socket.readyState<2||Date.now()<next)return;
     close();signature=key;symbols=new Set(wanted);
     try{
       const s=socket=new WebSocket('wss://fstream.binance.com/market/ws');
       const fail=()=>{if(socket===s){close();next=Date.now()+15000}};
       s.onerror=s.onclose=fail;
       s.onopen=()=>{
         if(socket!==s)return;
         try{
           for(let i=0;i<wanted.length;i+=180){
             s.send(JSON.stringify({method:'SUBSCRIBE',params:wanted.slice(i,i+180).map(x=>x.toLowerCase()+'@kline_1m'),id:i+1}));
           }
         }catch{fail()}
       };
       s.onmessage=e=>{
         if(socket!==s)return;
         let d;try{d=JSON.parse(e.data)}catch{return}
         if(d?.code!==undefined){fail();return}
         const k=d?.k;
         if(d?.e!=='kline'||!k||k.s!==d.s||!symbols.has(k.s)||k.x!==true||k.i!=='1m'||
           !Number.isSafeInteger(k.t)||k.t%MIN||k.T!==k.t+MIN-1||Math.abs(Date.now()-k.T)>3*MIN)return;
         const T=k.T+1;
         if(!buckets.has(T))buckets.set(T,new Map());
         while(buckets.size>3)buckets.delete(Math.min(...buckets.keys()));
         const bin=buckets.get(T);if(!bin)return;
         const first=bin.get(k.s);
         if(!bin.has(k.s))bin.set(k.s,k);
         else if(first&&(first.q!==k.q||first.c!==k.c))bin.set(k.s,null);
       };
     }catch{close();next=Date.now()+15000}
   }
   return {start,close,get connected(){return socket?.readyState===1},
     count:T=>buckets.get(T)?.size||0,
     read:(s,T,prev)=>append(prev,buckets.get(T)?.get(s),T)};
 }
 return {make,append};
})();
