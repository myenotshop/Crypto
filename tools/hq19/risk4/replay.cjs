'use strict';
// Node 22+ · только синтетика. Аргумент — каталог screener/core целевой копии.
const assert = require('node:assert/strict');
const path = require('node:path'), fs = require('node:fs'), {createHash} = require('node:crypto');
const core = path.resolve(process.argv[2] || path.resolve(__dirname,'../../../screener/core'));
const input = ['keeper.js','source.js','market.js','account.js','trade.js'];
const digest = Object.fromEntries(input.map(f=>[f, createHash('sha256').update(fs.readFileSync(path.join(core,f))).digest('hex')]));
globalThis.fetch = () => {throw Error('Network disabled')};
const K = require(path.join(core,'keeper.js'));
const T = Date.UTC(2025,0,1,7,45), BAR = 900000, POLL = 15000, H = 3600000;
const plan = {symbol:'DEMOUSDT',tf:'15m',risk:.01};
const crash = () => {throw Object.assign(Error('cut power'), {crash:true})};
const near = (x,y) => assert.ok(Number.isFinite(x)&&Math.abs(x-y)<1e-9, x+' != '+y);

// 14 завершённых свечей с закрытием 100. В четырёх местах расширена тень.
// Низ 96, максимум 104 после 103, новый минимум 98, подтверждение, вход 100.
function candle(t,stamp){
  const i = (t-T)/BAR;
  const hi = i===-6 ? 103 : i===-3 ? 104 : 101;
  const lo = i===-5 ? 96 : i===-2 ? 98 : i===1 && stamp>=t+60000 ? 97 : 99;
  const count = Math.floor((Math.min(stamp,t+BAR-1)-t)/1000)+1;
  return [t,100,hi,lo,100,count,t+BAR-1,count*100,count];
}

// Никаких подмен состояния Енота. Вход только через адаптер источника и байты журнала.
function rig(){
  const a = {t:-POLL,lag:0,fail:'',frozen:null,fault:'',bytes:Buffer.alloc(0),rate:0};
  const io = {
    read:()=>a.bytes.toString(), size:()=>a.bytes.length,
    cut:n=>{a.bytes=a.bytes.subarray(0,n)},
    append:line=>{
      const all=Buffer.from(line), hit=a.fault && line.includes('"type":"exit"');
      if(hit && a.fault==='before')crash();
      if(hit && a.fault==='disk')throw Error('disk full');
      a.bytes=Buffer.concat([a.bytes,hit && a.fault==='mid'?all.subarray(0,all.length>>1):all]);
      if(hit)crash();
    }
  };
  const get = async route=>{
    const serverTime=T+a.t-a.lag;
    if(a.fail==='offline')throw new TypeError('offline');
    if(route==='time')return {serverTime};
    const [label,q]=route.split('?'), params = new URLSearchParams(q);
    const first=Number(params.get('startTime')), rows=[];
    if(label==='klines'){
      const until=a.frozen??serverTime;
      for(let t=first;t<=until && rows.length<1000;t+=BAR)rows.push(candle(t,until));
      if(a.fail==='hole')rows.splice(30,1);
      return rows;
    }
    assert.equal(label,'fundingRate');
    if(a.fail==='noRates')return [];
    for(let t=Math.ceil(first/(8*H))*8*H;t<=serverTime;t+=8*H)
      rows.push({fundingTime:t, fundingRate:a.rate});
    return rows;
  };
  a.boot=()=>{a.k=K.open({get,io,local:()=>T+a.t,mono:()=>H+a.t,plan,engine:'fixture',source:'synthetic',account:()=>'demo'})};
  a.poll=async t=>{assert(t>=a.t);a.t=t;return a.k.look()};
  a.ok=async t=>{const r=await a.poll(t);assert.equal(r.ok,true,r.why)};
  a.read=()=>K.read(io.read());
  a.boot();
  return a;
}
async function holding(){
  const a=rig();
  await a.ok(-POLL);await a.ok(0);
  const v=a.k.view();
  assert.equal(v.holding.entry,100);assert.equal(v.protection,'ok');assert.equal(v.screens,0);
  return a;
}
const concise=(a,r)=>{
  const v=a.k.view();
  return {ms:a.t,accepted:r.ok,reason:r.why,protection:v.protection,alive:v.alive,
    seenOffsetMs:T+a.t-v.seen,displayedAgeMs:v.now-v.seen,steady:v.steady,gaps:v.gaps};
};
async function drift(lag){
  const a=await holding();a.lag=lag;
  const log=[];
  for(const t of [POLL,30000,45000,45001,...Array.from({length:17},(_,i)=>60000+i*POLL),
                  314999,315000,315001,330000]){
    const r=await a.poll(t);
    log.push(concise(a,r));
  }
  a.lag=0;
  let resumed=null;
  for(let t=345000;t<=675000;t+=POLL){
    const r=await a.poll(t);
    if(r.ok){resumed=concise(a,r);break}
  }
  return {log,resumed};
}
const failClosed = v=>!v.alive && v.protection==='unknown' && v.price===null;
const tests=[];
function test(name,run){tests.push({name,run})}
for(const lag of [0,45000,45001,50000,85000,89999,90000,90001]){
  test('lag-'+lag,async out=>{
    const {log,resumed}=await drift(lag);
    assert.deepEqual(await drift(lag),{log,resumed},'повтор дал иной результат');
    out.repeat=true;
    out.samples=log.filter(x=>[45000,45001,314999,315000,315001,330000].includes(x.ms));
    out.resume=resumed;
    assert(resumed && resumed.protection==='ok','не восстановился за 5,5 мин');
    if(lag===0){
      assert(log.every(r=>r.accepted&&r.protection==='ok'&&r.steady));
      return;
    }
    if(lag>45000){
      const bad=log.find(r=>r.ms>45000 && (r.alive||r.protection!=='unknown'));
      assert(!bad,'ложное подтверждение в '+bad?.ms+' мс');
      assert(!resumed.steady && resumed.gaps.some(g=>g.trade && g.from===T && g.to>=T+330000),'утрачена часть разрыва');
    }
    if(lag>90000)assert(log.every(r=>!r.accepted),'вышли за внешний предел');
  });
}
test('offline-45s',async out=>{
  const a=await holding(); a.fail='offline';
  out.samples=[];
  for(const t of [15000,30000,44999,45000,45001,60000]){
    const r=await a.poll(t);assert(!r.ok);out.samples.push(concise(a,r));
    const v=a.k.view();
    assert(t<=45000?v.alive&&v.steady&&v.protection==='ok':failClosed(v)&&!v.steady);
  }
  a.fail='';await a.ok(75000);
  assert(a.k.stop());a.boot();
  const v=a.k.view();out.recovered=v.gaps;
  assert.equal(v.stops,1);assert.equal(v.crashes,0);assert(!v.steady);
  assert.deepEqual(v.gaps,[{from:T,to:T+75000,why:['source'],trade:true}]);
});
test('repeat-packet',async out=>{
  const a=await holding();
  for(let t=POLL;t<=360000;t+=POLL){
    a.lag=t;
    const r=await a.poll(t);
    assert(!r.ok);
    if(t>45000)assert(failClosed(a.k.view()));
  }
  out.last=concise(a,{ok:false,why:a.k.view().trouble});
});
test('flat-klines',async out=>{
  const a=await holding();await a.ok(POLL);a.frozen=T+POLL;
  out.samples=[];
  for(const t of [30000,45000,60000,60001,75000,90000,105000,105001,120000]){
    const r=await a.poll(t);out.samples.push(concise(a,r));
    if(t>105000)assert(failClosed(a.k.view()),'дольше 90 с после заморозки свечей');
  }
  a.frozen=null;await a.ok(135000);
  assert.equal(a.k.view().gapTrade,1);
});
for(const lag of [45001,90000,90001]){
  test('cold-'+lag,async out=>{
    const a=rig();a.lag=lag;
    const r=await a.poll(lag-POLL);
    if(r.ok)out.next=concise(a,await a.poll(lag));
    out.started=r.ok;
    if(lag>90000)assert(!r.ok,'открыт журнал за границей 90 с');
    if(r.ok)assert(failClosed(a.k.view())&&!a.k.view().holding,'устаревшая лента допускает вход');
  });
}
test('restart-85s',async out=>{
  const a=await holding();a.fail='offline';await a.poll(90000);a.boot();
  a.fail='';a.lag=85000;
  out.last=concise(a,await a.poll(100000));
  out.journal=a.bytes.toString().trim().split('\n').map(row=>JSON.parse(row.slice(17))).map(({k,t,from,to,why,n})=>({n,k,t,from,to,why}));
  assert(failClosed(a.k.view())&&!a.k.view().steady,'перезапуск скрыл отставание либо разрыв');
});
test('long-gap-72h',async out=>{
  const a=await holding();
  a.fail='offline';await a.poll(60000);a.fail='';a.lag=50000;
  out.last=concise(a,await a.poll(72*H));
  assert(failClosed(a.k.view()),'после 72 часов отставший на 50 с ответ признан свежим');
});
test('outer-limit-running',async out=>{
  const a=await holding();a.lag=90000;
  for(let t=POLL;t<=315000;t+=POLL)await a.poll(t);
  a.lag=90001;
  out.last=concise(a,await a.poll(330000));
  assert(!out.last.accepted,'принят ответ старше 90 с после смены точки отсчёта');
});
test('lag-plus-idle',async out=>{
  // 45 секунд до приёма ответа + 1 мс без следующего пакета.
  const a=await holding();a.lag=45000;
  for(let t=POLL;t<=315000;t+=POLL)await a.poll(t);
  a.t=315001;
  const v=a.k.view();
  out.age=T+a.t-v.seen;out.status=v.protection;
  assert(failClosed(v),'задержка источника и время после приёма не суммируются');
});
test('stale-clock-and-flat-klines',async out=>{
  const a=await holding();a.lag=85000;
  for(let t=POLL;t<=315000;t+=POLL)await a.poll(t);
  a.frozen=T+315000-a.lag;
  out.samples=[];
  for(const t of [330000,345000,360000,375000,390000,405000,405001]){
    const r=await a.poll(t);
    out.samples.push({...concise(a,r),candleAgeMs:T+t-a.frozen});
  }
  assert(out.samples.every(r=>!r.alive&&r.protection==='unknown'),'старая лента и замершие свечи');
});
for(const fail of ['hole','noRates']){
  test('reject-'+fail,async out=>{
    const a=await holding();a.fail=fail;
    const t=fail==='hole'?60000:BAR;
    const r=await a.poll(t);out.last=concise(a,r);
    assert(!r.ok && failClosed(a.k.view()));
    assert.deepEqual(a.read().s.events.map(x=>x.type),['plan']);
    a.fail='';await a.ok(t+POLL);
    assert(a.k.view().gapTrade===1 && a.k.view().protection==='ok');
  });
}
test('damaged-journal',async out=>{
  const a=await holding();
  const i=a.bytes.indexOf('DEMOUSDT');assert(i>=0);a.bytes[i]=65;
  const before=Buffer.from(a.bytes);
  a.boot();const r=await a.poll(60000);
  out.reason=r.why;
  assert(!r.ok&&!a.k.ready()&&a.bytes.equals(before));
});
test('late-entry',async out=>{
  for(const t of [120000,120001]){
    const a=rig();await a.ok(-POLL);await a.ok(t);
    const v=a.k.view();
    out[t]=v.events.map(e=>[e.type,e.why]);
    assert.equal(!!v.holding,t===120000);
    if(t>120000)assert.equal(v.missed,1);
  }
});

function verifyDeal(a){
  const j=a.read();
  assert(!j.broken&&!j.torn && j.good===a.bytes.length);
  const events=j.s.events;
  assert.deepEqual(events.map(e=>e.type),['plan','enter','exit']);
  const [p,e,x]=events;
  const stop=98-37/140, qty=10/(100-stop+0.0007*(100+stop));
  const fee=.0005*(100+stop)*qty, slip=.0002*(100+stop)*qty, funding=100*qty*a.rate;
  assert.equal(p.t,T);assert.equal(e.t,T);assert.equal(x.opened,T);
  assert.equal(x.t,T+2*BAR);assert.equal(x.why,'stop');assert.equal(e.entry,100);
  near(e.qty,qty);near(p.stop,stop);near(x.price,stop);near(x.costs,fee+slip);
  near(x.gross,(stop-100)*qty);near(x.funding,funding);near(x.net,-10-funding);
  near(x.equity,990-funding);near(j.s.trade.equity,990-funding);
  const v=a.k.view();near(v.summary.equity,990-funding);
  assert.equal(v.summary.trades,1); assert.equal(v.summary.refills,0);assert.equal(v.summary.deposited,1000);
  assert.equal(v.holding,null);assert.equal(v.plan,null);assert.equal(v.screens,0);
  return {events,fee,slip,summary:v.summary,crashes:v.crashes,stops:v.stops,gaps:v.gaps};
}
for(const fault of ['none','before','mid','after','disk','funding']){
  test('deal-'+fault,async out=>{
    const a=await holding();
    if(fault==='funding')a.rate=.0001;
    for(let t=POLL;t<2*BAR;t+=POLL)await a.ok(t);
    assert.equal(a.k.view().protection,'hit');
    if(['none','funding'].includes(fault))await a.ok(2*BAR);
    else if(fault==='disk'){
      a.fault=fault;const r=await a.poll(2*BAR);
      assert(!r.ok && failClosed(a.k.view()) && !a.k.ready());
      assert.deepEqual(a.read().s.events.map(e=>e.type),['plan','enter']);
      a.fault='';await a.ok(2*BAR+60000);
    }else{
      a.fault=fault;
      await assert.rejects(a.poll(2*BAR),err=>err.crash===true);
      const j=a.read();out.torn=j.torn;
      assert.equal(j.torn,fault==='mid');
      assert.equal(j.s.events.filter(x=>x.type==='exit').length,fault==='after'?1:0);
      a.fault='';a.t+=75000;a.boot();
      assert(failClosed(a.k.view()));await a.ok(a.t);
      assert.equal(a.k.view().crashes,1);assert.equal(a.k.view().gapCount,1);
    }
    await a.ok(a.t);await a.ok(a.t+POLL);assert(a.k.stop());a.boot();
    out.deal=verifyDeal(a);
    if(fault==='mid')out.journal=a.bytes.toString();
    if(['none','funding'].includes(fault))assert(a.k.view().steady && a.k.view().stops===1);
    else assert(!a.k.view().steady);
  });
}
(async()=>{
  const results=[];
  for(const {name,run} of tests){
    const out={name};
    try{await run(out);out.ok=true}
    catch(e){out.ok=false;out.error=e.message;out.at=e.stack.split('\n').find(x=>x.includes('replay.cjs:'))?.split('replay.cjs:').pop().replace(')','')}
    results.push(out);
  }
  const failed=results.filter(x=>!x.ok).map(x=>x.name);
  console.log(JSON.stringify({node:process.version,digest,total:results.length,failed,results},null,2));
  if(failed.length)process.exitCode=1;
})().catch(e=>{console.error(e);process.exitCode=2});
