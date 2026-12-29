'use strict';
// A private Playwright binding for one harness-owned local file and main frame.
// Not a general browser/native bridge. Only two synthetic symbols and four ops.
function bindPilot(session,url){
 let current=null,gen=0,busy=false,retired=new Set();
 const deny=()=>{throw Error('pilot-binding-context')};
 return async function(source,m){
  if(source.frame!==source.page.mainFrame()||source.frame.url()!==url||!m||Object.keys(m).sort().join('|')!=='doc|op|rev|sym'||!['SYNUSDT','ALTUSDT'].includes(m.sym)||typeof m.doc!=='string'||!/^[0-9a-f-]{36}$/.test(m.doc)||!Number.isSafeInteger(m.rev)||m.rev<1)deny();
  const {doc,rev,op,sym}=m;
  if(op==='open'){
   if(rev!==1||retired.has(doc)||current?.doc===doc)deny();
   if(current)retired.add(current.doc);current={doc,rev,sym};
   session.setContext(++gen,sym);
  }else{
   if(!current||doc!==current.doc||rev<=current.rev||!['select','refresh','ack'].includes(op))deny();
   if(op!=='select'&&sym!==current.sym)deny();
   current={doc,rev,sym};
   if(op==='select')session.setContext(++gen,sym);
   else if(op==='refresh'){
    if(busy)return {doc,rev,view:{state:'busy_current',source:'synthetic_loopback',context:null,snapshot:null}};busy=true;
    try{await session.refresh()}catch(_){/* expose only guarded session state */}
    finally{busy=false}
   }else{
    if(busy)return {doc,rev,view:{state:'busy_current',source:'synthetic_loopback',context:null,snapshot:null}};
    session.acknowledgeUnknowns();
   }
  }
  // At host consumption boundary stale async completions have no payload.
  if(current.doc!==doc||current.rev!==rev)deny();
  return {doc,rev,view:session.view};
 }
}
module.exports={bindPilot};
