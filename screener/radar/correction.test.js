'use strict';
// Real fixture endpoints and form callbacks, simulated DOM and shared storage.
const {test}=require('node:test'), A=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),vm=require('node:vm');
const crypto=require('node:crypto'),{spawn,execFileSync}=require('node:child_process');
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function until(ok){
 for(let i=0;i<150;i++){if(ok())return;await wait(20)}
 throw Error('fixture timeout');
}
function scenario(name,run){test(name,async t=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-correction-'));
 const proc=spawn('python3',['-B',path.resolve(__dirname,'../../tools/brain02/integration_app.py'),
   path.join(dir,'ledger.sqlite'),__dirname,'--port','0'],{stdio:['ignore','pipe','inherit']});
 t.after(()=>{proc.kill();fs.rmSync(dir,{recursive:true,force:true})});
 const url=await new Promise((ok,no)=>{proc.stdout.once('data',d=>ok(String(d).trim()));proc.once('error',no);proc.once('exit',no)});
 A.match(url,/^http:\/\/127\.0\.0\.1:\d+$/);
 const sources=await Promise.all(['bridge_client.cjs','transport.cjs','outbox.cjs','bridge_form.js']
  .map(async f=>(await fetch(url+'/'+f)).text()));
 const page=await (await fetch(url)).text();
 const radar=fs.readFileSync(path.join(__dirname,'radar.js'),'utf8').trim();
 A.ok(page.includes(radar));
 const db=new Map(),store={get length(){return db.size},key:i=>[...db.keys()][i]??null,
   getItem:k=>db.get(k)??null,setItem:(k,v)=>db.set(k,v),removeItem:k=>db.delete(k)};
 let queue=Promise.resolve(),sent=[];
 const locks={request(_,fn){const p=queue.then(fn);queue=p.catch(()=>{});return p}};
 function tab({lose=0,receipt,attempts,paperPost}={}){
   const el={},listeners={},events={};
   const get=k=>el[k]??={style:{},children:[],disabled:false,value:'',
    replaceChildren(){this.children=[]},append(b){this.children.push(b)},prepend(b){this.children.unshift(b)},
    addEventListener(n,fn){events[n]=fn}};
   const form=get('testCard'),reason=get('reason');
   form.elements=Object.fromEntries('action style reason needs side trigger cancel target minutes'.split(' ').map(n=>[n,get(n)]));
   get('action').value='pass';get('style').value='scalp';
   let binding,choices=0,confirmations=0;
   const ctx=vm.createContext({crypto,localStorage:store,navigator:{locks},AbortSignal,performance,setTimeout,
    addEventListener(n,fn){listeners[n]=fn},confirm(){confirmations++;return false},
    document:{body:{prepend(){}},createElement:()=>({style:{}}),getElementById:get,querySelectorAll:()=>[]},
    snap:null,running:false,focusM1:{decisionBinding:()=>binding,select(symbol){
      binding={symbol,mode:'fixture',tab:crypto.randomUUID(),source:'binance-usdm-focus-m1',stream:++choices,through:0};
      vm.runInContext('observer',ctx).select({binding,origin:performance.timeOrigin,mono:performance.now()});
    }},
    fetch:async(u,o)=>{
      A.ok(u.startsWith('/api/bridge/'));
      if(u.endsWith('decide'))sent.push(JSON.parse(o.body));
      if(paperPost&&u.endsWith('/paper')&&o.method==='POST')return paperPost(url+u,o);
      const r=await fetch(url+u,o);
      if(attempts&&u.endsWith('/attempts'))return attempts(r);
      if(u.endsWith('decide')&&r.ok&&lose>0){
        lose--;await r.text();throw Error('lost response');
      }
      if(receipt&&u.startsWith('/api/bridge/receipt/'))return receipt(r);
      return r;
    }
   });
   ctx.window=ctx;
   for(const s of sources)vm.runInContext(s,ctx);
   vm.runInContext(radar,ctx);
   listeners.DOMContentLoaded();
   return {el,reason,paperFrame:vm.runInContext('paperFrame',ctx),storage:listeners.storage,write(s){reason.value=s;events.input()},prompts:()=>confirmations,
    save(){form.onsubmit({preventDefault(){}})},edit(){return el.testPending.children[0].onclick()}};
 }
 const rows=async()=>await (await fetch(url+'/api/bridge/history')).json();
 await run({tab,db,sent,rows,url,dir});
})}
scenario('paper M1 buttons resume independent long and short with no manual decisions',async({tab,url,rows})=>{
 const inspect=name=>fetch(url+'/api/bridge/paper/fixture-'+name+'-v2').then(r=>r.json());
 for(const [key,name,net] of [['fixtureLong','long',/1\.41316%/],['fixtureShort','short',/-0\.83330%/]]){
   const click=async()=>{const {el}=tab();await el[key].onclick();return el.fixturePaperReport.textContent};
   A.match(await click(),/План сохранён/);
   const initial=await inspect(name);
   A.ok(initial.active);A.equal(initial.state.log[0].status,'planned');
   A.equal(initial.comparisons[0].ref,initial.active);
   A.equal(initial.comparisons[0].delayed,null);
   A.match(await click(),/Виртуальный вход/);
   A.match(await click(),/Срез \+3 мин сохранён/);
   A.equal((await inspect(name)).comparisons[0].delta_pp,null);
   const done=await click();A.match(done,net);A.match(done,/Новый план пропущен/);
   A.match(done,/разница с \+2 мин/);
   A.equal(await click(),done);
   const final=await inspect(name);
   A.equal(final.training_eligible,false);A.equal(final.active,null);
   A.deepEqual(final.report.counts,{confirmed:1,no_trade:1,error:0,unprovable:0});
   A.equal(final.report.items.find(x=>x.verdict==='confirmed').ref,initial.active);
   const [pair]=final.comparisons;
   A.equal(pair.status,'paired');A.equal(pair.ref,initial.active);
   const long=name==='long',ratio=long?101.93/101.14:0.08575/0.08597;
   const expected=(long?100:-100)*(ratio-1)-.07*(1+ratio);
   A.ok(Math.abs(pair.delayed.net-expected)<1e-10);
   A.ok(Math.abs(pair.delta_pp-(expected-final.state.log[0].net))<1e-10);
 }
 A.deepEqual(await rows(),[]);
});
scenario('read after a lost paper response does not advance state or create a second journal',async({tab,url})=>{
 let writes=0;
 const paperPost=async(u,o)=>{
   writes++;
   const r=await fetch(u,o);await r.text();throw Error('lost after commit');
 };
 const a=tab({paperPost}).el;
 await a.readShort.onclick();A.match(a.fixturePaperReport.textContent,/сохранённых шагов нет/);
 await a.fixtureLong.onclick();A.match(a.fixturePaperReport.textContent,/Подтверждения нет/);
 const b=tab({paperPost}).el;
 for(let i=0;i<2;i++){
   await b.readLong.onclick();A.match(b.fixturePaperReport.textContent,/План сохранён/);
 }
 A.equal(writes,1);
 const state=await (await fetch(url+'/api/bridge/paper/fixture-long-v2')).json();
 A.match(state.checkpoint,/^1:/);A.equal(state.state.log[0].status,'planned');
});
// Simulate a database created before v1 became an archive. This is test-only:
// the normal HTTP endpoint may no longer create a first v1 frame.
function seedArchive(dir,packet){
 const py=`
import json,sys,sqlite3,paper_frames as pf
p=json.load(sys.stdin)
name=p["journal"]
assert name in pf.ARCHIVE_JOURNALS and pf.replay(name,[p])["active"]
db=sqlite3.connect(sys.argv[1])
with db:
    db.execute("INSERT INTO fixture_paper_frames VALUES(?,?,?)",(name,p["last"],pf.canonical(p)))
    db.execute("INSERT INTO fixture_paper_heads VALUES(?,?,?,?)",(name,1,pf.chain(name,[p]),0))
db.close()
`;
 execFileSync('python3',['-B','-c',py,path.join(dir,'ledger.sqlite')],{
   cwd:path.resolve(__dirname,'../../tools/brain02'),input:JSON.stringify(packet)});
}
scenario('a modified wait price hides the difference but keeps the original outcome in v1',async({tab,url,dir})=>{
 const {el,paperFrame}=tab({paperPost:(u,o)=>{
   const packet=JSON.parse(o.body);
   if(packet.last===1800000000000+3*60000)packet.closes[0].close='1';
   return fetch(u,{...o,body:JSON.stringify(packet)});
 }});
 const read=async v=>(await fetch(url+'/api/bridge/paper/fixture-long-v'+v)).json();
 await el.resumeLong.onclick();
 const initial=await read(1);
 A.equal(initial.state.log.length,0);
 seedArchive(dir,paperFrame(initial,1));
 await el.legacyLong.onclick();
 for(let i=0;i<3;i++)await el.resumeLong.onclick();
 const output=el.fixturePaperReport.textContent;
 A.match(output,/1\.41316%/);A.match(output,/изменилась/);
 A.doesNotMatch(output,/разница с/);
 A.match(output,/Архив v1/);
 await el.legacyLong.onclick();A.equal(el.fixturePaperReport.textContent,output);
 A.equal((await read(2)).state.log.length,0);
});
scenario('changed +2 in the final v2 window leaves the prefix resumable',async({tab,url})=>{
 const read=async()=>(await fetch(url+'/api/bridge/paper/fixture-short-v2')).json();
 const {el}=tab({paperPost:async(u,o)=>{
   const p=JSON.parse(o.body);p.window[1].c[91]=100;
   const r=await fetch(u,{...o,body:JSON.stringify(p)});
   return r;
 }});
 const fresh=tab().el;
 for(let i=0;i<3;i++)await fresh.fixtureShort.onclick();
 const before=await read();
 A.match(before.checkpoint,/^3:/);
 await el.fixtureShort.onclick();
 A.match(el.fixturePaperReport.textContent,/не прошли проверку/);
 A.deepEqual(await read(),before);
 await fresh.fixtureShort.onclick();
 A.match(fresh.fixturePaperReport.textContent,/Синтетика v2/);
 A.match((await read()).checkpoint,/^4:/);
});
scenario('an external checkpoint prevents treating a rolled-back journal as new',async({tab,db,url})=>{
 const key='enot.fixture.checkpoint.fixture-long-v2';
 const page=tab();await page.el.fixtureLong.onclick();
 const real=db.get(key);A.match(real,/^1:[0-9a-f]{64}$/);
 const newer='2:'+real.split(':')[1];db.set(key,newer);
 const reloaded=tab();await reloaded.el.fixtureLong.onclick();
 A.match(reloaded.el.fixturePaperReport.textContent,/не прошли проверку/);
 A.equal(db.get(key),newer);
 const state=await (await fetch(url+'/api/bridge/paper/fixture-long-v2')).json();
 A.equal(state.checkpoint,real);A.equal(state.state.log[0].status,'planned');
});
scenario('rejected card: reload, dirty form, concurrent corrections, one stored decision',async({tab,db,sent,url})=>{
 const a=tab();a.el.testA.onclick();a.write('  ');a.save();
 await until(()=>a.el.testCorrect.hidden===false);
 A.equal(sent.length,1);a.el.testCorrect.onclick();A.equal(a.reason.disabled,false);
 const b=tab();b.el.testB.onclick();b.write('unsent');
 await b.edit();A.equal(b.prompts(),1);A.equal(b.reason.value,'unsent');A.match(b.el.testPair.textContent,/SOLUSDT/);
 const c=tab();await c.edit();A.equal(c.reason.value,'  ');A.match(c.el.testPair.textContent,/STRKUSDT/);
 a.write('fixed');c.write('other');a.save();c.save();
 await until(()=>a.el.testFresh.disabled===false&&c.reason.disabled===false);
 A.equal(sent.length,2);A.notEqual(sent[0].requestId,sent[1].requestId);
 A.equal(c.reason.value,'other');A.match(c.el.testResult.textContent,/другой вкладке/);
 A.equal(db.size,0);
 const history=await (await fetch(url+'/api/bridge/history')).json();
 A.equal(history.length,1);A.equal(history[0].fields.reason,'fixed');A.equal(history[0].binding.symbol,'STRKUSDT');
});

async function refuse(a){
 a.el.testA.onclick();a.write('  ');a.save();
 await until(()=>a.el.testCorrect.hidden===false);
}
scenario('a delayed snapshot cannot certify an earlier state after refusal, correction or storage change',async({tab})=>{
 let resume;
 const a=tab({attempts:r=>new Promise(ok=>{resume=()=>ok(r)})});
 const load=()=>a.el.testAttemptsLoad.onclick(),text=()=>a.el.testAttempts.textContent;
 const old=load();await until(()=>!!resume);
 await refuse(a);resume();await old;
 A.match(text(),/устареть/);
 async function refresh(){
   resume=null;const p=load();await until(()=>!!resume);resume();await p;
   A.match(text(),/Проверенный снимок/);A.match(text(),/Обновляется вручную/);
 }
 await refresh();A.match(text(),/отказов 1/);
 a.el.testCorrect.onclick();a.write('corrected');a.save();
 await until(()=>!a.el.testFresh.disabled);A.match(text(),/устареть/);
 await refresh();A.match(text(),/исправлений 1/);
 a.storage({key:'other'});A.match(text(),/Проверенный снимок/);
 a.storage({key:'enot.fixture.pending.v1.change'});A.match(text(),/устареть/);
});
for(const symbol of ['STRKUSDT','SOLUSDT']){
 scenario('stale direct correction after another tab saved: '+symbol,async({tab,rows,sent,db})=>{
   const a=tab();await refuse(a);
   const b=tab();await b.edit();b.write('winner');b.save();
   await until(()=>b.el.testFresh.disabled===false);
   a.el.testCorrect.onclick();a.write('stale');
   if(symbol==='SOLUSDT')a.el.testB.onclick();
   a.save();await until(()=>!a.el.testFresh.disabled);
   const result=(await rows()).map(x=>[x.binding.symbol,x.fields.reason]);
   A.deepEqual(result,[['STRKUSDT','winner']]);
   A.equal(sent.length,2);A.equal(db.size,0);
   A.equal(a.reason.value,'stale');A.match(a.el.testResult.textContent,/вкладке/);
 });
}
async function lost(tab,receipt){
 const a=tab({lose:3,receipt});await refuse(a);a.el.testCorrect.onclick();
 a.write('committed');a.save();
 await until(()=>/не подтверждена/.test(a.el.testResult.textContent));
 return a;
}
scenario('queue receipt settles the same form after three dropped responses',async({tab,db,sent,rows})=>{
 const a=await lost(tab);await a.edit();
 A.equal(db.size,0);A.equal((await rows()).length,1);
 if(!a.el.testSave.disabled)a.save();
 await until(()=>!a.el.testFresh.disabled);
 A.match(a.el.testResult.textContent,/"coverage"/);
 A.equal(a.el.testSave.disabled,true);A.equal(sent.length,5);
 A.equal(new Set(sent.slice(1).map(JSON.stringify)).size,1);
});

scenario('another tab verified the receipt: read back without a second decision POST',async({tab,sent,rows,db})=>{
 const a=await lost(tab), b=tab();
 await b.edit();A.equal(db.size,0);
 a.save();await until(()=>!a.el.testFresh.disabled);
 A.match(a.el.testResult.textContent,/"coverage"/);
 A.equal(sent.length,5);A.equal((await rows()).length,1);
 A.equal(sent[1].correctionOf,sent[0].requestId);
});
scenario('second refusal still refers to the first rejected id after reload',async({tab,sent,rows,db})=>{
 const a=tab();await refuse(a);a.el.testCorrect.onclick();a.write('   ');a.save();
 await until(()=>a.el.testCorrect.hidden===false);
 const b=tab();await b.edit();b.write('third');b.save();
 await until(()=>!b.el.testFresh.disabled);
 A.equal(db.size,0);A.equal(sent.length,3);
 A.equal(sent[1].correctionOf,sent[0].requestId);
 A.equal(sent[2].correctionOf,sent[0].requestId);
 A.deepEqual((await rows()).map(x=>x.correction_of),[sent[0].requestId]);
 await b.el.testAttemptsLoad.onclick();
 const report=b.el.testAttempts.textContent;
 A.match(report,/Уникальных записей 3 · сохранено 1 · отказов 2 · подтверждённых пропусков 1 · исправлений 1/);
 const root=report.match(/исправление отказа ([0-9a-f]{16})/)[1];
 A.ok(report.includes(root+' · Отказ'));
 A.ok(!report.includes('third')&&!report.includes(sent[0].requestId));
});
scenario('replaying an unrelated queue entry leaves a different draft untouched',async({tab,sent,rows})=>{
 await lost(tab);const b=tab();b.el.testB.onclick();b.write('keep me');
 await b.edit();A.equal(b.reason.value,'keep me');A.equal(b.reason.disabled,false);
 A.match(b.el.testPair.textContent,/SOLUSDT/);A.equal(sent.length,5);
 A.equal((await rows()).length,1);
});
scenario('wrong root and missing receipt never unlock the frozen card or claim success',async({tab,sent,rows})=>{
 let reads=0;
 const a=await lost(tab,async r=>{
   reads++;
   if(reads===1)return Response.json({...await r.json(),correction_of:'other'});
   if(reads===2){await r.text();return new Response(null,{status:404})}
   return r;
 });
 await tab().edit();
 for(let i=1;i<=2;i++){
   a.save();
   await until(()=>reads===i&&!a.el.testSave.disabled);
   A.match(a.el.testResult.textContent,/не подтверждена/);
   A.equal(a.reason.disabled,true);A.equal(a.el.testFresh.disabled,true);
 }
 a.save();await until(()=>!a.el.testFresh.disabled);
 A.equal(reads,3);A.equal(sent.length,5);
 A.equal((await rows()).length,1);
});

for(const [side,name,id] of [[1,'Long','лонг'],[-1,'Short','шорт']]){
 scenario('v1 is continuation only, lost reply and recovery isolated from v2: '+name,async({tab,url,dir,db})=>{
   const prefix='fixture-'+name.toLowerCase()+'-v';
   const read=async v=>(await fetch(url+'/api/bridge/paper/'+prefix+v)).json();
   const submit=packet=>fetch(url+'/api/bridge/paper',{method:'POST',headers:{'Content-Type':'application/json'},
     body:JSON.stringify(packet)});
   const old=await read(1),plan=tab().paperFrame(old,side);
   A.equal((await submit(plan)).status,409);
   A.deepEqual(await read(1),old);
   seedArchive(dir,plan);
   const original=await read(1);
   A.equal((await submit(plan)).status,200);A.deepEqual(await read(1),original);
   let posts=0;
   const lost=tab({paperPost:async(u,o)=>{
     posts++;const r=await fetch(u,o);await r.text();throw Error('lost');
   }}).el;
   await lost['resume'+name].onclick();
   const failure=lost.fixturePaperReport.textContent;
   A.ok(failure.includes('Архив v1')&&failure.includes('Открыть '+id+' v1'));
   const entered=await read(1);
   A.match(entered.checkpoint,/^2:/);
   const recovery='enot.fixture.recover.'+prefix+1;
   A.ok(db.has(recovery));
   const fresh=tab().el;
   await fresh['read'+name].onclick();
   A.match(fresh.fixturePaperReport.textContent,/v2.*сохранённых шагов нет.*архиве v1/);
   await fresh['fixture'+name].onclick();
   const v2=await read(2);A.match(v2.checkpoint,/^1:/);A.ok(db.has(recovery));
   await fresh['resume'+name].onclick();
   A.match(fresh.fixturePaperReport.textContent,/После сбоя/);A.ok(!db.has(recovery));
   A.deepEqual(await read(1),entered);
   for(let i=0;i<2;i++)await fresh['resume'+name].onclick();
   const final=await read(1);
   A.match(final.checkpoint,/^4:/);A.equal(final.active,null);
   A.equal((await submit(plan)).status,200);
   A.equal((await submit({...plan,last:final.state.last+60000,previous:final.state.last})).status,409);
   A.deepEqual(await read(1),final);A.deepEqual(await read(2),v2);A.equal(posts,1);
 });
}
scenario('sibling tabs cannot advance twice from one cursor and older output is invalidated',async({tab,url,db})=>{
 const a=tab(),b=tab(),key='enot.fixture.checkpoint.fixture-long-v2';
 const read=async()=>(await fetch(url+'/api/bridge/paper/fixture-long-v2')).json();
 await Promise.all([a.el.fixtureLong.onclick(),b.el.fixtureLong.onclick()]);
 A.match((await read()).checkpoint,/^1:/);
 await Promise.all([a.el.fixtureLong.onclick(),b.el.fixtureLong.onclick()]);
 A.match((await read()).checkpoint,/^2:/);
 await b.el.fixtureLong.onclick();
 A.match(db.get(key),/^3:/);a.storage({key});
 A.match(a.el.fixturePaperReport.textContent,/v2.*другой вкладке/);
 await a.el.fixtureLong.onclick();A.match(a.el.fixturePaperReport.textContent,/Срез \+3 мин/);
 A.match((await read()).checkpoint,/^3:/);
 await a.el.fixtureLong.onclick();A.match((await read()).checkpoint,/^4:/);
 // No storage event delivered to b yet.
 await b.el.fixtureLong.onclick();A.match(b.el.fixturePaperReport.textContent,/без перехода/);
});
scenario('after a lost v2 response the next advance only recovers the acknowledged step',async({tab,url})=>{
 for(const committed of [false,true]){
   const name=committed?'Long':'Short';
   const broken=tab({paperPost:async(u,o)=>{
     if(committed)await (await fetch(u,o)).text();throw Error('connection');
   }}).el;
   await broken['fixture'+name].onclick();
   A.match(broken.fixturePaperReport.textContent,/v2.*Подтверждения нет.*v2/);
   const next=tab().el;
   await next['fixture'+name].onclick();
   const read=async()=>(await fetch(url+'/api/bridge/paper/fixture-'+name.toLowerCase()+'-v2')).json();
   A.equal((await read()).state.log.length,Number(committed));
   await next['fixture'+name].onclick();
   A.equal((await read()).state.log[0].status,committed?'entered':'planned');
 }
});
