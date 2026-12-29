// node restart-check.cjs path/to/Enot.html, Node 22+. Одноразовый каталог, HTTP только на loopback.
// Проверяет логику установленного HTML. Хранилище, Web Locks и биржа имитированы.
// Не запускать на чужих HTML. Отрицательный контроль — прежняя версия без проверки полноты ставок.
'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),http=require('node:http');
const html=fs.readFileSync(process.argv[2],'utf8');
assert(['242d66dc6c7939bb7900b247cc81d5160e39cc59bb860756a62afbb8f5996742',
        'b9aa6bedddd9448f74b131d13f5946f69647c046140215e07840934fe5940072']
        .includes(require('node:crypto').createHash('sha256').update(html).digest('hex')));
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-test-'));
const H=3600000,T=50000*H,noop=()=>{},key='enot-trial-v1',engine=html.match(/ENGINE='([a-f0-9]+)'/)[1];
const elem=()=>({dataset:{},append:noop,addEventListener:noop,replaceChildren:noop,setAttribute:noop});
const server=http.createServer((req,res)=>{if(req.url!='/Enot.html'){res.writeHead(404);return res.end()}res.end(html)});
let port=0;
const up=()=>new Promise((resolve,reject)=>{
 server.once('error',reject);
 server.listen(port,'127.0.0.1',()=>{server.off('error',reject);port=server.address().port;resolve()});
});
const down=()=>new Promise(resolve=>{server.close(resolve);server.closeAllConnections()});
const load=async()=>await (await fetch('http://127.0.0.1:'+port+'/Enot.html',{headers:{connection:'close'}})).text();
async function run(d){
 const position={d,t:T-4*H,entry:100,stop:100-d*5,target:100+d*10,risk:5,qty:1};
 const saved=JSON.stringify({v:1,engine,symbol:'BTCUSDT',tf:'1h',since:T-6*H,state:{cursor:T,equity:1000,pos:position,plan:null},events:[{type:'enter',...position,seen:T-3*H,intime:false}]});
 const disk=path.join(dir,'journal-'+d),read=()=>fs.readFileSync(disk,'utf8');fs.writeFileSync(disk,saved);
 let writes=0;
 async function start(mode){
  const page=await load();assert.equal(page,html);
  const blocks=Array.from(page.matchAll(/<script>([\s\S]*?)<\/script>/g),m=>m[1]);
  const code=blocks.filter(b=>/^\s*['"]use strict['"]/.test(b)&&(/const (Market|Trade)=\(\(\)=>/.test(b)||b.includes("KEY='enot-trial-v1'")));
  assert.equal(code.length,3);
  const elements={},now=T+6*H+500;
  async function get(p){
   if(p==='time')return {serverTime:now};
   if(mode==='offline')throw TypeError();
   const q=new URLSearchParams(p.split('?')[1]),out=[];
   if(p.startsWith('fundingRate?'))return (mode==='rates'?[-4]:[-4,4]).map(i=>({symbol:'BTCUSDT',fundingTime:T+i*H,fundingRate:'0'}));
   assert(p.startsWith('klines?'));
   for(let i=(+q.get('startTime')-T)/H;i<=6&&out.length<1000;i++){
    if(mode==='gap'&&i===3)continue;
    const t=T+i*H,x=100+d*(i===3?-6:i===4?11:0);out.push([t,100,Math.max(101,x),Math.min(99,x),100,1,t+H-1,1,10]);
   }return out;
  }
  vm.runInNewContext(code.join('\n'),{get,navigator:{locks:{request:(_,opts,cb)=>cb(mode==='duplicate'?null:{})}},
   document:{getElementById:id=>elements[id]??=elem(),createElement:elem,addEventListener:noop},
   localStorage:{getItem:k=>k===key?read():null,setItem:(k,v)=>{assert.equal(k,key);if(mode==='full')throw Error('quota');writes++;fs.writeFileSync(disk,v)}},
   LightweightCharts:{createSeriesMarkers:()=>({setMarkers:noop})},EnotChart:{clock:String,stamp:String,money:String,fresh:()=>()=>{},onDraw:noop},
   ResizeObserver:class{observe(){}},AbortController,Date:class extends Date{static now(){return now}},setTimeout:noop,clearTimeout:noop,console,URLSearchParams},{timeout:2000});
  await new Promise(r=>setImmediate(r));
  if(mode==='full')assert.match(elements.trFeed?.textContent,/не сохранился/);
  if(mode==='rates')assert.match(elements.trFeed?.textContent,/ставки финансирования/);
  return elements.trFeed?.dataset.state;
 }
 await up();await start('offline');assert.equal(read(),saved);await down();
 await assert.rejects(load(),e=>e.cause?.code==='ECONNREFUSED');assert.equal(read(),saved);await up();
 for(const mode of ['offline','gap','rates','full','duplicate']){const status=await start(mode);if(mode!=='duplicate')assert.equal(status,'lost',mode);assert.equal(read(),saved);assert.equal(writes,0)}
 assert.equal(await start('live'),'live');const after=read(),j=JSON.parse(after);
 assert.equal(j.state.cursor,T+5*H);assert.equal(j.state.pos,null);assert.deepEqual(j.events[0],JSON.parse(saved).events[0]);
 const closed=j.events.filter(e=>e.type==='exit');assert.equal(closed.length,1);assert.equal(closed[0].bar,T+3*H);assert.equal(closed[0].why,'stop');assert.equal(closed[0].intime,false);
 assert(Math.abs(j.state.equity-(995-.0007*(100+position.stop)))<1e-7);
 await down();await up();assert.equal(await start('live'),'live');assert.equal(read(),after);assert.equal(writes,1);await down();
 console.log(d,'OK, one write, one exit, recovered 5 bars, identical after restart');
}
(async()=>{for(const d of [1,-1])await run(d)})().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{if(server.listening)await down();fs.rmSync(dir,{recursive:true,force:true})});
