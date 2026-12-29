'use strict';
// Opt-in local synthetic pilot. The original AG entry points stay available.
// Compare the received value with the live host candidate, without another
// transport request or a new receipt. Both endpoints and the local binding
// are trusted. This is not market provenance or authentication of a bridge.
const {buildPilot}=require('./browser_pilot1264.cjs');
const {bindPilot}=require('./browser_host1264.cjs');
const limit=65536;

function bindChecked(session,url){
 const original=bindPilot(session,url);
 let pending=null;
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
   return {doc:expected.doc,rev:expected.rev,attempt:expected.view.snapshot.attempt};
  }
  const {doc,rev,op,sym}=m||{};
  const reply=await original(source,m);
  pending=null;
  if(reply.view?.state==='current_synthetic'){
   if(op!=='refresh'||reply.view!==session.view||reply.view.context?.symbol!==sym)deny();
   const serialized=JSON.stringify(reply.view);
   if(serialized.length>limit)deny();
   pending={doc,rev,sym,frame:source.frame,page:source.page,view:reply.view,serialized};
  }
  return reply;
 };
}

// Keep confirmation inside AG's existing single deadline. A late answer cannot
// revive an expired operation. The UI consumes only its own detached copy.
function buildChecked(html,options){
 const page=buildPilot(html,options);
 const anchor='return window.enotPilot(request)';
 if(page.split(anchor).length!==2)throw Error('pilot-request-marker');
 return page.replace(anchor,`return (async()=>{
  const {doc:documentId,rev:revision,op,sym}=request;
  const reply=await window.enotPilot(request);
  if(reply?.doc!==documentId||reply.rev!==revision)throw Error('reply-context');
  if(reply.view?.state!=='current_synthetic')return reply;
  if(op!=='refresh'||revision!==rev||sym!==selected()||performance.now()>=end)throw timeoutTag;
  const value=JSON.stringify(reply.view);
  if(value.length>${limit})throw Error('candidate-size');
  const view=JSON.parse(value);
  if(!view?.snapshot||!closedSnapshot(view.snapshot)||!evidenceShape(view.snapshot.readEvidence))
   throw Error('candidate-shape');
  if(performance.now()>=end)throw timeoutTag;
  const check=await window.enotPilot({doc:documentId,rev:revision,op:'confirm',sym,value});
  if(check?.doc!==documentId||check.rev!==revision||check.attempt!==view.snapshot.attempt)
   throw Error('candidate-receipt');
  return {doc:documentId,rev:revision,view};
 })()`);
}
module.exports={buildChecked,bindChecked};
