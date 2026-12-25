'use strict';
// Из screener/radar: node путь/random.js
// Полный путь цены известен проверке, модель видит только часть сообщений.
const F=require(require('path').resolve('focus.js')),M=60000,T=1800000000000,S='X';
let seed=+process.argv[2]||31;const R=()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const sg=(c)=>{const s=(n)=>c.slice(-n).reduce((a,b)=>a+b,0)/n,d=s(9)-s(50);return Math.abs(d)<1e-9?0:Math.sign(d)};
const r={runs:0,confirmed:0,falseConfirmed:0,spurious:0,mismatch:0,hidden:0};
for(let n=0;n<10000;n++){
 const flip=R()<.5?1:-1,c=Array(42).fill(100).concat(Array(8).fill(100-flip)),m=F.model(S,{T,c});
 const vol=6+R()*30;let v=100,h=v,l=v,pend=0,E0=0,last=-1,lastv=null;const path=[],ev=[],want=[];const drop=R()*.9;
 const prev=sg(c);let alive=true;
 for(let t=250;t<=M&&alive;t+=250){
  v=Math.max(20,Math.round((v+(R()-.5)*vol+(100+flip*8-v)*.03)*100)/100);h=Math.max(h,v);l=Math.min(l,v);path.push([t,v]);
  const x=t===M;if(!x&&R()<drop)continue;
  const d={e:'kline',s:S,E:T+t,k:{t:T,T:T+M-1,x,s:S,i:'1m',c:String(v),h:String(h),l:String(l)}};
  // эталон по видимым сообщениям, написан отдельно от модели
  const w=[],gap=(last<0?t:t-last)>10000;
  if(gap){if(!want.gapped)w.push('partial');want.gapped=1;if(pend){w.push('unknown');pend=0}}
  const s=sg(c.slice(1).concat(v)),cand=s&&s!==prev?s:0;
  if(pend&&!cand){w.push('cancelled');pend=0}
  if(cand)if(x)w.push(pend?'confirmed':'closeOnly');else if(!pend){pend=cand;w.push('early')}
  last=t;
  const u=m.ingest(d,d.E+20);if(!u||u.bad){alive=false;r.mismatch++;break}
  want.push(...w);for(const e of u.events)ev.push([e.status,t,e.dir]);
  if(R()<.2&&!x&&m.ingest(d,d.E+30)!==null)r.mismatch++;
 }
 r.runs++;if(ev.map(e=>e[0]).join()!==want.join())r[process.argv[3]?'hidden':'mismatch']++;
 const stays=(a,b,dir)=>path.every(([t,p])=>t<a||t>b||sg(c.slice(1).concat(p))===dir);
 let start=null;for(const [s,t,dir] of ev){
  if(s==='early')start=t;
  if(s==='confirmed'){r.confirmed++;if(!stays(start,t,dir))r.falseConfirmed++}
  if(s==='unknown'&&start&&stays(start,t,dir)&&!want.gapped)r.spurious++;
 }
}
console.log(JSON.stringify(r));

