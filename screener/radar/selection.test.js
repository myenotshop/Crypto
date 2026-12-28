'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const read=file=>fs.readFileSync(path.join(__dirname,file),'utf8');
const T=1800000000000,M=60000,key='enot-paper-v1';
function pair(name,slope,cash=30000,spread=.01,age=0){
  const closes=Array.from({length:95},(_,i)=>100+slope*Math.max(i-79,0));
  return {symbol:name+'USDT',closes,cash,spread,age};
}
function page(coins,store=new Map(),now=T+2000){
  let blob;
  class Clock extends Date{static now(){return now}}
  const el={},document={hidden:false,addEventListener(){},createElement:()=>({click(){}}),
    getElementById:id=>el[id]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}}}};
  const localStorage={getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v)};
  const fetch=async address=>{
    const url=new URL(address);
    const route=url.pathname.split('/').at(-1);
    let result;
    if(route==='time')result={serverTime:now};
    else if(route==='exchangeInfo')result={symbols:coins.map(({symbol})=>({symbol,status:'TRADING',
      contractType:'PERPETUAL',quoteAsset:'USDT',underlyingType:'COIN'}))};
    else if(route==='bookTicker')result=coins.map(c=>({symbol:c.symbol,bidPrice:100-c.spread/2,
      askPrice:100+c.spread/2,time:now-c.age}));
    else if(route==='klines'){
      const symbol=url.searchParams.get('symbol'),end=+url.searchParams.get('endTime')+1;
      const row=symbol==='BTCUSDT'?pair('BTC',.2):coins.find(c=>c.symbol===symbol);
      result=row.closes.map((price,i)=>{
        const open=end+(i-95)*M;
        return [open,0,0,0,String(price),'1',open+M-1,String(row.cash)];
      });
    }else throw Error('unexpected request');
    return {status:200,ok:true,json:async()=>result};
  };
  const ctx=vm.createContext({document,Date:Clock,fetch,AbortController,localStorage,
    setInterval(){},setTimeout(fn,ms){if(ms<=100){now+=ms;fn()}},clearTimeout(){},
    Blob:class{constructor(content){blob=content.join('')}},URL:class extends URL{
      static createObjectURL(){return 'blob:test'} static revokeObjectURL(){}
    }});
  const evaluate=code=>vm.runInContext(code,ctx);
  for(const [,script] of read('Enot-Radar.html').matchAll(/<script>([\s\S]*?)<\/script>/g))evaluate(script);
  evaluate("for(const k of Object.keys(fields))$(k).value=fields[k][1]");
  el.mode.value='moving';el.sort.value='swingScore';el.liquid.checked=true;
  return {el,store,scan(d=0){now=T+d*M+2000;return evaluate('scan(new AbortController().signal)')},
    first(){return el.rows.innerHTML.match(/data-pin="([^"]+)"/)?.[1]},
    file(id){el[id].onclick();return blob},journal(){return JSON.parse(store.get(key))},
    set(id,v){el[id][typeof v==='boolean'?'checked':'value']=v;el[id].oninput()}};
}
function csv(page){
  const [header,...lines]=page.file('save').split('\r\n').map(s=>s.split(','));
  return lines.map(a=>Object.fromEntries(header.map((k,i)=>[k,a[i]])));
}
function candidates(rows){
  return rows.filter(r=>r.moving==='true'&&['up','down'].includes(r.regime)&&
    r.spread!==''&&Number(r.spread)<=.05).sort((x,y)=>y.score-x.score||(x.symbol<y.symbol?-1:1));
}
const tie=()=>[pair('AAA',.6,30000,.04),pair('ZZZ',-.7,60000)];
const clear=()=>[pair('AAA',.6,30000,.04),pair('ZZZ',-.14,60000)];
const extra='enot-paper-selection-v1';
const proof=p=>JSON.parse(p.file('selectionFile'));
test('same v1 ledger distinguishes tied opposite directions from outright winner in selection file',async()=>{
  const a=page(tie()),b=page(clear());
  await a.scan();await b.scan();
  assert.equal(a.file('paperFile'),b.file('paperFile'));
  assert.equal(a.first(),'ZZZUSDT');assert.equal(b.first(),'AAAUSDT');
  for(const [p,ties] of [[a,2],[b,1]]){
    const db=proof(p),r=db.records[0],plan=p.journal().log[0];
    assert.equal(db.training_eligible,false);assert.equal(r.ties,ties);
    assert.equal(r.T,plan.T);assert.equal(r.now,plan.now);assert.equal(r.eligible,2);
    assert.deepEqual(r.top.map(x=>x.side),[1,-1]);
    assert.deepEqual(r.top.map(x=>x.score),[7.5,ties===2?7.5:3.849093268831505]);
    assert.equal(p.file('selectionFile'),p.store.get(extra));
    const loaded=page([],p.store);
    assert.equal(loaded.el.paperRows.innerHTML,p.el.paperRows.innerHTML);
    assert.deepEqual(proof(loaded),db);
  }
  assert.match(a.el.paperRows.innerHTML,/Равных лидеров 2/);
  assert.match(b.el.paperRows.innerHTML,/Выше остальных/);
});
test('controls before and after selection cannot rewrite it, CSV has its own spread threshold',async()=>{
  const coins=clear().concat(pair('WIDE',.8,120000,.08),pair('OLD',.8,150000,.01,6000),pair('FLAT',0));
  for(const before of [true,false]){
    const p=page(coins);if(before)p.set('sp','.03');await p.scan();
    const original=p.file('selectionFile'),journal=p.file('paperFile'),item=proof(p).records[0];
    assert.equal(item.eligible,2);
    for(const [id,v] of [['sp','.03'],['weak',true],['weak',false],['sp','.1'],['liquid',false],
      ['mode','down'],['sort','cash'],['find','ZZZ']]){
      p.set(id,v);
      const rows=csv(p),pool=candidates(rows);
      assert.equal(rows.length,5);
      assert.equal(pool[0].symbol,'AAAUSDT');
      assert.equal(+pool[0].tableSpreadLimit,+p.el.sp.value);
      assert.equal(pool[0].paperRule,proof(p).rule);
      assert.equal(Date.parse(pool[0].end_utc),item.T);
      assert.equal(Date.parse(pool[0].book_check_utc),item.now);
      assert.equal(p.file('selectionFile'),original);
      assert.equal(p.file('paperFile'),journal);
    }
  }
});
test('top three, total ties, and deterministic order independent of input order',async()=>{
  const coins=tie().concat(pair('CCC',-.8),pair('BBB',.8));
  for(const order of [coins,coins.slice().reverse()]){
    const p=page(order);await p.scan();const item=proof(p).records[0];
    assert.equal(item.ties,4);assert.equal(item.eligible,4);
    assert.deepEqual(item.top.map(x=>x.symbol),['AAAUSDT','BBBUSDT','CCCUSDT']);
  }
});
test('a later scan, entry and settlement never revise the first selection',async()=>{
  const coins=tie(),p=page(coins);await p.scan();
  const first=proof(p).records[0];
  coins[1]=pair('ZZZ',-.14);
  for(const d of [1,2,5]){
    await p.scan(d);
    const db=proof(p);
    assert.deepEqual(db.records[0],first);
    assert.equal(db.records.length,d===5?2:1);
  }
  assert.equal(p.journal().log[0].status,'closed');
  assert.equal(proof(p).records[1].ties,1);
  assert.deepEqual(proof(page([],p.store,T+6*M)),proof(p));
});
test('missing, damaged or foreign selection never invalidates the journal or inserts markup',async()=>{
  const p=page(tie());await p.scan();
  const stored=p.store.get(key);
  for(const edit of [x=>x.T+=M,x=>x.now++,x=>x.top.reverse(),x=>x.ties=1,
    x=>x.top[1].symbol='<img>',x=>x.top[1].symbol=x.top[0].symbol,
    x=>x.top[0].score=1,x=>x.top[1].spread=.1,x=>x.extra=true]){
    const bad=proof(p);edit(bad.records[0]);
    const storage=new Map(p.store);storage.set(extra,JSON.stringify(bad));
    const q=page([],storage);
    assert.match(q.el.selectionWarning.textContent,/сверить/);
    assert.equal(q.file('paperFile'),stored);
    assert.equal(q.el.selectionFile.disabled,true);
    assert.match(q.el.paperRows.innerHTML,/не сохранён/);
    assert.doesNotMatch(q.el.paperRows.innerHTML,/img/);
  }
  p.store.delete(extra);
  const older=page([],p.store);
  assert.equal(older.el.selectionFile.disabled,true);
  assert.equal(older.file('paperFile'),stored);
});
test('no phantom choice for skip or interrupted secondary storage',async()=>{
  const none=page([pair('FLAT',0)]);await none.scan();
  assert.equal(none.el.selectionFile.disabled,true);
  const p=page([pair('ONE',.6)]);p.store.set(extra,'another tab');await p.scan();
  assert.equal(p.store.get(extra),'another tab');
  assert.match(p.el.selectionWarning.textContent,/не сохранены/);
  assert.equal(p.journal().log[0].symbol,'ONEUSDT');
  assert.match(p.el.paperRows.innerHTML,/Единственный кандидат/);
  assert.equal(proof(p).records[0].eligible,1);
});
