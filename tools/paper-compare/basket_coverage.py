"""Offline R27 diagnostic. Does not alter trading, monitoring or collection."""
def schedule(leaders, rotation, current=None):
    """Keep an existing position observable and interleave new symbols from the first batch."""
    old=list(dict.fromkeys(leaders))
    extra=[s for s in dict.fromkeys(rotation) if s not in old]
    request=[current] if current else []
    for lane in (old,extra):
        if current in lane:
            lane.remove(current)
    while old or extra:
        if extra:
            request.append(extra.pop(0))
        request.extend(old[:3])
        del old[:3]
    return request

def observe(leaders,rotation,observed,current=None):
    """Coverage by provenance BEFORE selection. Same denominator regardless of scheduling."""
    base=set(leaders)
    new=set(rotation)-base
    watched=({current} if current else set())-base-new
    got=set(observed)
    def counts(lane):
        return (len(lane&got),len(lane))
    signal=base|new
    all_rows=signal|watched
    valid=bool(signal) and 5*len(signal&got)>=4*len(signal)
    group_ok=all(not lane or len(lane&got)*5>=len(lane)*4 for lane in (base,new))
    return dict(leaders=counts(base),rotation_only=counts(new),monitor_only=counts(watched),
                overall=counts(all_rows),current_observed=(current in got if current else None),
                current_threshold=bool(all_rows) and 5*len(all_rows&got)>=4*len(all_rows),
                research_coverage_ok=valid and group_ok,
                ranking_pool=sorted(signal&got))
