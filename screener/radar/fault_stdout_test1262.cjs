'use strict';
const A=require('node:assert/strict'), fs=require('node:fs'), os=require('node:os'),path=require('node:path'), net=require('node:net'),cp=require('node:child_process');
const realSpawn=cp.spawn; let active=[];
cp.spawn=function(file,args,opts){
 const child=realSpawn(file,args,opts);
 if(file==='python3'&&args.some(x=>x.endsWith('pipe_worker1260.py'))){
   let rec={bytes:0,lf:0,signal:null};active.push(rec);
   child.stdout.on('data',b=>{rec.bytes+=b.length;rec.lf+=b.filter(x=>x===10).length});
   child.on('exit',(code,signal)=>rec.signal=signal);
 }
 return child;
};
const {PipeOwner}=require('./pipe_client1260.cjs');
const python=cp.spawnSync('which',['python3'],{encoding:'utf8'}).stdout.trim();
function py(code,...args){const r=cp.spawnSync(python,['-B','-c',code,...args],{cwd:__dirname,encoding:'utf8'});A.equal(r.status,0,r.stderr);return r.stdout}
function rows(g){return JSON.parse(py('import sys,sqlite3,json; d=sqlite3.connect(sys.argv[1]); print(json.dumps(d.execute("select seq,kind,reason,digest from events order by seq").fetchall()))',path.join(g,'gate.sqlite')))}
async function test(mode){
 let previous=process.env.PATH,root=fs.mkdtempSync(path.join(os.tmpdir(),'fault1262-')),g=path.join(root,'g'),bin=path.join(root,'bin'),mark=path.join(root,'mark.json');
 fs.mkdirSync(bin);py('import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',g);
 // Trusted wrapper of our own process, no shell in W; this executable is scoped to temporary PATH.
 fs.writeFileSync(path.join(bin,'python3'),`#!/bin/sh\nexec "${python}" -B -u "${path.join(__dirname,'fault_stdout1262.py')}" "$3" "$4" "$5"\n`,{mode:0o700});
 let hits=0, owners=[],sockets=new Set();active=[];
 const server=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let q='';
  s.on('data',b=>{q+=b.toString();if(!q.includes('\r\n\r\n'))return;s.removeAllListeners('data');A.ok(q.startsWith('GET /fixture HTTP/1.1\r\n'));
   const body=JSON.stringify({serverTime:++hits});s.end(`HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: ${Buffer.byteLength(body)}\r\nConnection: close\r\n\r\n${body}`);
  });
 });
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 try{
  process.env.PATH=bin+':'+previous;process.env.ENOT_TEST_MODE=mode;process.env.ENOT_TEST_MARK=mark;
  const a=new PipeOwner(g,server.address().port);owners.push(a); const handle=a.setContext(17,'SYNUSDT'); let published=0;
  if(mode==='control'){const v=await handle.read('time');handle.publish(v,()=>published++);A.equal(v.serverTime,1)}
  else{await A.rejects(handle.read('time'),/worker-closed/);A.throws(()=>handle.publish(1,()=>published++),/stale-context/);await A.rejects(handle.read('time'),/stale-context/)}
  const m=JSON.parse(fs.readFileSync(mark));let observed=rows(g);A.deepEqual(observed,m.rows);A.equal(hits,1);A.equal(active.length,1);
  const rec={...active[0]};
  if(mode==='zero')A.equal(rec.bytes,0);
  if(mode==='partial')A.ok(rec.bytes>0&&rec.bytes<m.planned_bytes);
  if(mode!=='control'){A.equal(rec.signal,'SIGKILL');A.equal(rec.lf,0);A.equal(published,0)}
  else{A.equal(rec.lf,1);A.equal(published,1);A.equal(rec.bytes,m.planned_bytes+1)}
  await new Promise(r=>setTimeout(r,4700));A.equal(hits,1);A.equal(active.length,1);A.deepEqual(rows(g),observed);
  a.close();process.env.PATH=previous;
  const b=new PipeOwner(g,server.address().port);owners.push(b);const h=b.setContext(17,'SYNUSDT');
  A.equal((await h.read('time')).serverTime,2);A.equal(hits,2);A.equal(rows(g).at(-1)[0],4);
  A.throws(()=>handle.publish(2,()=>published++),/stale-context/);
  console.log(JSON.stringify({mode,wire:rec,oldPublishes:published,first:true,getCount:hits,rowsBeforeNew:observed,rowsAfterNew:rows(g)}));
 }finally{process.env.PATH=previous;delete process.env.ENOT_TEST_MODE;delete process.env.ENOT_TEST_MARK;owners.forEach(o=>o.close());sockets.forEach(s=>s.destroy());await new Promise(r=>server.close(r));fs.rmSync(root,{recursive:true,force:true})}
}
(async()=>{for(let i=0;i<3;i++)for(const mode of ['zero','partial','control'])await test(mode);console.log('PASS 9/9 explicit IPC failure/control, exact W, independent witness')})().catch(e=>{console.error(e);process.exitCode=1});
