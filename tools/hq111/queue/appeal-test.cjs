'use strict';
const {audit,startReview}=require('./appeal.cjs'),a=require('node:assert/strict');
const root=process.argv[2],{sample}=require('./prefix-check.cjs');
const {watch,resume}=require(require('node:path').resolve(root,'tools/hq110/learning/sentinel.cjs'));
let rejected=0,restored=0;
for(const drain of [false,true])for(const stop of [false,true]){
 const {cfg,ask,fb}=sample({old:'none',drain}),g=watch(cfg);
 g.ask(ask('a',9));const f=fb('a',0);g.verify(f);
 g.ask(ask('b',44));g.verify(fb('b',1));
 a.equal(g.ask(ask('c',14)).value,0);g.verify(fb('c',Number(stop)));
 a.equal(g.state(),stop?'quarantine':'observing');
 const req={cfg,monitor:g.save(),receipt:g.head(),reader:'second'},before=structuredClone(req);
 const older={part:'prefix',id:'t20',originalAt:4,reader:'second',evidence:'original',proposed:1,available:17,at:18};
 const concern={...older,part:'watch',id:'a',originalAt:f.at,evidence:'second_event',available:19,at:20};
 const r=startReview(root,req),empty={text:r.save(),receipt:r.head()};
 const reject=(fn)=>{const stamp=r.head(),status=r.status();a.throws(fn);a.equal(stamp,r.head());a.deepEqual(status,r.status());rejected++};
 a.equal(r.status().verdictReview,false);
 for(const edit of [{id:'absent'},{part:'watch'},{originalAt:0},{reader:'judge'},{at:17,available:18},
  {available:3},{at:10,available:8},{proposed:0},{proposed:true},{evidence:''},{extra:0}]){
  reject(()=>r.append({...older,...edit}));
 }
 for(const reader of ['teacher','judge'])reject(()=>startReview(root,{...req,reader}));
 r.append(older);const one=r.save(),oneReceipt=r.head();
 reject(()=>r.append({...older,at:19}));
 r.append(concern);
 r.append({...concern,at:21,evidence:'third_event'});
 a.equal(r.status().records,3);a.equal(r.status().disputed.length,2);
 a.deepEqual(r.status().disputed.map(d=>d.raised),[[18],[20,21]]);
 const now={text:r.save(),receipt:r.head()};
 // Explicit counterexample: losing BOTH the latest checkpoint and its
 // independent reference cannot be detected by either historical log alone.
 const earlier=audit(root,req,{text:one,receipt:oneReceipt});
 a.equal(earlier.status().disputed.length,1);
 a.equal(startReview(root,req).status().records,0);
 reject(()=>audit(root,req));
 reject(()=>audit(root,{...req,reader:'another'}));
 const copy=audit(root,req,now);
 a.deepEqual(r.status(),copy.status());a.equal(copy.head(),r.head());restored++;
 a.equal(copy.status().monitorState,g.state());a.equal(copy.status().verdictReview,true);
 a.equal(copy.status().accepted,false);a.equal(copy.status().execution,false);
 a.equal(resume(cfg,req.monitor,req.receipt).head(),g.head());
 reject(()=>audit(root,req,{...empty,receipt:r.head()}));
 reject(()=>audit(root,req,{text:one,receipt:r.head()}));
 reject(()=>audit(root,{...req,reader:'another'},now));
 reject(()=>audit(root,{...req,receipt:'stale'},now));
 const changed=JSON.parse(r.save());changed.entries[1].evidence='replaced';
 reject(()=>audit(root,req,{text:JSON.stringify(changed),receipt:r.head()}));
 a.deepEqual(before,req);a.equal(req.monitor,g.save());
}
console.log({rejected,restored});
