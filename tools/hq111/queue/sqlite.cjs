'use strict';
const a=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {obs,fb,setup,warm}=require('./cases.cjs');
const old=require('./base/custodian.cjs'),cur=require('./candidate/custodian.cjs');
const c=setup(),{backlog,...v4}=c;
const root=fs.mkdtempSync(path.join(os.tmpdir(),'hq111-cross-'));
try {
 for(const [rank,[writer,reader]] of [[old,cur],[cur,old]].entries()){
  const file=path.join(root,rank+'.db');
  writer.enroll(file,v4);warm(writer.attach(file,v4));
  const ask=(who,t,v,w)=>who.attach(file,v4).ask(obs(t,v,w)).value;
  const verify=(who,t,prior,y)=>who.attach(file,v4).verify(fb(t,prior,y));
  a.equal(ask(writer,14,23,27),1);
  a.equal(ask(reader,15,null,6),null);
  a.equal(ask(reader,16,2,3),null);
  a.equal(verify(reader,17,14,1),'observing');
  a.equal(ask(reader,18,21,28),1); // watch4 holds only the previously displayed answer
  a.equal(verify(writer,19,16,1),'quarantine');
  a.equal(ask(reader,20,26,24),null);
  a.deepEqual(writer.attach(file,v4).status(),reader.attach(file,v4).status());
  console.log(rank,'watch4 cross-version replay and quarantine OK');
 }
 const file=path.join(root,'drain.db');
 cur.enroll(file,c);warm(cur.attach(file,c));
 const ask=(t,v,w)=>cur.attach(file,c).ask(obs(t,v,w));
 const verify=(t,k,y)=>cur.attach(file,c).verify(fb(t,k,y));
 a.equal(ask(14,2,7).value,0);
 a.equal(ask(15,null,7).reason,'pending_reviews');
 a.equal(ask(16,4,48).reason,'pending_reviews');
 verify(17,14,0);
 a.equal(ask(18,23,26).reason,'pending_reviews');
 verify(19,16,0);verify(20,18,1);
 a.equal(ask(21,3,4).value,null);verify(22,21,0);
 a.throws(()=>verify(90,15,1));a.throws(()=>old.attach(file,v4));
 a.equal(ask(23,26,27).reason,'pending_reviews');verify(24,23,1);
 verify(25,15,0);
 a.equal(ask(26,25,28).value,1);
 console.log('drain: non-class held slot after partial return, recovered once complete');
}finally{fs.rmSync(root,{recursive:true,force:true})}
