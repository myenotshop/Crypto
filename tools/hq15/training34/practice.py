"""Generator and evaluator only. Never imported by the pupil."""
from pathlib import Path
from hashlib import sha256
from itertools import product
from collections import Counter
import json
import random
import sys
import subprocess
import tempfile
import shutil
if __package__:
    from .structure import fit
else:
    from structure import fit

BASE = Path(__file__).resolve().parent
OLD = BASE.parent / 'training'
MEM = OLD / 'practice_copy/memory.json'
AI = OLD / 'reference/enot.py'


def digest(p):
    return sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def save(p, obj):
    p.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True)+'\n').encode())


def cases():
    # In the first 16 families every body, confirmation and time stays fixed.
    # Only the two later extremum prices vary across the nine siblings.
    for j in range(24):
        scale, center = 1 + j % 4, 1000 + 110*j
        n = 15 + j % 4
        slots = [2 + j % 2 + 3*k for k in range(4)]
        sides = 'hlhl' if (j//2)%2 else 'lhlh'
        for a, b, kind in [(*s,'clean') for s in product((-1,0,1),repeat=2)] + [(1,1,'flat'),(-1,-1,'missing')]:
            rows = []
            marks = []
            truth = []
            for t in range(1,n+1):
                val = dict(o=center, c=center+scale, h=center+2*scale, l=center-2*scale)
                if t in slots:
                    k = slots.index(t)
                    side = sides[k]
                    base = center + (20 if side == 'h' else -20)*scale
                    value = base + (0 if k < 2 else (a if side == 'h' else b)*5*scale)
                    val[side] = value
                    if j >= 16:
                        val['c'] = value
                    issued = t + 1 + ((j+k)%3)
                    if not (k==3 and kind=='missing'):
                        marks.append([t,side,issued])
                        if not (k==3 and kind=='flat'):
                            truth.append([t,side,value,issued])
                if kind == 'flat' and t == slots[-1]+1:
                    val[sides[-1]] = rows[-1][sides[-1]]
                rows.append(dict(stream='SIM/M1', end=t, received=t, final=True, **val))
            goal = {(1,1):'UP',(-1,-1):'DOWN'}.get((a,b),'UNKNOWN') if kind=='clean' else 'UNKNOWN'
            group = kind if kind!='clean' else ('equal' if not a*b else 'mixed' if a!=b else goal)
            yield rows, marks, truth, goal, group


def stream(payload, rule):
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root/'training/reference').mkdir(parents=True)
        (root/'training34').mkdir()
        shutil.copyfile(AI, root/'training/reference/enot.py')
        shutil.copyfile(BASE/'structure.py', root/'training34/structure.py')
        ret = subprocess.run([sys.executable,'-I','-B','-S','training34/structure.py'],
                             cwd=d, input=(json.dumps(rule)+'\n').encode()+payload,
                             stdout=subprocess.PIPE, check=True, timeout=60)
        return [json.loads(line) for line in ret.stdout.splitlines()]


def run(out):
    out.mkdir(exist_ok=True, parents=True)
    if (digest(MEM)!='65957f4ff2eae839e292ff6184a98fe7798dec1d2fe605d56ccbebcecaa2b7e8'
            or digest(AI)!='d40bac78ed5a66e66ba0352f2314ec1e180bbfa6aaa3f5820998524d86674720'):
        raise ValueError('changed reference')
    rule, trace = fit(json.loads((BASE/'cards.json').read_text(encoding='utf-8')))
    if rule is None:
        raise ValueError('inconclusive training')
    save(out/'memory.json', dict(scope='two approved highs and lows only', rule=rule,
                                trace=trace, previous_memory_sha256=digest(MEM),
                                cards_sha256=digest(BASE/'cards.json'), ai02_sha256=digest(AI)))
    rule = json.loads((out/'memory.json').read_text())['rule']
    batch = []
    for i,(rows,marks,points,goal,group) in enumerate(cases()):
        for t in range(1,len(rows)+1):
            x = dict(t=t,rows=rows[:t],marks=[m for m in marks if m[2]<=t])
            shown = [p for p in points if p[3]<=t]
            d = goal if len(shown)==4 else 'UNKNOWN'
            y = [d, max(p[3] for p in shown) if d!='UNKNOWN' else None, shown]
            batch.append((i, t, x, y, t==len(rows), group))
    random.Random(34).shuffle(batch)
    payload = ''.join(json.dumps(b[2],sort_keys=True)+'\n' for b in batch).encode()
    report = dict(rows=i+1,snapshots=len(batch),payload_sha256=sha256(payload).hexdigest(),
                  structure_sha256=digest(BASE/'structure.py'),practice_sha256=digest(BASE/'practice.py'))
    journal = []
    for mode,candidate in [('before',None),('body',['body','body','both',1]),
                           ('high_only',['wick','wick','h',1]),('after',rule)]:
        result = stream(payload, candidate)
        if len(result)!=len(batch):
            raise ValueError('incomplete response')
        c = Counter()
        for (idx,t,x,y,last,group), actual in zip(batch,result):
            c['exact_snapshots'] += int(actual==y)
            c['early_or_unsupported'] += int(actual[0]!='UNKNOWN' and y[0]=='UNKNOWN')
            if last:
                c['point_total'] += len(y[2])
                c['point_exact'] += sum(p in actual[2] for p in y[2])
                c['extra_points'] += sum(p not in y[2] for p in actual[2])
                c['exact_rows'] += int(y==actual)
                c['direction_exact'] += int(y[:2]==actual[:2])
                c['supported_correct'] += int(y[0]!='UNKNOWN' and y[:2]==actual[:2])
                c['unsupported_calls'] += int(y[0]=='UNKNOWN' and actual[0]!='UNKNOWN')
                c['abstentions'] += int(actual[0]=='UNKNOWN')
                c['correct_'+group] += int(y[:2]==actual[:2])
            if mode=='after':
                journal.append([idx,t,actual])
        report[mode] = dict(c)
    if digest(MEM) != json.loads((out/'memory.json').read_text())['previous_memory_sha256']:
        raise ValueError('old memory changed')
    # Store every change. Between two entries the response remains identical.
    lines = []
    previous = None
    for i,t,answer in sorted(journal):
        if t==1 or previous!=answer:
            lines.append(json.dumps([i,t,answer],separators=(',',':')))
        previous=answer
    (out/'journal.jsonl').write_bytes(('\n'.join(lines)+'\n').encode())
    report['journal_sha256'] = digest(out/'journal.jsonl')
    save(out/'run.json', report)
    return report


if __name__=='__main__':
    print(json.dumps(run(BASE/'practice_copy'),indent=2))
