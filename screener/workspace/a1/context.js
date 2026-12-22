'use strict';
// Input timestamps denote openings. T denotes the first instant excluded.
const Flow=(()=>{
  const M=900000,DAY=96*M;
  function index(rows){
    const map=new Map();
    for(const r of rows){
      const [t,o,h,l,c,q,v,b]=r;
      if(!Number.isSafeInteger(t)||t%M)throw Error('Invalid M15 timestamp');
      const valid=r.length===8&&r.every(Number.isFinite)&&l>0&&l<=Math.min(o,c)&&h>=Math.max(o,c)
        &&v>=0&&q>=0&&(q===0)===(v===0)&&b>=0&&b<=q;
      map.set(t,valid&&!map.has(t)?r:null);
    }
    return map;
  }
  function metrics(map,T){
    const day=Math.floor((T-1)/DAY)*DAY, hour=T-4*M;
    let q=0,v=0,turn=0,buy=0,full=true,daily=true;
    for(let t=Math.min(day,hour);t<T;t+=M){
      const r=map.get(t);
      if(t>=hour){
        if(r){turn+=r[5];buy+=r[7]}else full=false;
      }
      if(t>=day){
        if(r){q+=r[5];v+=r[6]}else daily=false;
      }
    }
    return {change:full?(map.get(T-M)[4]/map.get(hour)[1]-1)*100:null,
      turnover:full?turn:null,delta:full?2*buy-turn:null,vwap:daily&&v>0?q/v:null};
  }
  function snapshot(asset,benchmark,T){
    if(!Number.isSafeInteger(T)||T%M)throw Error('Expected closed M15');
    const coin=metrics(asset,T),btc=asset===benchmark?coin:metrics(benchmark,T);
    const spread=coin.change===null||btc.change===null?null:coin.change-btc.change;
    return {coin,btc,spread};
  }
  return {index,snapshot};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=Flow;
