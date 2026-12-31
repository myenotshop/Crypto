"""Time both kernels including complete serialized responses and packet ingestion."""
import json
import sys
import platform
import random
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns
from statistics import median
if __package__:
    from .incremental import Stream, old
else:
    from incremental import Stream, old

BASE=Path(__file__).resolve().parent
P=BASE.parent
if __package__:
    from ..training35.practice import datasets, PINS, digest, save
else:
    from hq15.training35.practice import datasets, PINS, digest, save

def memory(folder):
    return json.loads((P/folder/'practice_copy/memory.json').read_text())['rule']


PRICES=memory('training34')
RULE=memory('training35')


def traces(late):
    out=[]
    for _,rows,_ in datasets():
        groups=[[] for _ in rows]
        for r in rows:
            t=r['end']
            if late and t%5==2 and t+2<=len(rows):
                t+=2
            groups[t-1].insert(0,dict(r,received=t))
        out.append(groups)
    return out


def evaluate(scenarios,fast):
    answers=[]
    for batches in scenarios:
        if fast:
            state=Stream(PRICES,RULE)
        else:
            all_rows=[]
        for t,new in enumerate(batches,1):
            if fast:
                answer=state.advance(t,new)
            else:
                all_rows.extend(new)
                answer=old.read(dict(t=t,rows=all_rows),PRICES,RULE)
            answers.append(json.dumps(answer).encode())
    return answers


def compare(a,b):
    if len(a)!=len(b):
        raise ValueError('lost snapshot')
    for j,(left,right) in enumerate(zip(a,b)):
        if left!=right:
            raise AssertionError((j,left,right))


def bench(late,cycles=5):
    scenarios=traces(late)
    baseline=evaluate(scenarios,False)
    compare(baseline,evaluate(scenarios,True))
    samples=[[],[]]
    for k in range(cycles):
        for fast in ((False,True) if k%2==0 else (True,False)):
            start=perf_counter_ns()
            got=evaluate(scenarios,fast)
            elapsed=perf_counter_ns()-start
            compare(baseline,got)
            samples[fast].append(elapsed)
    a,b=(median(s) for s in samples)
    order=list(range(len(baseline)))
    random.Random(35).shuffle(order)
    return dict(streams=len(scenarios),steps=len(baseline),byte_mismatch=0,
                delayed=sum(p['end']!=p['received'] for batch in scenarios for step in batch for p in step),
                blocked_steps=baseline.count(b'null'),old_ms=round(a/1e6,3),new_ms=round(b/1e6,3),
                ratio=round(a/b,3),before_ns=samples[0],after_ns=samples[1],
                response_sha256=sha256(b'\n'.join(baseline[i] for i in order)).hexdigest())


if __name__=='__main__':
    for name,h in PINS.items():
        if digest(P/name)!=h:
            raise ValueError(name)
    if digest(P/'training35/practice_copy/memory.json')!='c574f283bd74c8314bfa4d91001aa740f74ad1b2856da0d21c44c592d6837a0c':
        raise ValueError('memory')
    report=dict(python=platform.python_version(),system=platform.system(),
                files={f:digest(BASE/f) for f in ('measure.py','incremental.py')},
                rules=[PRICES,RULE],normal=bench(False),late=bench(True))
    save(BASE/'result.json',report)
    print(json.dumps(report,indent=2))
