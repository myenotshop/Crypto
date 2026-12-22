'use strict';
// Optional short public network test. Node 22+. Ends both sessions before returning.
const model=require('./model'),feed=require('./feed'),assert=require('node:assert/strict');
const direct=feed('ETHUSDT',globalThis,model);
const reserve=feed('BTCUSDT',{WebSocket:class{constructor(){throw Error('force REST')}},fetch:globalThis.fetch},model);
setTimeout(()=>{
  try{
    const views=[direct.frame(),reserve.frame()];
    for(const v of views)console.log(v.symbol,'REST?',v.polling,'aggregates',v.count,'OI samples',v.oi.length,'tape or OI stale?',v.stale,v.staleOI,v.tapeError,v.oiError);
    assert(!views[0].polling&&views[1].polling);
    for(const v of views)assert(v.count>0&&v.oi.length>0&&!v.stale&&!v.staleOI);
  }finally{direct.close();reserve.close()}
},20500)
