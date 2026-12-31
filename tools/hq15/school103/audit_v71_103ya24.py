"""Independent teacher check around V71+G71. No learner execution or admission."""
from hashlib import sha256
from collections import Counter
from verify_counts_103ya21 import strict_json, need, verify, SKILLS


def preflight(plan):
    from check import instant
    # This variant asks for the point reached IN the interval. Origin and peak
    # may be history. Not for questions about an older retracement.
    for case in plan['cases']:
        if case['skill']==9:
            for side in case['reviews']:
                expected=side.get('expected')
                if side['state']=='clear' and expected is not None and 'wait' not in expected:
                    t=instant(expected['pullback']['open'])
                    need(instant(case['start'])<=t<instant(case['end']),
                         'Q9: observed pullback outside scored interval')
    return plan


def distribution(plan,codes):
    out={k:Counter() for k in codes}
    for c in plan['cases']:
        code,sep,num=c['id'].rpartition('-')
        need(sep and num.isascii() and num.isdigit() and code in out and
             int(code.split('.')[0])==c['skill'],'question ID')
        out[code][c['reviews'][0]['state']]+=1
    return out


def recompute(series,inputs,expected_session):
    """Pass raw plan, log, receipts each followed by its separately pinned SHA.
    Independently known session ID is required. No supplied summary is trusted.
    Needs frozen V71 and G71 on PYTHONPATH. Result is a list of reasons to stop.
    """
    from paired71 import assess
    from g70_gate import CODES,series_faults,result_faults
    p,ph,l,lh,s,sh=inputs
    for raw,digest in ((p,ph),(l,lh),(s,sh)):
        need(sha256(raw).hexdigest()==digest,'different bytes')
    plan=preflight(strict_json(p))
    need(type(series['порог']) is list and len(series['порог'])==2 and
         all(type(v) is int for v in series['порог']) and series['порог']==[99,100],
         'exact threshold required')
    strict_json(l)
    proof=strict_json(s)
    need(type(expected_session) is str and expected_session.strip() and
         proof['session']==expected_session,'wrong session')
    need(series['план_sha']==ph and series['ответы_sha']==lh,'wrong series')
    need(not series_faults(series),'series not ready')
    # V71 validates matching reviews, point data, fractions and sealed answers.
    result=assess(*inputs)
    need(result['adapter']=='paired71' and result['seals']==sh,'wrong receipts')
    dist=distribution(plan,CODES)
    reasons=result_faults(series,p,result)
    planned={}
    for skill in SKILLS:
        group=sum((v for k,v in dist.items() if k.split('.')[0]==skill),Counter())
        planned[skill]=tuple(group[x] for x in ('clear','disputed','outside'))
    # Reuse the separate signed-integer and per-skill check. Do not feed this
    # projection to G71, which must see native V71 issues and log identifiers.
    projection=dict(mode=plan['version'],source_checked=plan['source_checked'],
                    source_or_reviews_incomplete=result['incomplete'],
                    below_proposed_size=result['below_min'],
                    plan_sha256=result['plan'],answers_sha256=result['log'],
                    by_skill=result['by_skill'],total=result['total'])
    failed=verify(projection,ph,lh,planned,series['минимум_на_вопрос'])
    reasons.extend('порог '+k for k in failed)
    return reasons
