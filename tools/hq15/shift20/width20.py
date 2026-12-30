"""Compare one/two in-flight parts on the original ordered + review_one. Artificial delays only."""
import inspect,sys,json,statistics,time,threading
import concurrent.futures as futures
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import timing20 as bench
if not __debug__:raise RuntimeError('checks required')
raw=Path(sys.argv[1]).read_bytes()
def execute(width,serial,fix):
    scope=bench.load(raw,False)
    scope.update(ThreadPoolExecutor=futures.ThreadPoolExecutor,wait=futures.wait,FIRST_COMPLETED=futures.FIRST_COMPLETED)
    scope['watch'].same_job=lambda pool,func,x:pool.submit(func,x)
    actual=scope['review_one']
    def review(folder,meta,side,limit,*args):
        limit.width=width
        limit.gate=bench.SimpleNamespace(wake=lambda:None)
        out=actual(folder,meta,side,limit,*args)
        progress=args[-1]
        if fix:
            for k in ['links','empty_parts']:
                if k in progress:progress[k].sort()
        return out
    scope['review_one']=review
    guard,service=threading.Lock(),threading.Lock()
    times=[]
    def wrap(fn):
        def wrapped(side,exe,prompt,pics,tmp):
            fmt,data=map(json.loads,prompt.splitlines()[-2:])
            stage='board' if 'detail' in fmt else 'zoom' if pics else 'merge'
            start=time.monotonic_ns()
            with (service if serial else threading.Lock()):
                ready=time.monotonic_ns()
                delay=.024 if stage=='board' and data['lines'][0][0]==1 else .003
                time.sleep(delay)
                end=time.monotonic_ns()
            with guard:
                times.append((start,ready,end,stage))
                return fn(side,exe,prompt,pics,tmp)
        return wrapped
    # Synthetic stand-in, no client executable. Serialize bookkeeping only.
    source=inspect.getsource(bench.run)
    assert source.count('request=model,')==1
    env=dict(vars(bench),wrap=wrap)
    exec(source.replace('request=model,','request=wrap(model),'),env)
    start=time.monotonic_ns()
    output,calls,quota=env['run'](scope,None,'fixed',n=24,sides='B')
    elapsed=(time.monotonic_ns()-start)/1e6
    assert sum(calls.values())==len(times)==quota['B']
    peak=max(sum(s<=a<e for s,r,e,k in times) for a,_,_,_ in times)
    assert peak<=width
    return json.loads(output)['B'],calls,elapsed,sum(r-s for s,r,e,k in times)/1e6,peak
def main():
    base,calls,*_=execute(1,False,False)
    parallel,cmp,*_=execute(2,False,False)
    assert cmp==calls and base[0]==parallel[0] and sorted(parallel[1]['links'])==base[1]['links']
    print('before correction: identical parts + summary; identical multiset; different raw link order:',base[1]!=parallel[1])
    print('24 synthetic parts, side B, fake service 3 ms (first board 24 ms), no model requests')
    print('calls per run',dict(calls))
    for serial in [False,True]:
        results={1:[],2:[]}
        for w in [1,2,2,1,1,2,2,1]:
            out,count,ms,blocked,peak=execute(w,serial,True)
            assert out==base and count==calls
            results[w].append((ms,blocked,peak))
        med=[statistics.median(t[0] for t in results[w]) for w in (1,2)]
        print('single service slot' if serial else 'independent slots','median wall ms (1,2)',*[round(t,2) for t in med],
            'ratio',round(med[0]/med[1],3),'median total wait ms at width 2',round(statistics.median(t[1] for t in results[2]),2))
    print('16/16 fixed runs matched serial output including progress. Not an estimate for L1.')
if __name__=='__main__':main()
