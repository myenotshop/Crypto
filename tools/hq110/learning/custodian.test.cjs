'use strict';
const a=require('node:assert/strict'),test=require('node:test');
const {join}=require('node:path'),fs=require('node:fs'),os=require('node:os');
const {execFile}=require('node:child_process'),exec=require('node:util').promisify(execFile);
const {DatabaseSync}=require('node:sqlite');
const {open}=require('./learner.cjs'),{enroll,attach}=require('./custodian.cjs');
const event=(at,size,split='probe')=>({at,available:at,id:'q'+at,kind:'observe',skill:'test',family:'f'+at,x:{size},split});
const label=(at,i,y,source='judge')=>({at,id:'q'+i,kind:'feedback',source,y});
function context(t){
 const dir=fs.mkdtempSync(join(os.tmpdir(),'test-custodian-'));
 t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
 const path=join(dir,'lab.db'),features=['size'],m=open(features,{features,sources:['teacher']});
 for(let i=1;i<=4;i++){m.append(event(i*2,i*10,'learn'));m.append(label(i*2+1,i*2,Number(i>2),'teacher'))}
 const c={text:m.save(),receipt:m.head(),judge:'judge',skill:'test',expires:1000};
 enroll(path,c);const g=attach(path,c);
 g.ask(event(10,11));g.verify(label(11,10,0));g.ask(event(12,38));g.verify(label(13,12,1));
 return {path,c,g};
}
test('Two previously attached processes see the same outstanding answer and quarantine',t=>{
 const {path,c,g}=context(t),other=attach(path,c);
 a.equal(g.ask(event(14,12)).value,0);
 a.equal(other.ask(event(15,13)).reason,'awaiting_verdict');
 a.throws(()=>enroll(path,c));
 a.throws(()=>attach(path,{...c,expires:1001}));
 a.throws(()=>other.verify(label(16,14,0,'teacher')));
 a.equal(attach(path,c).ask(event(17,14)).value,null);
 a.equal(other.verify(label(18,14,1)),'quarantine');
 a.equal(g.ask(event(19,15)).state,'quarantine');
 a.deepEqual(attach(path,c).status(),g.status());
});
test('No output if write aborts. Missing or changed records cannot initialize another run',t=>{
 const {path,g,c}=context(t),prior=g.status();
 const db=new DatabaseSync(path);
 try{
  db.exec("CREATE TRIGGER block BEFORE UPDATE ON checkpoint BEGIN SELECT RAISE(ABORT,'simulate failed write'); END;");
  a.throws(()=>g.ask(event(20,33)),/simulate failed write/);a.deepEqual(g.status(),prior);
  db.exec('DROP TRIGGER block;');
  a.equal(g.ask(event(20,33)).value,1);
  db.exec("UPDATE checkpoint SET head='wrong'");
  a.throws(()=>attach(path,c),/receipt/);
  db.exec('DELETE FROM checkpoint');a.throws(()=>g.ask(event(21,34)),/missing/);
 }finally{db.close()}
 fs.unlinkSync(path);a.throws(()=>g.status());a.equal(fs.existsSync(path),false);
});
test('Parallel Node clients sharing one trusted file publish at most one class',async t=>{
 const {path,c,g}=context(t);
 const code=`
 const {attach}=require(process.argv[1]);
 const {path,c,q}=JSON.parse(process.argv[2]);
 const h=attach(path,c);
 try{process.stdout.write(JSON.stringify(h.ask(q)))}
 catch(e){if(e.message!=='order')throw e;process.stdout.write('{"value":null,"reason":"out_of_order"}')}
 `;
 const answers=await Promise.all(Array.from({length:8},async(_,i)=>{
  const r=await exec(process.execPath,['-e',code,require.resolve('./custodian.cjs'),JSON.stringify({path,c,q:event(20+i,12+i)})]);
  return JSON.parse(r.stdout);
 }));
 a.equal(answers.filter(r=>r.value!==null).length,1);
 a.equal(g.ask(event(30,32)).reason,'awaiting_verdict');
});
