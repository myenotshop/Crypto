"""Offline candidate pairing the existing verification and guarded reader. No installation."""
from pathlib import Path
from contextlib import contextmanager
import sys,threading
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'in00'))
import hold00
def protect(verify,opener,layout,disk):
    def validate(root,frames,index,stop):
        if stop.is_set():raise InterruptedError('Остановлено')
        return verify(root,frames,index,stop)
    inner=hold00.guarded(validate,opener,layout,disk)
    def wrapped(root,frames,index,stop):
        result=inner(root,frames,index,stop)
        if stop.is_set():raise InterruptedError('Остановлено')
        layout(root,frames)
        if stop.is_set():raise InterruptedError('Остановлено')
        return result
    return wrapped
def attach(module,opener=None):
    if getattr(module,'_guard17',False):raise RuntimeError('already attached')
    if opener is None:
        if sys.platform!='win32':raise OSError('Windows only')
        opener=hold00.readonly
    module._verify00=protect(module._verify00,opener,module._layout00,module.disk)
    module._guard17=True
def probe(factory,at,action):
    frames={str(i)+'.png' for i in range(398)}
    stop=threading.Event()
    active=[];seen=[];checked=[];extra=[]
    @contextmanager
    def acquire(path):
        n=len(seen)+1
        if n==at and action=='fail':raise PermissionError('busy')
        active.append(path);seen.append(path)
        try:
            if n==at and action=='stop':stop.set()
            yield
        finally:
            assert active.pop()==path
            if n==at and action=='close':stop.set()
            if n==at and action=='add':extra.append('new')
    def verify(*args):
        checked.append(len(active))
        assert len(set(active))==400
        return 'ok'
    def layout(*args):
        if extra:raise ValueError('new')
    fn=factory(verify,acquire,layout,lambda p:None)
    def invoke():return fn(Path('fake'),frames,None,stop)
    try:result=invoke()
    except (InterruptedError,PermissionError,ValueError) as exc:result=type(exc).__name__
    assert not active
    first=(result,len(seen),len(checked))
    seen.clear();checked.clear();stop.clear();extra.clear()
    action='none'
    assert invoke()=='ok' and not active and checked==[400]
    return first
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    for action,positions in [('stop',[1,197,399,400]),('fail',[1,200,400]),('close',[400,1]),('add',[1])]:
        for at in positions:
            old=probe(hold00.guarded,at,action)
            new=probe(protect,at,action)
            assert new[0]==dict(stop='InterruptedError',fail='PermissionError',close='InterruptedError',add='ValueError')[action]
            if action in ('stop','fail'):assert new[2]==0
            print(action,at,old,'=>',new,'clean restart')
    print('mock only, Windows acceptance open')
