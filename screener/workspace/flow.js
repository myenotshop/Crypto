'use strict';
// All windows are half-open. Data time and observed time are independent.
const Flow=(()=>{
  const M=60000,keys=['tape','cvd','spot','oi'];
  const valid=n=>Number.isFinite(n);
  const requireOK=x=>{if(!x)throw Error('Неполный или противоречивый ряд')};
  function num(x){requireOK(typeof x==='number'||typeof x==='string'&&/^\d+(\.\d+)?$/.test(x));requireOK(valid(+x));return +x}
  function delta(q,b){
    q=num(q);b=num(b);requireOK(q>0&&b>=0&&b<=q);
    return [2*b-q,q];
  }
  function cvd(rows,T){
    requireOK(rows.length===15);
    let q=0,b=0;
    rows.forEach((r,i)=>{
      requireOK(r[0]===T+(i-15)*M&&r[6]===r[0]+M-1);
      const v=num(r[7]),a=num(r[10]);requireOK(a>=0&&v>=a);
      q+=v;b+=a;
    });
    return delta(q,b);
  }
  function tape(rows,T){
    const seen=new Map();let net=0,q=0,last=null;
    for(const r of rows){
      requireOK(Number.isSafeInteger(r.T));
      if(r.T>=T||r.T<T-10000)continue;
      requireOK(Number.isSafeInteger(r.a)&&typeof r.m==='boolean');
      const v=num(r.p)*num(r.q);requireOK(v>0&&valid(v));
      const tag=[r.T,r.p,r.q,r.m].join('/');
      if(seen.has(r.a)){requireOK(seen.get(r.a)===tag);continue}
      requireOK(last===null||r.a===last+1);
      seen.set(r.a,tag);last=r.a;q+=v;net+=r.m?-v:v;
    }
    requireOK(q>0);return [net,q];
  }
  function oi(rows,T,coin){
    const vals=[20,5].map(k=>{
      const items=rows.filter(r=>r.symbol===coin&&r.timestamp===T-k*M);
      requireOK(items.length===1);const v=num(items[0].sumOpenInterest);requireOK(v>0);return v;
    });
    return [vals[1]-vals[0],vals[0]];
  }
  function ratio(v,k){
    if(!Array.isArray(v)||v.length!==2||!v.every(valid)||v[1]<=0||
       (k==='oi'?v[0]<=-v[1]:Math.abs(v[0])>v[1]*1.0000001))return null;
    return v[0]/v[1];
  }
  function outcome(p,m,T,rows){
    if(rows.length!==30||rows.some((b,i)=>b[0]!==T+i*M))return 'missing';
    for(const [t,o,h,l,c] of rows){
      const d=p.side,hit=d*((d===1?h:l)-p.trigger)>=Math.abs(p.trigger-p.stop)-1e-12;
      const back=(t+M)%(5*M)===0&&d*(c-p.trigger)<-m/4-1e-12;
      if(hit&&back)return 'ambiguous';
      if(hit)return 'extended';
      if(back)return 'false';
    }
    return 'unresolved';
  }
  return {delta,cvd,tape,oi,ratio,outcome,keys};
})();
if(typeof module!=='undefined')module.exports=Flow;
