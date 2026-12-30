"""Read-only DATA01 view over sealed synthetic membership evidence. No trading code."""
import hashlib
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ENGINE = Path(os.environ.get('DATA01_ENGINE', HERE.parent/'ui02/source/tools/enot-eval')).resolve()
PINS = {
    'listing_radar.py': '660efd4460ceada5c3b156c7b004954eef67fceb82718a67cbdce1e86c29eb31',
    'test_listing_radar.py': 'f294c7ca574236ef337eeff83531d42b585d60350145e248579a1fa6d949caf5',
    'radar_rehearsal.py': '785d5f07a16163c0743fdbe48d9fd2a9f29494abc575bc4e3e3fa027bdfc4e50',
}
for name, digest in PINS.items():
    if hashlib.sha256((ENGINE/name).read_bytes()).hexdigest() != digest:
        raise ValueError('unsupported source: '+name)
sys.path.insert(0,str(ENGINE))
import listing_radar as lr
from costs import require

ERRORS = (OSError, ValueError, TypeError, LookupError, ArithmeticError)

def unique_marks(marks):
    # A conservative local policy: for a single source, demand one last value
    # per through_ms. The upstream contract permits loose upper bounds.
    latest = {}
    for through, last in marks:
        require(latest.setdefault(through, last) == last, 'ambiguous mark at same horizon')


def cut(plan, key, m, messages, archived):
    """Replay only the prefix at capture and the evidence received before deadline."""
    names, digest = lr.before(plan,key,m.snapshot,messages)
    stored = archived.get('prefix') if type(archived) is dict else archived
    require(digest == stored, 'prefix mismatch')
    row = dict(snapshot=m.snapshot, at=m.at_ms, deadline=m.deadline_ms,
               seen=list(names), checked=None, added=None, removed=None,
               status='no_mark', prefix=digest)
    try:
        events, marks, _ = lr._read(plan,messages,m.deadline_ms)
        unique_marks(marks)
        covers = [n for w,n in marks if w>=m.at_ms]
        if not covers:
            return row
        need = min(covers)
        if sum(i<=need for i in events) != need:
            return dict(row,status='gap')
        live = lr._members(plan.initial,events,m.at_ms,True)
    except ERRORS as exc:
        return dict(row,status='conflict',cause=str(exc))
    if list(live) != list(names):
        status='different'
    elif not live:
        status='empty_universe'
    elif any(start>m.rule.end_ms-60000 for start in live.values()):
        status='partial_listing_minute'
    else:
        status='verified'
    return dict(row,status=status,checked=list(live),added=sorted(set(live)-set(names)),
                removed=sorted(set(names)-set(live)))

def membership(view):
    """Preserve instrument-level knowledge without implying filter decisions."""
    observed = set(view['seen'] or ())
    checked = set(view['checked'] or ())
    states = {}
    for uid in sorted(observed | checked):
        if view['checked'] is None:
            states[uid] = 'not_established'
        elif uid not in observed:
            states[uid] = 'missed_at_capture'
        elif uid not in checked:
            states[uid] = 'absent_at_check'
        else:
            states[uid] = 'present_at_both'
    return states


def digest_result(plan,key,evidence,scans):
    """External pins and ordered receiver timestamps are trusted only as a whole."""
    require(lr.pin(plan)==key,'registration changed')
    messages = lr._messages(evidence)
    ids={m.snapshot for m in plan.moments}
    require(set(evidence.prefixes)==ids and set(scans)<=ids,'missing or extra receipt')
    last=0
    for msg in messages:
        require(type(msg) is dict and lr.trial.j.stamp(msg.get('got_ms')) and
                msg['got_ms']>=last,'untrusted arrival order')
        last=msg['got_ms']
    rows=[]
    for m in plan.moments:
        try:
            row=cut(plan,key,m,messages,evidence.prefixes[m.snapshot])
        except ERRORS as exc:
            row=dict(snapshot=m.snapshot,at=m.at_ms,deadline=m.deadline_ms,seen=None,
                     checked=None,status='invalid_prefix',cause=str(exc))
        row['membership'] = membership(row)
        row['scope'] = 'historical_membership_only'
        rows.append(row)
    # Full-stream verification is authoritative. Local rows are only historical views.
    result=dict(views=rows,global_status='invalid',roster_size=None,
                checks=None,entry_allowed=False)
    try:
        _, full_marks, _ = lr._read(plan,messages,last)
        unique_marks(full_marks)
        ref=lr.diagnose(plan,key,evidence,scans)
        for row,old in zip(rows,ref['listings'],strict=True):
            require((row['snapshot'],row['seen'],row['checked'],row['status'])==
                    (old['snapshot'],old['known'],old['actual'],old['status']),
                    'replay diverges from reference')
    except ERRORS as exc:
        return dict(result,cause=str(exc))
    return dict(result,global_status=ref['status'],roster_size=ref['actual_pairs'],
                checks=ref['checks'])

def inspect(plan,key,evidence,scans):
    try:
        return digest_result(plan,key,evidence,scans)
    except ERRORS as exc:
        return dict(views=[],global_status='invalid',roster_size=None,checks=None,
                    entry_allowed=False,cause=str(exc))
