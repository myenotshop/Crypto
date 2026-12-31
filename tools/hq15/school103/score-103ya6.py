"""Open controls only. No student file input, no permission to run or grade an exam."""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from itertools import product
import sys

PIN='d3f78e53764f0da282989d5ed143647a9f627a0c4246f315dee8e6f02a406be2'
def require(ok, why):
    if not ok: raise ValueError(why)

def baseline(path):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==PIN,'wrong public scorer version')
    ns={'__name__':'pinned_reference'}
    exec(compile(raw,'public_lesson99.py','exec'),ns)
    return ns['score']

def fixture(n=100,minimum=100):
    ids=dict(lesson='synthetic',source='demo',rubric='draft',exam='test',model='none')
    cases=[dict(episode=str(i),expected=dict(point=['A','B'],reason='R')) for i in range(n)]
    plan=dict(ids,skills=['point','reason'],cases=cases,minimum={'point':minimum,'reason':minimum})
    reply=dict(ids,answers={str(i):{'point':['A'],'reason':['R']} for i in range(n)})
    return plan,reply

def measure(score,plan,run):
    # The first item occupies the preassigned answer field. Order is immutable.
    # Never choose the matching item after seeing the key. Each later item is extra.
    require(set(plan['minimum'])==set(plan['skills']),'all minima required')
    primary=deepcopy(run)
    extras={s:[] for s in plan['skills']}
    for episode,row in primary['answers'].items():
        require(type(row) is dict,'answer row')
        for skill,items in list(row.items()):
            require(skill in extras and type(items) is list and
                    all(type(x) is str and x in ('A','B','C','R','X') for x in items),
                    'open demo symbols only')
            if not items:
                del row[skill]
            else:
                row[skill]=items[0]
                extras[skill].extend((episode,v) for v in items[1:])
    checked=score(plan,primary)
    deferred={(x['episode'],x['skill']) for x in checked['review']}
    stats={}
    for s,r in checked['by_skill'].items():
        extra=sum((e,s) not in deferred for e,_ in extras[s])
        wrong=sum(t=='wrong' and field==s for _,field,t in checked['errors'])
        missing=sum(t=='missing' and field==s for _,field,t in checked['errors'])
        count=r['correct']+wrong+missing
        require(count==r['total'],'lost decision')
        stats[s]=[r['correct'],wrong,missing,extra,count+extra,r['unresolved']]
    total=list(map(sum,zip(*stats.values())))
    meets=lambda a:a[4]>0 and 100*a[0]>=99*a[4]
    arithmetic=not checked['shortfall'] and all(meets(a) for a in [total,*stats.values()])
    review=[(e,s,run['answers'].get(e,{}).get(s,[])) for e,s in sorted(deferred)]
    return stats,total,arithmetic,review

def comparison(score):
    rows=['test\tfirst_plus_extras\told_hits\told_n\told_threshold\thits\twrong\tmissing\textra\tn\tunresolved\tall_hits\tall_n\tnew_threshold']
    for name,point in [('first',['A']),('option',['B']),('missing',[]),('replace',['C']),
                       ('extra1',['A','A']),('extra2',['A','A','A']),
                       ('replace_extra',['C','A']),('option_extra',['B','A','B'])]:
        p,r=fixture()
        r['answers']['0']['point']=point
        before=deepcopy(r)
        flat=deepcopy(r)
        for answer in flat['answers'].values():
            for s,items in list(answer.items()):
                if items: answer[s]=','.join(items)
                else: del answer[s]
        old=score(p,flat)
        stats,total,ok,_=measure(score,p,r)
        require(r==before,'answer mutation')
        hits=old['by_skill']['point']
        if name=='extra2':
            require(hits['correct']==99 and hits['total']==100 and hits['met'] and
                    stats['point']==[100,0,0,2,102,0] and not ok and
                    total[0]==200 and total[4]==202,'duplicate threshold')
        rows.append('\t'.join(map(str,[name,','.join(point) or '-',hits['correct'],hits['total'],
                                       int(hits['met']),*stats['point'],total[0],total[4],int(ok)])))
    return ('\n'.join(rows)+'\n').encode()

def controls(score):
    for size in range(6):
        for seq in product('ABC',repeat=size):
            p,r=fixture(2,2)
            r['answers']['0']['point']=list(seq)
            by,_,_,_=measure(score,p,r)
            require(by['point']==[1+int(seq[:1] in [('A',),('B',)]),int(seq[:1]==('C',)),
                                  int(not seq),max(size-1,0),2+max(size-1,0),0],'counting')
    p,r=fixture(99,100)
    r['answers']['0']['point'].append('B')
    require(not measure(score,p,r)[2],'extras cannot close shortfall')
    p,r=fixture(100,100)
    p['cases'][0]['unresolved']={'point':'ambiguous'}
    del p['cases'][0]['expected']['point']
    r['answers']['0']={'point':['B','B','C'],'reason':['X']}
    by,total,ok,review=measure(score,p,r)
    require(not ok and by['point']==[99,0,0,0,99,1] and by['reason']==[99,1,0,0,100,0]
            and review==[('0','point',['B','B','C'])],'defer one field')
    p,r=fixture(1000,1000)
    for i in range(10):r['answers'][str(i)]['point']=['C']
    require(measure(score,p,r)[2],'99 percent')
    r['answers']['10']['point']=['B','A']
    require(not measure(score,p,r)[2],'990/1001 must not round up')
    for bad in (None,'A',['A,B'],[1],[True],[''],[{}]):
        p,r=fixture(1,1)
        r['answers']['0']['point']=bad
        try:measure(score,p,r)
        except ValueError:continue
        raise AssertionError('ambiguous demo field')
    print('364 sequences, minimum, disputed field, exact threshold, 7 malformed fields OK')

if __name__=='__main__':
    require(len(sys.argv) in (2,3) and sys.argv[2:] in ([],['--write']),'lesson99.py [--write]')
    base=baseline(Path(sys.argv[1]))
    controls(base)
    data=comparison(base)
    dest=Path(__file__).with_suffix('.tsv')
    if sys.argv[2:]:dest.write_bytes(data)
    require(dest.read_bytes()==data,'different controls')
    print(sha256(data).hexdigest())
