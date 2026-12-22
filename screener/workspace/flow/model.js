'use strict';
const Tape=(()=>{
  const minute=60000,second=1000;
  const ok=(x,m='Некорректные данные')=>{if(!x)throw Error(m)};
  const symbols=['ETHUSDT','BTCUSDT','SOLUSDT','XRPUSDT','DOGEUSDT','LINKUSDT'];
  const n=x=>{ok((typeof x==='number'||typeof x==='string')&&Number.isFinite(+x)&&+x>0);return +x};
  const unit=x=>Math.round(Number(x)*1e5);
  function archive(data,symbol,end,span){
    ok(Number.isInteger(end)&&end>0&&end<=1440&&[5,15,60].includes(span)&&symbol in data.markets);
    const m=data.markets[symbol],time=data.start+end*minute,first=Math.max(0,end-span);
    const rows=m.rows.slice(0,end);
    const recent=rows.slice(first);
    const bars=rows.slice(-360).map((r,i,all)=>{
      ok(r[0]===time-(all.length-i)*minute&&r[8]>0,'Пропуск M1');
      return {t:r[0],o:+r[1],h:+r[2],l:+r[3],c:+r[4],d:(2*unit(r[7])-unit(r[6]))/1e5};
    });
    const oi=m.oi.filter(([t])=>t<time).map(([t,x])=>({t,v:n(x),received:null}));
    const last=oi.at(-1),valid=last&&time-last.t<=5*minute;
    const prior=valid&&oi.find(x=>x.t===last.t-span*minute);
    const r=rows.at(-1);
    const prints=r[14].slice().reverse().map(([ms,p,q])=>({t:r[0]+ms,p:p/100,q:Math.abs(q)/1000,buy:q>0}));
    const large=recent.flatMap(x=>x.slice(12,14).map((z,i)=>z&&({t:z[0],p:+z[1],q:+z[2],buy:!i}))).filter(Boolean)
        .sort((a,b)=>b.p*b.q-a.p*a.q).slice(0,24);
    const sum=i=>recent.reduce((s,x)=>s+unit(x[i]),0);
    const buys=sum(7),volume=sum(6),diff=2*buys-volume,candle=2*sum(10)-sum(9);
    return {mode:'archive',symbol,time,span,complete:span===recent.length,bars,price:bars.at(-1).c,
      oi:oi.filter(o=>o.t>=bars[0].t),last:valid?last:null,change:prior?100*(last.v/prior.v-1):null,
      prints,large,buy:buys/1e5,sell:(volume-buys)/1e5,delta:diff/1e5,candle:candle/1e5,
      discrepancy:(diff-candle)/1e5,count:recent.reduce((s,x)=>s+x[8],0),minutes:recent.length};
  }
  function session(symbol){
    ok(symbols.includes(symbol));
    const bars=new Map(),oi=[],prints=[],large=[];
    let id=null,first=null,latest=null,gaps=0,skipped=0;
    function trade(x,received){
      ok(x.e==='aggTrade'&&x.s===symbol&&typeof x.m==='boolean'&&Number.isSafeInteger(x.a)&&x.a>=0);
      const t=n(x.T),p=n(x.p),q=n(x.q),event=x.rest===true?null:n(x.E);
      ok(Number.isSafeInteger(t)&&(event===null||Number.isSafeInteger(event)&&t<=event+10000)&&Number.isSafeInteger(received)&&Number.isFinite(p*q));
      if(id!==null&&x.a<=id){if(x.a<id)skipped++;return false}
      if(id!==null&&x.a!==id+1)gaps++;
      id=x.a;
      const print={id,t,p,q,buy:!x.m,event,received};
      if(!first)first=print;
      latest=print;
      prints.unshift(print);if(prints.length>24)prints.pop();
      large.push(print);large.sort((a,b)=>b.p*b.q-a.p*a.q);if(large.length>24)large.pop();
      const k=Math.floor(t/second)*second;
      const row=bars.get(k)||{t:k,o:p,h:p,l:p,c:p,buy:0,sell:0,d:0,count:0};
      row.h=Math.max(row.h,p);row.l=Math.min(row.l,p);row.c=p;
      row[x.m?'sell':'buy']+=p*q;row.d=row.buy-row.sell;row.count++;
      bars.set(k,row);
      if(bars.size>600)bars.delete(bars.keys().next().value);
      return true;
    }
    function interest(x,received){
      ok(x.symbol===symbol&&Number.isSafeInteger(x.time)&&x.time>0&&Number.isSafeInteger(received));
      const v=n(x.openInterest);
      if(oi.length&&x.time<oi.at(-1).t)throw Error('Устаревшая метка OI');
      if(oi.length&&x.time===oi.at(-1).t)return false;
      oi.push({t:x.time,v,received});if(oi.length>60)oi.shift();
      return true;
    }
    function frame(now){
      const barsList=[...bars.values()].map(b=>({...b})).sort((a,b)=>a.t-b.t);
      const last=oi.at(-1),recent=barsList.filter(b=>b.t>=now-60000&&b.t<=now);
      const sum=k=>recent.reduce((total,b)=>total+b[k],0);
      const buy=sum('buy'),sell=sum('sell');
      return {mode:'live',symbol,time:now,bars:barsList,oi:oi.slice(),last,price:latest?.p??null,
        change:last&&oi.length>1?100*(last.v/oi[0].v-1):null,prints:prints.slice(),large:large.slice(),
        delta:recent.length?buy-sell:null,buy,sell,count:sum('count'),latest,first,gaps,skipped,
        stale:!latest||now-latest.received>10000||Math.abs(now-latest.t)>15000,
        staleOI:!last||now-last.received>35000||Math.abs(now-last.t)>45000,
        complete:!!first&&first.received<=now-60000&&!gaps&&!skipped};
    }
    return {trade,interest,frame};
  }
  return {archive,session,symbols};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=Tape;
