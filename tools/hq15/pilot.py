"""Offline replay and validation only. No sending, credentials or live runner."""
import json
import re
import math
from pathlib import Path
from statistics import median
from measure import require

DATA=json.loads(Path(__file__).with_name("coverage.json").read_bytes())["pilot"]
IDS=(280,281,282)
def schedule(side,width,phase):
    """Independent by side. A single model and an externally fixed zoom per trial."""
    require(side in ("A","B") and width in (1,2) and phase in ("baseline","candidate"), "variant")
    # Cross-over order within a model pair, identical payloads, never answers from this run.
    ids=IDS if phase=="baseline" else IDS[::-1]
    return [(side,"probe",None,None)]+[
        (side,stage,i,DATA[side+str(i)][stage+"_input"]) for stage in ("overview","zoom") for i in ids]

def number(t):
    return type(t) in (int,float) and math.isfinite(t) and t>=0

def assess(events,side,width,phase,model,effort):
    """Check the submitted ledger against the independent plan. Invalid means hold, no retries."""
    plan=schedule(side,width,phase)
    require(len(events)==len(plan)==7,"incomplete or duplicate")
    require(isinstance(model,str) and model.strip() and isinstance(effort,str) and effort.strip(),"model")
    durs={"overview":[],"zoom":[]}
    active=[]
    peak=0
    previous=0
    for e,expected in zip(events,plan,strict=True):
        who,stage,i,digest=expected
        require((e['side'],e['stage'],e['part'],e['input'])==expected,"wrong material")
        require((e['observed_model'],e['effort'])==(model,effort),"runtime substitution")
        require(e["status"]=="ok" and e["attempts"]==1 and e["cache_hit"] is False and
                e["subscription_only"] is True and e["fast"] is False and
                e["charged"] is False and e["quota_block"] is False,"stop")
        start,end=e["start"],e["finish"]
        require(number(start) and number(end) and previous<=start<end,"clock")
        if stage=="zoom" and not durs["zoom"] or stage=="overview" and not durs["overview"]:
            require(not active or max(active)<=start,"phase barrier")
        active=[v for v in active if v>start]+[end]
        require(len(active)<=width,"parallelism")
        previous=start
        if stage!="probe":
            require(isinstance(e["output"],str) and re.fullmatch("[a-f0-9]{64}",e["output"]),"receipt")
            durs[stage].append(end-start)
            peak=max(peak,len(active))
    require(peak==width,"parallelism not demonstrated")
    return dict(side=side,model=model,effort=effort,phase=phase,width=peak,
        elapsed_with_probe=max(active)-events[0]['start'],
        elapsed_work=max(active)-events[1]['start'],
        medians={k:median(v) for k,v in durs.items()},
        maxima={k:max(v) for k,v in durs.items()},quality="ungraded",approved=False)

def compare(a,b):
    require(a['phase']=='baseline' and b['phase']=='candidate' and
            a['side']==b['side'] and a['effort']==b['effort'] and
            ((a['model']==b['model']) != (a['width']==b['width'])),"confounded")
    return dict(raw_ratio=a['elapsed_work']/b['elapsed_work'],approved=False)
