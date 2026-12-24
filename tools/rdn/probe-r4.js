'use strict';
// Offline comparison. Supply the old or new tools/rdn tree and observe the
// same requests through public methods, with a real SQLite close and reopen.
const path=require('node:path'),fs=require('node:fs'),os=require('node:os');
const base=path.resolve(process.argv[2]||__dirname);
const {open}=require(path.join(base,'auto-a')), {setup,request,complete}=require(path.join(base,'retry-case'));
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'r4-'));
const rows=[];
try{
for(const side of [1,-1])for(const n of [0,20])for(const kind of n?['technical','unknown','manual']:['technical','unknown','manual','rejected']){
  const file=path.join(tmp,String(rows.length)),connect=()=>open(file,{simulatedRetry:'A1'});
  let db=connect();const z=setup(db,{side}),r=request(z,{n,status:kind==='rejected'?'rejected':'canceled',cause:kind==='unknown'?null:kind});
  const b=db.retry(r,'A1');db.close();db=connect();
  const f=b.qty&&complete(z.x,r,b,1000100);
  const settlement=f&&db.settleRetry(r.permit,f.events,f.snapshot,f.now);
  rows.push({side,n,kind,reservation:b.qty||0,noPreflight:settlement?.status||'no_reservation',
    pendingAlert:db.pendingAlerts?.().length??null});
  db.close();
}
}finally{fs.rmSync(tmp,{recursive:true,force:true});}
console.log(JSON.stringify(rows,null,1));
