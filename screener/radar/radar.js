'use strict';
const Radar=(()=>{
  const MIN=60000, N=95, sum=a=>a.reduce((x,y)=>x+y,0);
  function median(a) {
    const s=a.slice().sort((x,y)=>x-y);
    return (s[s.length/2]+s[s.length/2-1])/2;
  }
  // JSON numbers have no spelling after parsing. Strings must be plain
  // decimals. Never coerce booleans, arrays or other objects into prices.
  function candleNumber(value){
    if(typeof value==='number')return Number.isFinite(value)&&value>=0?value:null;
    if(typeof value!=='string'||!/^\d+(\.\d+)?$/.test(value))return null;
    const n=Number(value);
    if(!Number.isFinite(n)||(n===0&&/[1-9]/.test(value)))return null;
    return n;
  }
  // Preserve the original price and turnover decimals while a live window is in memory.
  // No extra fields in snapshots, paper records or exported JSON.
  const inputDecimals=new WeakMap();
  function appendValue(prev,value,raw){
    const v=prev.slice(1).concat(value);
    inputDecimals.set(v,(inputDecimals.get(prev)||prev).slice(1).concat(raw));
    return v;
  }
  function decimal(x){
    const [mantissa,exp='0']=String(x).split('e');
    const [whole,fraction='']=mantissa.split('.');
    return [BigInt(whole+fraction),Number(exp)-fraction.length];
  }
  // Nonnegative sums of up to 65 inputs. This margin only selects the
  // exact path. It never widens a threshold or admits a value below it.
  function near(x,y){
    return !Number.isFinite(x)||!Number.isFinite(y)||Math.abs(x-y)<=128*Number.EPSILON*Math.max(x,y);
  }
  function exactVolumes(v,count){
    const raw=inputDecimals.get(v);
    let last=0n,prior=0n,power=0;
    for(let i=v.length-count;i<v.length;i++){
      const x=raw?.[i];
      const [units,p]=decimal(x!==undefined&&Number(x)===v[i]?x:v[i]);
      if(!units)continue;
      if(p<power){
        const factor=10n**BigInt(power-p);
        last*=factor;prior*=factor;power=p;
      }
      const scaled=units*10n**BigInt(p-power);
      if(i>=v.length-5)last+=scaled;
      else prior+=scaled;
    }
    return {last,prior,power};
  }
  function turnover15(v){
    const total=sum(v.slice(-15)),floor=300000;
    if(!near(total,floor))return {q15:total,low:total<floor};
    const {last,prior,power}=exactVolumes(v,15),units=last+prior;
    // The numeric summary may round to the floor from either side.
    // Only the comparison in integer units decides admission.
    return {q15:Number(units+'e'+power),low:units<BigInt(floor)*10n**BigInt(-power)};
  }
  function volumeBurst(v){
    const recent=sum(v.slice(-5)),prior=sum(v.slice(-65,-5));
    if(!near(recent,200000)&&!near(6*recent,prior))return recent>=200000&&6*recent>=prior;
    const x=exactVolumes(v,65);
    return x.last>=200000n*10n**BigInt(-x.power)&&6n*x.last>=x.prior;
  }
  function series(k,T){
    if(T%MIN || !Array.isArray(k) || k.length!==N) return null;
    const c=[],v=[],r=[];
    for(const [i,b] of k.entries()){
      const t=T-(N-i)*MIN;
      if(!Array.isArray(b)||b[0]!==t||b[6]!==t+MIN-1)return null;
      const price=candleNumber(b[4]),volume=candleNumber(b[7]);
      if(!price||volume===null)return null;
      if(i)r.push(price/c.at(-1)-1);
      c.push(price);v.push(volume);
    }
    inputDecimals.set(c,k.map(b=>b[4]));
    inputDecimals.set(v,k.map(b=>b[7]));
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
    let busy=0,recentSteps=0;
    const raw=inputDecimals.get(a.c);
    for(let i=N-15;i<N;i++){
      if(quietStep(a.c[i-1],a.c[i],raw?.[i-1],raw?.[i]))continue;
      busy++;
      if(i>=N-5)recentSteps++;
    }
    const {q15,low}=turnover15(a.v);
    if(!Number.isFinite(q15))return null;
    const persistent=recentSteps>=2;
    const old=low?'low_cash':busy<5||!persistent?'isolated':
       belowSpan(a.c,6,recent,25)?'cooled':belowSpan(a.c,16,band,80)?'quiet':'';
    // Secondary lane for new activity. Volume alone cannot admit a candidate.
    const burst=!belowSpan(a.c,6,recent,80)&&volumeBurst(a.v);
    const reason=old||(!burst&&belowSpan(a.c,61,hourBand,150)?'short_history':'');
    const regime=direction(a.c,drift,band);
    const score=Math.min(band,4)+Math.min(recent,2)+Math.min(path-Math.max(...size),3)*.5;
    return {hourBand,band,recent,drift,busy,q15,regime,score,reason,burst,moving:!reason};
  }
  // Only use source decimals if the caller has not changed the numeric input.
  function priceParts(value,raw){
    return decimal(raw!==undefined&&Number(raw)===value?raw:value);
  }
  // Normalize the actual source prices, including extrema indistinguishable
  // as Numbers, only on the exact comparison path.
  function windowUnits(prices,count){
    const raw=inputDecimals.get(prices),parts=[];
    for(let i=prices.length-count;i<prices.length;i++){
      parts.push(priceParts(prices[i],raw?.[i]));
    }
    const power=Math.min(...parts.map(([,p])=>p));
    const values=parts.map(([units,p])=>units*10n**BigInt(p-power));
    let low=values[0],high=low;
    for(const x of values){
      if(x<low)low=x;
      if(x>high)high=x;
    }
    return {low,high,first:values[0],last:values.at(-1)};
  }
  function belowSpan(prices,count,span,bp){
    if(!near(1+span/100,1+bp/10000))return span<bp/100;
    const {low,high}=windowUnits(prices,count);
    return (high-low)*10000n<low*BigInt(bp);
  }
  function direction(prices,drift,band){
    // Compare percentages before division. Include the 100 subtracted
    // from each ratio in the error scale. Keep the existing flat guard.
    if(band>=1e-9&&near(100+Math.abs(drift),100+.6*band)){
      const {low,high,first,last}=windowUnits(prices,16);
      const distance=last>=first?last-first:first-last;
      if(!distance||5n*distance*low<3n*first*(high-low))return 'swing';
      return last>first?'up':'down';
    }
    const trend=drift/Math.max(band,1e-9);
    return trend>=.6?'up':trend<=-.6?'down':'swing';
  }
  // Exactly 0.05% is significant for both the 15-step and 5-step counts.
  function quietStep(prev,next,rawPrev,rawNext){
    const scaled=Math.abs(next-prev)*2000;
    if(Math.abs(scaled-prev)>5000*Number.EPSILON*prev)return scaled<prev;
    const [a,i]=priceParts(prev,rawPrev),[b,j]=priceParts(next,rawNext),base=Math.min(i,j);
    const start=a*10n**BigInt(i-base),end=b*10n**BigInt(j-base);
    return (end>start?end-start:start-end)*2000n<start;
  }
  function relation(a,b,p,cut){
    // Keep each left edge fixed. Lag pairs alt[t] with BTC[t-1].
    const end=N-1-cut, short=a.r.slice(-15,end), long=a.r.slice(-60,end);
    const hour=corr(long,b.r.slice(-60,end)),fast=corr(short,b.r.slice(-15,end));
    const lag=corr(long,b.r.slice(-61,end-1));
    let quiet=true;
    for(let i=N-60;i<=end;i++){
      if(!quietStep(b.c[i-1],b.c[i])){quiet=false;break}
    }
    const thin=short.filter(x=>x!==0).length<8;
    const weak=!quiet&&!thin&&[hour,fast,lag].every(Number.isFinite)&&
      Math.abs(hour)<p.h && Math.abs(fast)<p.f && Math.abs(lag)<0.45;
    return {hour,fast,lag,weak,thin,quiet};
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
    const full=relation(a,b,p,0), withoutLast=relation(a,b,p,1);
    const delta=(a.c.at(-1)/a.c.at(-6)-1)*100;
    return {...s,close:a.c.at(-1),...full,withoutLast,weakSensitive:full.weak!==withoutLast.weak,delta,history:a.v.slice(-20)};
  }
  // Keep bookTicker strings intact until bid and ask share one decimal unit.
  function bookPrice(value){
    if(typeof value!=='string'&&typeof value!=='number')return null;
    const s=String(value);
    if(s.length>128||!(+s>0)||!Number.isFinite(+s))return null;
    const m=/^\+?(\d*\.?\d+|\d+\.)(?:e([+-]?\d+))?$/i.exec(s);
    if(!m)return null;
    const [whole,fraction='']=m[1].split('.');
    return {units:BigInt(whole+fraction),power:Number(m[2]||0)-fraction.length};
  }
  // Both selection and the paper quote log need the original price order.
  // They have different time windows, so age is checked by each caller.
  function orderedBook(b){
    if(!b)return null;
    const bid=bookPrice(b.bidPrice),ask=bookPrice(b.askPrice);
    if(!bid||!ask)return null;
    const power=Math.min(bid.power,ask.power);
    const lo=bid.units*10n**BigInt(bid.power-power),hi=ask.units*10n**BigInt(ask.power-power);
    return hi<lo?null:{lo,hi};
  }
  function quote(b,now){
    if(!b||!Number.isFinite(b.time)||b.time>now+1000||now-b.time>5000)return null;
    const ordered=orderedBook(b);
    if(!ordered)return null;
    const {lo,hi}=ordered;
    const sum=hi+lo,diff=hi-lo;
    // With bounded inputs an overflowing sum means the smaller price is negligible.
    if(!Number.isFinite(Number(sum)))return 200;
    const spread=200*(Number(diff)/Number(sum));
    // Table limits are multiples of 0.001%, including PAPER-01's 0.050%.
    // Decide the side in integers. Preserve it in the numeric journal even
    // when conversion to Number would collapse a neighbour onto the limit.
    const tick=Math.round(spread*1000),limit=tick/1000;
    if(tick<1||tick>2000)return spread;
    const delta=200000n*diff-BigInt(tick)*sum;
    if(delta===0n)return limit;
    const unit=2**(Math.floor(Math.log2(limit))-52);
    if(delta>0n&&spread<=limit)return limit+unit;
    if(delta<0n&&spread>=limit)return limit-unit;
    return spread;
  }
  function bookIndex(quotes){
    // A disputed quote stays unavailable even if another copy arrives later in the batch.
    const books=new Map();
    for(const b of quotes){
      if(typeof b?.symbol!=='string')continue;
      const old=books.get(b.symbol);
      if(old===undefined)books.set(b.symbol,b);
      else if(old!==null&&(old.time!==b.time||old.bidPrice!==b.bidPrice||old.askPrice!==b.askPrice))
        books.set(b.symbol,null);
    }
    return books;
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
  // Preserve a decimal string from the accepted candle when available.
  // A parsed numeric input has no additional recoverable digits.
  function lastClose(prices,back=0){
    const value=prices?.at(-1-back),raw=inputDecimals.get(prices)?.at(-1-back);
    return typeof raw==='string'&&candleNumber(raw)===value?raw:value;
  }
  // Validated positive closes. Compare decimals before rounding to Number.
  function sameClose(a,b){
    if(Number(a)!==Number(b))return false;
    const [x,i]=decimal(a),[y,j]=decimal(b),base=Math.min(i,j);
    return x*10n**BigInt(i-base)===y*10n**BigInt(j-base);
  }
  return {MIN,N,candleNumber,appendValue,lastClose,sameClose,movement,series,analyze,quote,orderedBook,bookIndex,coins,corr,signal,impulse};
})();

// PAPER-01. Reference returns only. Separate immutable rule and journal from SCR-008.
const Paper=(()=>{
 const M=60000,costRule='paper01-5bp-2bp-v1';
 function account(side,entry,exit){
   const ratio=exit/entry,gross=100*side*(ratio-1);
   const fees=100*.0005*(1+ratio),slip=100*.0002*(1+ratio);
   return {gross,fees,slip,net:gross-fees-slip};
 }
 const valid=s=>typeof s==='string'&&/^[\p{L}0-9_]+USDT$/u.test(s)&&s!=='BTCUSDT';
 const fresh=()=>({v:1,last:0,log:[]});
 const open=x=>x&&(x.status==='planned'||x.status==='entered');
 function currentRows(res,T){
   const rows=new Map(),conflicts=new Set();
   for(const item of res){
     if(!Array.isArray(item))continue;
     const [symbol,a]=item;
     if(!valid(symbol)||a?.T!==T||conflicts.has(symbol))continue;
     const old=rows.get(symbol);
     let usable=Array.isArray(a.c)&&Array.isArray(a.v)&&a.c.length===Radar.N&&a.v.length===Radar.N;
     for(let i=0;usable&&i<Radar.N;i++){
       usable=Number.isFinite(a.c[i])&&a.c[i]>0&&Number.isFinite(a.v[i])&&a.v[i]>=0&&
         (!old||(a.c[i]===old.c[i]&&a.v[i]===old.v[i]));
     }
     if(!usable){rows.delete(symbol);conflicts.add(symbol)}
     else if(!old)rows.set(symbol,a);
   }
   return {rows,conflicts};
 }
 const selectionRule='paper01-direction-spread005-score-symbol-v1';
 const ranking=(a,b)=>b.score-a.score||(a.symbol<b.symbol?-1:a.symbol>b.symbol?1:0);
 function plan({T,now,books},{rows,conflicts},historical,report,explain){
  const pool=[];
  // First rejection only, in the same order as the actual selection.
  const counts={conflict:0,turnover:0,motion:0,direction:0,quote:0,spread:0};
  for(const [symbol,a] of rows){
   if(!historical&&books.get(symbol)===null){counts.conflict++;continue}
   const f=Radar.movement(a);
   if(!f?.moving){
     if(f?.reason==='low_cash')counts.turnover++;
     else counts.motion++;
     continue;
   }
   if(!['up','down'].includes(f.regime)){counts.direction++;continue}
   const spread=historical?null:Radar.quote(books.get(symbol),now);
   if(!historical&&spread===null){counts.quote++;continue}
   if(!historical&&spread>.05){counts.spread++;continue}
   pool.push({symbol,spread,side:f.regime==='up'?1:-1,score:f.score,band:f.band,drift:f.drift,q15:f.q15});
  }
  pool.sort(ranking);
  const base={T,now,historical,checked:rows.size,eligible:pool.length};
  const quoteConflicts=counts.conflict;
  if(!historical&&typeof explain==='function')explain({counts});
  if(conflicts.size||quoteConflicts)Object.assign(base,{seriesConflicts:conflicts.size,quoteConflicts});
  if(!pool.length)return {...base,status:'skip'};
  // Snapshot the actual pool before entry. Keep v1 ledger and fixture packets unchanged.
  if(!historical&&typeof report==='function'){
    const top=pool.slice(0,3).map(({symbol,score,side,spread})=>({symbol,score,side,spread}));
    report({T,now,eligible:pool.length,ties:pool.filter(x=>x.score===pool[0].score).length,top});
  }
  return {...base,...pool[0],entryAt:T+2*M,exitAt:T+5*M,status:'planned'};
 }
 // Browser scans carry per-symbol provenance. Appending one stream candle
 // cannot independently confirm the older candles copied from the prior row.
 function auditEntry(x,{T,now,streamSymbols},observed){
   if(!streamSymbols||!Number.isFinite(observed))return x;
   const streamed=streamSymbols.has(x.symbol);
   if(x.entry===undefined){
     const source=streamed?(T===x.entryAt?'stream':'carried'):'rest';
     return {...x,entryAudit:{first:{T,now,source}}};
   }
   const audit=x.entryAudit??{first:null}; // resumed pre-audit entry
   if(streamed||audit.review&&audit.review.price!==x.entry)return x;
   return {...x,entryAudit:{...audit,review:{T,now,price:observed}}};
 }
 function settle(x,snap,rows){
   const {T}=snap;
   if(T<x.entryAt)return x;
   const a=rows.get(x.symbol);
   const close=t=>a?.T===T&&a.c.length===95?a.c[94-(T-t)/M]:null;
   const good=p=>Number.isFinite(p)&&p>0;
   const observed=close(x.entryAt),entry=x.entry??observed;
   if(!good(entry))return T>=x.entryAt+95*M?{...x,status:'gap'}:x;
   x=auditEntry(x,snap,observed);
   if(T<x.exitAt)return {...x,entry,status:'entered'};
   const exit=close(x.exitAt);
   if(!good(exit))return {...x,entry,status:T>=x.exitAt+95*M?'gap':'entered'};
   const closed={...x,entry,exit,...account(x.side,entry,exit),status:'closed'};
   // The following decision already holds the settlement scan's T and now.
   if(snap.streamSymbols){
     const source=snap.streamSymbols.has(x.symbol)?(T===x.exitAt?'stream':'carried'):'rest';
     closed.exitAudit={source};
   }
   return closed;
 }
 function reviewExits(log,{T,now,streamSymbols},rows){
   if(!streamSymbols)return;
   // Only earlier settlements. Stop at the left edge of the 95-close window.
   for(let i=log.length-2;i>=0;i--){
     const x=log[i];
     if(x.T+5*M+Radar.N*M<=T)break;
     if(x.status!=='closed'||streamSymbols.has(x.symbol)||now<=log[i+1].now)continue;
     const audit=x.exitAudit??{source:null};
     if(audit.review&&audit.review.price!==x.exit)continue;
     const price=rows.get(x.symbol)?.c[Radar.N-1-(T-x.exitAt)/M];
     if(!Number.isFinite(price)||price<=0||!Number.isFinite(account(x.side,x.entry,price).net))continue;
     log[i]={...x,exitAudit:{...audit,review:{T,now,price}}};
   }
 }
 function step(state,snap,historical=false,report,observeRows,explain){
   const {T,now}=snap;
   if(!Number.isSafeInteger(T)||T%M||T<=state.last||!Number.isFinite(now)||now<T)return state;
   const log=state.log.slice(),current=currentRows(snap.res,T);
   if(!historical&&observeRows)observeRows(current.rows);
   if(!historical)reviewExits(log,snap,current.rows);
   if(open(log.at(-1)))log[log.length-1]=settle(log.at(-1),snap,current.rows);
   if(!open(log.at(-1))){
     if(now>=T+M)log.push({T,now,status:'stale'});
     else log.push(plan(snap,current,historical,report,explain));
   }
   const next={v:1,last:T,log},last=log.at(-1);
   if(open(last)&&last.T<T&&current.conflicts.has(last.symbol))next.disputed=true;
   return next;
 }
 return {step,fresh,open,valid,costRule,account,selectionRule,ranking};
})();
