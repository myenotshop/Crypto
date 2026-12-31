"""В62. Проверка состава вопросов 4–8. Проект для преподавателей, без допуска."""
from check import validate, require, check
from collections import Counter

def audit(plan, answers):
    result = check(plan,answers)
    grouped = {i:Counter() for i in range(4,9)}
    periods=[]
    from check import instant
    for _,(case,state,expected) in validate(plan).items():
        s=case['skill']
        if state!='clear' or s not in grouped:
            continue
        label=expected[0]
        if label in ('NONE','WAIT'):
            require(all(v is None for v in expected[2:]), 'лишняя точка у NONE или WAIT')
            key=label
        else:
            require(case['direction'] in ('up','down'),'направление разбираемого движения')
            key=case['direction']
        grouped[s][key]+=1
        periods.append((instant(case['start']),instant(case['end']),case['id']))
    periods.sort()
    overlap=[]
    latest=None
    for start,end,i in periods:
        if latest and start < latest[0]:
            overlap.append([latest[1],i])
        if not latest or end>latest[0]:
            latest=(end,i)
    result['time_conflicts']=overlap
    result['composition']={}
    for s,counts in grouped.items():
        n=sum(counts.values())
        # For extended sets keep the same proportions. No result can waive this flag.
        result['composition'][str(s)]={'group_counts':dict(counts),
            'review_needed':n<100 or any(counts[k]*5<n*w for k,w in
                                          [('up',1),('down',1),('NONE',2),('WAIT',1)])}
    return result
