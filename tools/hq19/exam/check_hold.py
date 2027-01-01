"""Run from repo root with G80, unpacked Э82 practice directories and its ZIP folder."""
import sys,json
from pathlib import Path
from collections import Counter
slice_only = sys.argv[-1:] == ['--slice']
g,e,folder=map(Path,sys.argv[1:-1] if slice_only else sys.argv[1:])
sys.path[:0]=[str(g)]+[str(e/('practice'+n)) for n in ('82','81','79','78','75','74/move','73')]
from hold import verdict,calculate,Choice
from prices import candles, load
if slice_only:
    from slice82 import sliced as candles, index as load
import ask79, ask78, mover77
def student(t,rows):
    q=t['вопрос']
    if q=='02.3':return mover77.solve(rows)
    if q in ('12','график'):return ask79.solve(dict(t,свечи=rows))
    def one(rs):
        return ask78.solve(dict(вопрос=q,вид=t.get('вид'),начало=rs[max(0,len(rs)-21)][0],свечи=rs))
    return [one(rows[:-1]),one(rows)] if q=='10' else one(rows)
def test_case(rows,q,why):
    a=student(q,rows)
    b=verdict(rows,q,a)
    print(len(rows),q['вопрос'],a,'=>',b)
    assert b=={'ждать':why},b
tasks=[json.loads(l) for p in sorted((e/'practice82/e').glob('*/second.jsonl')) for l in p.read_text().splitlines()]
changes=Counter()
assert len(set(t['id'] for t in tasks))==len(tasks)==1209
for t in sorted(tasks,key=lambda x:x['файл']):
    if load.cache_info().currsize>2:load.cache_clear()
    rows=candles(folder,t)
    q={k:t[k] for k in ('вопрос','начало','вид') if k in t}
    orig=student(q,rows)
    new=verdict(rows,q,orig)
    if new!=orig:
        changes[new['ждать']]+=1
        print(t['id'],new)
    if t['id']=='Э78-273':
        test_case(rows,q,'Б3')
        test_case(rows[:78],q,'Б3')
        assert verdict(rows,q,orig,1)=={'ждать':'лимит развилок'}
        assert verdict(rows[:19]+rows[20:],q,orig)=={'ждать':'неполные M15'}
        mirrored=[[t,1000000-o,1000000-l,1000000-h,1000000-c] for t,o,h,l,c in rows]
        test_case(mirrored,q,'Б3')
    if t['id']=='Э79-077':
        test_case(rows[:116],{'вопрос':'5.1','вид':'линия слома'},'Б3')
        assert new==orig
print('Replayed',len(tasks),'unchanged',len(tasks)-sum(changes.values()),'changes',changes)
