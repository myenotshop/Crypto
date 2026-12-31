"""One sealed reply per atomic question. Arithmetic audit only, never an admission."""
from hashlib import sha256
from collections import Counter
from check import validate, normalized, parse, require, fields, summary, SKILLS, MIN_CASES
from decisions import single

def review(plan_raw, plan_sha, log_raw, log_sha):
    require(sha256(plan_raw).hexdigest()==plan_sha, 'план изменён')
    require(sha256(log_raw).hexdigest()==log_sha, 'ответы изменены')
    plan,log=parse(plan_raw),parse(log_raw)
    keys=validate(plan)
    require(isinstance(log,list),'ожидается журнал')
    records={}
    for row in log:
        fields(row,'id first extra')
        k=row['id']
        require(type(k) is str and k in keys and k not in records,'чужая или повторная запись')
        require(isinstance(row['extra'],list),'неверные дополнения')
        first=row['first']
        require(first is not None or not row['extra'],'дополнение без первого ответа')
        marks=[] if first is None else [first]+row['extra']
        records[k]=[normalized(m,keys[k][0]) for m in marks]
    require(set(keys)==set(records),'неполный журнал, пропуск должен быть явным')
    scores={i:Counter() for i in SKILLS}
    issues=[]
    for k,(case,state,key) in keys.items():
        marks=records[k]
        counts=Counter()
        if state!='clear':
            counts[state]=1
        else:
            if key[0] in ('WAIT','NONE'):
                require(key[2:]==(None,None,None),'лишняя точка в эталоне ожидания')
            vals=single(key,marks[0] if marks else None,marks[1:])
            counts.update(dict(zip(('correct','replacement','omission','extra'),vals)))
        scores[case['skill']].update(counts)
        if counts['correct']!=1 or counts['extra']:issues.append((k,dict(counts)))
    by_skill={str(i):summary(v) for i,v in scores.items()}
    total=summary(sum(scores.values(),Counter()))
    insufficient=[i for i,r in by_skill.items() if r['cases']<MIN_CASES]
    under=[i for i,r in by_skill.items() if r['at_least_99'] is not True]
    return dict(plan=plan_sha,log=log_sha,by_skill=by_skill,total=total,
                below_99_or_empty=under,below_min=insufficient,issues=issues,
                incomplete=not plan['source_checked'] or bool(total['unchecked']),
                mode='first69-audit-only')
