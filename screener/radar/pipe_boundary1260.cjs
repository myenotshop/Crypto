'use strict';
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net');
const {spawnSync}=require('node:child_process'),{PipeOwner}=require('./pipe_client1260.cjs');
const CAP=262144;
async function fixture(data,test){
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'pipe1260-bound-')),gate=path.join(root,'g');
  const p=spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname,encoding:'utf8'});A.equal(p.status,0,p.stderr);
  let hits=0;const clients=new Set();
  const srv=net.createServer(s=>{
    clients.add(s);s.on('error',()=>{});s.on('close',()=>clients.delete(s));let q='';
    s.on('data',b=>{q+=b.toString();if(!q.includes('\r\n\r\n'))return;
      s.removeAllListeners('data');hits++;A.ok(q.startsWith('GET /fixture HTTP/1.1\r\n'));
      s.end(Buffer.concat([Buffer.from(`HTTP/1.1 200 X\r\nContent-Type: application/json\r\nContent-Length: ${data.length}\r\nConnection: close\r\n\r\n`),data]));
    });
  });
  await new Promise(r=>srv.listen(0,'127.0.0.1',r));const o=new PipeOwner(gate,srv.address().port);
  try{await test(o,()=>hits)}
  finally{o.close();clients.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(root,{recursive:true,force:true})}
}
(async()=>{
  await fixture(Buffer.from('[]'+' '.repeat(CAP-2)),async(o,hits)=>{
    const b=o.setContext(Number.MAX_SAFE_INTEGER,'A'.repeat(24)+'USDT');
    const v=await b.read('time');A.deepEqual(v,[]);A.equal(hits(),1);
    console.log('PASS exact V body cap 262144, max safe generation/max symbol, real pipe partial chunks assembled, one GET');
  });
  await fixture(Buffer.from('[]'+' '.repeat(CAP-1)),async(o,hits)=>{
    const b=o.setContext(0,'SYNUSDT');await A.rejects(b.read('time'),/body-too-large/);
    await A.rejects(b.read('time'),/unknown:transport-opaque/);A.equal(hits(),1);
    console.log('PASS cap+1 refuses body and unknown sticky, one GET');
  });
  await fixture(Buffer.from('{"serverTime":1}'),async(o,hits)=>{
    const b=o.setContext(0,'SYNUSDT');
    for(const bad of ['https://example.invalid','/fixture','klines?symbol=OTHERUSDT&interval=1m&limit=151','klines?symbol=SYNUSDT&interval=5m&limit=151','time\n','time?now=1'])
      await A.rejects(b.read(bad),/unsupported-fixture-path/);
    for(const [gen,sym,it] of [[-1,'SYNUSDT','1m'],[2**53,'SYNUSDT','1m'],[0,'synusdt','1m'],[0,'SYNUSDT','5m'],[0,'A'.repeat(25)+'USDT','1m'],[0,'SYNUSDT\n','1m']])
      A.throws(()=>o.setContext(gen,sym,it),/invalid-context/);
    A.equal(hits(),0);
    A.deepEqual(await b.read('time'),{serverTime:1});A.equal(hits(),1);
    console.log('PASS 6 path and 6 context preflight denials, zero GET; previously valid capability still works');
  });
  console.log('PASS 3/3 boundary families');
})().catch(e=>{console.error(e);process.exitCode=1});
