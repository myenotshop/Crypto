"""Independent analytic checks, ambiguity and an illustrative question selector."""
from itertools import product
import json
from math import comb
from pathlib import Path
from study import sign, net2, schedule, SEED, N, SIZE

def crosscheck():
    # Count outcomes of a fair sign coin directly, without the implementation's tail formula.
    for n in range(65):
        for a in range(n+1):
            b = n-a
            count = sum(comb(n,k) for k in range(n+1) if abs(2*k-n)>=abs(a-b))
            exact = (1 if a>b else -1) if count*200 <= 2**n else 0
            assert sign(a,b)==exact
    for steps in product((-1,3), repeat=8):
        px = [100]
        for v in steps:
            px.append(px[-1]+v)
        for t, direction in product((0,1,2),(-1,1)):
            # Cash-flow identity using two half-units, independently of increments.
            cash = -2*px[t]*direction
            end = px[t+4]*direction
            middle = px[t+2]*direction
            assert net2(steps,t,direction)==(cash+end*2-8,cash+middle+end-10)
    assert schedule()==schedule()
    r=json.loads(Path(__file__).with_name('results.json').read_text())
    assert (r['seed'],r['series'],r['episodes'])==(SEED,N,SIZE)
    w=r['worlds']
    assert all(sum(a)==N for row in w.values() for a in row.values())
    assert max(w[j]['timing'][2] for j in ('drift','noise')) <= 20
    assert min(w['timing']['timing'][2],w['adverse']['timing'][0],w['reversal']['exit'][2])>=1600
    return 2145, 1536

def candle(tape):
    px=[p for p,q in tape]
    return px[0],max(px),min(px),px[-1],sum(q for p,q in tape)

def evidence(start,end,prints,at,book_seen,tape_seen,continuous=True):
    # Single synthetic level. No claim that L2 identifies individual cancels.
    if not continuous or max(book_seen,tape_seen)>at:
        return 'unknown'
    net_added=end-start+prints
    if end>=start and prints>=2*start:
        return 'replenishment-compatible'
    if end==0 and net_added<0:
        return 'visible-removal-compatible'
    if end==0 and net_added==0:
        return 'prints-compatible'
    return 'unknown'

def examples():
    # Price path in cents. All tapes have identical candle and volume.
    a=[(10000,50),(9999,5),(10002,3),(10001,2)]
    b=[(10000,5),(9999,50),(10002,3),(10001,2)]
    assert candle(a)==candle(b)==(10000,10002,9999,10001,60)
    assert evidence(50,0,50,10,10,9)=='prints-compatible'
    assert evidence(50,0,5,10,10,9)=='visible-removal-compatible'
    assert evidence(50,50,200,10,10,9)=='replenishment-compatible'
    assert evidence(50,0,5,9,10,9)==evidence(50,0,50,9,10,9)=='unknown'
    assert evidence(50,0,5,10,10,9,False)=='unknown'
    # Both histories have same final L2 size, 5 executions and different cancellations.
    assert 50+0-45-5==50+30-75-5==0
    return "equal candles; three distinct compatible observations; late/gap unknown"

def suggest(possible, questions):
    # Purely local explanatory demo. No change of orders or permissions.
    if len({d for d in possible.values()})<2:
        return None
    ranked=[]
    for q,answers in questions.items():
        if set(answers)!=set(possible):
            continue
        worst=max(len({possible[k] for k in possible if answers[k]==v})
                  for v in set(answers.values()))
        if worst < len(set(possible.values())):
            ranked.append((worst,q))
    return min(ranked)[1] if ranked else None

if __name__=='__main__':
    assert __debug__
    print("sign and cash comparisons:",crosscheck())
    print(examples())
    worlds={0:"unconfirmed",1:"recorded",2:"recorded"}
    facts={"price_touched":{0:1,1:1,2:1},"order_receipt":{0:0,1:1,2:1}}
    assert suggest(worlds,facts)=="order_receipt"
    assert suggest(worlds,{"price_touched":facts["price_touched"]}) is None
    assert suggest({0:"wait",1:"wait"},facts) is None
    print("three tests of context questions passed")
