"""Single-side test double with restart-aware budget. Run only in temporary folders."""
import sqlite3,sys,hashlib,json,tempfile,os
from pathlib import Path
if not __debug__:raise ValueError()
class Hold(Exception):pass
def digest(b):return hashlib.sha256(b).hexdigest()
def open_store(base,fresh=False):
    path=base/'work'/'calls.db'
    marker=base/'audit'
    if fresh:
        marker.mkdir()
        path.parent.mkdir()
        con=sqlite3.connect(path,isolation_level=None)
        con.execute('CREATE TABLE events(id INTEGER PRIMARY KEY,body BLOB NOT NULL)')
        con.close()
    if not marker.is_dir():raise Hold()
    return sqlite3.connect(path.as_uri()+'?mode=rw',uri=True,isolation_level=None)
def write(db,marker,row):
    b=json.dumps(row,sort_keys=True).encode()
    n=db.execute('INSERT INTO events(body) VALUES(?)',(b,)).lastrowid
    with (marker/str(n)).open('xb') as f:
        f.write(digest(b).encode())
        f.flush()
        os.fsync(f.fileno())
def history(db,marker):
    rows=db.execute('SELECT id,body FROM events ORDER BY id').fetchall()
    if len(rows)!=len(list(marker.iterdir())):raise Hold()
    for j,(n,b) in enumerate(rows,1):
        if j!=n or (marker/str(n)).read_text()!=digest(b):raise Hold()
    return [json.loads(b) for n,b in rows]
def transact(db,fn):
    db.execute('BEGIN IMMEDIATE')
    try:
        ret=fn()
        db.commit()
        return ret
    except BaseException:
        db.rollback()
        raise
def replay(base,sent,side='B',key='v1',fault='',part=1,stage='board',during=None):
    if type(part)!=int or part<1 or not isinstance(key,str) or not key or side not in ('A','B'):raise Hold()
    if stage not in ('board','zoom','merge'):raise Hold()
    part=[stage,part]
    db=open_store(base)
    marker=base/'audit'
    try:
        while True:
            def admit():
                state=[r for r in history(db,marker) if r[0]==side]
                if state and state[-1][2]=='pending':raise Hold()
                if any(r[1]==key and r[-1]!=part for r in state):raise Hold()
                this=[r for r in state if r[-1]==part]
                if any(r[1]!=key for r in this):raise Hold()
                if this and this[-1][2]=='accepted':return None
                attempt=sum(r[2]=='rejected' for r in this)
                if attempt>=2:raise Hold()
                if fault=='cancel':return None
                write(db,marker,[side,key,'pending',attempt,part])
                return attempt
            i=transact(db,admit)
            if i is None:return
            if fault=='lost':raise Hold()
            sent.append(i)
            if fault=='timeout':raise Hold()
            body='bad' if fault in ('bad','pause') or (fault=='range' and not i) else 'good'
            if during:during()
            def settle():
                record=json.dumps([side,key,'pending',i,part],sort_keys=True).encode()
                if db.execute('SELECT COUNT(*) FROM events WHERE body=?',(record,)).fetchone()[0]!=1:raise Hold()
                write(db,marker,[side,key,'accepted' if body=='good' else 'rejected',i,body,part])
                if fault=='disconnect':raise Hold()
            transact(db,settle)
            if fault=='pause':raise Hold()
            if body=='good':return
    finally:db.close()
def must_hold(*a,**kw):
    try:replay(*a,**kw)
    except (Hold,sqlite3.OperationalError,FileNotFoundError):return
    raise AssertionError()
for fault in ('pause','bad','timeout','lost','disconnect','range','cancel','missing','row','marker','swapped'):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        open_store(p,True).close()
        sent=[]
        if fault in ('pause','bad','timeout','lost','disconnect'):
            must_hold(p,sent,fault=fault)
            before=sent[:]
            must_hold(p,sent,key='other')
            assert before==sent
            if fault=='pause':
                replay(p,sent)
                assert sent==[0,1]
            else:must_hold(p,sent)
        else:
            replay(p,sent,fault=fault)
            if fault=='cancel':assert not sent
            if fault=='missing':(p/'work/calls.db').unlink()
            if fault=='marker':(p/'audit/2').unlink()
            if fault in ('row','swapped'):
                db=open_store(p)
                db.execute('DELETE FROM events WHERE id=2' if fault=='row' else "UPDATE events SET body=x'00' WHERE id=2")
                db.close()
            if fault in ('row','missing','marker','swapped'):must_hold(p,sent)
            else:replay(p,sent)
        expected=[0,1] if fault in ('pause','bad','range') else [] if fault=='lost' else [0]
        assert sent==expected,(fault,sent)
        print(fault,'stub attempts',sent)
print('No external calls. Assumes single lesson, multiple parts, fixed trusted audit folder, fails closed on divergence.')

with tempfile.TemporaryDirectory() as td:
    p=Path(td)
    open_store(p,True).close()
    sent=[]
    replay(p,sent)
    must_hold(p,sent,key='v2')
    assert sent==[0]
    replay(p,sent,part=2,key='v2')
    replay(p,sent,part=2,key='v2')
    must_hold(p,sent,part=1,key='v2')
    replay(p,sent,side='A')
    assert sent==[0,0,0]
    print('changed key after success held; distinct part and side independent; repeated identical hit')

with tempfile.TemporaryDirectory() as td:
    p=Path(td)
    open_store(p,True).close()
    sent=[]
    must_hold(p,sent,fault='pause')
    replay(p,sent,part=2,key='two')
    replay(p,sent)
    must_hold(p,sent,part=3)
    must_hold(p,sent,stage='zoom')
    replay(p,sent,stage='zoom',key='zoom1')
    assert sent==[0,0,1,0]
    replay(p,sent,stage='merge',key='merge1',during=lambda:(p/'audit/extra').touch())
    must_hold(p,sent,part=4,key='four')
    assert sent==[0,0,1,0,0]
    db=open_store(p)
    assert json.loads(db.execute('SELECT body FROM events ORDER BY id DESC LIMIT 1').fetchone()[0])[2]=='accepted'
    db.close()
    print('retry across distinct parts, stage separation, duplicate identity held, result retained on foreign marker; subsequent dispatch held')
