from pathlib import Path
import json
import tempfile
import subprocess
import sys
import random
import shutil
from itertools import groupby
from collections import Counter
from hashlib import sha256

BASE = Path(__file__).resolve().parent
P = BASE.parent
if __package__:
    from .local_points import fit
    from ..training34.practice import cases, digest, save
    from ..training.reference.paired_l1 import generate
else:
    from local_points import fit
    from hq15.training34.practice import cases, digest, save
    from hq15.training.reference.paired_l1 import generate

PINS = {
    'training/reference/enot.py':'d40bac78ed5a66e66ba0352f2314ec1e180bbfa6aaa3f5820998524d86674720',
    'training/reference/paired_l1.py':'cd42b04cd38dba1ceffb50af8457e6ba9c4dfad803959e4f36517c1ccd18b4f8',
    'training34/structure.py':'ab4b89131e1cc9335cd0b078494c17d371a9f40492d3ee695611e285e277b8af',
    'training34/practice.py':'686fc5437da192be871856745bc8dee874c1c08ac602a47fb41d3db8785dfcdc',
    'training34/practice_copy/memory.json':'bd90afc233de4a74c37f9f116cfaa334476038da2523b1e4dd449f24ef4195ea',
    'training35/protocol.md':'dd40c947bb00c6eb73f860f743f1c2fe30d69dc2dc508790e1020c98b67ecf0a',
    'training35/cards.json':'6f647b853cf3cce8fe04571b2683e942efb214b99ed17061094a41f2edc26234',
    'training35/local_points.py':'5620f70f62e8eaf10724a2a7758c5ae51bad91adc46a08142b9d52fb5c6cbceb'
}


def datasets():
    for x,_ in generate():
        yield 'first',[dict(stream='SIM/M1',end=t,received=t,final=True,**dict(zip('ohlc',bar)))
                       for t,bar in enumerate(x['bars'],1)],None
    for rows,_,marked,_,_ in cases():
        yield 'second',rows,{(i,s) for i,s,_,_ in marked}


def oracle(rows):
    expected = []
    ties = []
    for s,best in [('h',max),('l',min)]:
        seq = [r[s] for r in rows]
        for i in range(1,len(seq)-1):
            window = seq[i-1:i+2]
            if seq[i]==best(window) and window.count(seq[i])==1:
                known = max(r['received'] for r in rows[i-1:i+2])
                expected.append([i+1,s,seq[i],known])
        for val,indices in groupby(range(len(seq)), key=seq.__getitem__):
            slots=list(indices)
            a,b=slots[0],slots[-1]
            if a and a<b<len(seq)-1 and val==best(seq[a-1:b+2]):
                ties.append([(j+1,s) for j in slots])
    return sorted(expected),ties


def stream(payload,modes,price):
    with tempfile.TemporaryDirectory() as d:
        for path in ['training/reference/enot.py','training34/structure.py','training35/local_points.py']:
            dest = Path(d)/'hq15'/path
            dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(P/path,dest)
        p = subprocess.run([sys.executable,'-I','-B','-S','hq15/training35/local_points.py'],
                           cwd=d,input=(json.dumps([price,modes])+'\n').encode()+payload,
                           stdout=subprocess.PIPE,timeout=100,check=True)
        return [json.loads(line) for line in p.stdout.splitlines()]


def run(out):
    for path,expected in PINS.items():
        if digest(P/path)!=expected:
            raise ValueError(path)
    out.mkdir(parents=True,exist_ok=True)
    rule,trace=fit(json.loads((BASE/'cards.json').read_text(encoding='utf-8')))
    if not rule:
        raise ValueError('inconclusive fit')
    price=json.loads((P/'training34/practice_copy/memory.json').read_text())['rule']
    save(out/'memory.json',dict(scope='local only',rule=rule,trace=trace,pins=PINS))
    fitted=json.loads((out/'memory.json').read_text())['rule']
    modes=dict(before='old_without_marks',left_only=[1,-1,'strict','ignore'],ai02='ai02',trained=fitted)
    data=list(datasets())
    order=[(i,t) for i,(_,r,_) in enumerate(data) for t in range(1,len(r)+1)]
    random.Random(35).shuffle(order)
    payload=''.join(json.dumps(dict(rows=data[i][1][:t],t=t),sort_keys=True)+'\n' for i,t in order).encode()
    results=stream(payload,list(modes.values()),price)
    if len(results)!=len(order):
        raise ValueError('incomplete run')
    history=dict(zip(order,results))
    report=dict(practice_sha256=digest(BASE/'practice.py'),payload_sha256=sha256(payload).hexdigest())
    journal=[]
    for name in ('first','second'):
        counts=Counter()
        scores={k:Counter() for k in modes}
        unique=set()
        for i,(kind,rows,marked) in enumerate(data):
            if kind!=name:
                continue
            unique.add(tuple(tuple(r[s] for s in 'ohlc') for r in rows))
            expected,plateaus=oracle(rows)
            keys={(k,s) for k,s,_,_ in expected}
            counts.update(rows=1,prefixes=len(rows),points=len(expected),plateaus=len(plateaus))
            if marked is not None:
                counts['local_only']+=len(keys-marked)
                counts['marked_missing']+=len(marked-keys)
            previous=[]
            for t in range(1,len(rows)+1):
                shown=[p for p in expected if p[3]<=t]
                for mode,ans in zip(modes,history[i,t]):
                    c=scores[mode]
                    c['exact_prefixes']+=int(ans==shown)
                    c['premature']+=sum((k,s) in keys and t<=k for k,s,_,_ in ans)
                    if mode=='trained':
                        if ans[:len(previous)]!=previous:
                            raise ValueError('rewritten history')
                        if len(ans)>len(previous):
                            journal.append([i,t,ans[len(previous):]])
                        previous=ans
                    if t!=len(rows):
                        continue
                    extra={(k,s) for k,s,_,_ in ans}-keys
                    c['exact_points']+=sum(p in expected for p in ans)
                    c['missed']+=sum(p not in ans for p in expected)
                    c['false']+=len(extra)
                    c['false_between']+=sum(any(j<k and u==s for j,u in keys) and
                                            any(j>k and u==s for j,u in keys) for k,s in extra)
                    c['plateau_picks']+=sum(bool(extra.intersection(zone)) for zone in plateaus)
                    c['one_bar_later']+=sum(known==j+1 and p in expected for p in ans for j,_,_,known in [p])
        report[name]=dict(counts,distinct_ohlc=len(unique),**scores)
    (out/'journal.jsonl').write_bytes(''.join(json.dumps(v)+'\n' for v in journal).encode())
    report['journal_sha256']=digest(out/'journal.jsonl')
    save(out/'run.json',report)
    return report


if __name__=='__main__':
    print(json.dumps(run(BASE/'practice_copy'),indent=2))
