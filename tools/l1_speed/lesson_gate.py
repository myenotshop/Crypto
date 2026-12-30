"""Offline readiness report only. No writer to training memory, trading, or scheduler."""
import json
from pathlib import Path
from review import require
from compare import KEY

def assess(record, required):
    # The rubric is an external input fixed before scoring, not chosen by the lesson.
    blocked={'training_connected':False,'next_lesson':False,'trade':False}
    if type(record) is not dict or record.get('source')!=KEY:
        return dict(blocked,step='identify_lesson')
    rows=record.get('intervals')
    if not isinstance(rows,dict) or set(rows)!=set(map(str,range(1,138))):
        return dict(blocked,step='complete_137_reviews')
    missing=[i for i in range(1,138) if rows[str(i)] is not True]
    if missing or record.get('open_issues')!=[] or record.get('media_verified') is not True:
        return dict(blocked,step='resolve_with_original',intervals=missing)
    if record.get('independent_checks') is not True or record.get('quality_accepted') is not True:
        return dict(blocked,step='verify_quality')
    if not required or type(required) not in (set,frozenset) or any(type(x)!=str or not x for x in required):
        return dict(blocked,step='freeze_rubric')
    if record.get('unseen') is not True or record.get('no_hints') is not True or record.get('no_future') is not True:
        return dict(blocked,step='fresh_exam')
    scores=record.get('scores')
    if type(scores)!=dict or set(scores)!=required:
        return dict(blocked,step='missing_skill')
    failed=[]
    total=correct=0
    for k in sorted(required):
        pair=scores[k]
        if type(pair)!=list or len(pair)!=2 or not all(type(x)==int for x in pair) or not 0<=pair[0]<=pair[1] or not pair[1]:
            return dict(blocked,step='invalid_score')
        if 100*pair[0]<99*pair[1]:failed.append(k)
        correct+=pair[0]
        total+=pair[1]
    if failed or 100*correct<99*total:
        return dict(blocked,step='revisit_weak_skills',skills=failed)
    return dict(blocked,step='review_exam_evidence')

if __name__=='__main__':
    results=json.loads((Path(__file__).parent/'verified/results.json').read_bytes())
    require(results['ready_for_training'] is False,'changed evidence')
    print(json.dumps(assess({'source':KEY},None),sort_keys=True))
