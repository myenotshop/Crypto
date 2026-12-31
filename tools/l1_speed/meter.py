"""Offline pilot adapter. Observe requests, never create, retry, or change them."""
from contextlib import contextmanager
import json, threading, time

@contextmanager
def measured(readers, dest, clock=time.monotonic_ns):
    original = readers.request
    lock = threading.Lock()
    start = clock()
    active = {'A':0,'B':0}
    serial = 0
    # A fresh destination avoids replacing evidence from another run.
    with dest.open('x', encoding='ascii') as file:
        def emit(row):
            file.write(json.dumps(row,separators=(',',':'))+'\n')
            file.flush()
        def track(side,exe,prompt,images,folder):
            nonlocal serial
            stage = 'text'
            if images:
                stage = 'sheet' if all(x.name.startswith('sheet') for x in images) else 'individual'
            with lock:
                serial += 1
                ident = serial
                active[side] += 1
                emit(dict(id=ident,side=side,event='begin',ns=clock()-start,
                          concurrency=active[side],stage=stage,images=len(images)))
            returned = False
            try:
                result=original(side,exe,prompt,images,folder)
                returned=True
                return result
            finally:
                with lock:
                    active[side] -= 1
                    emit(dict(id=ident,side=side,event='return' if returned else 'error',ns=clock()-start))
        readers.request = track
        try:
            yield
        finally:
            readers.request = original

def summarize(rows):
    active={}
    counts={}
    peak={'A':0,'B':0}
    intervals={}
    duration=0
    last=0
    for row in rows:
        at=row['ns']
        if at<last:raise ValueError('clock')
        if active:duration+=at-last
        last=at
        k=row['id']
        side=row['side']
        if row['event']=='begin':
            if k in active or k in intervals:raise ValueError('duplicate')
            active[k]=row
            current=sum(x['side']==side for x in active.values())
            if current!=row['concurrency']:raise ValueError('lost record')
            peak[side]=max(peak[side],current)
        else:
            first=active.pop(k)
            if row['event'] not in ('error','return') or first['side']!=side:raise ValueError('event')
            key=side+'_'+first['stage']+'_'+row['event']
            counts[key]=counts.get(key,0)+1
            intervals[k]=at-first['ns']
    if active:raise ValueError('incomplete')
    return dict(peak=peak,counts=counts,union_ns=duration,summed_ns=sum(intervals.values()))

if __name__=='__main__':
    import sys
    with open(sys.argv[1],encoding='ascii') as f:
        print(json.dumps(summarize(map(json.loads,f)),indent=2))
