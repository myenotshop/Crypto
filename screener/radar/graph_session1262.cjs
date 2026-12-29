'use strict';
// X: one synthetic M1 snapshot per explicit request. One local graph owner,
// one existing T/V/W child, separate receipt journal. No GUI, live data,
// scheduler, restart/retry, recovery of current view, or trading.
const fs=require('node:fs'),crypto=require('node:crypto'),vm=require('node:vm'),path=require('node:path');
const {DatabaseSync}=require('node:sqlite');
const {PipeOwner,InvalidPayloadError,NotDispatchedError}=require('./pipe_client1260.cjs');
const GRAPH_SHA='ca1cd119eaa4d6fc0e86e8afdf44c5f7d78907c09803297cfa3eb7348fe43bea';
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function graphMath(htmlFile){
 const html=fs.readFileSync(htmlFile);
 if(sha(html)!==GRAPH_SHA)throw Error('graph-pin');
 const text=html.toString('utf8');
 if(!text.includes('СИНТЕТИКА · ТЕСТОВЫЙ ФАЙЛ · НЕ РЫНОК'))throw Error('graph-source');
 function slice(a,b){if(text.split(a).length!==2)throw Error('graph-marker');const i=text.indexOf(a),j=text.indexOf(b,i+a.length);if(j<=i)throw Error('graph-marker');return text.slice(i,j)}
 return vm.runInNewContext(slice("const frames={'1m':'1 м'","// AI02's equal adjacent bars")+'\n'+slice('function decodeKlines(raw,f){','const stamp=')+'\nmarket',{}, {timeout:1000});
}
const config=db=>{
 db.exec('PRAGMA journal_mode=DELETE; PRAGMA synchronous=EXTRA; PRAGMA busy_timeout=0');
 if(db.prepare('PRAGMA synchronous').get().synchronous!==3||db.prepare('PRAGMA journal_mode').get().journal_mode!=='delete')throw Error('receipt-config');
};
const SCHEMA=`CREATE TABLE receipts(seq INTEGER PRIMARY KEY, attempt TEXT NOT NULL, generation INTEGER NOT NULL, symbol TEXT NOT NULL, event TEXT NOT NULL, detail TEXT NOT NULL);
PRAGMA user_version=1;`;
function provisionReceipt(file){
 // Only explicit synthetic setup, no implicit recreation in GraphSession.
 const fd=fs.openSync(file,'wx',0o600);fs.closeSync(fd);
 const db=new DatabaseSync(file);
 try{config(db);db.exec(SCHEMA)}finally{db.close()}
 const d=fs.openSync(path.dirname(file),'r');try{fs.fsyncSync(d)}finally{fs.closeSync(d)}
}
// Receipt version 1 historically stored only endpoint names. New rows store
// canonical verified byte identity, not raw payload, response authentication,
// actual socket observation or market provenance. Never invent old digests.
function readEvidence(detail,endpoint){
 if(detail===endpoint)return null;
 let e;
 try{e=JSON.parse(detail)}catch(_){throw Error('receipt-read-evidence')}
 if(!e||typeof e!=='object'||Array.isArray(e)||Object.keys(e).join('|')!=='endpoint|sha256|bytes|source|routeMode'||
    e.endpoint!==endpoint||typeof e.sha256!=='string'||!/^[0-9a-f]{64}$/.test(e.sha256)||
    !Number.isSafeInteger(e.bytes)||e.bytes<1||e.bytes>262144||e.source!=='synthetic_loopback'||
    !['bound_fixture','legacy_fixture'].includes(e.routeMode)||JSON.stringify(e)!==detail)throw Error('receipt-read-evidence');
 return Object.freeze(e);
}
// Rejected payload is a complete committed bounded HTTP 200 with no valid
// JSON packet. The worker reports its byte identity; old rows are not rewritten.
function rejectedEvidence(detail,endpoint){
 let e;
 try{e=JSON.parse(detail)}catch(_){throw Error('receipt-invalid-payload')}
 if(!e||typeof e!=='object'||Array.isArray(e)||Object.keys(e).join('|')!=='endpoint|reason|sha256|bytes|source|routeMode'||
    e.endpoint!==endpoint||e.reason!=='invalid-json'||typeof e.sha256!=='string'||e.sha256.length!==64||!/^[0-9a-f]{64}$/.test(e.sha256)||
    !Number.isSafeInteger(e.bytes)||e.bytes<0||e.bytes>262144||(e.bytes===0&&e.sha256!==sha(Buffer.alloc(0)))||e.source!=='synthetic_loopback'||
    !['bound_fixture','legacy_fixture'].includes(e.routeMode)||JSON.stringify(e)!==detail)throw Error('receipt-invalid-payload');
 return Object.freeze(e);
}
// Explicit pre-callback block: the current read did not enter the only
// transport callback; does not claim anything about older attempts.
function blockedEvidence(detail,endpoint){
 let e;
 try{e=JSON.parse(detail)}catch(_){throw Error('receipt-not-dispatched')}
 if(!e||typeof e!=='object'||Array.isArray(e)||Object.keys(e).join('|')!=='endpoint|reason|source|routeMode'||
    e.endpoint!==endpoint||!['authority-unknown','authority-hold'].includes(e.reason)||e.source!=='synthetic_loopback'||
    !['bound_fixture','legacy_fixture'].includes(e.routeMode)||JSON.stringify(e)!==detail)throw Error('receipt-not-dispatched');
 return Object.freeze(e);
}
const terminal=new Set(['validated_candidate','failed_not_dispatched','failed_invalid_payload','failed_unknown_delivery','failed_no_candidate','superseded','unresolved_on_restart']);
function histories(db){
 const rows=db.prepare('SELECT seq,attempt,generation,symbol,event,detail FROM receipts ORDER BY seq').all();
 const attempts=new Map();let seq=0;
 for(const r of rows){
  if(r.seq!==++seq||!/^[0-9a-f-]{36}$/.test(r.attempt)||!Number.isSafeInteger(r.generation)||r.generation<0||!/^[A-Z0-9]{1,24}USDT$/.test(r.symbol)||typeof r.detail!=='string')throw Error('receipt-invalid');
  let a=attempts.get(r.attempt);
  if(r.event==='started'){
   if(a||r.detail!=='synthetic_loopback')throw Error('receipt-start');
   a={id:r.attempt,generation:r.generation,symbol:r.symbol,events:[],done:false,phase:0};attempts.set(r.attempt,a);
  }else{
   if(!a||a.done||a.generation!==r.generation||a.symbol!==r.symbol)throw Error('receipt-context');
   if(r.event==='read_intent'&&r.detail==='time'&&a.phase===0)a.phase=1;
   else if(r.event==='read_delivered'&&a.phase===1){readEvidence(r.detail,'time');a.phase=2;}
   else if(r.event==='read_intent'&&r.detail==='klines'&&a.phase===2)a.phase=3;
   else if(r.event==='read_delivered'&&a.phase===3){
     const first=readEvidence(a.events.find(e=>e.event==='read_delivered').detail,'time'),second=readEvidence(r.detail,'klines');
     if((first===null)!==(second===null)||(first&&first.routeMode!==second.routeMode))throw Error('receipt-read-evidence');
     a.phase=4;
   }
   else if(terminal.has(r.event)){
     if(r.event==='validated_candidate'&&(a.phase!==4||!/^[0-9a-f]{64}$/.test(r.detail)))throw Error('receipt-candidate');
     // Match the writer's phase/detail contract before treating a row as
     // terminal. A valid-shaped but contradictory failure cannot silently
     // turn a delivered-unknown prefix into a closed attempt.
     const deliveryUnknown=a.phase===1||a.phase===3;
     const unknown='delivery_unknown_not_no_get',none='no_complete_candidate';
     if((r.event==='failed_unknown_delivery'&&(!deliveryUnknown||r.detail!==unknown))||
        (r.event==='failed_no_candidate'&&(deliveryUnknown||r.detail!==none))||
        (r.event==='superseded'&&r.detail!==(deliveryUnknown?unknown:none))||
        (r.event==='unresolved_on_restart'&&r.detail!==unknown))throw Error('receipt-terminal');
     if(r.event==='failed_invalid_payload'){
       if(!deliveryUnknown)throw Error('receipt-terminal');
       const rejected=rejectedEvidence(r.detail,a.phase===1?'time':'klines');
       if(a.phase===3){
         const time=readEvidence(a.events.find(e=>e.event==='read_delivered').detail,'time');
         if(!time||time.routeMode!==rejected.routeMode)throw Error('receipt-invalid-payload');
       }
     }
     if(r.event==='failed_not_dispatched'){
       if(!deliveryUnknown)throw Error('receipt-terminal');
       const blocked=blockedEvidence(r.detail,a.phase===1?'time':'klines');
       if(a.phase===3){
         const time=readEvidence(a.events.find(e=>e.event==='read_delivered').detail,'time');
         if(!time||time.routeMode!==blocked.routeMode)throw Error('receipt-not-dispatched');
       }
     }
     a.done=true;
   }else throw Error('receipt-transition');
  }
  a.events.push(Object.freeze({...r}));
 }
 return [...attempts.values()].map(a=>Object.freeze({...a,events:Object.freeze(a.events)}));
}
class Receipt {
 #db; #file; #identity; #failed=false;
 constructor(file){
   this.#file=path.resolve(file);
   const st=fs.lstatSync(this.#file);if(!st.isFile()||st.isSymbolicLink())throw Error('receipt-file');
   this.#identity=[st.dev,st.ino];this.#db=new DatabaseSync(this.#file);
   try{config(this.#db);if(this.#db.prepare('PRAGMA user_version').get().user_version!==1||this.#db.prepare('PRAGMA integrity_check').get().integrity_check!=='ok')throw Error('receipt-schema');this.read()}
   catch(e){this.#db.close();throw e}
 }
 #check(){if(this.#failed)throw Error('receipt-sticky');const s=fs.lstatSync(this.#file);if(!s.isFile()||s.dev!==this.#identity[0]||s.ino!==this.#identity[1]){this.#failed=true;throw Error('receipt-replaced')}}
 checkIdentity(){this.#check()}
 read(){this.#check();return histories(this.#db)}
 add(a,event,detail){
   this.#check();
   try{
    this.#db.exec('BEGIN IMMEDIATE');
    if(event==='started'&&histories(this.#db).some(a=>!a.done))throw Error('historical-delivery-unresolved');
    const v=this.#db.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)').run(a.id,a.generation,a.symbol,event,detail);
    const before=histories(this.#db);const last=before.find(t=>t.id===a.id).events.at(-1);
    if(last.seq!==Number(v.lastInsertRowid)||last.event!==event||last.detail!==detail)throw Error('receipt-before-commit');
    this.#db.exec('COMMIT');this.#check();
    const after=histories(this.#db).find(t=>t.id===a.id).events.at(-1);
    if(JSON.stringify(last)!==JSON.stringify(after))throw Error('receipt-readback');
   }catch(e){try{if(this.#db.isTransaction)this.#db.exec('ROLLBACK')}catch(_){}this.#failed=true;throw e}
 }
 close(){this.#db.close()}
}
const empty=(state,context=null)=>Object.freeze({state,source:'synthetic_loopback',context,snapshot:null});
// A global historical gate is distinct from the selected chart. Summarize
// only unfinished durable attempts, never infer their symbol from context.
function historicalView(context, attempts){
 const counts=new Map();
 for(const a of attempts)if(!a.done)counts.set(a.symbol,(counts.get(a.symbol)||0)+1);
 const unknownHistory=Object.freeze([...counts.keys()].sort().map(symbol=>Object.freeze({symbol,count:counts.get(symbol)})));
 return Object.freeze({...empty('historical_delivery_unresolved',context),unknownHistory});
}
class GraphSession {
 #receipt; #owner; #market; #context=null; #busy=false; #fault=false; #closed=false; #view=empty('no_current_snapshot'); #lastDenial=null;
 constructor({receipt,gate,port,html,boundRoute=false}){
  this.#market=graphMath(html);this.#receipt=new Receipt(receipt);
  try{this.#owner=new PipeOwner(gate,port,{boundRoute})}catch(e){this.#receipt.close();throw e}
 }
 get view(){
  // Re-observe receipt path identity at the final memory-view boundary; an
  // already returned object is historical, not a capability to publish.
  if(!this.#closed&&!this.#fault&&(this.#view.snapshot!==null||this.#view.lastDispatchDenial)){
   try{this.#receipt.checkIdentity()}catch(_){this.#fault=true;this.#lastDenial=null;this.#view=empty('receipt_fault')}
  }
  return this.#view;
 }
 history(){return this.#receipt.read()}
 // Explicit historical closure; says NOTHING about whether an actual GET occurred.
 // It cannot clear the T authority. No automatic retry and no recovered snapshot.
 acknowledgeUnknowns(){
  if(this.#busy||this.#closed||this.#fault)throw Error('session-unavailable');
  let markAttempted=false;
  try{
    for(const a of this.history().filter(x=>!x.done)){markAttempted=true;this.#receipt.add(a,'unresolved_on_restart','delivery_unknown_not_no_get')}
    if(this.#view.state==='historical_delivery_unresolved'){
     this.#lastDenial=null;
     const c=this.#context;
     this.#view=empty('no_current_snapshot',c?Object.freeze({generation:c.generation,symbol:c.symbol,interval:'1m'}):null);
    }
  }
  catch(e){this.#fault=true;this.#view=markAttempted?Object.freeze({...empty('receipt_fault'),markMayBePartial:true}):empty('receipt_fault');throw e}
 }
 setContext(generation,symbol){
  if(this.#closed||this.#fault)throw Error('session-unavailable');
  // Validate R identity and the durable prefix even when a prior read
  // is in flight. An unfinished live prefix is valid, not historical
  // recovery. Do not confirm a new context if this preflight fails.
  let past;
  try{past=this.history()}
  catch(_){this.#fault=true;this.#lastDenial=null;this.#view=empty('receipt_fault');return}
  const handle=this.#owner.setContext(generation,symbol,'1m');
  this.#context={generation,symbol,handle};const context=Object.freeze({generation,symbol,interval:'1m'});
  this.#view=empty('no_current_snapshot',context);
  if(!this.#busy){
   if(past.some(a=>!a.done)){this.#lastDenial=null;this.#view=historicalView(context,past)}
   else if(this.#lastDenial){
    // Only remember this session's verified refusal; do not infer current T
    // admission from history, and never restore a hint on a new session.
    const {attempt,generation,symbol,endpoint,reason,source,routeMode}=this.#lastDenial;
    const a=past.find(x=>x.id===attempt&&x.generation===generation&&x.symbol===symbol);
    const tail=a?.events.at(-1);
    if(tail?.event==='failed_not_dispatched'&&tail.detail===JSON.stringify({endpoint,reason,source,routeMode}))
     this.#view=Object.freeze({...empty('no_current_snapshot',context),lastDispatchDenial:this.#lastDenial});
    else this.#lastDenial=null;
   }
  }
 }
 async refresh(request=null){
  // A direct graph consumer has no browser request identity. At the private
  // browser binding only, commit the validated doc/rev into the same snapshot
  // as its context, before durable candidate readback. No new receipt schema.
  const binding=request===null?null:(()=>{
   if(!request||Array.isArray(request)||typeof request!=='object'||Object.keys(request).sort().join('|')!=='doc|rev'||
      typeof request.doc!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(request.doc)||
      !Number.isSafeInteger(request.rev)||request.rev<2)throw Error('candidate-request');
   return Object.freeze({doc:request.doc,rev:request.rev});
  })();
  if(this.#closed||this.#fault||!this.#context)throw Error('session-unavailable');
  if(this.#busy)throw Error('graph-busy'); // rejected command, not queued or counted as dispatch
  this.#lastDenial=null;
  let past;try{past=this.history()}catch(e){this.#fault=true;this.#view=empty('receipt_fault');throw e}
  if(past.some(a=>!a.done)){const {generation,symbol}=this.#context;this.#view=historicalView(Object.freeze({generation,symbol,interval:'1m'}),past);throw Error('historical-delivery-unresolved')}
  const c=this.#context, context=Object.freeze({generation:c.generation,symbol:c.symbol,interval:'1m'});const a={id:crypto.randomUUID(),...context};
  this.#view=empty('loading',context);this.#busy=true;let phase='no_candidate', serverTime=null;const evidence=[];
  const add=(event,detail)=>{
   // An already admitted T read may finish after a different command
   // detects a receipt fault. Never resume R writes or the next read
   // even if the original path/bytes reappear before that reply.
   if(this.#fault)throw Error('receipt-sticky');
   try{this.#receipt.add(a,event,detail)}catch(e){this.#fault=true;this.#view=empty('receipt_fault');throw e}
  };
  try{
   add('started','synthetic_loopback');
   const read=async endpoint=>{
    if(this.#context!==c||this.#closed)throw Error('superseded');
    const kind=endpoint==='time'?'time':'klines';
    add('read_intent',kind);phase='delivery_unknown';
    const {value,evidence:ev}=await c.handle.readWithEvidence(endpoint);
    const detail=JSON.stringify(ev);readEvidence(detail,kind);
    add('read_delivered',detail);evidence.push(ev);phase='no_candidate';
    if(kind==='time')serverTime=value?.serverTime;
    return value;
   };
   const rows=await this.#market(c.symbol,'1m',read,null);
   if(this.#context!==c||this.#closed)throw Error('superseded');
   const frozenRows=Object.freeze(Array.from(rows,row=>Object.freeze(Array.from(row))));
   const snapshot=Object.freeze({attempt:a.id,source:'synthetic_loopback',context,request:binding,serverTime,rows:frozenRows,readEvidence:Object.freeze(evidence.slice())});
   return c.handle.publish(snapshot,value=>{
    // "validated candidate" is not a claim that a GUI painted it.
    // Only an in-memory current view can hold it; no replay after restart.
    const candidateSha256=sha(Buffer.from(JSON.stringify(value)));
    add('validated_candidate',candidateSha256);
    // Carry the exact readback-confirmed candidate digest, not a new hash
    // calculated at the host-to-page boundary. No post-delivery R claim.
    this.#view=Object.freeze({state:'current_synthetic',source:'synthetic_loopback',context,snapshot:value,candidateSha256});return this.#view;
   });
  }catch(e){
   if(!this.#fault){
    const superseded=this.#context!==c||this.#closed;
    const rejected=!superseded&&phase==='delivery_unknown'&&e instanceof InvalidPayloadError;
    const blocked=!superseded&&phase==='delivery_unknown'&&e instanceof NotDispatchedError;
    const status=superseded?'superseded':blocked?'failed_not_dispatched':rejected?'failed_invalid_payload':phase==='delivery_unknown'?'failed_unknown_delivery':'failed_no_candidate';
    const detail=blocked||rejected?JSON.stringify(e.evidence):phase==='delivery_unknown'?'delivery_unknown_not_no_get':'no_complete_candidate';
    add(status,detail);
    if(!superseded){
     if(blocked)this.#lastDenial=Object.freeze({attempt:a.id,generation:c.generation,symbol:c.symbol,...e.evidence});
     this.#view=blocked?Object.freeze({...empty(status,context),dispatchDenial:e.evidence}):empty(status,context);
    }
   }
   throw e;
  }finally{this.#busy=false}
 }
 close(){if(this.#busy)throw Error('graph-busy');if(!this.#closed){this.#closed=true;this.#view=empty('closed');this.#owner.close();this.#receipt.close()}}
}
module.exports={GraphSession,provisionReceipt};
