// A distinct namespace for each copy. This avoids accidental collisions,
// not access by other scripts within the same browser origin.
const Workspace = (() => {
  const prefix='sm.stage1:'+location.pathname+':';
  const journal=prefix+'journal', prefs=prefix+'prefs';
  const format=new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Kyiv',year:'numeric',
    month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
  let utc=false;
  const stamp=(ms,seconds=false)=>(utc?new Date(ms).toISOString().replace('T',' '):format.format(ms)).slice(0,seconds?19:16);
  const zone=()=>utc?'UTC':'Киев';
  const showUTC=flag=>{utc=!!flag};
  const validSymbol=s=>typeof s==='string'&&/^[A-Z0-9\p{Script=Han}]{1,28}USDT$/u.test(s);
  const block=300000, minute=60000;
  const ts=n=>Number.isSafeInteger(n)&&n>=0&&n<8640000000000000;
  const object=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
  const decimal=x=>typeof x==='number'?Number.isFinite(x):
    typeof x==='string'&&/^-?[0-9]+(?:\.[0-9]+)?$/.test(x)&&Number.isFinite(Number(x));
  function bad(){throw Error('Нарушена целостность журнала. Запись отменена.')}
  function validateBars(rows) {
    if(!Array.isArray(rows)||rows.length!==65)bad();
    for(const row of rows){
      if(!Array.isArray(row)||row.length!==5||!row.every(Number.isFinite))bad();
      const [o,h,l,c,q]=row;
      if(l<=0||l>Math.min(o,c)||h<Math.max(o,c)||q<0)bad();
    }
  }
  function bars(rows,end,tf){
    const n=tf==='1m'?1:5, result=[];
    for(let i=0;i<rows.length;i+=n){
      const group=rows.slice(i,i+n);
      result.push({t:end-(rows.length-i)*minute,o:group[0][0],h:Math.max(...group.map(r=>r[1])),
        l:Math.min(...group.map(r=>r[2])),c:group.at(-1)[3],v:group.reduce((s,r)=>s+r[4],0)});
    }
    return result;
  }
  function validate(j){
    if(!object(j)||j.version!==SCR.JOURNAL_VERSION||!Array.isArray(j.ideas)||
       !Number.isSafeInteger(j.seq)||j.seq<j.ideas.length||
       (j.lastApplied!==null&&(!object(j.lastApplied)||!ts(j.lastApplied.T)||!ts(j.lastApplied.asOf)||
         j.lastApplied.T!==SCR.boundary(j.lastApplied.asOf,5)))||(j.ideas.length&&!j.lastApplied))bad();
    const ids=new Set(),opened=new Set(),lastEnd=new Map();
    let lastStart=0;
    const cfg=SCR.DEFAULT_CFG;
    for(const x of j.ideas){
      if(!object(x)||!validSymbol(x.symbol)||typeof x.id!=='string'||!x.id||ids.has(x.id)||
        !ts(x.detectedAt)||!ts(x.lastSeenAt)||x.lastSeenAt<x.detectedAt||x.lastSeenAt>j.lastApplied.asOf||
        !['open','closed'].includes(x.state)||!object(x.metrics)||x.T!==SCR.boundary(x.detectedAt,5)||
        x.insideBlockMs!==x.detectedAt-x.T||x.lastSeenT!==SCR.boundary(x.lastSeenAt,5)||
        !Number.isSafeInteger(x.seenCount)||x.seenCount<1||!Array.isArray(x.blocksSeen)||
        x.blocksSeen.length>x.seenCount||x.blocksSeen[0]!==x.T||x.blocksSeen.at(-1)!==x.lastSeenT||
        !x.blocksSeen.every((t,i,a)=>ts(t)&&t%block===0&&(!i||t>a[i-1])))bad();
      if(x.detectedAt<lastStart||x.detectedAt<(lastEnd.get(x.symbol)??0)||
         !x.id.startsWith(x.symbol+'-'+x.detectedAt+'-')||
         (x.seenCount===1)!==(x.detectedAt===x.lastSeenAt)||
         typeof x.rulesVersion!=='string'||!x.rulesVersion)bad();
      lastStart=x.detectedAt;
      lastEnd.set(x.symbol,x.closedAt??Infinity);
      const m=x.metrics;
      if(['ratio','q5','range','spread','median','turnover24','quoteAgeS','close'].some(
        f=>!decimal(m[f])||Number(m[f])<0)||+m.median<=0||+m.close<=0||
        Math.abs(m.q5/m.median-m.ratio)>1e-7*Math.max(1,+m.ratio)||
        !decimal(m.change)||+m.change<=-100||+m.spread>200||
        (m.btcCorr!=null&&(!Number.isFinite(m.btcCorr)||Math.abs(m.btcCorr)>1.0000001)))bad();
      if(x.rulesVersion===cfg.version&&(+m.turnover24<+cfg.min24||+m.q5<+cfg.min5||
        +m.range<+cfg.minRange||+m.ratio<+cfg.minRatio||+m.spread>+cfg.maxSpread||
        +m.quoteAgeS>+cfg.maxQuoteAgeS))bad();
      if(x.state==='open'){
        if(opened.has(x.symbol)||x.closedAt!=null||x.closedT!=null||x.closeReason!=null)bad();
        if((x.noData?.lastAt??x.lastSeenAt)!==j.lastApplied.asOf)bad();
        opened.add(x.symbol);
      }else if(!ts(x.closedAt)||x.closedAt<x.lastSeenAt||x.closedAt>j.lastApplied.asOf||
        x.closedT!==SCR.boundary(x.closedAt,5)||typeof x.closeReason!=='string'||!x.closeReason)bad();
      if(x.missedBlocks!=null&&(!Number.isSafeInteger(x.missedBlocks)||x.missedBlocks<0||
        x.missedBlocks>Math.max(0,((x.closedT??j.lastApplied.T)-x.lastSeenT)/block-1)))bad();
      if(x.closeReason==='interrupted'&&x.closedT-x.lastSeenT<=block)bad();
      const nd=x.noData;
      if(nd!=null&&(!object(nd)||!ts(nd.since)||!ts(nd.lastAt)||nd.since<x.lastSeenAt||nd.since>nd.lastAt||
          nd.lastAt>(x.closedAt??j.lastApplied.asOf)||!Number.isSafeInteger(nd.count)||nd.count<1))bad();
      if(x.frame!==undefined){
        if(!object(x.frame)||x.frame.end!==x.T||x.frame.symbol!==x.symbol)bad();
        validateBars(x.frame.asset);
        if(x.frame.btc!==null){
          if(x.symbol==='BTCUSDT')bad();
          validateBars(x.frame.btc);
        }
        const five=bars(x.frame.asset,x.T,'5m'),last=five.at(-1);
        const volumes=five.slice(0,-1).map(r=>r.v).sort((a,b)=>a-b);
        const same=(a,b)=>Math.abs(a-b)<=1e-8*Math.max(1,Math.abs(b));
        if(!same(last.c,m.close)||!same(last.v,m.q5)||!same(100*(last.h-last.l)/last.o,m.range)||
           !same(100*(last.c/last.o-1),m.change)||!same((volumes[5]+volumes[6])/2,m.median))bad();
      }
      ids.add(x.id);
    }
    return j;
  }
  // End the observation on missing boundaries. No outcome is inferred for the gap.
  function apply(j,snapshot,now,cache){
    const T=snapshot.T;
    const hits=new Set(snapshot.active.map(r=>r.symbol));
    const hidden=new Map(snapshot.hidden.map(r=>[r.symbol,r]));
    const previous={...j,ideas:j.ideas.map(x=>{
      if(x.state!=='open')return x;
      // Only gaps in the whole scan stream count as missed M5 boundaries.
      // A recorded scan lacking this particular pair is still a scan.
      const missed=(x.missedBlocks||0)+Math.max(0,(T-j.lastApplied.T)/block-1);
      if(missed)x={...x,missedBlocks:missed};
      // No reliable observation yet: let SCR record noData and hold the idea.
      // Only a later usable sample can separate episodes across a gap.
      if(!hits.has(x.symbol)&&SCR.dataFailure(hidden.get(x.symbol),x.symbol,snapshot))return x;
      const reason=missed?'interrupted':x.rulesVersion!==snapshot.cfg.version?'rules_changed':null;
      return reason?{...x,state:'closed',closedAt:snapshot.evalAt,closedT:T,closeReason:reason}:x;
    })};
    const result=SCR.journalApply(previous,snapshot,{serverNow:now});
    if(result.skipped)throw Error(result.skipped);
    function capture(symbol){
      const rows=[],m=cache.get(symbol);
      for(let t=T-65*minute;t<T;t+=minute){
        const k=m?.get(t);
        if(!k||k.t!==t||k.closeTime!==t+minute-1||SCR.minuteProblems(k).length)return null;
        rows.push([+k.open,+k.high,+k.low,+k.close,+k.quote]);
      }
      return rows;
    }
    const added=new Set(result.changes.opened);
    const btc=added.size?capture('BTCUSDT'):null;
    for(const x of result.journal.ideas){
      if(!added.has(x.id))continue;
      const asset=capture(x.symbol);
      if(!asset)throw Error('Нет полного снимка '+x.symbol);
      x.frame={symbol:x.symbol,end:T,asset,btc:x.symbol==='BTCUSDT'?null:btc};
    }
    return validate(result.journal);
  }
  return {journal,prefs,stamp,zone,showUTC,validSymbol,bars,validate,apply};
})();
