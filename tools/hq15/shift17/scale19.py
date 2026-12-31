"""Adapter candidate. Use after progress17, without the reserve wrapper."""
from pathlib import Path
import sys,threading
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import progress17

def attach(m):
    process=m.process
    def run(files,out,stop,event):
        def emit(action,i,v):
            if 0 in files and action!='verify':
                if i==0 and action in ('done','reused'):
                    if stop.is_set():raise InterruptedError('cancelled')
                elif action in ('progress','done','reused'):
                    v=min(v,len(files)-0.1)
            event(action,i,v)
        return process(files,out,stop,emit)
    m.process=run

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    for n in (1,9):
        for mode in ('done','reused'):
            for reason in ('ok','fail','stop'):
                def fake(files,out,stop,event):
                    if n==9:
                        for i in range(8):event('verify',i+1,i+1)
                    for i in range(n):
                        event('step',i,i)
                        for j in range(101):event('progress',i,i+j/100)
                        event(mode,i,i+1)
                    if reason=='stop':stop.set()
                    if reason=='fail':raise ValueError('injected')
                m=SimpleNamespace(process=fake,_verify00=None,_layout00=None,disk=None)
                progress17.install(m,object())
                attach(m)
                received=[]
                try:m.process(dict.fromkeys(range(n)),None,threading.Event(),lambda *args:received.append(args))
                except ValueError:assert reason=='fail'
                except InterruptedError:assert reason=='stop'
                else:assert reason=='ok'
                vals=[v if n==1 else v*n/16 if a=='verify' else n/2+v/2 for a,i,v in received]
                assert vals==sorted(vals)
                assert (vals[-1]==n)==(reason=='ok')
                assert (len([a for a,i,v in received if i==0 and a in ('done','reused')])==1)==(reason=='ok')
                tail=[v for a,i,v in received if a=='progress' and i==n-1]
                assert all(x<y for x,y in zip(tail[:90],tail[1:91])) and min(tail[90:])==max(tail[90:])==n-.1
                print(n,mode,reason,round(max(v for v in vals if v<n)/n*100,3),round(vals[-1]/n*100,3))
