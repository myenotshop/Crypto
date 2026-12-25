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
function pathOf(start,scale){
  const values=[start];
  while(values.length<205)values.push(+(values.at(-1)*(1+draw()*scale)).toFixed(8));
  return values;
}
const btc=pathOf(100000,.001),alt=pathOf(10,.002);
function sample(d,{delay=3000,calm=false,missing=false,revised=false}={}){
  const end=T+d*M;
  const volume=[16000,18000,12000,...(calm?[]:[60000,40000,40000,40000])];
  function series(c){
    return R.series(Array.from({length:95},(_,i)=>{
      const open=end+(i-95)*M,j=i+d;
      const close=revised&&c===alt&&j===94?123:c[j];
      return [open,0,0,0,String(close),'1',open+M-1,String(volume[j-93]??10000)];
    }),end);
  }
  const a=series(alt),b=series(btc),symbol='AUSDT';
  const data=d?[]:[{...R.analyze(a,b,defaults),symbol,spread:.02,ok:true}];
  return [{T:end,now:end+delay,btc:b,res:missing?[]:[[symbol,a]]},data,defaults,false,true];
}
function replay(steps,options={}){
  const j=H.make();
  for(const d of [0,...steps])assert.ok(j.take(...sample(d,options[d])));
  assert.equal(j.rows.length,1);
  return {row:j.rows[0],raw:j.json(),facts:H.facts(j.rows[0])};
}
const paths=[[1,2,3,4,5],[5],[94],[95],[1,95],[1,96],[1,2,5],[1,3,4,5]];
function browser(storage){
  const el={},document={hidden:false,addEventListener(){},createElement:()=>({click(){}}),
    getElementById:id=>el[id]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}}}};
  let file;
  const localStorage={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,v)};
  const ctx=vm.createContext({document,localStorage,AbortController,setInterval(){},setTimeout(){},
    Blob:class{constructor(content){file=content.join('')}},URL:{createObjectURL(){return 'blob:test'}}});
  for(const [,script] of read('Enot-Radar.html').matchAll(/<script>([\s\S]*?)<\/script>/g))
    vm.runInContext(script,ctx);
  const history=vm.runInContext('historyUI',ctx);
  return {el,record:(...args)=>history.record(...args),download(){el.jsonLog.onclick();return file},
    async open(raw){await el.logFile.onchange({target:{files:[{size:raw.length,text:async()=>raw}]}})}};
}
async function screen(steps,options={}){
  const storage=new Map(),ui=browser(storage);
  for(const d of [0,...steps])ui.record(...sample(d,options[d]));
  const raw=ui.download();
  assert.equal(raw,storage.get('enot-radar-history-1'));
  const archive=browser(new Map());
  await archive.open(raw);
  assert.equal(archive.el.logSource.textContent,'Архив JSON');
  for(const k of ['events','eventInfo'])assert.equal(archive.el[k].innerHTML,ui.el[k].innerHTML);
  return {html:ui.el.eventInfo.innerHTML,list:ui.el.events.innerHTML};
}
test('A-H: first availability and gap boundaries, including archive round trip',async()=>{
  const seconds=[123,303,5643,null,5703,null,123,183];
  for(const [i,steps] of paths.entries()){
    const {row,raw,facts:m}=replay(steps),expected=seconds[i];
    const {html,list}=await screen(steps);
    assert.equal(H.make(raw).json(),raw);
    assert.equal(m.wave,'build');
    assert.equal(row.after.length,[5,5,5,0,5,1,5,5][i]);
    if(expected===null){
      assert.equal(m.outcome,null);
      assert.equal(row.issue,'gap');
      assert.equal(row.issueSeen,T+steps.at(-1)*M+3000);
      assert.match(html,/Обнаружено к/);
      assert.doesNotMatch(html,/Исход известен|задним числом/);
      continue;
    }
    assert.equal(m.burst,2);
    assert.equal(m.outcome.closeAt,T+2*M);
    assert.equal(m.outcome.seen,T+expected*1000);
    assert.equal(m.outcome.late,expected>=180);
    assert.equal(list.includes('задним числом'),expected>=180);
    assert.match(html,/Исход известен к/);
    assert.equal((html.match(/<circle /g)||[]).length,[0,4,5,0,4,0,2,1][i]);
    assert.equal((html.match(/Срез прохода /g)||[]).length,5);
    for(const [j,a] of row.after.entries()){
      const cut=steps.find(d=>d>j);
      assert.equal(a.passT,T+cut*M);
      assert.equal(a.seen,T+cut*M+3000);
    }
  }
});
test('absence requires three observations, missing symbol cannot supply an outcome',async()=>{
  const options=Object.fromEntries([1,2,3,4,5].map(i=>[i,{calm:true}]));
  for(const d of [[],[1],[1,2]]){
    assert.equal(replay(d,options).facts.outcome,null);
    assert.doesNotMatch((await screen(d,options)).html,/Исход известен/);
  }
  const m=replay([5],options).facts;
  assert.equal(m.burst,0);assert.equal(m.outcome.closeAt,T+3*M);
  assert.equal(m.outcome.seen,T+5*M+3000);
  assert.match((await screen([5],options)).list,/без всплеска · задним числом/);
  assert.equal(replay([1,2,3,5],options).facts.outcome.late,false);
  assert.equal(replay([5],{5:{missing:true}}).facts.outcome,null);
});
test('late is inclusive at 60 seconds and is independent of later arrivals',async()=>{
  for(const delay of [59999,60000,80000,90000]){
    const opts={2:{delay}},m=replay([1,2,5],opts).facts;
    assert.equal(m.outcome.late,delay>=60000);
    assert.equal(m.outcome.seen,T+2*M+delay);
    const {html}=await screen([1,2,5],opts);
    assert.equal(html.includes('задним числом'),delay>=60000);
    assert.ok(html.includes(delay===59999?'59,999 с':'1 мин '+(delay-60000)/1000+' с'));
  }
});
test('same clock, different pass, plus legacy data without a known pass',async()=>{
  const a=replay([5],{5:{delay:80000}}),b=replay([6],{6:{delay:20000}});
  assert.equal(a.row.after[4].seen,b.row.after[4].seen);
  assert.notEqual(a.row.after[4].passT,b.row.after[4].passT);
  const old=JSON.parse(a.raw);delete old.pass;
  for(const point of old.rows[0].after)delete point.passT;
  old.rows[0].after[0].seen+=1000;
  const raw=JSON.stringify(old),log=H.make(raw);
  assert.equal(log.json(),raw);
  assert.equal(H.facts(log.rows[0]).outcome.seen,T+5*M+81000);
  const ui=browser(new Map());await ui.open(raw);
  assert.match(ui.el.eventInfo.innerHTML,/Срез прохода неизвестен/);
});
test('revision is dated once and does not replace the preceding facts',async()=>{
  const before=replay([1,2]),opts={3:{revised:true}},after=replay([1,2,3,4],opts);
  assert.equal(after.row.issue,'revised');
  assert.equal(after.row.issueSeen,T+3*M+3000);
  assert.deepEqual(after.facts.outcome,before.facts.outcome);
  assert.equal(H.make(after.raw).json(),after.raw);
  assert.match((await screen([1,2,3,4],opts)).list,/пересмотр свечей/);
  assert.equal(replay([1,3],opts).facts.outcome,null);
});
test('incoherent pass stamps cannot be read as evidence',()=>{
  for(const mutate of [r=>r.after[0].passT++,r=>r.after[0].passT=T,
    r=>r.after[1].seen++,r=>r.after[2].passT-=M,r=>r.issueSeen=T+M]){
    const pack=JSON.parse(replay([5]).raw);
    mutate(pack.rows[0]);
    assert.throws(()=>H.make(JSON.stringify(pack)));
  }
});
