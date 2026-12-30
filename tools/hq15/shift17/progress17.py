"""Use this installer instead of status17.install for the combined queue."""
from pathlib import Path
from types import SimpleNamespace
import sys,threading
sys.path.insert(0,str(Path(__file__).resolve().parent))
import status17

def install(module,opener=None):
    status17.install(module,opener)
    old=module.process
    def run(files,out,stop,event):
        def emit(action,i,value):
            if i==0 and action in ('done','reused'):
                value=len(files)
            event(action,i,value)
        return old(files,out,stop,emit)
    module.process=run
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    for count in (1,9):
        for mode in ('done','reused'):
            def fake(files,out,stop,event):
                event('step',0,0)
                event(mode,0,1)
                for j in range(1,count):event('done',j,j+1)
                return 'ok'
            for installer in [status17.install,install]:
                m=SimpleNamespace(process=fake,_verify00=None,_layout00=None,disk=None)
                installer(m,object())
                log=[]
                m.process(dict.fromkeys(range(count)),None,threading.Event(),lambda *e:log.append(e))
                values=[v for action,i,v in log]
                if installer is install:
                    assert values==sorted(values) and log[-1]==(mode,0,count)
                elif count==9:assert values[-2:]==[9,1]
                print(installer.__module__,count,mode,values)
