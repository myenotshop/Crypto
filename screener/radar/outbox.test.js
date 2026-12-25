'use strict';
const {test}=require('node:test'),A=require('node:assert/strict'),{createOutbox}=require('./outbox.cjs'),{cardController}=require('./bridge_form.js');
function memory(){const m=new Map();return {get length(){return m.size},key:i=>[...m.keys()][i],getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v),removeItem:k=>m.delete(k)}}
const raw=JSON.stringify({requestId:'d',binding:{mode:'fixture',symbol:'SOLUSDT',through:0},fields:{action:'pass'},client_acks:{},failedSequences:[],origin:1,mono:12,through:0,selection:null,localId:'l',transport:'pending'});
const receipt={id:'d',binding:JSON.parse(raw).binding,fields:{action:'pass'},browser_decision:12,through:0,selection:null,local_id:'l',transport:'pending',coverage:'partial',flags:['selection_unknown'],evidence:[],missing:[],failed_sequences:[]};
test('pending is persisted before any send; failed response survives reload then replay sends exact bytes',async()=>{
 const storage=memory(),first=createOutbox(storage);
 await A.rejects(first.replay(raw,async body=>{A.equal(first.list()[0].raw,raw);A.equal(body,raw);throw Error('lost')}));
 const second=createOutbox(storage);A.equal(second.list().length,1);
 await second.replay(second.list()[0].raw,async body=>{A.equal(body,raw);return receipt});A.equal(second.list().length,0);
});
test('wrong receipt and conflicting request do not erase frozen body',async()=>{
 const box=createOutbox(memory());await A.rejects(box.replay(raw,async()=>({id:'other'})));
 A.throws(()=>box.put(raw.replace('pass','idea')));A.equal(box.list()[0].raw,raw);
});
test('storage write error fails closed before submitting',async()=>{
 const s=memory();s.setItem=()=>{throw Error('quota')};let calls=0;
 const box=createOutbox(s);await A.rejects(box.replay(raw,async()=>{calls++}));A.equal(calls,0);
});
test('controller persists before submit and later retry uses same request',async()=>{
 const o=createOutbox(memory());let n=0;const c=cardController({prepare:()=>raw,submit:async body=>{A.equal(body,raw);A.equal(o.list().length,1);if(++n===1)throw Error('lost');return receipt}},()=>({}),()=>{},o);
 await c.submit({action:'pass'});A.equal(o.list().length,1);await c.submit({action:'idea'});A.equal(o.list().length,0);
});

test('same id, wrong payload is not success; queue survives',async()=>{
 const box=createOutbox(memory());for(const r of [{id:'d'},null,{...receipt,fields:{action:'idea'}},{...receipt,browser_decision:99},{...receipt,through:1}])await A.rejects(box.replay(raw,async()=>r));
 A.equal(box.list()[0].raw,raw);
});
test('terminal server refusal permits correction only after matching persisted reject id',async()=>{
 const box=createOutbox(memory());let attempts=0;
 const c=cardController({prepare:(_b,f)=>JSON.stringify({...JSON.parse(raw),requestId:f.action==='pass'?'d':'new',fields:f}),submit:async()=>{attempts++;throw Object.assign(Error('bad field'),{rejected:true,requestId:attempts===1?'d':'wrong'})}},()=>({}),()=>{},box);
 await c.submit({action:'pass'});A.equal(box.list()[0].rejection,'bad field');A.equal(c.correct(),true);A.equal(box.list().length,0);
 await c.submit({action:'idea'});A.equal(c.correct(),false);A.equal(box.list()[0].id,'new');
});
