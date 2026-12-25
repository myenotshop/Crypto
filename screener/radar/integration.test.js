'use strict';
const {test}=require('node:test'),A=require('node:assert/strict'),{createBridge}=require('./bridge_client.cjs'),{createTransport}=require('./transport.cjs'),{cardController}=require('./bridge_form.js');
const base={source:'x',mode:'fixture',tab:'t',stream:1,symbol:'SOLUSDT',through:0};
const wait=()=>new Promise(r=>setImmediate(r));
test('stale binding cannot hide newest observed event',async()=>{
 const messages=[];
 const b=createBridge((k,p)=>{messages.push([k,p]);return k==='select'?{selection:'s'}:k==='observe'?{seq:p.event.seq,token:'a'.repeat(64)}:{}},()=>({origin:1,mono:100}),()=>String(messages.length));
 b.select({binding:base,origin:1,mono:1});await wait();b.event({...base,seq:1});await wait();
 await b.decision(base,{action:'pass'});A.equal(messages.at(-1)[1].through,1);A.equal(messages.at(-1)[1].client_acks['1'],'a'.repeat(64));
});
test('double click blocked, failed response retries frozen exact card, explicit new required',async()=>{
 let prep=0,release,attempt=0;const requests=[];
 const bridge={prepare:(_b,f)=>JSON.stringify({id:++prep,fields:f}),submit:raw=>{requests.push(raw);return ++attempt===1?new Promise((_,r)=>release=r):Promise.resolve({ok:true})}};
 const c=cardController(bridge,()=>base,()=>{});
 const a=c.submit({action:'pass'});await c.submit({action:'idea'});A.equal(requests.length,1);
 release(Error('lost'));await a;A.equal(c.fresh(),false);
 await c.submit({action:'idea'});A.equal(requests[0],requests[1]);await c.submit({action:'unknown'});A.equal(requests.length,2);
 A.equal(c.fresh(),true);await c.submit({action:'unknown'});A.equal(prep,2);
});
test('transport retries immutable bodies and does not wait for blocked observations',async()=>{
 let release;const req=[],held=new Promise(r=>release=r),counts={};
 const fetcher=async(url,opt)=>{req.push([url,opt.body]);counts[url]=(counts[url]||0)+1;
  if(url.endsWith('observe'))await held;
  if(url.endsWith('select')&&counts[url]===1)throw Error('lost response');
  return {ok:true,status:200,json:async()=>({})}};
 const t=createTransport(fetcher,{slots:2,pause:1});const pending=[1,2,3,4].map(seq=>t('observe',{seq}));
 const p={localId:'x'};const selected=t('select',p);p.localId='mutated';
 await t('decide',{requestId:'d'});A.equal(req.filter(x=>x[0].endsWith('observe')).length,2);await selected;
 A.equal(new Set(req.filter(x=>x[0].endsWith('select')).map(x=>x[1])).size,1);
 release();await Promise.all(pending);
});
test('permanent rejection never retries',async()=>{
 let n=0;const t=createTransport(async()=>{n++;return {ok:false,status:409}},{pause:1});
 await A.rejects(t('decide',{}));A.equal(n,1);
});
test('last binding retained after stopping, no stale cursor',async()=>{
 const sent=[];const b=createBridge((k,p)=>{sent.push([k,p]);return k==='select'?{selection:'s'}:k==='observe'?{seq:p.event.seq,token:'a'.repeat(64)}:{}},()=>({origin:1,mono:100}),()=>String(sent.length));
 b.select({binding:base,origin:1,mono:1});await wait();b.event({...base,seq:1});await wait();
 const stopped=b.lastBinding();A.equal(stopped.through,1);A.equal(stopped.streamStopped,true);
 const p=JSON.parse(b.prepare(stopped,{action:'pass'}));A.equal(p.streamStopped,true);A.equal(p.through,1);A.equal(p.binding.streamStopped,undefined);
});
