'use strict';
// W: Node owner of a private child pipe. Synthetic harness only, not browser
// renderer, native bridge, real market authority or transport authentication.
const {spawn}=require('node:child_process');
const path=require('node:path');
const crypto=require('node:crypto');
const {TextDecoder}=require('node:util');
const MAX_FRAME=352000, MAX_BODY=262144, WAIT_MS=4500;
const strictUtf8=new TextDecoder('utf-8',{fatal:true});
const keys=(x,expect)=>x!==null&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).sort().join('|')===expect;
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
// This metadata comes from the trusted local worker, not independently
// rehashed here and not proof of historical authenticity. No invalid bytes
// are ever passed to graph math.
class InvalidPayloadError extends Error {
 constructor(evidence){super('no-packet:invalid-json');this.evidence=Object.freeze(evidence)}
}
// Worker-observed non-entry into the current synthetic transport callback.
// Not proof that any previous request never ran and not a new admission.
class NotDispatchedError extends Error {
 constructor(reason,evidence){super('no-packet:'+reason);this.evidence=Object.freeze(evidence)}
}
class PipeOwner {
 #child; #context=null; #pending=null; #seq=0; #buf=Buffer.alloc(0); #closed=false; #boundRoute;
 constructor(gate,port,{boundRoute=false}={}){
    if(!path.isAbsolute(gate)||!Number.isInteger(port)||port<1||port>65535||typeof boundRoute!=='boolean')throw Error('fixture-preflight');
    this.#boundRoute=boundRoute;
    // No shell, no caller commands or dynamically chosen script.
    this.#child=spawn('python3',['-B','-u',path.join(__dirname,'pipe_worker1260.py'),gate,String(port),...(boundRoute?['bound']:[])],{stdio:['pipe','pipe','pipe']});
    this.#child.stderr.resume();
    this.#child.on('error',()=>this.#fail('worker-error'));
    this.#child.stdin.on('error',()=>this.#fail('worker-input-error'));
    this.#child.stdout.on('error',()=>this.#fail('worker-output-error'));
    this.#child.on('close',()=>this.#fail('worker-closed'));
    this.#child.stdout.on('data',chunk=>this.#receive(chunk));
 }
 setContext(generation,symbol,interval='1m'){
    if(this.#closed||!Number.isSafeInteger(generation)||generation<0||typeof symbol!=='string'||!/^[A-Z0-9]{1,24}USDT$/.test(symbol)||interval!=='1m')
      throw Error('invalid-context');
    if(this.#boundRoute&&!['SYNUSDT','ALTUSDT'].includes(symbol))throw Error('invalid-bound-fixture-context');
    // Identity, not just generation equality; even identical values replace
    // the capability. A read closure can never migrate to another context.
    const ticket=Object.freeze({generation,symbol,interval});
    this.#context=ticket;
    const check=()=>{if(this.#context!==ticket||this.#closed)throw Error('stale-context')};
    return Object.freeze({
       read:async endpoint=>{check();return this.#request(ticket,endpoint,false)},
       // Same verified packet; expose byte identity without treating it as authentication.
       readWithEvidence:async endpoint=>{check();return this.#request(ticket,endpoint,true)},
       // Clients must call publish at the synchronous consumption boundary.
       // A previously awaited value does not become current by itself.
       publish:(value,consume)=>{check();return consume(value)}
    });
 }
 close(){this.#fail('owner-closed')}
 #fail(reason){
    if(this.#closed)return;
    this.#closed=true; this.#context=null; this.#buf=Buffer.alloc(0);
    const pending=this.#pending; this.#pending=null;
    if(pending){clearTimeout(pending.timer);pending.reject(Error(reason))}
    this.#child.stdin.destroy();this.#child.kill();
 }
 #request(context,request,withEvidence){
    let endpoint;
    if(request==='time')endpoint='time';
    else if(request===`klines?symbol=${context.symbol}&interval=1m&limit=151`)endpoint='klines';
    else throw Error('unsupported-fixture-path');
    if(this.#pending)throw Error('owner-busy'); // no queue, no auto retry
    const seq=++this.#seq;
    if(!Number.isSafeInteger(seq)){this.#fail('sequence-exhausted');throw Error('sequence-exhausted')}
    const intent={...context,endpoint};
    return new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>this.#fail('worker-timeout'),WAIT_MS);
      this.#pending={context,seq,intent,resolve,reject,timer,withEvidence};
      this.#child.stdin.write(JSON.stringify({seq,...intent})+'\n');
    });
 }
 #receive(chunk){
    if(this.#closed)return; // events from a retired private pipe cannot reach new owner
    if(!this.#pending||this.#buf.length+chunk.length>MAX_FRAME){this.#fail('unexpected-or-oversize-frame');return}
    this.#buf=Buffer.concat([this.#buf,chunk]);
    const end=this.#buf.indexOf(10);
    if(end<0)return;
    // No other bytes may follow a reply; this protocol has one outstanding request.
    if(end!==this.#buf.length-1){this.#fail('extra-frame-bytes');return}
    let frame, value, evidence, rejection, blocked;
    const p=this.#pending;
    try{
      frame=JSON.parse(strictUtf8.decode(this.#buf.subarray(0,end)));
      if(!keys(frame,'blocked|intent|observed_status|outcome_committed|packet|reason|rejection|seq')||
         frame.seq!==p.seq||typeof frame.outcome_committed!=='boolean'||
         !(frame.observed_status===null||(Number.isInteger(frame.observed_status)&&frame.observed_status>=100&&frame.observed_status<=599))||
         typeof frame.reason!=='string'||frame.reason.length>256||
         !keys(frame.intent,'endpoint|generation|interval|symbol')||
         Object.keys(p.intent).some(k=>frame.intent[k]!==p.intent[k]))throw Error('frame-schema');
      const knownBlock=frame.reason==='hold:not-dispatched'?'hold':
        (/^unknown:[a-z0-9-]{1,100}:not-dispatched$/.test(frame.reason)&&frame.reason.endsWith(':not-dispatched')?'unknown':null);
      if(frame.blocked!==null){
         if(frame.blocked!==knownBlock||frame.packet!==null||frame.rejection!==null||frame.outcome_committed||frame.observed_status!==null)throw Error('block-schema');
         blocked={endpoint:p.intent.endpoint,reason:'authority-'+frame.blocked,source:'synthetic_loopback',routeMode:this.#boundRoute?'bound_fixture':'legacy_fixture'};
      }else if(knownBlock!==null)throw Error('missing-block');
      if(frame.rejection!==null){
         const r=frame.rejection;
         if(frame.packet!==null||!frame.outcome_committed||frame.observed_status!==200||frame.reason!=='invalid-json'||
            !keys(r,'bytes|sha256')||typeof r.sha256!=='string'||r.sha256.length!==64||!/^[0-9a-f]{64}$/.test(r.sha256)||
            !Number.isSafeInteger(r.bytes)||r.bytes<0||r.bytes>MAX_BODY||(r.bytes===0&&r.sha256!==sha(Buffer.alloc(0))))throw Error('rejection-schema');
         rejection={endpoint:p.intent.endpoint,reason:'invalid-json',sha256:r.sha256,bytes:r.bytes,source:'synthetic_loopback',routeMode:this.#boundRoute?'bound_fixture':'legacy_fixture'};
      }else if(frame.reason==='invalid-json')throw Error('missing-rejection');
      if(frame.packet!==null){
         if(!frame.outcome_committed||frame.observed_status!==200||
            !keys(frame.packet,'body64|sha256|source')||frame.packet.source!=='synthetic_loopback'||
            typeof frame.packet.body64!=='string'||typeof frame.packet.sha256!=='string')throw Error('packet-schema');
         const b=Buffer.from(frame.packet.body64,'base64');
         if(b.length>MAX_BODY||b.toString('base64')!==frame.packet.body64||sha(b)!==frame.packet.sha256)throw Error('packet-digest');
         value=JSON.parse(strictUtf8.decode(b)); // V already verified strict JSON
         evidence=Object.freeze({endpoint:p.intent.endpoint,sha256:frame.packet.sha256,bytes:b.length,source:'synthetic_loopback',routeMode:this.#boundRoute?'bound_fixture':'legacy_fixture'});
      }
    }catch(_){this.#fail('invalid-worker-frame');return}
    this.#pending=null;this.#buf=Buffer.alloc(0);clearTimeout(p.timer);
    if(this.#context!==p.context){p.reject(Error('stale-context'));return}
    if(frame.packet===null){p.reject(blocked?new NotDispatchedError(frame.reason,blocked):rejection?new InvalidPayloadError(rejection):Error('no-packet:'+frame.reason));return}
    p.resolve(p.withEvidence?Object.freeze({value,evidence}):value);
 }
}
module.exports={PipeOwner,InvalidPayloadError,NotDispatchedError};
