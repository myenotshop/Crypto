"""Rehearsal on format fixtures only. python -B join71.py <G71>/tools/hq15/school103"""
import json,sys
from pathlib import Path
from paired71 import assess,seal_first
from test_paired71 import item
from test_first69 import pack
from test_check import plan,sample,send
from copy import deepcopy

def run(gate,series,errors=()):
    cases,log=[],[]
    seals=dict(session='fixture71',locked={})
    for code in gate.CODES:
        k=int(code.split('.')[0])
        for i in range(100):
            uid=f'{code}-{i:03}'
            if k in (9,10,12):
                c,r,_=item(k)
                if k==10:
                    seals['locked'][uid]=seal_first('fixture71',uid,c['before'],r['first']['first'])
            else:
                c=sample(len(cases),k)
                r=dict(first=send(c)['marks'][0],extra=[])
            c.update(id=uid,symbol='T'+uid,family=uid)
            r.update(id=uid)
            if uid in errors:
                if k==9:r['first']['part']=3
                elif k==10:r['first']['later']['price']='111'
                elif k==12:r['first']['conclusion']='up'
                else:r['first']['price']='111'
            cases.append(c)
            log.append(r)
    p=plan(*cases)
    p['source_checked']=True
    pr,ps=pack(p)
    lr,ls=pack(log)
    out=assess(pr,ps,lr,ls,*pack(seals))
    s=gate.filled(series,ps,ls)
    return gate.series_faults(s)+gate.result_faults(s,pr,out)

if __name__=='__main__':
    sys.path.append(str(Path(sys.argv[1]).resolve()))
    import g70_gate as gate
    template=json.loads((gate.HERE/'series-g70.json').read_text())
    assert run(gate,template)==[]
    assert run(gate,template,['9-000','10-000','12-000'])==[]
    for code in ('5.1','5.2','9','10','12'):
        assert run(gate,template,[code+'-000',code+'-001'])==[f'вопрос {code}: ниже 99%']
    print('OK 7 runs at 1300 synthetic format records each')
