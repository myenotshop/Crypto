'use strict';
// Real fixture endpoints and form callbacks, simulated DOM and shared storage.
const {test}=require('node:test'), A=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),vm=require('node:vm');
const crypto=require('node:crypto'),{spawn}=require('node:child_process');
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function until(ok){
 for(let i=0;i<150;i++){if(ok())return;await wait(20)}
 throw Error('fixture timeout');
}
test('rejected card: reload, dirty form, concurrent corrections, one stored decision',async t=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-correction-'));
 const proc=spawn('python3',['-B',path.resolve(__dirname,'../../tools/brain02/integration_app.py'),
   path.join(dir,'ledger.sqlite'),__dirname,'--port','0'],{stdio:['ignore','pipe','inherit']});
 t.after(()=>{proc.kill();fs.rmSync(dir,{recursive:true,force:true})});
 const url=await new Promise((ok,no)=>{proc.stdout.once('data',d=>ok(String(d).trim()));proc.once('error',no);proc.once('exit',no)});
 A.match(url,/^http:\/\/127\.0\.0\.1:\d+$/);
 const sources=await Promise.all(['bridge_client.cjs','transport.cjs','outbox.cjs','bridge_form.js']
  .map(async f=>(await fetch(url+'/'+f)).text()));
 const db=new Map(),store={get length(){return db.size},key:i=>[...db.keys()][i]??null,
   getItem:k=>db.get(k)??null,setItem:(k,v)=>db.set(k,v),removeItem:k=>db.delete(k)};
 let queue=Promise.resolve(),sent=[];
 const locks={request(_,fn){const p=queue.then(fn);queue=p.catch(()=>{});return p}};
 function tab(){
   const el={},listeners={},events={};
   const get=k=>el[k]??={style:{},children:[],disabled:false,value:'',
    replaceChildren(){this.children=[]},append(b){this.children.push(b)},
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
    fetch:(u,o)=>{A.ok(u.startsWith('/api/bridge/'));if(u.endsWith('decide'))sent.push(JSON.parse(o.body));return fetch(url+u,o)}
   });
   ctx.window=ctx;
   for(const s of sources)vm.runInContext(s,ctx);
   listeners.DOMContentLoaded();
   return {el,reason,write(s){reason.value=s;events.input()},prompts:()=>confirmations,
    save(){form.onsubmit({preventDefault(){}})},edit(){return el.testPending.children[0].onclick()}};
 }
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
