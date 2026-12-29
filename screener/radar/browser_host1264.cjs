'use strict';
// A private Playwright binding for one harness-owned local file and main frame.
// Not a general browser/native bridge. Only two synthetic symbols and four ops.
function bindPilot(session,url){
 let current=null,lastBoundSymbol=null,gen=0,busy=false,retired=new Set();
 const deny=()=>{throw Error('pilot-binding-context')};
 // Only a receipt fault or terminal close confirmed by the session may be exposed as such.
 // Other exceptions retain the original fail-closed binding behavior.
 const terminal=state=>['receipt_fault','closed'].includes(state);
 const establish=sym=>{
  const generation=++gen;
  try{
   session.setContext(generation,sym);
   // setContext can return normally after detecting a receipt fault. Only
   // its actual matching live projection confirms a binding.
   const v=session.view,c=v?.context;
   current.bound=!terminal(v?.state)&&c?.symbol===sym&&c.generation===generation&&c.interval==='1m';
   if(current.bound)lastBoundSymbol=sym;
   else if(!terminal(v?.state))deny();
  }catch(e){if(!terminal(session.view?.state))throw e}
 };
 return async function(source,m){
  if(source.frame!==source.page.mainFrame()||source.frame.url()!==url||!m||Object.keys(m).sort().join('|')!=='doc|op|rev|sym'||!['SYNUSDT','ALTUSDT'].includes(m.sym)||typeof m.doc!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(m.doc)||!Number.isSafeInteger(m.rev)||m.rev<1)deny();
  const {doc,rev,op,sym}=m;
  let retainedSymbol;
  if(op==='open'){
   if(rev!==1||retired.has(doc)||current?.doc===doc)deny();
   // A new document starts with an HTML default, not a confirmed new
   // selection. Retain only the previous bound symbol in this binding.
   // New binding/session has no inherited choice or recovered snapshot.
   // Neither a real receipt fault nor a terminal close can bind a
   // context. Preserve only the last verified choice as display history
   // across terminal documents, without making the new document bound.
   // Never remember a refused select or grant an ACK/GET from history.
   const selected=terminal(session.view?.state)?(lastBoundSymbol??sym):(current?.bound?current.sym:sym);
   if(selected!==sym)retainedSymbol=selected;
   if(current)retired.add(current.doc);current={doc,rev,sym:selected,bound:false};
   establish(selected);
  }else{
   if(!current||doc!==current.doc||rev<=current.rev||!['select','refresh','ack'].includes(op))deny();
   // A select can be lost before reaching the host. The next explicit refresh
   // authorizes its own named synthetic symbol, not an earlier host context.
   // An acknowledgement never authorizes a rebind or a fetch.
   if(op==='ack'&&(sym!==current.sym||!current.bound))deny();
   const rebind=op==='select'||sym!==current.sym||!current.bound;
   current={doc,rev,sym,bound:!rebind};
   // Establish the new context before any read, even when a previous read is
   // busy. If setContext throws, retain the revision but never read on it.
   if(rebind)establish(sym);
   if(['receipt_fault','closed'].includes(session.view?.state)){/* terminal; never dispatch or acknowledge */}
   else if(op==='refresh'){
    if(busy)return {doc,rev,view:{state:'busy_current',source:'synthetic_loopback',context:null,snapshot:null}};busy=true;
    try{await session.refresh({doc,rev})}catch(_){/* expose only guarded session state */}
    finally{busy=false}
   }else if(op==='ack'){
    if(busy)return {doc,rev,view:{state:'busy_current',source:'synthetic_loopback',context:null,snapshot:null}};
    try{session.acknowledgeUnknowns()}catch(e){if(session.view?.state!=='receipt_fault')throw e}
   }
  }
  // At host consumption boundary stale async completions have no payload.
  if(current.doc!==doc||current.rev!==rev)deny();
  return {doc,rev,view:session.view,...(retainedSymbol===undefined?{}:{retainedSymbol})};
 }
}
module.exports={bindPilot};
