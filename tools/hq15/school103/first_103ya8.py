"""Teacher-only adapter for V62. No student, key lookup or file writes.
The first snapshot must be sealed by the caller BEFORE any answer key is revealed.
A trusted external log retains the first receipt. Never recompute it at grading time.
"""
import hashlib
import json


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    obj=dict(pairs)
    need(len(obj)==len(pairs),'duplicate field')
    return obj


def reject_constant(value):
    raise ValueError('not JSON')


def ids(rows,fields):
    need(type(rows) is list and rows,'expected nonempty list')
    out=[]
    for item in rows:
        need(type(item) is dict and set(item)==fields,'unexpected fields')
        key=item['id']
        need(type(key) is str and key and key==key.strip(),'invalid ID')
        need(type(item['marks']) is list,'invalid answer')
        out.append(key)
    need(len(set(out))==len(out),'duplicate submission')
    return set(out)


def seal(plan_hash, scheduled, first_bytes):
    """Before opening the key. Input is *one* closed snapshot, never an attempt log.
    The capture process records explicit marks=[] on timeout, including a skipped item.
    A missing row here is an incomplete transport, not a reason to retry the exercise.
    """
    need(type(plan_hash) is str and len(plan_hash)==64 and
         all(c in '0123456789abcdef' for c in plan_hash),'bad plan receipt')
    need(type(scheduled) is list and scheduled and
         all(type(i) is str and i and i==i.strip() for i in scheduled) and
         len(scheduled)==len(set(scheduled)),'bad roster')
    need(type(first_bytes) is bytes,'immutable input required')
    rows=json.loads(first_bytes.decode('utf-8'),object_pairs_hook=unique,parse_constant=reject_constant)
    need(ids(rows,{'id','marks'})==set(scheduled),'incomplete or foreign roster')
    return ('V62-first-v1',plan_hash,hashlib.sha256(first_bytes).hexdigest())


def assess(plan_bytes, first_bytes, receipt, scorer, balance):
    """Compare to a previously recorded receipt. No automatic admission decision."""
    need(type(plan_bytes) is bytes and type(first_bytes) is bytes,'immutable input required')
    actual=('V62-first-v1',hashlib.sha256(plan_bytes).hexdigest(),hashlib.sha256(first_bytes).hexdigest())
    need(type(receipt) in (list,tuple) and tuple(receipt)==actual,'not the initial snapshot')
    plan=scorer.parse(plan_bytes)
    roster=list(scorer.validate(plan))
    need(seal(actual[1],roster,first_bytes)==actual,'receipt mismatch')
    result=balance.audit(plan,scorer.parse(first_bytes))
    result.update(plan_sha256=actual[1],answers_sha256=actual[2],scope='instructor_draft_only')
    return result
