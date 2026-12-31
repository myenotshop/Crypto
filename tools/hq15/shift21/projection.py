"""Audit information lost between the terminal archived stage and v2. No search for a digest."""
import contextlib,runpy,io,json,collections,sys,re
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    r=runpy.run_path(str(Path(__file__).with_name('revisions_zoom.py')))
from bundle import digest,encode,address
from timing20 import load
reader=load(Path(sys.argv[5]).read_bytes(),False)
def observed(p):
    value={k:p[k] for k in ('first','last','rules','observations','gaps')}
    text,sep,tail=value['observations'].partition('\nСвязи SRT → кадр (гипотезы): ')
    if sep:
        pairs=[list(map(int,item.split('→'))) for item in tail.split(', ')]
        assert pairs==sorted(pairs)
        value['observations']=text
    else:
        assert value['gaps'].endswith('\nНет проверяемой связи SRT с кадром в этой части.')
        value['gaps']=value['gaps'].removesuffix('\nНет проверяемой связи SRT с кадром в этой части.')
        pairs=[]
    zoom=p['zoom']
    if not zoom:value['detail']=[]
    value['anchors']=[k for k in p['anchors'] if not zoom or k in zoom]
    value['links']=[x for x in pairs if not zoom or x[1] in zoom]
    return value
for s,who in r['sides'].items():
    counts=collections.Counter()
    examples={}
    for i,pair in enumerate(r['parts'],1):
        p=pair[who]
        guess=observed(p)
        stages=address(r['ref'],s,i)
        obj=json.loads(r['ref'][stages[-1]])
        actual=obj['reply']
        keys=sorted(k for k in guess if encode(guess[k])!=encode(actual[k]))
        assert set(guess)==set(actual) and set(keys)<={'anchors','links'}
        assert sorted(actual['links'])==guess['links']
        assert set(actual['anchors'])<=set(guess['anchors'])
        assert (digest(encode(guess))==obj['output'])==(not keys)
        counts[tuple(keys)]+=1
        examples.setdefault(tuple(keys),i)
        if len(actual['links'])>1:
            counts['nonunique order']+=1
            other=dict(actual,links=actual['links'][::-1])
            assert encode(other)!=encode(actual) and sorted(other['links'])==sorted(actual['links'])
            assert reader['validate'](other,p['first'],p['last'])
            a,b=r['e']['e']['spans'][i-1]
            assert reader['evidence'](other['links'],dict(lines=[[c] for c in range(a,b+1)],context=[]),obj['images'])==other['links']
        if s=='B' and i==317:
            print('B317 output, projection',obj['output'],digest(encode(guess)))
            for k in keys:print(k,'archive',actual[k],'derived',guess[k])
        if 'anchors' in keys:
            fp=set(guess['anchors'])-set(actual['anchors'])
            first=json.loads(r['ref'][stages[0]])['reply']
            assert fp<=set(first['anchors']) and not fp&{k for n,k in actual['links']}
    print(s,dict(counts),'example parts',examples)
print('A matching projection is not evidence of archived order or of the superseded answer.')
