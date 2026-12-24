'use strict';
// Offline outbox. The coordinator writes the alert in the SAME transaction
// as the retry decision. No network, no trading or automatic unlock in here.
// A delivery receipt means a simulated channel accepted the message. It does
// not mean that a human read it, nor that a position is flat or protected.
function attach(db){
  db.exec(`CREATE TABLE IF NOT EXISTS r4_outbox(
    permit TEXT PRIMARY KEY, account TEXT NOT NULL, instrument TEXT NOT NULL,
    incident TEXT NOT NULL, reason TEXT NOT NULL, revision INTEGER NOT NULL,
    delivered INTEGER NOT NULL DEFAULT 0, seen INTEGER NOT NULL DEFAULT 0,
    CHECK(revision>0 AND seen<=delivered));
    CREATE INDEX IF NOT EXISTS r4_account ON r4_outbox(account);
    CREATE INDEX IF NOT EXISTS r4_pending ON r4_outbox(seen,permit)`);
  const put=db.prepare(`INSERT INTO r4_outbox(permit,account,instrument,incident,reason,revision)
    VALUES(?,?,?,?,?,1)
    ON CONFLICT(permit) DO UPDATE SET reason=excluded.reason,revision=revision+1,
    delivered=0,seen=0 WHERE reason<>excluded.reason AND reason<>'review_required'`);
  const pending=db.prepare('SELECT * FROM r4_outbox WHERE seen=0 ORDER BY permit');
  const byId=db.prepare('SELECT * FROM r4_outbox WHERE permit=?');
  const delivered=db.prepare('UPDATE r4_outbox SET delivered=1 WHERE permit=? AND revision=? AND delivered=0');
  const seen=db.prepare('UPDATE r4_outbox SET seen=1 WHERE permit=? AND revision=? AND delivered=1 AND seen=0');
  function raise(row,reason){
    if(!row?.binding)return;
    const {permit,account,instrument,incident}=JSON.parse(row.binding);
    put.run(permit,account,instrument,incident,reason);
  }
  function view(r){
    if(!r)return null;
    return {...r,delivered:!!r.delivered,seen:!!r.seen,priority:r.reason==='flat_confirmed'?'update':'urgent',blockNew:true,
      check:['orders','fills','position','protection'],remaining:r.reason==='flat_confirmed'?0:null};
  }
  function receipt(ref,step){
    if(!ref||typeof ref.permit!=='string'||!Number.isSafeInteger(ref.revision))return false;
    const operation=step==='channel'?delivered:step==='owner'?seen:null;
    return !!operation&&operation.run(ref.permit,ref.revision).changes===1;
  }
  return {raise,api:{pendingAlerts:()=>pending.all().map(view),
    alertStatus:permit=>view(byId.get(permit)),alertReceipt:receipt}};
}
module.exports={attach};
