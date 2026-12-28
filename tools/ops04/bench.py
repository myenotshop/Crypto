"""Paired local benchmark. Generated fixture only. No inference, disk reads or network in timing."""
import json
from statistics import median
from time import perf_counter
from prepare import git_blob, Index, render


def ts(t):
    return f'{t//3600:02}:{t//60%60:02}:{t%60:02},000'


raw=''.join(f'{i}\n{ts(2*i)} --> {ts(2*i+1)}\nExample {i}\n\n'
            for i in range(1,2325)).encode()
sha=git_blob(raw)
path='курс-транскрипции/Тест.srt'
parts=[(1+i*24,24+i*24,[(1+i*24,10+i*24),(11+i*24,24+i*24)]) for i in range(10)]


def run(reuse):
    idx=Index.build(raw,sha) if reuse else None
    return [render(idx or Index.build(raw,sha),'b'*40,path,*p) for p in parts]


def timed(reuse):
    start=perf_counter()
    result=run(reuse)
    return result,(perf_counter()-start)*1000


if __name__=='__main__':
    timings={True:[],False:[]}
    for i in range(12):
        outputs=[]
        for reuse in (bool(i%2),not bool(i%2)):
            out,t=timed(reuse)
            outputs.append(out)
            timings[reuse].append(t)
        if outputs[0]!=outputs[1]:
            raise ValueError('mismatch')
    cold,warm=median(timings[False]),median(timings[True])
    print(json.dumps(dict(rebuild_ms=cold,once_ms=warm,ratio=cold/warm,raw_ms=timings),indent=2))
