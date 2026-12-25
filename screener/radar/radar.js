'use strict';
const Radar=(()=>{
  const MIN=60000, N=95, sum=a=>a.reduce((x,y)=>x+y,0);
  function median(a) {
    const s=a.slice().sort((x,y)=>x-y);
    return (s[s.length/2]+s[s.length/2-1])/2;
  }
  function series(k,T){
    if(T%MIN || !Array.isArray(k) || k.length!==N) return null;
    const c=[],v=[],r=[];
    for(const [i,b] of k.entries()){
      const t=T-(N-i)*MIN;
      if(!Array.isArray(b)||b[0]!==t||b[6]!==t+MIN-1||
        !(+b[4]>0)||!Number.isFinite(+b[4])||!/^\d+(\.\d+)?$/.test(b[7])||!Number.isFinite(+b[7]))return null;
      if(i) r.push(b[4]/c.at(-1)-1);
      c.push(+b[4]);v.push(+b[7]);
    }
    return {c,v,r,T};
  }
  function corr(a,b) {
    const n=a.length, x=sum(a)/n,y=sum(b)/n;
    let xx=0,yy=0,xy=0;
    for(let i=0;i<n;i++){
      const u=a[i]-x,v=b[i]-y;
      xx+=u*u; yy+=v*v; xy+=u*v;
    }
    return xx<1e-18||yy<1e-18?null:Math.min(1,Math.max(-1,xy/Math.sqrt(xx*yy)));
  }
  function signal(v,n,p) {
    const base=median(v.slice(n-61,n-1)), q=v[n-1], q5=sum(v.slice(n-5,n));
    const blocks=Array.from({length:12},(_,i)=>sum(v.slice(n-65+5*i,n-60+5*i)));
    const base5=median(blocks), r1=base>0?q/base:null, r5=base5>0?q5/base5:null;
    const wake=q>=p.q && r1!==null && r1>=p.m;
    const sustained=base>0 && v.slice(n-3,n).filter(x=>x>=base*1.5).length>=2;
    const active=sustained && q5>=p.q5 && r5!==null && r5>=p.m5;
    return {q,q5,r1,r5,phase:active?'active':wake?'wake':'rest'};
  }
  // SCR-009. Price movement from completed M1 closes, never the size of one wick.
  function movement(a){
    if(!a||a.c.length!==N||a.v.length!==N||
       !a.c.every(x=>Number.isFinite(x)&&x>0)||!a.v.every(x=>Number.isFinite(x)&&x>=0))return null;
    const span=x=>100*(Math.max(...x)/Math.min(...x)-1);
    const c=a.c.slice(-16), hourBand=span(a.c.slice(-61)), band=span(c), recent=span(c.slice(-6));
    const steps=c.slice(1).map((x,i)=>100*(x/c[i]-1));
    const drift=100*(c.at(-1)/c[0]-1), size=steps.map(Math.abs), path=sum(size);
    const busy=size.filter(x=>x>=.05).length, q15=sum(a.v.slice(-15));
    const persistent=steps.slice(-5).filter(x=>Math.abs(x)>=.05).length>=2;
    const old=q15<300000?'low_cash':busy<5||!persistent?'isolated':
       recent<.25?'cooled':band<.8?'quiet':'';
    // Secondary lane for new activity. Volume alone cannot admit a candidate.
    const burst=recent>=.8&&sum(a.v.slice(-5))>=200000&&
      sum(a.v.slice(-5))>=2*sum(a.v.slice(-65,-5))/12;
    const reason=old||(hourBand<1.5&&!burst?'short_history':'');
    const trend=drift/Math.max(band,1e-9);
    const regime=trend>=.6?'up':trend<=-.6?'down':'swing';
    const score=Math.min(band,4)+Math.min(recent,2)+Math.min(path-Math.max(...size),3)*.5;
    return {hourBand,band,recent,drift,busy,q15,regime,score,reason,burst,moving:!reason};
  }
  function analyze(a,b,p){
    if(!a||!b||a.T!==b.T)return null;
    const s=signal(a.v,N,p);
    const live=s.phase!=='rest', possible=!live&&s.q>=15000&&s.q>a.v[N-2]&&s.r1>=1.5;
    let ready=s.r1!==null&&s.r5!==null, prev=null, ago=null;
    for(let i=1;i<=((live||possible)?30:5);i++){
      const z=signal(a.v,N-i,p);
      if(i===1)prev=z;
      if(z.r1===null||z.r5===null)ready=false;
      if(ago===null&&z.phase!=='rest')ago=i;
    }
    if(!live&&ago!==null&&ago<=5)s.phase='fade';
    s.ago=ago;
    s.wave=live?(!ready?'unknown':ago===null?'first':ago<=5?'ongoing':'repeat'):
      (possible&&ready&&ago===null&&prev.r1>=1.5?'build':'');
    const hour=corr(a.r.slice(-60),b.r.slice(-60)), fast=corr(a.r.slice(-15),b.r.slice(-15));
    const lag=corr(a.r.slice(-60),b.r.slice(-61,-1));
    const quiet=Math.max(...b.r.slice(-60).map(Math.abs))<0.0005;
    const thin=a.r.slice(-15).filter(x=>x!==0).length<8;
    const weak=!quiet&&!thin&&hour!==null&&fast!==null&&lag!==null&&
      Math.abs(hour)<p.h && Math.abs(fast)<p.f && Math.abs(lag)<0.45;
    const delta=(a.c.at(-1)/a.c.at(-6)-1)*100;
    return {...s,close:a.c.at(-1),hour,fast,lag,weak,thin,quiet,delta,history:a.v.slice(-20)};
  }
  function quote(b,now){
    if(!b||!(+b.bidPrice>0&&+b.askPrice>=+b.bidPrice)||!Number.isFinite(+b.askPrice)||
       !Number.isFinite(b.time)||b.time>now+1000||now-b.time>5000)return null;
    return 200*(b.askPrice-b.bidPrice)/(+b.askPrice + +b.bidPrice);
  }
  function coins(info){
    return [...new Set(info.symbols.filter(x=>x.status==='TRADING' && x.contractType==='PERPETUAL' &&
      x.quoteAsset==='USDT'&& x.underlyingType==='COIN' && x.symbol!=='BTCUSDT' &&
      /^[\p{L}0-9_]+USDT$/u.test(x.symbol)).map(x=>x.symbol))];
  }
  function impulse(start,end,price){
    if(![start,end].every(x=>Number.isFinite(x)&&x>0)||start===end)return null;
    return {mid:start+(end-start)/2,depth:Number.isFinite(price)?100*(end-price)/(end-start):null};
  }
  return {MIN,N,movement,series,analyze,quote,coins,corr,signal,impulse};
})();

// PAPER-01. Reference returns only. Separate immutable rule and journal from SCR-008.
const Paper=(()=>{
 const M=60000,fee=.0005,friction=.0002;
 const valid=s=>typeof s==='string'&&/^[\p{L}0-9_]+USDT$/u.test(s)&&s!=='BTCUSDT';
 const fresh=()=>({v:1,last:0,log:[]});
 const open=x=>x&&(x.status==='planned'||x.status==='entered');
 function plan({T,now,res,books},historical=false){
  const pool=[];
  for(const [symbol,a] of res){
   if(!valid(symbol)||a?.T!==T)continue;
   const f=Radar.movement(a);
   if(!f?.moving||!['up','down'].includes(f.regime))continue;
   const spread=historical?null:Radar.quote(books.get(symbol),now);
   if(!historical&&(spread===null||spread>.05))continue;
   pool.push({symbol,spread,side:f.regime==='up'?1:-1,score:f.score,band:f.band,drift:f.drift,q15:f.q15});
  }
  pool.sort((a,b)=>b.score-a.score||(a.symbol<b.symbol?-1:a.symbol>b.symbol?1:0));
  const base={T,now,historical,checked:res.length,eligible:pool.length};
  if(!pool.length)return {...base,status:'skip'};
  return {...base,...pool[0],entryAt:T+2*M,exitAt:T+5*M,status:'planned'};
 }
 function settle(x,{T,res}){
   if(T<x.entryAt)return x;
   const a=res.find(([s])=>s===x.symbol)?.[1];
   const close=t=>a?.T===T&&a.c.length===95?a.c[94-(T-t)/M]:null;
   const good=p=>Number.isFinite(p)&&p>0;
   const entry=x.entry??close(x.entryAt);
   if(!good(entry))return T>=x.entryAt+95*M?{...x,status:'gap'}:x;
   if(T<x.exitAt)return {...x,entry,status:'entered'};
   const exit=close(x.exitAt);
   if(!good(exit))return {...x,entry,status:T>=x.exitAt+95*M?'gap':'entered'};
   const ratio=exit/entry, gross=100*x.side*(ratio-1);
   const fees=100*fee*(1+ratio), slip=100*friction*(1+ratio);
   return {...x,entry,exit,gross,fees,slip,net:gross-fees-slip,status:'closed'};
 }
 function step(state,snap,historical=false){
   const {T,now}=snap;
   if(!Number.isSafeInteger(T)||T%M||T<=state.last||!Number.isFinite(now)||now<T)return state;
   const log=state.log.slice();
   if(open(log.at(-1)))log[log.length-1]=settle(log.at(-1),snap);
   if(!open(log.at(-1))){
     if(now>=T+M)log.push({T,now,status:'stale'});
     else log.push(plan(snap,historical));
   }
   return {v:1,last:T,log};
 }
 return {step,fresh,open,valid};
})();
