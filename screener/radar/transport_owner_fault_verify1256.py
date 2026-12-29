import os, sys, tempfile, time, subprocess, resource
from pathlib import Path
import transport_authority1254 as T

def attempt(g, mode):
    a=T.Authority(g, lock_timeout=.15)
    def send():
        marker=g.parent/'dispatch'
        with marker.open('a') as f: f.write(mode+'\n')
        if mode in ('A','io'):
            (g.parent/'started').touch()
            deadline=time.monotonic()+5
            while not (g.parent/'release').exists():
                if time.monotonic()>deadline: raise RuntimeError('test deadline')
                time.sleep(.002)
        if mode=='io': resource.setrlimit(resource.RLIMIT_FSIZE,(0,resource.RLIM_INFINITY))
        return T.Observation(200, headers_complete=True)
    try: a.run_synthetic(send); print('ok')
    except T.Denied as e: print(e.reason)

def child(g, mode):
    return subprocess.Popen([sys.executable,__file__,'child',str(g),mode],stdout=subprocess.PIPE,text=True)
def result(p):
    out=p.communicate(timeout=6)[0].strip()
    assert p.returncode==0
    return out
def case(mode):
    with tempfile.TemporaryDirectory(prefix='own1256-') as d:
        p=Path(d); g=T.provision_synthetic(p/'g'); a=child(g,'io' if mode=='io' else 'A')
        try:
            deadline=time.monotonic()+3
            while not (p/'started').exists():
                assert a.poll() is None and time.monotonic()<deadline
                time.sleep(.002)
            lock=g/'owner.lock'
            if mode in ('replace','restore'):
                lock.rename(p/'old')
                lock.touch()
            elif mode=='unlink': lock.unlink()
            b=None if mode=='io' else result(child(g,'B'))
            if mode=='restore': (p/'old').replace(lock)
            (p/'release').touch(); aa=result(a)
            if mode=='unlink': lock.touch()
            cc=result(child(g,'C'))
            markers=(p/'dispatch').read_text().splitlines()
            if mode=='normal': assert (aa,b,cc,markers)==('ok','queue-timeout','ok',['A','C'])
            else: assert len(markers)==1 and cc.startswith('unknown') and aa!='ok' and b!='ok'
            print(mode, aa,b,cc,markers)
        finally:
            if a.poll() is None: a.kill(); a.wait()
if __name__=='__main__':
    if len(sys.argv)>1: attempt(Path(sys.argv[2]),sys.argv[3])
    else:
        for mode in ('normal','replace','unlink','restore','io'):
            for _ in range(3): case(mode)
        print('PASS 15/15 independent process scenarios')
