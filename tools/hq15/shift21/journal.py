"""Standalone simulator. The only client is a deterministic fixture, never the editor."""
from pathlib import Path
import hashlib,json,sqlite3,tempfile
if not __debug__:raise ValueError()
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def open_db(path):
    db=sqlite3.connect(path,isolation_level=None,timeout=1)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY,side TEXT NOT NULL,k TEXT NOT NULL,attempt INTEGER,state TEXT,digest TEXT);
    CREATE UNIQUE INDEX IF NOT EXISTS pending ON calls(side) WHERE state='pending';
    CREATE TABLE IF NOT EXISTS answers(id INTEGER PRIMARY KEY,body BLOB);
    """)
    return db
class Hold(Exception):pass
def decide(db,side,k):
    if db.execute("SELECT 1 FROM calls WHERE side=? AND state='pending'",(side,)).fetchone():raise Hold('pending')
    r=db.execute("SELECT id,digest FROM calls WHERE side=? AND k=? AND state='accepted' ORDER BY id DESC LIMIT 1",(side,k)).fetchone()
    if not r:return
    body=db.execute('SELECT body FROM answers WHERE id=?',(r[0],)).fetchone()
    if not body or sha(body[0])!=r[1]:raise Hold('changed')
    v=json.loads(body[0])
    if v['key']!=k or v['side']!=side:raise Hold('wrong input')
    return v
def demo(db,sent,mode='',side='B',sheet=b'sheet',client='v1',model='sim',stage='board',label=1):
    if not model or not client or not sheet:raise Hold('identity')
    k=sha(enc([side,stage,label,'source1','prompt1',model,client,sha(sheet)]))
    for attempt in (0,1):
        if mode=='before':return 'cancel'
        db.execute('BEGIN IMMEDIATE')
        try:
            hit=decide(db,side,k)
            if hit is not None:
                db.commit()
                return hit
            if mode=='gate':raise Hold('gate')
            i=db.execute("INSERT INTO calls(side,k,attempt,state) VALUES(?,?,?,'pending')",(side,k,attempt)).lastrowid
            db.commit()
        except BaseException:
            db.rollback()
            raise
        if mode=='after_gate':
            db.execute("UPDATE calls SET state='cancelled' WHERE id=?",(i,))
            return 'cancel'
        sent.append((side,k,attempt))
        if mode=='timeout':raise Hold('uncertain')
        if mode=='range' and not attempt:
            db.execute("UPDATE calls SET state='rejected' WHERE id=?",(i,))
            continue
        value=dict(key=k,side=side,answer='fixture',image=sha(sheet))
        body=enc(value)
        db.execute('BEGIN IMMEDIATE')
        db.execute('INSERT INTO answers VALUES(?,?)',(i,body))
        if mode=='interrupt':raise InterruptedError()
        db.execute("UPDATE calls SET state='accepted',digest=? WHERE id=?",(sha(body),i))
        db.commit()
        return value
def blocked(mode,fn):
    try:fn()
    except Hold as e:assert str(e)==mode
    else:raise AssertionError(mode)
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'fixture.db'
    db=open_db(p)
    sent=[]
    def call(**kw):return demo(db,sent,**kw)
    assert call(mode='before')==call(mode='after_gate')=='cancel'
    blocked('gate',lambda:call(mode='gate'))
    assert not sent
    a=call(mode='range')
    assert [x[-1] for x in sent]==[0,1]
    db.close()
    db=open_db(p)
    assert call()==a and len(sent)==2
    assert call(sheet=b'changed')!=a and len(sent)==3
    print('cancel before and after admission, refused gate: 0 sent; bad range -> distinct attempt; reopen hit; new sheet miss')
    for stage in ('board','zoom','merge'):
        value=call(stage=stage,label=2)
        k=value['key']
        db.execute('UPDATE answers SET body=? WHERE id IN (SELECT id FROM calls WHERE k=?)',(enc(dict(value,answer='other')),k))
        n=len(sent)
        blocked('changed',lambda:call(stage=stage,label=2))
        assert len(sent)==n
    print('three changed answer bodies rejected with unchanged audit rows')
    blocked('uncertain',lambda:call(mode='timeout',label=3))
    n=len(sent)
    db.close()
    db=open_db(p)
    for kw in ({},{'model':'other'},{'client':'v2'},{'sheet':b'new'},{'label':4}):
        blocked('pending',lambda:call(**kw))
    assert n==len(sent)
    try:call(mode='interrupt',side='A')
    except InterruptedError:db.close()
    else:raise AssertionError()
    db=open_db(p)
    blocked('pending',lambda:call(side='A'))
    assert n+1==len(sent)
    assert db.execute("SELECT COUNT(*) FROM calls WHERE state='pending'").fetchone()==(2,)
    db.close()
    print('timeout on B survives reopen and 5 variations without resend; A independent; disconnect before commit leaves A pending')
    print('standalone logical tests, not a process kill, no model, no external integrity anchor')
