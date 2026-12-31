"""Synthetic pre-selection diagnostics only. No replay, installation or I/O outside test copy."""
import sys, threading, tempfile, hashlib, zipfile, itertools, contextlib
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
if not __debug__:raise RuntimeError("assertions required")
import time17 as t,progress17,check

def flags(items):
    items=tuple(items)
    # Use the original validators, never assign a winner to a tie.
    t.order(items)
    stamps=set()
    out=set()
    for item in items:
        when=item.decision_ms
        if when in stamps:
            out.add(('sequence_unconfirmed',when))
        stamps.add(when)
        values=set()
        for err,price,oi in t.c.select(item).values():
            if err is None:
                if oi in values:out.add(('oi_tie',item.snapshot['id']))
                values.add(oi)
    return sorted(out)

for step,names,backwards in itertools.product((1,1000),('AZ','ZA'),(False,True)):
    a=t.sample('one',1,step)
    b=t.sample('two',0,step)
    candidates=a.snapshot['candidates']
    for row,name in zip(candidates,names):
        row['symbol']=name
        row['inputs']['oi']['value']=2
    if backwards:candidates.reverse()
    tie=('oi_tie','one')
    seq=('sequence_unconfirmed',a.decision_ms)
    assert flags([a,b])==flags([b,a])==sorted([tie,seq])
    ranking=t.c._timeline
    def reverse_rows(batches,exits):
        for when,rows,releases in ranking(batches,exits):
            yield when,list(reversed(rows)),releases
    t.c._timeline=reverse_rows
    try:assert flags(iter([a,b]))==sorted([tie,seq])
    finally:t.c._timeline=ranking
    try:flags([t.replace(a,sequence=None),b])
    except ValueError as exc:assert 'explicit snapshot sequence' in str(exc)
    else:raise AssertionError('missing order allowed')
    oi=candidates[0]['inputs']['oi']
    oi['verified_ms']+=1
    assert flags([a,b])==[seq]
    for k in ('event_ms','verified_ms','available_ms'):oi[k]=a.decision_ms-6000
    assert flags([a,b])==[seq]
    del candidates[0]['inputs']['oi']
    assert flags([a,b])==[seq]
print('8 synthetic configurations: order and tie independent; late, stale, missing excluded; reversed ranking stable, missing order rejected')

def reserve(module,opener):
    progress17.install(module,opener)
    prior=module.process
    def process(files,out,stop,event):
        if 0 not in files:return prior(files,out,stop,event)
        def emit(action,i,v):
            if action in ('done','reused') and i==0:
                if stop.is_set():raise InterruptedError('cancelled')
            elif action!='verify':
                v=min(v,len(files)-0.1*len(files))
            event(action,i,v)
        return prior(files,out,stop,emit)
    module.process=process

def test(archive):
    assert check.digest(archive)==check.module(True).ZERO
    for patch in (progress17.install,reserve):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            m=check.module(True)
            log=[]
            observed=[]
            @contextlib.contextmanager
            def acquire(path):
                yield
            patch(m,acquire)
            real=m._verify00
            def hook(*args):
                real(*args)
                observed.append(max(log))
                if condition=='stop':stop.set()
                if condition=='fail':raise ValueError('late failure')
            m._verify00=hook
            files={0:archive}
            for n in (1,9):
                if n==9:
                    # Real 00 plus eight small synthetic ZIP parts on private copy.
                    m.LIMIT=512*1024*1024
                    payloads=[bytes([i])*1024 for i in range(1,9)]
                    m.VIDEO=hashlib.sha256(b''.join(payloads)).hexdigest()
                    for i,payload in enumerate(payloads,1):
                        files[i]=folder/m.NAMES[i]
                        with zipfile.ZipFile(files[i],'w') as z:z.writestr('video.bin',payload)
                    big=m.LIMIT
                    original=m._original_unpack
                    def small(i,*args):
                        m.LIMIT=big if i==0 else 1024
                        try:return original(i,*args)
                        finally:m.LIMIT=1024
                    m._original_unpack=small
                    m.LIMIT=1024
                out=folder/str(n)
                for condition in ('new','reuse','stop','fail','resume'):
                    stop=threading.Event()
                    log.clear();observed.clear();success=[]
                    def event(action,i,v):
                        log.append(v if n==1 else (v*n/16 if action=='verify' else n/2+v/2))
                        if i==0 and action in ('done','reused'):success.append(action)
                    try:m.process(files,out,stop,event)
                    except InterruptedError:assert condition=='stop'
                    except ValueError as exc:assert condition=='fail' and str(exc)=='late failure',exc
                    else:assert condition in ('new','reuse','resume')
                    good=condition not in ('stop','fail')
                    assert success==(['done' if condition=='new' else 'reused'] if good else [])
                    if patch is reserve:
                        assert observed[0]<n and all(a<=b for a,b in zip(log,log[1:])),log[-5:]
                        assert (log[-1]==n)==good
                    print(patch.__name__,n,condition,'before final',round(observed[0]/n*100,3),'end',round(log[-1]/n*100,3),success)
    assert check.digest(archive)==check.module(True).ZERO
if __name__=='__main__':test(Path(sys.argv[2]).resolve())
