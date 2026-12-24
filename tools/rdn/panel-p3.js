'use strict';
// Loopback-only demonstrator. Own disposable SQLite store, no credentials,
// network feeds, exchange adapters or automatic return to trading.
const http=require('node:http'),fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {open}=require('./auto-a'),{sample}=require('./auto-case'),{send,stages}=require('./p3-case'),L=require('./ledger');
const account='demo-p3',permit='offline-1';
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-p3-')),file=path.join(dir,'simulation.sqlite');
const db=open(file,{simulatedRetry:'A1',verifyFirst:true});
const x=sample({account,permit,symbol:'BTCUSDT',entry:93893000000,partial:93893000000,late:0});
db.enroll(x.binding,x.plan);
const start=stages(x).protected;
let incident=false,dispatch=false;
function state(){
  const log=incident?x.log:start;
  const report=L.report(L.restore(log,x.plan)),s=db.controlState(account);
  return {...s,incident,dispatch,position:dispatch?null:report.position,covered:report.protected};
}
function loss(){
  if(incident)return;
  if(!db.observe(permit,0,x.log,x.scope,x.packets))throw Error('missing observation');
  incident=true;
  const a=db.claim(x.request);
  if(a.decision==='simulate_once')dispatch=send(db,x,a).decision==='simulate_dispatch';
}
const html=fs.readFileSync(path.join(__dirname,'panel-p3.html'));
let host;
const server=http.createServer((req,res)=>{
  function answer(code,value){
    res.writeHead(code,{'Content-Type':Buffer.isBuffer(value)?'text/html; charset=utf-8':'application/json',
      'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
      'Content-Security-Policy':"default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"});
    res.end(Buffer.isBuffer(value)?value:JSON.stringify(value));
  }
  try{
    if(req.headers.host!==host)return answer(403,{});
    if(req.method==='GET'&&req.url==='/')return answer(200,html);
    if(req.method==='GET'&&req.url==='/state')return answer(200,state());
    if(req.method!=='POST'||req.headers.origin!=='http://'+host||req.headers['x-enot']!=='simulation')return answer(403,{});
    if(req.url==='/loss')loss();
    else if(['/pause','/takeover'].includes(req.url)){
      const result=db.control(account,req.url.slice(1));
      if(!result.saved)return answer(409,state());
    }else return answer(404,{});
    answer(200,state());
  }catch{return answer(500,{error:'unconfirmed'});}
});
server.listen(0,'127.0.0.1',()=>{host='127.0.0.1:'+server.address().port;console.log('http://'+host);});
process.on('exit',()=>{db.close();fs.rmSync(dir,{recursive:true,force:true});});
for(const sig of ['SIGINT','SIGTERM'])process.once(sig,()=>process.exit(0));
