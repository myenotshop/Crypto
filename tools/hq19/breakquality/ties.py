"""Additional explanation on a copy. Preserve the pupil's response and ambiguity."""
import run,sys,csv,json,zipfile
from pathlib import Path
from decimal import Decimal
from itertools import groupby
from collections import Counter
root=Path(sys.argv[1]);run.setup(root)
import mover77
def explain(rows):
    m=run.Mover()
    for r in rows:m.add(r)
    answer=mover77.solve(rows)
    if 'опори' not in answer:return answer,{}
    g=m.legs[-1]
    out={}
    for k,src in [('початок','begin'),('кінець','end'),('відкат','pull')]:
        j,p=g[src];time,price=answer['опори'][k]
        assert p==price and (time==rows[j][0] or time is None)
        if time is None:
            out[k]=dict(price=price,chosen_time=rows[j][0],bar_index=j,ambiguous=True,basis='индекс ученика, равные края')
    return answer,out
if __name__=='__main__':
    counts=Counter();cases=[]
    for item in json.load(open('additional.json')):
        if item['kind']!='up':continue
        name=item['file'];r=run.read(Path(sys.argv[2 if name.split('-15m-')[1]<'2026-10' else 3])/name)
        i=(item['t']-r[0][0])//900
        r=[v[:5] for v in r[i:i+160]]
        a,aux=explain(r)
        assert a==item['original']
        observed={k:[aux[k]['chosen_time'] if k in aux else v[0],v[1]] for k,v in a['опори'].items()}
        assert observed==item['second']['опори']
        if aux:cases.append(dict(name=name,t=item['t'],extra=aux))
        counts['explained']+=1
    d=root/'practice82/e/77'
    tasks=[json.loads(z) for z in (d/'second.jsonl').read_text().splitlines()]
    first={t['id']:t['ответ'] for t in map(json.loads,(d/'first.jsonl').read_text().splitlines())}
    for file,group in groupby(sorted(tasks,key=lambda v:v['файл']),key=lambda v:v['файл']):
        with zipfile.ZipFile(Path(sys.argv[2])/file) as z:
            raw=[r.split(',')[:5] for r in z.read(z.namelist()[0]).decode().splitlines()[1:]]
        scale=10**max(len(x.partition('.')[2]) for row in raw for x in row[1:])
        rows=[[int(x[0])//1000,*[int(Decimal(v)*scale) for v in x[1:]]] for x in raw]
        for task in group:
            j=(task['с']-rows[0][0])//900
            a,aux=explain(rows[j:j+task['свечей']])
            assert a==first[task['id']],task
            counts['original unchanged']+=1
            counts['ambiguities']+=bool(aux)
    print(counts,'tied cases',len(cases))
    Path('ties.json').write_text(json.dumps(cases,ensure_ascii=False,indent=1))
