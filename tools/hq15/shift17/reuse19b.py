"""Isolated 00-only reuse experiment. No installation or changes to recovered data."""
from pathlib import Path
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib, sys, threading, tempfile, time, statistics
sys.path.insert(0,str(Path(__file__).resolve().parent))
import progress17,check

def install(m,opener):
    progress17.install(m,opener)
    previous=m.process
    normal=m.unpack
    target=ContextVar('verified_single_00',default=None)
    def unpack(*args,**kwargs):
        return (target.get() or normal)(*args,**kwargs)
    m.unpack=unpack
    def process(files,out,stop,event):
        if target.get() is not None:raise RuntimeError('nested intake')
        root=out/'L1-00'
        if set(files)!={0} or not root.exists():
            return previous(files,out,stop,event)
        # The existing strict verifier still authenticates the index and every
        # on-disk file. Skip only the redundant ZIP expansion on this path.
        src=files[0]
        m.check_cancel(stop)
        m.disk(out)
        m.disk(root)
        m.disk(src)
        m.ensure(src.is_file() and src.stat().st_size==329015191,'Размер 00')
        m.ensure(root.is_dir(),'Каталог 00')
        event('step',0,0)
        def stamp():
            st=src.stat()
            return st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns
        def once(i,path,dest,cancel,full,update):
            m.ensure(i==0 and path==src and dest==out and cancel is stop,'Неверный вход')
            m.check_cancel(stop)
            h=hashlib.sha256()
            with path.open('rb') as f:m.copy_stream(f,None,stop,h,lambda n:update(n/329015191))
            m.ensure(h.hexdigest()==m.ZERO,'Копия архива 00 отличается от оригинала.')
            return True
        # Context-local dispatch. Keep the live verification hooks, never
        # rebuild a second module from neighbouring sources during a request.
        pending=[]
        def relay(action,i,value):
            if action=='step':return
            if action=='reused':pending.append((action,i,value))
            elif action=='progress':event(action,i,min(value,1)*0.9)
            else:raise ValueError('unexpected event')
        with opener(src):
            initial=stamp()
            token=target.set(once)
            try:result=previous(files,out,stop,relay)
            finally:target.reset(token)
            m.check_cancel(stop)
            m.ensure(initial==stamp(),'Архив 00 изменён')
        m.check_cancel(stop)
        m.ensure(initial==stamp() and pending==[('reused',0,1)],'Изменение или неполная сверка')
        m.check_cancel(stop)
        event(*pending[0])
        return result
    m.process=process

def test(src):
    if not __debug__:raise RuntimeError('assertions required')
    base=check.module(True)
    fast=check.module(True)
    assert check.digest(src)==base.ZERO
    active=set()
    stop=threading.Event()
    mode='ok'
    @contextmanager
    def opened(p):
        assert p not in active
        active.add(p)
        try:
            if mode=='busy' and len(active)==150:raise PermissionError('busy')
            if mode=='cancel' and len(active)==39:stop.set()
            yield
        finally:
            active.remove(p)
            if mode=='late' and p==src:stop.set()
    progress17.install(base,opened)
    install(fast,opened)
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)
        log=[]
        def run(m,source=src):
            stop.clear()
            log.clear()
            def emit(a,i,v):
                log.append((a,i,v))
                if a in ('reused','done'):assert not active
                if a=='progress' and mode=='reading':stop.set()
            result=m.process({0:source},out,stop,emit)
            assert not active and log[-1][0] in ('reused','done')
            if m is fast and log[-1][0]=='reused':
                assert max(x[2] for x in log[:-1])<=.9
                assert all(x[2]<=y[2] for x,y in zip(log,log[1:]))
            return result
        run(fast)
        def forbid_build(*args):raise AssertionError('must not reassemble module')
        import unittest.mock as mock
        patch=mock.patch.object(check,'module',forbid_build)
        patch.start()
        assert log[-1][0]=='done'
        elapsed={base:[],fast:[]}
        expected=None
        for m in (base,fast,fast,base,base,fast):
            start=time.perf_counter()
            result=run(m)
            if expected is None:expected=result
            assert log[-1]==('reused',0,1) and result==expected
            elapsed[m].append(time.perf_counter()-start)
        a,b=[statistics.median(elapsed[m]) for m in (base,fast)]
        print('real 00 Linux, simulated holds, warm cache, seconds AB BA AB')
        for m in (base,fast):print([round(x,4) for x in elapsed[m]])
        print('medians',round(a,4),round(b,4),'speedup',round(a/b,2))
        def reject(error,source=src):
            try:run(fast,source)
            except error:pass
            else:raise AssertionError(mode)
            assert not active and not any(e[0] in ('done','reused') for e in log)
        for mode in ('reading','busy','cancel','late'):
            reject(PermissionError if mode=='busy' else InterruptedError)
        mode='ok'
        old_check=fast._verify00
        def veto(*args):raise ValueError("late hook applied")
        fast._verify00=veto
        try:reject(ValueError)
        finally:fast._verify00=old_check
        print("post-install verification veto honoured")
        root=out/'L1-00'
        for p in [root/'index.json',root/'audio.flac',next((root/'frames').glob('*.png'))]:
            with p.open('r+b') as f:
                before=f.read(1)
                f.seek(0);f.write(bytes([before[0]^1]));f.flush()
                try:reject(ValueError)
                finally:f.seek(0);f.write(before)
        more=root/'extra'
        more.touch()
        reject(ValueError)
        more.unlink()
        import shutil
        bad=out/'bad.zip'
        shutil.copyfile(src,bad)
        with bad.open('r+b') as f:
            f.seek(2000000);v=f.read(1);f.seek(2000000);f.write(bytes([v[0]^1]))
        reject(ValueError,bad)
        assert run(fast)==expected and check.digest(src)==base.ZERO
        patch.stop()
        print('no module rebuild on reuse')
        print('4 stop/busy paths, 3 same-size disk changes, extra file, ZIP flip rejected; successful restart')
if __name__=='__main__':test(Path(sys.argv[1]).resolve())
