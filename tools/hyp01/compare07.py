import json
from bench07 import run, path, summary
from brain07 import Monitor
from durable07 import LaterAlarm, LongAudit, Durable


def compare(start=8100, stop=8228):
    result={}
    for s in ('stable','flip','loss','softer','noise','gradual'):
        result[s]={}
        for model in (Monitor,LaterAlarm,LongAudit,Durable):
            paths = [run(path(i,s),model) for i in range(start,stop)]
            scores=summary(paths)
            scores['answered_paths']=sum(any(r['answer']!='unknown' for r in p[80:]) for p in paths)
            scores['same_sign_as_old']=sum(
                r['answer']!=r['old'] for p in paths for r in p[80:]
                if 'unknown' not in (r['old'],r['answer']))
            scores['true_anchors_at_boundary']=sum(p[80]['anchor']==1 for p in paths)
            aligned=[p for p in paths if p[80]['anchor']==1]
            if aligned:
                scores['alarms_if_anchor_was_correct']=summary(aligned)['alarms']
            result[s][model.__name__]=scores
    return result


if __name__=='__main__':
    print(json.dumps(compare(),sort_keys=True,indent=2))
