'use strict';
// Opt-in local synthetic pilot. The original AH entry points stay available.
// Compare the received value with the live host candidate, without another
// transport request or a new receipt. Both endpoints and the local binding
// are trusted. This is not market provenance or authentication of a bridge.
const {buildPilot}=require('./browser_pilot1264.cjs');
const {bindPilot}=require('./browser_host1264.cjs');
const limit=65536;

function bindChecked(session,url){
 const original=bindPilot(session,url);
 let pending=null,ackScope=null;
 // This harness has one writer. Re-read pending attempts at confirmation
 // and immediately before explicit ACK, including identities and phases.
 function scope(view){
  const open=session.history().filter(a=>!a.done);
  const counts=new Map();
  for(const a of open)counts.set(a.symbol,(counts.get(a.symbol)||0)+1);
  const summary=[...counts.keys()].sort().map(symbol=>({symbol,count:counts.get(symbol)}));
  if(!open.length||JSON.stringify(summary)!==JSON.stringify(view.unknownHistory))deny();
  return JSON.stringify(open);
 }
 function deny(){throw Error('candidate-mismatch')}
 return async (source,m)=>{
  if(source.frame!==source.page.mainFrame()||source.frame.url()!==url)deny();
  if(m?.op==='confirm'){
   const expected=pending;
   if(!expected||expected.frame!==source.frame||expected.page!==source.page||
      m.doc!==expected.doc||m.rev!==expected.rev||m.sym!==expected.sym)deny();
   pending=null;
   if(Object.keys(m).sort().join('|')!=='doc|op|rev|sym|value'||
      typeof m.value!=='string'||m.value.length>limit||
      session.view!==expected.view||m.value!==expected.serialized)deny();
   const {view}=expected;
   if(view.state==='historical_delivery_unresolved'){
    ackScope={...expected,open:scope(view)};
   }
   return {doc:expected.doc,rev:expected.rev,state:view.state,attempt:view.snapshot?.attempt??null};
  }
  const {doc,rev,op,sym}=m||{};
  const previous=ackScope;
  ackScope=null;
  if(op==='ack'&&(!previous||previous.doc!==doc||previous.sym!==sym||
     previous.frame!==source.frame||previous.page!==source.page||
     previous.rev+1!==rev||previous.view!==session.view||previous.open!==scope(previous.view)))deny();
  const reply=await original(source,m);
  pending=null;
  if(reply.view?.state==='current_synthetic'||reply.view?.state==='historical_delivery_unresolved'){
   if((op!=='refresh'&&reply.view.state==='current_synthetic')||reply.view!==session.view||reply.view.context?.symbol!==sym)deny();
   const serialized=JSON.stringify(reply.view);
   if(serialized.length>limit)deny();
   pending={doc,rev,sym,frame:source.frame,page:source.page,view:reply.view,serialized};
  }
  return reply;
 };
}

// Keep confirmation inside AH's existing single deadline. A late answer cannot
// revive an expired operation. The UI consumes only its own detached copy.
function buildChecked(html,options){
 const page=buildPilot(html,options);
 const anchor='return window.enotPilot(request)';
 if(page.split(anchor).length!==2)throw Error('pilot-request-marker');
 return page.replace(anchor,`return (async()=>{
  const {doc:documentId,rev:revision,op,sym}=request;
  const reply=await window.enotPilot(request);
  if(reply?.doc!==documentId||reply.rev!==revision)throw Error('reply-context');
  if(reply.view?.state!=='current_synthetic'&&reply.view?.state!=='historical_delivery_unresolved')return reply;
  if((op!=='refresh'&&reply.view.state==='current_synthetic')||revision!==rev||sym!==selected()||performance.now()>=end)throw timeoutTag;
  const value=JSON.stringify(reply.view);
  if(value.length>${limit})throw Error('candidate-size');
  const view=JSON.parse(value);
  if(view.state==='current_synthetic'&&(!view.snapshot||!closedSnapshot(view.snapshot)||!evidenceShape(view.snapshot.readEvidence)))
   throw Error('candidate-shape');
  if(performance.now()>=end)throw timeoutTag;
  const check=await window.enotPilot({doc:documentId,rev:revision,op:'confirm',sym,value});
  if(check?.doc!==documentId||check.rev!==revision||check.state!==view.state||check.attempt!==(view.snapshot?.attempt??null))
   throw Error('candidate-receipt');
  return {doc:documentId,rev:revision,view};
 })()`);
}
module.exports={buildChecked,bindChecked};
