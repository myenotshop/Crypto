'use strict';
// One selected pair. Nothing in this module writes to the trading or paper ledger.
const FocusM1=(()=>{
 const M=60000;
 const validPrice=p=>Number.isFinite(p)&&p>0;
 function side(c){
   const mean=n=>c.slice(-n).reduce((a,b)=>a+b,0)/n;
   const fast=mean(9),slow=mean(50),diff=fast-slow;
   return Math.abs(diff)<=Number.EPSILON*64*Math.max(fast,slow)?0:Math.sign(diff);
 }
 function quantile(a,p){
   if(!a.length)return null;
   return a.slice().sort((x,y)=>x-y)[Math.ceil(p*a.length)-1];
 }
 function model(symbol,base){
   if(!base||!Number.isSafeInteger(base.T)||base.T%M||!Array.isArray(base.c)||
      base.c.length<50||!base.c.every(validPrice))throw Error('Неполный ряд М1');
   let values=base.c.slice(-50),bar=base.T,prev=side(values),pending=0,lastE=-1,last=null;
   let hi=null,lo=null;
   let uncertain=false,ended=false,observed=false;
   function gap(){
     if(ended)return [];
     ended=true;
     return [{status:'unknown',dir:pending,bar}];
   }
   function ingest(d,now){
     const k=d?.k;
     if(ended||d?.e!=='kline'||d.s!==symbol||k?.s!==symbol||k.i!=='1m')return null;
     if(!Number.isSafeInteger(k.t)||k.t%M||k.T!==k.t+M-1||typeof k.x!=='boolean'||
        !Number.isSafeInteger(d.E)||d.E<k.t||!Number.isFinite(now)||d.E>now+2000||
        !/^\d+(\.\d+)?$/.test(k.c)||!validPrice(+k.c))return {events:gap(),bad:true};
     if(k.t<bar){
       if(k.x&&k.t===bar-M&&+k.c!==values.at(-1))return {events:[{status:'unknown',dir:0,bar:k.t},...gap()],bad:true};
       return null;
     }
     if(k.t!==bar||now-d.E>10000||d.E-k.t> M+10000||
        (k.x&&d.E<k.T))return {events:gap(),bad:true};
     const v=+k.c,events=[];
     if(lastE===d.E&&last===v&&!k.x)return null;
     if(d.E<lastE||(last!==null&&d.E===lastE&&last!==v&&!k.x))return {events:gap(),bad:true};
     if((lastE<0?d.E-bar:d.E-lastE)>10000){
       if(!uncertain)events.push({status:'partial',bar,dir:pending});
       uncertain=true;
       // A missing prefix does not erase a later observed cancellation.
       // A gap across an active signal breaks its continuity, even if the price returns.
       if(pending){events.push({status:'unknown',dir:pending,bar});pending=0}
     }
     observed=true;lastE=d.E;last=v;
     const next=values.slice(1).concat(v),dir=side(next);
     const candidate=dir&&dir!==prev?dir:0;
     // A new cumulative extreme can disprove continuity, but its absence cannot prove it.
     const h=Number(k.h),l=Number(k.l);
     if(validPrice(h)&&validPrice(l)&&h>=v&&l<=v&&h>=l){
       const edge=pending>0?l:h;
       const fresh=pending>0?lo!==null&&l<lo:hi!==null&&h>hi;
       if(pending&&candidate===pending&&fresh&&side(values.slice(1).concat(edge))!==pending){
         events.push({status:'unknown',dir:pending,bar});pending=0;uncertain=true;
       }
       hi=h;lo=l;
     }
     if(pending&&candidate!==pending){
       events.push({status:'cancelled',dir:pending,bar});
       pending=0;
     }
     if(candidate){
       if(k.x)events.push({status:pending?'confirmed':'closeOnly',dir:candidate,bar});
       else if(!pending){pending=candidate;events.push({status:'early',dir:pending,bar})}
     }
     const result={events,points:values.concat(v),bar,price:v,closed:k.x,uncertain};
     if(k.x){
       values=next;bar+=M;prev=dir;pending=0;last=null;hi=lo=null;uncertain=false;observed=false;
     }
     return result;
   }
   return {ingest,gap,get pending(){return pending},get bar(){return bar},get seen(){return observed}};
 }
 // Measure only an actual rendered revision. Hidden, superseded and stopped frames are excluded.
 function meter(raf,clock,visible,done){
   const samples=[];
   let revision=0,discarded=0,oldest=null;
   function submit(tick,render){
     const id=++revision;oldest??=tick.received;
     const skip=()=>{tick.frame=null;discarded++;if(revision===id&&!visible())oldest=null};
     raf(()=>{
       if(revision!==id||!visible())return skip();
       render();tick.domMs=clock()-tick.received;
       raf(()=>{
         if(revision!==id||!visible())return skip();
         const t=clock();
         tick.frame=t;tick.frameMs=t-tick.received;
         samples.push(t-(oldest??tick.received));oldest=null;if(samples.length>500)samples.shift();
         done({n:samples.length,p95:quantile(samples,.95),p99:quantile(samples,.99),discarded});
       });
     });
   }
   return {submit,cancel(){revision++;oldest=null},samples};
 }
 return {model,meter,quantile,side};
})();
if(typeof module!=='undefined')module.exports=FocusM1;

