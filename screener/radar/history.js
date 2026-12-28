'use strict';
// One observation time for the asset and BTC. Later closes never replace the original series.
const RadarHistory=(()=>{
 const {N,MIN}=Radar, limit=120, format='enot-radar-history-1';
 const key=r=>r.T+'-'+r.symbol;
 const pct=(x,y)=>100*(x/y-1);
 function aligned(c,v,T){
   return {T,c,v,r:c.slice(1).map((x,i)=>x/c[i]-1)};
 }
 function facts(r){
   const m=Radar.analyze(aligned(r.c,r.v,r.T),aligned(r.b,[],r.T),r.p);
   const vols=r.v.concat(r.after.map(y=>y.volume));
   let burst=0;
   for(let i=1;i<=Math.min(3,r.after.length);i++){
     if(Radar.signal(vols,N+i,r.p).phase!=='rest'){burst=i;break}
   }
   // A negative result needs the whole three-minute window. Later samples
   // cannot move an already determined result forward in time.
   const n=burst||(r.after.length>=3?3:0);
   const points=r.after.map((a,i)=>{
     const closeAt=r.T+(i+1)*MIN;
     return {closeAt,seen:a.seen,passT:a.passT??null,late:a.seen-closeAt>=MIN};
   });
   const seen=n?Math.max(r.seen,...points.slice(0,n).map(a=>a.seen)):null;
   const closeAt=r.T+n*MIN;
   const outcome=n?{closeAt,seen,late:seen-closeAt>=MIN}:null;
   return {...m,burst,points,outcome,move:r.after.map(y=>({coin:pct(y.close,r.c.at(-1)),btc:pct(y.btc,r.b.at(-1))}))};
 }
 const positive=x=>Number.isFinite(x)&&x>0&&x<=1e25;
 const volume=x=>Number.isFinite(x)&&x>=0&&x<=1e25;
 const utc=x=>Number.isSafeInteger(x)&&x>0&&x<4102444800000;
 const series=(a,fn)=>Array.isArray(a)&&a.length===N&&a.every(fn);
 const symbolOK=s=>typeof s==='string'&&/^[\p{L}0-9_]{1,48}USDT$/u.test(s)&&s!=='BTCUSDT';
 const waves=new Set(['first','repeat','ongoing','build','unknown']);
 function valid(r){
   if(!r||!symbolOK(r.symbol)||
      !utc(r.T)||r.T%MIN||!utc(r.seen)||r.seen<r.T||r.seen>r.T+90000||
      !r.p||!['q','m','q5','m5','f','h','sp'].every(k=>positive(r.p[k]))||
      !series(r.c,positive)||!series(r.b,positive)||!series(r.v,volume)||
      !(r.spread===null||volume(r.spread))||typeof r.weakOnly!=='boolean'||typeof r.liquidOnly!=='boolean'||
      !['','gap','revised'].includes(r.issue)||!Array.isArray(r.after)||r.after.length>5||
      !r.after.every((a,i)=>a&&positive(a.close)&&positive(a.btc)&&volume(a.volume)&&utc(a.seen)&&a.seen>=r.T+(i+1)*MIN))return false;
   let previous=r.T,received=r.seen;
   for(const [i,a] of r.after.entries()){
     if(Object.hasOwn(a,'passT')){
       if(!utc(a.passT)||a.passT%MIN||a.passT<r.T+(i+1)*MIN||a.passT<previous||
          a.passT>r.T+(i+N-1)*MIN||a.seen<a.passT||a.seen>a.passT+90000||
          (previous===a.passT&&received!==a.seen))return false;
       previous=a.passT;
       received=a.seen;
     }
   }
   if(Object.hasOwn(r,'issueSeen')&&(!r.issue||!utc(r.issueSeen)||
      r.issueSeen<r.T+(r.after.length+1)*MIN))return false;
   const m=facts(r);
   return !!m.wave&&(!r.weakOnly||m.weak)&&(!r.liquidOnly||(r.spread!==null&&r.spread<=r.p.sp));
 }
 function follow(r,T,seen,a,b){
   const elapsed=(T-r.T)/MIN;
   if(r.issue||r.after.length===5||elapsed<=r.after.length)return;
   const offset=N-1-elapsed;
   if(offset+r.after.length<0){r.issue='gap';r.issueSeen=seen;return}
   if(!a||!b||a.T!==T||b.T!==T)return;
   // Check the overlap with both frozen paths before appending exact minute offsets.
   for(let i=Math.max(0,-offset);i<=r.after.length;i++){
     const point=r.after[i-1],j=offset+i;
     if(a.c[j] !== (point?.close??r.c[N-1])||b.c[j] !== (point?.btc??r.b[N-1])||
        a.v[j] !== (point?.volume??r.v[N-1])){r.issue='revised';r.issueSeen=seen;return}
   }
   for(let i=r.after.length+1;i<=Math.min(5,elapsed);i++){
     const j=offset+i;
     r.after.push({close:a.c[j],volume:a.v[j],btc:b.c[j],seen,passT:T});
   }
 }
 // A pass also contains symbols suppressed as continuations, including those
 // outside the retained 120 rows. Do not truncate the selection to the row cap.
 function restorePass(pass,rows,lowerBound){
   if(!pass||!utc(pass.T)||pass.T%MIN||pass.T<lowerBound||
      !utc(pass.seen)||pass.seen<pass.T||pass.seen>pass.T+90000||
      !Array.isArray(pass.waves))throw Error('invalid pass');
   const active=new Map();
   for(const pair of pass.waves){
     if(!Array.isArray(pair)||pair.length!==2||!symbolOK(pair[0])||
        !waves.has(pair[1])||active.has(pair[0]))throw Error('invalid selection');
     active.set(pair[0],pair[1]);
   }
   for(const row of rows){
     if(row.after.some(a=>a.passT>pass.T||(a.passT===pass.T&&a.seen!==pass.seen))||
        row.issueSeen>pass.T+90000)throw Error('pass precedes follow-up');
     if(row.T===pass.T&&(row.seen!==pass.seen||active.get(row.symbol)!==facts(row).wave))
       throw Error('pass conflicts with observation');
   }
   return active;
 }
 function make(raw=null){
   let rows=[],last=0,prev=new Map(),seen=null;
   if(raw!==null){
     if(typeof raw!=='string'||raw.length>2000000)throw Error('size');
     const pack=JSON.parse(raw);
     if(pack?.format!==format||!Array.isArray(pack.rows)||pack.rows.length>limit||
       !pack.rows.every(valid)||new Set(pack.rows.map(key)).size!==pack.rows.length)throw Error('invalid');
     rows=pack.rows;
     // Legacy files give only a lower bound. Later closes do not prove a
     // symbol was selected, so never invent an active set from their volume.
     last=Math.max(0,...rows.map(r=>r.T+r.after.length*MIN));
     if(Object.hasOwn(pack,'pass')){
       prev=restorePass(pack.pass,rows,last);
       last=pack.pass.T;
       seen=pack.pass.seen;
     }else{
       for(const r of rows)if(r.T===last)prev.set(r.symbol,facts(r).wave);
     }
   }
   function take(snap,data,p,weakOnly,liquidOnly){
     const {T,now,btc,res}=snap;
     if(!utc(T)||T%MIN||T<=last||!utc(now)||now<T||now-T>90000||btc?.T!==T)return false;
     const source=new Map(res);
     // Fail before extending any rows if the next pass cannot be restored.
     if(data.some(x=>x.wave&&(!waves.has(x.wave)||!symbolOK(x.symbol))))return false;
     for(const r of rows)follow(r,T,now,source.get(r.symbol),btc);
     const additions=[],next=new Map();
     for(const x of data){
       if(!x.wave||weakOnly&&!x.weak||liquidOnly&&!x.ok||next.has(x.symbol))continue;
       const a=source.get(x.symbol);
       if(!a||a.T!==T)continue;
       next.set(x.symbol,x.wave);
       const old=prev.get(x.symbol);
       // Do not repeat a running episode each minute or label it as a new burst.
       if(last===T-MIN && old && ((x.wave==='ongoing'&&old!=='build')||x.wave===old))continue;
       additions.push({symbol:x.symbol,T,seen:now,p:{...p},weakOnly,liquidOnly,
         spread:x.spread,c:a.c.slice(),v:a.v.slice(),b:btc.c.slice(),after:[],issue:''});
     }
     rows=additions.sort((a,b)=>b.v.at(-1)-a.v.at(-1)).concat(rows).slice(0,limit);
     last=T;prev=next;seen=now;
     return true;
   }
   function json(){
     const pack={format,rows};
     if(seen!==null)pack.pass={T:last,seen,waves:[...prev]};
     return JSON.stringify(pack);
   }
   return {take,get rows(){return rows},json};
 }
 return {make,key,facts,pct,limit};
})();
