"""Offline. python3 -I -B resume_test.py [original_work r2_work]"""
import sys,os,hashlib,json,tempfile,time,zipfile,statistics,subprocess,threading
from pathlib import Path
from unittest.mock import patch

def make(root,count,size):
    hashes={}
    def add(name,data):
        (root/name).write_bytes(data)
        hashes[name]=hashlib.sha256(data).hexdigest()
    add('lesson.json',json.dumps({'picks':[{'i':i} for i in range(count)]}).encode())
    add('timeline.csv',b'time,index\n')
    add('index.html',b'<html></html>')
    for i in range(count):
        add('f%08d.png'%i,i.to_bytes(4,'little')+b'Z'*(size-4))
    with zipfile.ZipFile(root/'lesson.zip','w',compression=zipfile.ZIP_STORED) as z:
        for n in hashes:z.write(root/n,n)
    with (root/'lesson.zip').open('rb') as f:hashes['lesson.zip']=hashlib.file_digest(f,'sha256').hexdigest()
    (root/'receipt.json').write_text(json.dumps(dict(key='key',hashes=hashes)))

def load(path):
    sys.path.insert(0,str(Path(path).resolve()))
    import engine,budget,watch
    return engine,budget,watch

def run(path,root):
    e,b,w=load(path)
    gate=b.Allowance(None)
    b.current.set(gate)
    gate.stop()
    try:stopped='miss' if e.get_ready(root,'key') is None else 'accepted'
    except e.IntakeError:stopped='stopped'
    b.current.set(b.Allowance(None))
    start=time.perf_counter()
    m=e.get_ready(root,'key')
    elapsed=time.perf_counter()-start
    assert len(m['picks'])==16673
    print(json.dumps([elapsed,stopped,hashlib.sha256(json.dumps(m).encode()).hexdigest()]))

def bench(paths):
    with tempfile.TemporaryDirectory() as d:
        make(Path(d),16673,16384)
        results=[[] for path in paths]
        digests=set()
        for j in range(8):
            for i in (range(len(paths)) if j%2==0 else reversed(range(len(paths)))):
                dt,stop,digest=json.loads(subprocess.check_output([sys.executable,'-I','-B',__file__,'--run',paths[i],d]))
                digests.add(digest)
                if j:results[i].append(dt)
                else:print(paths[i],stop,flush=True)
        assert len(digests)==1
        print('meta',digests.pop())
        for p,t in zip(paths,results):print(p,[round(x,4) for x in t],round(statistics.median(t),4))

def tests():
    e,b,w=load(Path(__file__).parent/'work')
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)/'lesson'
        root.mkdir()
        make(root,64,4096)
        g=b.Allowance(None)
        b.current.set(g)
        j=w.Run(Path(d)/'run.json')
        w.audit.set(j)
        def check():return e.get_ready(root,'key')
        assert check() and j.raw['cache_verify']['result']=='hit'
        assert j.raw['cache_verify']['files']==68
        assert e.get_ready(root,'bad') is None
        for n in ['lesson.zip','f00000032.png','index.html','timeline.csv','lesson.json']:
            f=root/n
            old=f.read_bytes()
            st=f.stat()
            f.write_bytes(bytes([old[0]^1])+old[1:])
            os.utime(f,ns=(st.st_atime_ns,st.st_mtime_ns))
            assert check() is None and j.raw['cache_verify']['result']=='miss'
            f.unlink()
            assert check() is None
            f.write_bytes(old)
            assert check()
        for n in ['f00000002.png','lesson.zip','receipt.json']:
            f=root/n
            t=Path(d)/'link-target'
            f.rename(t)
            f.symlink_to(t)
            assert check() is None
            f.unlink()
            t.rename(f)
        assert check()
        assert g.toggle_pause()
        with e.ThreadPoolExecutor(1) as pool:
            future=w.same_job(pool,check)
            try:
                for _ in range(200):
                    if g.pause_state()[4]:break
                    time.sleep(.005)
                assert g.pause_state()[4] and not future.done()
            finally:g.stop()
            assert isinstance(future.exception(timeout=3),e.IntakeError)
        data=json.loads(j.path.read_bytes())
        assert data['defer_requested'] and data['cache_verify']['result']=='stopped'
        assert data['manual_pauses']==1 and 'link-target' not in str(data)
        g=b.Allowance(None)
        b.current.set(g)
        j=w.Run(Path(d)/'next.json')
        w.audit.set(j)
        assert check()
        g.stop(closed=True)
        j.flush()
        assert not j.raw['defer_requested']
        print('PASS content, mtime, missing, links, pause, defer, recovery, close')
if __name__=='__main__':
    if sys.argv[1:2]==['--run']:run(sys.argv[2],Path(sys.argv[3]))
    elif len(sys.argv)>1:bench([*sys.argv[1:],'work'])
    else:tests()
