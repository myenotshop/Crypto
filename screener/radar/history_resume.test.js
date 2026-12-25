'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const read=file=>fs.readFileSync(path.join(__dirname,file),'utf8');
const {R,H}=vm.runInNewContext(['radar.js','history.js'].map(read).join('\n')+'\n({R:Radar,H:RadarHistory})');
const T=1800000000000,M=60000,defaults={q:25000,q5:100000,m:3,m5:2,f:.5,h:.35,sp:.05};
// Deterministic synthetic closes. One common tape per symbol across all cuts.
let seed=7;
function draw(){
  seed=(12345+1103515245*seed)%2147483648;
  return seed/1073741824-1;
}
for(let n=20;n;n--)draw();
function tape(price,amplitude){
  return Array.from({length:120},(_,i)=>i?price=+(price*(1+amplitude*draw())).toFixed(8):price);
}
const reference=tape(100000,.001),coin=tape(10,.002),second=tape(5,.002);
function snapshot(minute,{count=1,pair=false,build=false,spread=.02,settings=defaults,weak=false,liquid=true}={}){
  const end=T+minute*M;
  function cut(c,start){
    return R.series(Array.from({length:95},(_,i)=>{
      const d=minute+i-94,open=T+(d-1)*M;
      let v=d<start?10000:d===start?60000:40000;
      if(build&&d===-1)v=16000;
      if(build&&d===0)v=18000;
      return [open,0,0,0,String(c[94+d]),'1',open+M-1,String(v)];
    }),end);
  }
  const btc=cut(reference,100),a=cut(coin,build?1:0);
  const res=Array.from({length:count},(_,i)=>['A'+i+'USDT',a]);
  if(pair)res.push(['BUSDT',cut(second,1)]);
  const data=res.map(([symbol,s])=>({symbol,...R.analyze(s,btc,settings),spread,ok:spread<=settings.sp}));
  return [{T:end,now:end+3000,btc,res},data,settings,weak,liquid];
}
const changed={settings:{...defaults,q:30000,m:3.5,q5:110000,m5:2.2},liquid:false};
const excluded={settings:{...defaults,q:50000,m:5,q5:150000,m5:3},liquid:false};
const scenarios=[
  [[0,1,2,3,4,5],[]],[[0,1,2,3,4,5],[1]],[[0,1,2,3,4,5],[2]],
  [[0,1,2,3,4,5],[1,2,3,4,5]],[[0,0,1,2],[1]],[[0,1,1,2],[2]],
  [[0,1,2,2,3],[3]],[[0,1,2,3,4],[3],()=>({build:true})],
  [[0,1,2,3],[2],()=>({pair:true})],
  [[0,1,2],[],d=>d?changed:{weak:true}],[[0,1,2],[2],d=>d?changed:{weak:true}],
  [[0,1,2],[],d=>d?excluded:{weak:true}],[[0,3,4],[]],[[0,3,4],[1]],
  [[0,1,2,3],[],d=>({spread:d===1?1:.02})],[[0,1,2,3],[2],d=>({spread:d===1?1:.02})]
];
function replay(minutes,restart=[],params=()=>({})){
  let journal=H.make();
  const accepted=minutes.map((d,i)=>{
    if(restart.includes(i))journal=H.make(journal.json());
    return journal.take(...snapshot(d,params(d)));
  });
  const raw=journal.json(),rows=JSON.parse(raw).rows;
  return {raw,rows,accepted,keys:rows.map(r=>[(r.T-T)/M,r.symbol,H.facts(r).wave])};
}
function browser(storage){
  const el={},document={hidden:false,addEventListener(){},createElement:()=>({click(){}}),
    getElementById:id=>el[id]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}}}};
  let file;
  const localStorage={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,v)};
  const ctx=vm.createContext({document,localStorage,AbortController,setInterval(){},setTimeout(){},
    Blob:class{constructor(content){file=content.join('')}},URL:{createObjectURL(){return 'blob:test'}}});
  for(const [,script] of read('Enot-Radar.html').matchAll(/<script>([\s\S]*?)<\/script>/g))
    vm.runInContext(script,ctx);
  return {el,download(){el.jsonLog.onclick();return file},step(d){
    const [snap,,,weak,liquid]=snapshot(d,d?changed:{weak:true});
    ctx.fixture={...snap,universe:['A0USDT'],local:snap.now,total:1,attempts:1,
      books:new Map([['A0USDT',{time:snap.now,bidPrice:99.99,askPrice:100.01}]])};
    const p=d?changed.settings:defaults;
    for(const k of Object.keys(p))el[k].value=String(p[k]);
    el.mode.value='all';el.weak.checked=weak;el.liquid.checked=liquid;
    vm.runInContext('snap=fixture;draw(true)',ctx);
  }};
}
function screen(restarts){
  const storage=new Map();
  let app=browser(storage);
  for(let d=0;d<6;d++){
    if(restarts.includes(d))app=browser(storage);
    app.step(d);
  }
  const raw=storage.get('enot-radar-history-1');
  assert.equal(app.download(),raw);
  assert.equal(app.el.eventCount.textContent,JSON.parse(raw).rows.length);
  return {raw,html:app.el.eventInfo.innerHTML,count:app.el.eventCount.textContent};
}
test('16 history paths match uninterrupted processing including acceptance and replay',()=>{
  const first=[0,'A0USDT','first'],again=d=>[d,'A0USDT','ongoing'];
  const special=new Map([
    [8,[[1,'A0USDT','first'],[0,'A0USDT','build']]],
    [9,[[1,'BUSDT','first'],first]],[12,[again(2),first]],
    [13,[again(3),first]],[14,[again(3),first]],
    [15,[again(2),first]],[16,[again(2),first]]
  ]);
  for(const [i,[minutes,reset,params]] of scenarios.entries()){
    const result=replay(minutes,reset,params);
    assert.deepEqual(result.keys,special.get(i+1)??[first],String(i+1));
    assert.deepEqual(result.accepted,minutes.map((d,k)=>!k||d>minutes[k-1]));
    assert.equal(result.raw,replay(minutes,[],params).raw);
  }
});
test('selection can exceed retention without displacing any of the original 120',()=>{
  for(const count of [120,131]){
    const result=replay([0,1,2],[1,2],()=>({count}));
    assert.equal(result.rows.length,120);
    assert.ok(result.rows.every((r,i)=>r.T===T&&r.symbol==='A'+i+'USDT'&&r.after.length===2));
    assert.equal(JSON.parse(result.raw).pass.waves.length,count);
    assert.equal(H.make(result.raw).json(),result.raw);
  }
});
test('empty selections, no new rows after follow-up, and true interruptions',()=>{
  const empty=H.make();
  empty.take(...snapshot(0,{spread:.3}));
  const after=H.make(empty.json());
  assert.equal(after.take(...snapshot(0)),false);
  assert.equal(after.take(...snapshot(1)),true);
  assert.equal(after.rows.length,1);
  const seq=Array.from({length:10},(_,i)=>i);
  const result=replay(seq,[6,7,8,9]);
  assert.equal(result.rows.length,1);
  assert.equal(result.rows[0].after.length,5);
  assert.equal(JSON.parse(result.raw).pass.T,T+9*M);
  const resumed=H.make(result.raw);
  assert.equal(resumed.take(...snapshot(8)),false);
  assert.equal(resumed.take(...snapshot(9)),false);
  assert.equal(resumed.take(...snapshot(11)),true);
  assert.equal(resumed.rows.length,2);
});
test('old files retain original rows, newest known close and no invented active set',()=>{
  for(const minutes of [[0],[0,1,2]]){
    const pack=JSON.parse(replay(minutes).raw);
    delete pack.pass;
    const old=JSON.stringify(pack),log=H.make(old);
    assert.equal(log.json(),old);
    assert.equal(log.take(...snapshot(minutes.at(-1))),false);
    assert.ok(log.take(...snapshot(minutes.at(-1)+1)));
    assert.equal(log.rows.length,minutes.length===1?1:2);
    assert.equal(H.make(log.json()).json(),log.json());
  }
});
test('bad pass data, duplicate keys and inconsistent same-minute signals fail closed',()=>{
  const {raw}=replay([0]);
  for(const edit of [
    p=>p.pass=null,p=>p.pass.T++,p=>p.pass.T-=M,p=>p.pass.seen++,
    p=>p.pass.waves=[],p=>p.pass.waves.push(p.pass.waves[0]),
    p=>p.pass.waves[0][1]='ongoing',p=>p.pass.waves.push(['BUSDT','other']),
    p=>p.pass.waves.push(['BTCUSDT','first']),p=>p.pass.waves.push(['<x>','first']),
    p=>p.pass.waves.push(['AUSDT','build',null])
  ]){
    const p=JSON.parse(raw);edit(p);
    assert.throws(()=>H.make(JSON.stringify(p)));
  }
  const later=JSON.parse(replay([0,1,2]).raw);
  later.pass=JSON.parse(raw).pass;
  assert.throws(()=>H.make(JSON.stringify(later)));
  const log=H.make(raw),args=snapshot(1);
  args[1][0].wave='wrong';
  assert.equal(log.take(...args),false);
  assert.equal(log.json(),raw);
});
test('every partition of a six-minute run preserves all frozen facts',()=>{
  const seq=[0,1,2,3,4,5],options=d=>d?changed:{weak:true};
  const whole=replay(seq,[],options),row=whole.rows[0];
  assert.deepEqual(row.p,defaults);
  assert.ok(row.liquidOnly&&row.weakOnly);
  assert.equal(row.seen,T+3000);
  const m=H.facts(row);
  assert.deepEqual([m.fast,m.hour,m.lag].map(x=>x.toFixed(2)),['0.02','0.03','-0.24']);
  assert.deepEqual(row.after,seq.slice(1).map(d=>({
    close:coin[94+d],btc:reference[94+d],volume:40000,seen:T+d*M+3000,passT:T+d*M
  })));
  for(let mask=0;mask<32;mask++)
    assert.equal(replay(seq,seq.slice(1).filter(i=>mask&(1<<(i-1))),options).raw,whole.raw);
});
test('assembled UI keeps original context, storage and downloaded JSON across reloads',()=>{
  const first=screen([]);
  assert.equal(first.count,1);
  assert.match(first.html,/0,02 \/ 0,03 \/ -0,24/);
  assert.match(first.html,/25,0 тыс.*3,0×/);
  assert.match(first.html,/Спред ≤ 0,050%/);
  for(const restarts of [[2],[1,2,3,4,5]])assert.deepEqual(screen(restarts),first);
});
test('a stale writer cannot replace a newer selection with no new episode',()=>{
  const storage=new Map(),a=browser(storage);
  a.step(0);
  const b=browser(storage);
  a.step(1);
  const current=storage.get('enot-radar-history-1');
  b.step(2);
  assert.equal(storage.get('enot-radar-history-1'),current);
  assert.match(b.el.storageNote.textContent,/другой вкладке/);
  assert.equal(JSON.parse(b.download()).pass.T,T+2*M);
});
