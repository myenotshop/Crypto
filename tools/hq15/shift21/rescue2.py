"""Isolated incident fixture. No client, no dispatch or live database. All artefacts temporary."""
import json,sqlite3,tempfile,hashlib,os,sys,subprocess
from pathlib import Path
if not __debug__:raise RuntimeError()
def freeze(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def sha(v):return hashlib.sha256(v).hexdigest()
def save(p,b):
    with p.open('xb') as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
def stop(mark,target):
    if mark==target:os._exit(71)
def produce(root,when,case):
    req=freeze(case)
    save(root/'request',req)
    stop('intent',when)
    save(root/'test.db',b'')
    db=sqlite3.connect(root/'test.db',isolation_level=None)
    db.execute('CREATE TABLE events(id INTEGER PRIMARY KEY,event BLOB NOT NULL)')
    def record(item,phase):
        db.execute('BEGIN IMMEDIATE')
        seq=db.execute('INSERT INTO events(event) VALUES(?)',(item,)).lastrowid
        stop(phase+'-insert',when)
        save(root/str(seq),sha(item).encode())
        stop(phase+'-marker',when)
        db.commit()
        stop(phase+'-commit',when)
    record(freeze(['pending',sha(req)]),'reserve')
    stop('before',when)
    reply=freeze([sha(req),'synthetic only'])
    stop('after',when)
    with (root/'answer').open('xb') as f:
        f.write(reply[:8]);f.flush()
        stop('partial',when)
        f.write(reply[8:]);f.flush();os.fsync(f.fileno())
    stop('saved',when)
    save(root/'digest',sha(reply).encode())
    stop('paired',when)
    record(freeze(['candidate',sha(req),sha(reply)]),'finish')
    db.close()
def snapshot(root):
    if not root.is_dir() or root.is_symlink():raise ValueError()
    result={}
    for f in sorted(root.iterdir()):
        if f.is_symlink() or not f.is_file():raise ValueError()
        result[f.name]=f.read_bytes()
    return result
def inspect_stable(a,case):
    try:
        if set(a)-{'request','answer','digest','test.db','test.db-journal','1','2'}:return 'unexpected'
        req=freeze(case)
        if 'request' not in a:return 'missing request record'
        if a['request']!=req:return 'wrong request'
        if 'test.db' not in a:return 'missing database'
        if 'test.db-journal' in a:return 'interrupted, retain all'
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'db'
            save(p,a['test.db'])
            db=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
            try:
                if db.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]:return 'bad DB'
                rows=db.execute('SELECT id,event FROM events ORDER BY id').fetchall()
            finally:db.close()
        if len(rows) not in (1,2):return 'divergence'
        if any(n!=i or a.get(str(n))!=sha(b).encode() for i,(n,b) in enumerate(rows,1)):return 'divergence'
        if ('2' in a)!=(len(rows)==2) or rows[0][1]!=freeze(['pending',sha(req)]):return 'divergence'
        if 'answer' not in a and 'digest' not in a and len(rows)==1:return 'unknown'
        raw=a.get('answer')
        if not raw or a.get('digest')!=sha(raw).encode():return 'unverified file'
        if raw!=freeze([sha(req),'synthetic only']):return 'wrong binding'
        if len(rows)==1:return 'saved, review required'
        if rows[1][1]!=freeze(['candidate',sha(req),sha(raw)]):return 'divergence'
        return 'recorded, review required'
    except (ValueError,OSError,sqlite3.Error,TypeError):return 'unreadable'

def report(root,case,between=None):
    try:
        a=snapshot(root)
        if between:between()
        if a!=snapshot(root):return ('unstable','unknown','unchecked')
    except (ValueError,OSError):return ('unreadable','unknown','unchecked')
    state=inspect_stable(a,case)
    if 'answer' not in a:return (state,'absent','unchecked')
    req=freeze(case)
    bound=(a.get('request')==req and a.get('digest')==sha(a['answer']).encode() and
           a['answer']==freeze([sha(req),'synthetic only']))
    return (state,'present','fixture match' if bound else 'unchecked')

case=['fictional lesson','B','board',1,'profile X',0]
if len(sys.argv)>1:
    if sys.argv[1]!='test-child':raise ValueError()
    produce(Path(sys.argv[2]),sys.argv[3],case)
    sys.exit(0)
for mark in ['intent','reserve-insert','reserve-marker','reserve-commit','before','after','partial','saved','paired','finish-insert','finish-marker','finish-commit','complete']:
    with tempfile.TemporaryDirectory() as path:
        root=Path(path)
        child=subprocess.run([sys.executable,'-IB',__file__,'test-child',path,mark])
        assert child.returncode==(0 if mark=='complete' else 71)
        original=snapshot(root)
        label,presence,integrity=report(root,case)
        assert original==snapshot(root)
        print(mark,label,presence,integrity)
        assert (presence=='present')==('answer' in original)
        if mark in ('reserve-commit','before','after'):assert label=='unknown'
        if mark in ('partial','saved'):assert label=='unverified file'
        if mark=='paired':assert label=='saved, review required'
        if mark in ('finish-commit','complete'):assert label=='recorded, review required'
        if mark.endswith(('insert','marker')):assert label=='interrupted, retain all'
        if mark=='complete':
            for i in range(len(case)):
                changed=case.copy();changed[i]='alternative'
                assert report(root,changed)==('wrong request','present','unchecked')
            for p in sorted(root.iterdir()):
                initial=p.read_bytes()
                p.unlink()
                state,found,check=report(root,case)
                assert 'review required' not in state and (found=='absent')==(p.name=='answer')
                if p.name=='test.db':assert (state,found,check)==('missing database','present','fixture match')
                print('missing',p.name,state,found,check)
                save(p,initial)
            assert report(root,case,lambda:save(root/'3',b'x'))==('unstable','unknown','unchecked')
            (root/'3').unlink()
            other=freeze(['other','synthetic only'])
            (root/'answer').write_bytes(other)
            (root/'digest').write_bytes(sha(other).encode())
            assert report(root,case)==('wrong binding','present','unchecked')
print('No sending or acceptance. Linux process loss only, no power loss. Synthetic body is known to the test oracle.')
