'use strict';
// Offline only, single SQLite store. The two buttons only tighten control.
// There is deliberately no "resume" by restart, second click or read receipt.
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const L=require('./ledger');
const valid=x=>typeof x==='string'&&!!x&&x.trim()===x&&!x.includes('\0');
function attach(db,outbox){
  db.exec(`CREATE TABLE IF NOT EXISTS p3_control(
    account TEXT PRIMARY KEY, mode TEXT NOT NULL CHECK(mode IN ('pause','takeover')), revision INTEGER NOT NULL);
    CREATE INDEX IF NOT EXISTS p3_account ON permits(json_extract(binding,'$.account'));`);
  const members=db.prepare("SELECT * FROM permits WHERE json_extract(binding,'$.account')=?");
  // Permits are append-only. Remember verified identities for inhibition ONLY:
  // a transient exclusive lock can prevent even the first membership read.
  const knownAccounts=new Set(db.prepare("SELECT DISTINCT json_extract(binding,'$.account') AS account FROM permits").all().map(r=>r.account));
  function remember(account){knownAccounts.add(account);}
  const item=db.prepare('SELECT * FROM permits WHERE permit=?');
  const current=db.prepare('SELECT mode,revision FROM p3_control WHERE account=?');
  const lock=db.prepare('SELECT 1 FROM r4_outbox WHERE account=? LIMIT 1');
  const save=db.prepare(`INSERT INTO p3_control VALUES(?,?,1) ON CONFLICT(account)
    DO UPDATE SET mode=excluded.mode,revision=revision+1
    WHERE mode='pause' AND excluded.mode='takeover'`);
  const file=db.prepare('PRAGMA database_list').get().file,unsaved=new Map();
  // Independent inhibit only when SQLite cannot commit. It is never used as
  // proof of a successful control change. Keep these markers with a file DB.
  function marker(account,mode){
    return file+'.p3-'+createHash('sha256').update(account).digest('hex')+'-'+mode;
  }
  function exists(name){
    try{fs.statSync(name);return true;}catch(e){if(e.code==='ENOENT')return false;throw e;}
  }
  function pending(account){
    for(const m of ['takeover','pause'])
      if(unsaved.get(account)===m||(file&&exists(marker(account,m))))return m;
    return null;
  }
  function inhibit(account,mode){
    if(unsaved.get(account)!=='takeover')unsaved.set(account,mode);
    if(!file)return false;
    try{
      const name=marker(account,mode);
      try{
        const f=fs.openSync(name,'wx',0o600);
        try{fs.fsyncSync(f);}finally{fs.closeSync(f);}
      }catch(e){if(e.code!=='EEXIST')throw e;}
      const d=fs.openSync(path.dirname(name),'r');
      try{fs.fsyncSync(d);}finally{fs.closeSync(d);}
      return true;
    }catch{return false;}
  }
  function read(account){
    const row=current.get(account),mode=row?.mode||'active';
    const p=pending(account);
    const unresolved=mode!=='takeover'&&p!==null&&mode!==p;
    return {account,mode,revision:row?.revision||0,pending:unresolved?p:null,
      blockNew:mode!=='active'||unresolved||!!lock.get(account),
      blockAutomatic:mode==='takeover'||(unresolved&&p==='takeover')};
  }
  const unavailable=reason=>({mode:'unknown',reason,blockNew:true,blockAutomatic:true});
  function controlState(account){
    try{
      if(!valid(account)||!members.get(account))return unavailable('unknown_account');
      remember(account);return read(account);
    }
    catch{return unavailable('state_unavailable');}
  }
  function control(account,mode){
    const first=saveOnce(account,mode,0);
    if(first.saved||first.reason!=='control_not_saved')return first;
    // Retry ONLY the control write even if the first read was blocked,
    // never a market action. Re-read stronger state in the new transaction.
    return {...saveOnce(account,mode,500),retriedControl:true};
  }
  function saveOnce(account,mode,wait){
    const fail=reason=>({...unavailable(reason),saved:false});
    if(!valid(account)||!['pause','takeover'].includes(mode))return fail('invalid_request');
    let known=knownAccounts.has(account);
    // Do not leave controls waiting behind the normal 5s writer timeout.
    // This is a synchronous, non-reentrant coordinator.
    db.exec('PRAGMA busy_timeout='+wait);
    try{
      if(!members.get(account))return fail('unknown_account');
      known=true;remember(account);
      db.exec('BEGIN IMMEDIATE');
      const before=read(account);
      if((before.mode==='takeover'||before.pending==='takeover')&&mode==='pause'){
        db.exec('COMMIT');return {...before,saved:false,reason:'takeover_locked'};
      }
      const changed=save.run(account,mode).changes;
      if(mode==='takeover'&&changed)for(const row of members.all(account))outbox.raise(row,'review_required');
      const state=read(account);
      db.exec('COMMIT');unsaved.delete(account);
      return {...state,saved:true};
    }catch{
      if(db.isTransaction)db.exec('ROLLBACK');
      return {...fail('control_not_saved'),inhibitRecorded:known&&inhibit(account,mode)};
    }finally{db.exec('PRAGMA busy_timeout=5000');}
  }
  function manual(row){return !!row&&read(JSON.parse(row.binding).account).blockAutomatic;}
  // A queued command must pass the current control state, even when it was
  // prepared before a button click. An existing stop is never removed here.
  function pendingFor(permit,log){
    const blocked={send:[],query:[],review:['orders','position','fills','protection']};
    try{
      const row=item.get(permit);
      if(!row)return blocked;
      const plan=JSON.parse(row.plan),s=L.restore(log,plan);
      if(s.incomplete||s.legacy||s.conflict||L.dump(s)!==log)return blocked;
      const p=L.pending(s),mode=read(plan.account);
      if(mode.blockAutomatic)return {...blocked,query:p.query};
      return {...p,send:p.send.filter(c=>!mode.blockNew||c.kind!=='entry')};
    }catch{return blocked;}
  }
  return {read,manual,remember,api:{control,controlState,pendingFor}};
}
module.exports={attach};
