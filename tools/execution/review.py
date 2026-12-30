"""HYP03 evidence audit for a rejected candidate. Read-only, no promotion path."""
import json
from pathlib import Path
from fixture import unpack
from replay import BASE, HISTORY, PINS, check, enc, pinned
from settlement import run
from verify import verdict

RUN = 'HYP02-HIST/f4d0476f7085fb403abb2b188a799fa14b7f2882/H/T+1'
EVIDENCE = {
    'cases/checks.json':'1a657dd0dcb94f7bc04a826d8fc3759a6cd81589aa33659edb26753034250986',
    'account.json':'2ca1ca3924fdb8a7b1e971e36c989c8d36ba4d90e859999d46747c839009d70c',
    'results.json':'bffc2d6c695833b1485654a35dbe62fef0c149cb2030895ae66590be06b20710'
}

def audit(root=BASE, history=HISTORY):
    for name, digest in PINS.items():
        pinned(history/name,digest)
    source = json.loads((history/'decision.json').read_bytes())
    check(enc(verdict()) == enc(source), 'history verdict')
    check(all(source[k] is False for k in ('entry_allowed','executions_verified',
          'next_research_criterion_met','real_time_delivery_verified')), 'unexpected authorization')
    check(len(source['periods']) == 2 and all(
        p['passed'] is False and set(p['rejected_by']) == {'H_W','gross_selection'}
        for p in source['periods']), 'original rejection')
    data = {name:json.loads(pinned(root/name,h)) for name,h in EVIDENCE.items()}
    items,prices = unpack(root/'cases',data['cases/checks.json'])
    check(enc(run(items,prices)) == enc(data['account.json']), 'account not reproduced')
    return dict(registered=RUN, attempts=len(items), price_rows=len(prices),
                price_delays=[0,1], settlement_delays=[0,60],
                samples=sum(b['samples'] for p in data['account.json']['periods'] for b in p['book']),
                entry_allowed=False, new_risk=False, research_passed=False,
                verified=True, result='rejected', orders=0)

def inspect(request, root=BASE, history=HISTORY):
    denied = dict(entry_allowed=False,new_risk=False,verified=False,orders=0)
    if type(request) is not str or request != RUN:
        return dict(denied,result='not_registered')
    try:
        return audit(root,history)
    except (OSError, ValueError, LookupError, TypeError, ArithmeticError):
        return dict(denied,result='evidence_unavailable')

if __name__ == '__main__':
    result = inspect(RUN)
    print(json.dumps(result,indent=2,sort_keys=True))
    raise SystemExit(0 if result['verified'] and not result['entry_allowed'] else 1)

