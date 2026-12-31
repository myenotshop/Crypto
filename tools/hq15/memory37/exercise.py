"""Standalone synthetic checks. Inputs are pinned Python sources, no lesson files."""
from pathlib import Path
import os
import sys
import types
from unittest.mock import patch as mock_patch
from statistics import median
from time import perf_counter_ns
import platform
import json
import hashlib
if __package__:
    from .fast_memory import local_readers,PINS
else:
    from fast_memory import local_readers,PINS

HERE=Path(__file__).resolve().parent
SOURCE=Path(os.environ.get('ORIGINAL15','/tmp/orig15'))


def readers():
    sources={n:(SOURCE/n).read_bytes().decode('utf-8') for n in PINS}
    modules=[]
    with mock_patch.dict(sys.modules):
        for name,body in (sources|local_readers(sources)).items():
            mod=types.ModuleType(name[:-3])
            sys.modules[mod.__name__]=mod
            exec(compile(body,name,'exec'),vars(mod))
            modules.append(mod)
    return modules


def sample(m,count,seed=0):
    modern=m.SCHEMA.endswith('/2')
    if not modern:
        count=2
    video=hashlib.sha256(str(seed).encode()).hexdigest()
    captions=hashlib.sha256(b'synthetic').hexdigest()
    obj=dict(video=video,captions=captions,frames=count*6,cues=count,
             status='candidate',reviews={},schema=m.SCHEMA)
    if modern:
        obj.update(pictures=count*6,mode='study')
    for name in m.AUTHORS:
        def text(i):
            return {k:f'{name} {i} {j}. Пример учебной заметки. Сначала отмечаем область и ждём подтверждения. '
                    'Положение точки уточняется по следующему наблюдению.' for j,k in enumerate(m.FIELDS)}
        review=dict(summary=text('Общее'),parts=[])
        for i in range(count):
            start=i*6
            part=dict(first=start,last=start+5,anchors=[start],shown=[[n,n*40] for n in range(start,start+6)],**text(i))
            if modern:
                part.update(zoom=[],lines=[i+1])
            review['parts'].append(part)
        obj['reviews'][name]=review
    return m.identity(video,captions),obj


def bench(m,fast,count=360):
    key,lesson=sample(m,count)
    payload=m.pack(lesson)
    if payload!=fast.pack(lesson):
        raise ValueError('writer mismatch')
    expected=m.encoded(lesson)
    times=[[],[]]
    first=[]
    host=(m,fast)
    def trial(i):
        start=perf_counter_ns()
        obj=host[i].read_lesson(key,payload.__getitem__)
        elapsed=perf_counter_ns()-start
        if host[i].encoded(obj)!=expected:
            raise ValueError('reader mismatch')
        return elapsed
    for i in (0,1):
        first.append(trial(i))
    for turn in range(7):
        for i in ((1,0) if turn%2 else (0,1)):
            times[i].append(trial(i))
    before,after=map(median,times)
    return dict(schema=m.SCHEMA,files=len(payload),size=sum(map(len,payload.values())),
                parts_per_author=len(lesson['reviews'][m.AUTHORS[0]]['parts']),cold_ns=first,
                before_ns=times[0],after_ns=times[1],before_ms=round(before/1e6,3),
                after_ms=round(after/1e6,3),speedup=round(before/after,3),
                canonical_sha256=hashlib.sha256(expected).hexdigest(),pages=len(fast._pages))


if __name__=='__main__':
    a,b,c,d=readers()
    report=dict(system=platform.system(),python=platform.python_version(),v1=bench(a,c),v2=bench(b,d),
                pins=PINS,patch_sha256=hashlib.sha256((HERE/'fast_memory.py').read_bytes()).hexdigest())
    raw=json.dumps(report,indent=2)
    (HERE/'result.json').write_text(raw+'\n',encoding='utf-8')
    print(raw)
