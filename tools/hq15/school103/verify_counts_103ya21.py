"""Cross-check G70 / V61 aggregates. Never grants admission or opens a key."""
from collections import Counter
import json
import re

SKILLS = {str(i) for i in range(1,13)}
FIELDS = 'correct replacement omission extra disputed outside unchecked'.split()


def need(value, reason):
    if not value:
        raise ValueError(reason)


def strict_json(raw):
    def unique(pairs):
        obj=dict(pairs)
        need(len(obj)==len(pairs),'duplicate field')
        return obj
    def invalid(value):
        raise ValueError(value)
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def counts(row):
    need(type(row) is dict,'missing counts')
    need(all(type(row.get(k)) is int and row[k]>=0 for k in FIELDS),'count type or sign')
    n=sum(row[k] for k in FIELDS[:3])
    den=n+row['extra']
    ok=100*row['correct']>=99*den if den else None
    for key,value in [('cases',n),('denominator',den),('at_least_99',ok)]:
        need(type(row.get(key)) is type(value) and row[key]==value,'mismatch '+key)
    return n,ok


def verify(result,plan_sha,answers_sha,planned,minimum=100):
    """planned comes from the frozen manifest, never from the learner's totals.
    For each skill it gives clear, disputed and outside as a tuple (in that order).
    Call only on a fresh result computed using the independently frozen first answers.
    """
    need(type(result) is dict and result.get('mode')=='V61-draft1','format')
    need(type(minimum) is int and minimum>=100,'floor')
    for key,token in [('plan_sha256',plan_sha),('answers_sha256',answers_sha)]:
        need(type(token) is str and re.fullmatch('[0-9a-f]{64}',token)
             and result.get(key)==token,'unbound '+key)
    need(result.get('source_checked') is True and
         result.get('source_or_reviews_incomplete') is False,'incomplete')
    need(result.get('below_proposed_size')==[],'size warning')
    rows=result.get('by_skill')
    need(type(rows) is dict and rows.keys()==SKILLS and
         type(planned) is dict and planned.keys()==SKILLS,'skill set')
    total=Counter()
    failed=[]
    for skill in sorted(SKILLS,key=int):
        row=rows[skill]
        n,ok=counts(row)
        target=planned[skill]
        need(type(target) in (list,tuple) and len(target)==3 and
             all(type(i) is int and i>=0 for i in target),'plan counts')
        need(n>=minimum and (n,row['disputed'],row['outside'])==tuple(target)
             and not row['unchecked'],'size/classification '+skill)
        total.update({k:row[k] for k in FIELDS})
        if not ok:
            failed.append(skill)
    _,ok=counts(result.get('total'))
    need(all(result['total'][k]==total[k] for k in FIELDS),'sum')
    if not ok:
        failed.append('total')
    return failed


def audit_first(plan_raw,plan_sha,log_raw,log_sha,minimum=100):
    """V69 adapter. Needs first69.py and its dependencies on the import path.
    Trusted digests must predate disclosure. One ordered decision per item only.
    No externally supplied aggregate is used. Doesn't attest source or signatures.
    """
    from first69 import review
    from hashlib import sha256
    need(sha256(plan_raw).hexdigest()==plan_sha and
         sha256(log_raw).hexdigest()==log_sha,'different plan or log')
    plan=strict_json(plan_raw)
    strict_json(log_raw)
    original=review(plan_raw,plan_sha,log_raw,log_sha)
    need(original['mode']=='first69-audit-only' and
         original['plan']==plan_sha and original['log']==log_sha,'V69')
    size={k:Counter() for k in SKILLS}
    for case in plan['cases']:
        # review has checked agreement and two distinct reviewers for every case.
        size[str(case['skill'])][case['reviews'][0]['state']]+=1
    planned={k:tuple(v[f] for f in ('clear','disputed','outside')) for k,v in size.items()}
    converted=dict(mode=plan['version'],source_checked=plan['source_checked'],
                   plan_sha256=plan_sha,answers_sha256=log_sha,
                   by_skill=original['by_skill'],total=original['total'],
                   source_or_reviews_incomplete=original['incomplete'],
                   below_proposed_size=original['below_min'])
    failed=verify(converted,plan_sha,log_sha,planned,minimum)
    need([k for k in failed if k!='total']==original['below_99_or_empty'],'V69 disagreement')
    return converted,failed
