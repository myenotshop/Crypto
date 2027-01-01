"""Post-exam paired checks on already opened windows. No changes to exam keys."""
from collections import Counter
from pathlib import Path
import difflib,json,sys,zipfile
from decimal import Decimal
from types import ModuleType
from itertools import groupby
from operator import itemgetter
import run
root=Path(sys.argv[1])
run.setup(root)
sys.path.insert(0,str(root/'practice78'))
import ask78
sys.path[:0]=[str(root/'practice81'),str(root/'practice80'),*sys.argv[3:4]]
import second
before=Path(ask78.__file__).read_text()
needle="    if q == '11':\n        return {'достаточно': kind}"
assert before.count(needle)==1
after=before.replace(needle,"    if q == '11':\n        if kind != 'направление структуры':\n            raise ValueError('вид вопроса 11')\n        return {'достаточно': kind} if a['direction'] else WAIT('направление')")
file='tools/hq15/practice78/ask78.py'
Path('answer11.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/'+file,tofile='b/'+file)))
new=ModuleType('check');exec(compile(after,'candidate','exec'),new.__dict__)
q=lambda x:[json.loads(v) for v in (root/f'practice82/e/78/{x}.jsonl').read_text().splitlines()]
keys={t['id']:t for t in q('expected')}
result=[];counts=Counter()
for name,items in groupby(sorted(q('second'),key=itemgetter('файл')),key=itemgetter('файл')):
    with zipfile.ZipFile(Path(sys.argv[2])/name) as z:
        raw=[x.split(',')[:5] for x in z.read(z.namelist()[0]).decode().splitlines()[1:]]
    rows=[[int(x[0])//1000,*[int(Decimal(v)*10**10) for v in x[1:]]] for x in raw]
    index={x[0]:i for i,x in enumerate(rows)}
    for t in items:
        a=index[t['с']];r=rows[a:a+t['свечей']]
        task=dict(свечи=r,начало=t.get('начало',t['с']),вид='направление структуры',вопрос='11')
        old=ask78.solve(task);fixed=new.solve(task)
        now=ask78.solve(task|{'вопрос':'1','вид':None})
        assert ('ждать' in now)==('ждать' in fixed)
        ref=second.answer(r,task,dict(second.BASE,moving='замена'))
        counts['Q11 vs second same' if fixed==ref else 'Q11 vs second differs']+=1
        if t['вопрос']=='11':
            assert old==fixed==keys[t['id']]['ответ']
            counts['Q11 unchanged']+=1
        if t['вопрос']=='1':
            assert now==keys[t['id']]['ответ']
            counts['Q1 '+keys[t['id']]['группа']]+=1
        if old!=fixed:
            counts['disagree']+=1
            counts['Q1 discrepancy '+keys[t['id']]['группа'] if t['вопрос']=='1' else 'other discrepancy']+=1
            result.append(dict(id=t['id'],source=t['вопрос'],bar=r[-1][0],symbol=name,original=old,now=now,candidate=fixed))
        counts['windows']+=1
print(counts)
print(result[:2]);assert counts['Q11 unchanged']==40 and counts['disagree']>0
Path('conflicts.json').write_text(json.dumps(result,ensure_ascii=False,indent=1))
