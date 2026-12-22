'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const Tape=require('./model'),start=require('./feed');
const html=fs.readFileSync(process.argv[2],'utf8');
const data=JSON.parse(html.split('\nmountFlow(').at(-1).split(');\n</script>')[0]);
const read=(i,n=60,s='ETHUSDT',d=data)=>Tape.archive(d,s,i,n);
const eth=read(1050);
assert.equal(eth.delta,-189737768.38005);assert.equal(eth.candle,-189731850.13597);
assert.equal(eth.discrepancy,-5918.24408);assert.equal(eth.last.t,eth.time-300000);
assert.equal(eth.last.v,1644218.061);assert.equal(eth.last.received,null);
assert.equal(read(1051).last.v,1611000.376);
assert.equal(read(1050,5).delta,-171302511.08385);
assert.equal(read(1050,60,'BTCUSDT').last.v,84905.547);
assert.equal(read(1).complete,false);assert.equal(read(1).change,null);
let checks=0;
for(const [symbol,m] of Object.entries(data.markets)){
  assert.equal(m.rows.length,1440);assert.equal(m.oi.length,288);
  for(let end=1;end<=1440;end++){
    const span=[5,15,60][end%3],v=read(end,span,symbol);
    assert(v.bars.every(r=>r.t+60000<=v.time&&r.l<=r.o&&r.c<=r.h));
    assert(v.oi.every(x=>x.t<v.time));
    assert(v.prints.every(p=>p.t<v.time&&p.t>=v.time-60000));
    assert(v.large.every(p=>p.t<v.time&&p.t>=v.time-v.span*60000));
    assert(v.last.t===v.time-((end-1)%5+1)*60000);
    assert.equal(v.complete,end>=span);
    if(end%30===0){
      const d={start:data.start,markets:{[symbol]:{rows:m.rows.slice(0,end),oi:m.oi.filter(x=>x[0]<v.time)}}};
      assert.deepEqual(v,read(end,span,symbol,d));
    }
    checks++;
  }
}
const broken=structuredClone(data);broken.markets.ETHUSDT.oi.splice(209,1);assert.equal(read(1050,15,'ETHUSDT',broken).last,null);
const s=Tape.session('ETHUSDT'),now=Date.now();
const msg=(a,m=false)=>({e:'aggTrade',s:'ETHUSDT',T:now-200,E:now-100,p:'2000.2',q:'2',m,a});
s.trade(msg(1),now);s.trade(msg(1),now);s.trade(msg(3,true),now);
assert.equal(s.frame(now).gaps,1);assert.equal(s.frame(now).delta,0);assert.equal(s.frame(now).count,2);
assert.throws(()=>s.trade({...msg(4),p:'nan'},now));
assert.throws(()=>s.trade({...msg(4),s:'BTCUSDT'},now));
s.interest({symbol:'ETHUSDT',time:now-500,openInterest:'100'},now);
assert.equal(s.frame(now).change,null);
assert(s.frame(now+50000).staleOI&&s.frame(now+50000).stale);
assert.equal(s.frame(now+70000).delta,null);
assert.throws(()=>Tape.session('bad'));
let socket,signal;
const client=start('ETHUSDT',{WebSocket:class {constructor(url){socket=this;assert.equal(url,'wss://fstream.binance.com/market/ws/ethusdt@aggTrade')}close(){this.closed=true}},
fetch:(url,options)=>{assert.equal(options.credentials,'omit');signal=options.signal;return new Promise(()=>{})}},Tape);
socket.onmessage({data:JSON.stringify(msg(1))});assert.equal(client.frame().count,1);
client.close();assert(socket.closed&&signal.aborted);
socket.onmessage({data:JSON.stringify(msg(2))});assert.equal(client.frame().count,1);
console.log('OK · archive cutoffs',checks,'· OI before T · missing data · duplicate, stale and disconnected streams');
