"""Keep the UI's 00 completion pending until the outermost validation has succeeded."""
import sys,threading
from pathlib import Path
from types import SimpleNamespace
from pause17 import attach
def install(module,opener=None):
    process=module.process
    attach(module,opener)
    def wrapped(files,out,stop,event):
        if 0 not in files:return process(files,out,stop,event)
        pending=[]
        def emit(action,i,value):
            if i==0 and action in ('done','reused'):
                pending.append((action,i,value))
            else:event(action,i,value)
        result=process(files,out,stop,emit)
        if stop.is_set():raise InterruptedError('Остановлено')
        if len(pending)!=1:raise ValueError('Неверное число итогов 00')
        event(*pending[0])
        return result
    module.process=wrapped
def test():
    if not __debug__:raise RuntimeError('assertions required')
    from contextlib import contextmanager
    import check
    m=check.module(True)
    active=set()
    @contextmanager
    def acquire(path):
        active.add(path)
        try:yield
        finally:active.remove(path)
    def fake(files,out,stop,event):
        event('step',0,0)
        event(mode,0,1)
        event('done',1,2)
        if reason=='fail':raise ValueError('test')
        if reason=='stop':stop.set()
        return 'ok'
    mod=SimpleNamespace(process=fake,_verify00=m._verify00,_layout00=m._layout00,disk=m.disk)
    install(mod,acquire)
    for mode in ['done','reused']:
        for reason in ['fail','stop','ok']:
            log=[]
            try:result=mod.process({0:1,1:2},None,threading.Event(),lambda *args:log.append(args))
            except ValueError:assert reason=='fail'
            except InterruptedError:assert reason=='stop'
            else:assert reason=='ok' and result=='ok'
            assert (('done',1,2) in log) and (((mode,0,1) in log)==(reason=='ok'))
    print('6 simulated completion paths: no early green status for 00')
    if len(sys.argv)>1:
        import tempfile
        archive=Path(sys.argv[1]).absolute()
        assert check.digest(archive)==m.ZERO
        install(m,acquire)
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            def go():
                log=[]
                def event(*args):
                    if args[0] in ('done','reused'):
                        assert not active
                        log.append(args[0])
                m.process({0:archive},out,threading.Event(),event)
                return log
            assert go()==['done'] and go()==['reused']
            real=m._verify00
            def invalid(*args):
                real(*args)
                raise ValueError('forced final rejection')
            m._verify00=invalid
            log=[]
            try:m.process({0:archive},out,threading.Event(),lambda *e:log.append(e))
            except ValueError as e:assert str(e)=='forced final rejection'
            else:raise AssertionError
            assert not active and all(e[0] not in ('done','reused') for e in log)
        assert check.digest(archive)==m.ZERO
        print('real 00, simulated holds: fresh, reuse, forced rejection after verification passed, original unchanged')
if __name__=='__main__':test()
