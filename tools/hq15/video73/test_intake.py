import shutil
from tempfile import TemporaryDirectory
from fixture import *
from adapter import attach
def reject(fn,phrase):
    try:fn()
    except ValueError as e:
        if phrase not in str(e):raise
        return
    raise AssertionError(phrase)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def test():
    if not __debug__:raise RuntimeError("Use Python without -O")
    with TemporaryDirectory() as t:
        t=Path(t)
        code=attach(source(),(SRC/'window.py').read_text('utf8'))
        b=load(code)
        d=t/'Тест архивы'
        out=d/'L1-Unpacked'
        fixture(b,d)
        z=d/b.NAMES[0]
        with zipfile.ZipFile(z,'w') as arc:arc.writestr('test','not real media')
        assert list(b.collect({},folder=d))==list(range(9))
        z.unlink()
        print('IN01.1 · 00 + 8 queue only')
        valid=b.collect({},folder=d)
        inputs={p:digest(p) for p in valid.values()}
        ev=threading.Event()
        events=[]
        def verify(files):
            return b.process(files,out,ev,lambda *a:events.append(a))
        p=d/b.NAMES[4]
        cp=d/(p.stem+' (1).zip')
        shutil.copyfile(p,cp)
        reject(lambda:b.collect({},folder=d),'04')
        cp.unlink()
        p.unlink()
        reject(lambda:b.collect(valid,folder=d),'04')
        reject(lambda:verify({i:p for i,p in valid.items() if i!=4}),'04')
        print('IN01.3, IN01.4 · missing and duplicate before writing')
        for body,msg in [(b'short','04'),(b'X'*b.LIMIT,'SHA-256')]:
            write(p,body)
            reject(lambda:verify(valid),msg)
            assert not out.exists()
        print('IN01.5, IN02.1, IN02.2 · wrong length, same size foreign payload rejected with no output')
        write(p,b'\4'*b.LIMIT)
        assert inputs[p]==digest(p)
        reverse=b.collect({},list(reversed(list(valid.values()))))
        assert list(reverse)==list(range(1,9))
        def interrupt(k,i,v):
            if k=='progress' and i==4:
                ev.set()
        try:b.process(reverse,out,ev,interrupt)
        except InterruptedError:pass
        else:raise AssertionError('stop')
        published=sorted(out.iterdir())
        assert published==[out/valid[i].stem for i in range(1,4)]
        previous=[(p/'video.bin').stat().st_mtime_ns for p in published]
        assert inputs=={p:digest(p) for p in valid.values()}
        ev.clear()
        for i in [1,4]:
            path=valid[i]
            saved=path.read_bytes()
            stat=path.stat()
            write(path,b'Q'*b.LIMIT)
            os.utime(path,ns=(stat.st_atime_ns,stat.st_mtime_ns))
            assert path.stat().st_size==stat.st_size
            reject(lambda:verify(valid),'отличается' if i==1 else 'SHA-256')
            assert sorted(out.iterdir())==published
            assert previous==[(p/'video.bin').stat().st_mtime_ns for p in published]
            path.write_bytes(saved)
        print('resume · same filename, ZIP length and mtime, changed #01 or #04 blocked')
        b=load(code)
        fixture(b,t/'restart')
        events.clear()
        assert 'SHA-256' in verify(valid)
        assert [i for k,i,v in events if k=='step']==list(range(4,9))
        assert [i for k,i,v in events if k=='reused']==list(range(1,4))
        ui=[v*len(valid)/16 if k=='verify' else len(valid)/2+v/2 for k,_,v in events]
        assert ui==sorted(ui) and ui[0]==0 and ui[-1]==8
        assert "bar['value']=v if set(files)=={0}" in code
        print('progress · verification and writing monotonic to 8')
        assert previous==[(p/'video.bin').stat().st_mtime_ns for p in published]
        assert inputs=={p:digest(p) for p in valid.values()}
        print('IN02.3–IN02.5 · reverse order, stop inside 04, fresh instance writes only 04–08, 01–03 unchanged')
        for p in valid.values():p.unlink()
        files=b.collect({},folder=out)
        assert files==b.collect({},folder=d)
        events.clear()
        assert 'SHA-256' in verify(files)
        assert not [i for k,i,v in events if k=='step']
        files[6].write_bytes(b'Z'*b.LIMIT)
        reject(lambda:verify(files),'SHA-256')
        print('IN01.2, IN02.6 · ready without ZIP, ordered digest, same-size tampering rejected')
        d=t/'race'
        out=d/'L1-Unpacked'
        fixture(b,d)
        def change(k,i,v):
            if k=='step' and i==1:write(d/b.NAMES[1],b'X'*b.LIMIT)
        reject(lambda:b.process(b.collect({},folder=d),out,ev,change),'изменилась')
        assert not list(out.iterdir())
        print('changed after preflight · failed before publication')
if __name__=='__main__':test()
