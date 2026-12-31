"""Test local changes after initial verification but before handover. Inputs on disk never change."""
import runpy,io,contextlib,json,collections
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    x=runpy.run_path(str(Path(__file__).with_name('exceptions.py')))
w=x['w']
a,m=w['a'],w['m']
from bundle import Incomplete,digest,encode
source=dict(w['archive'])
rows=a['rows']
originals=tuple(a['match'](r) for r in rows)
assert originals==tuple(p for p,c in x['sealed'][:17])
def witness():
    w['check'](source,tuple(a['match'](r) for r in rows),w['baseline'])
def exceptions():
    for row in x['rows']:x['issue'](row)
def changes(key,mode):
    obj=json.loads(source[key])
    if mode=='gaps':obj['reply']['gaps']+='.'
    if mode=='images':obj['images']=obj['images'][::-1]
    if mode=='order':obj['reply']['links'].reverse()
    if mode=='input':obj['input']='0'*64
    obj['output']=digest(encode(obj['reply']))
    result=encode(obj)
    assert source[key]!=result
    return w['reg'],key,result
def trial(mapping,key,val):
    old=mapping[key]
    mapping[key]=val
    outcome=[]
    try:
        for check in (witness,exceptions):
            try:check()
            except Incomplete:outcome.append('rejected')
            else:outcome.append('accepted')
    finally:mapping[key]=old
    return outcome
def test():
    witness();exceptions()
    cases=[]
    for key,tag in [(('A','part-300'),'gaps'),(('A','part-300'),'input'),(('A','part-300'),'images'),
                     (('A','part-302'),'gaps'),(('B','zoom-316'),'order')]:
        assert any(key==k for p in originals for _,_,_,items in p[-1][-1] for k,raw in items)
        v=trial(*changes(key,tag))
        print(key,tag,*v)
        cases.append(v)
    cue=m['c'][1740]
    v=trial(m['c'],1740,cue[:3]+(cue[-1]+'!',))
    print('changed cue 1740',*v)
    cases.append(v)
    witness();exceptions()
    assert w['reg']==source
    return cases
if __name__=='__main__':
    assert all(z==['rejected']*2 for z in test())
