"""Test a publication policy against the original hypotheses on matched moments."""
import json
from random import Random
import sys
from brain06 import CONTINUE, STOP, PASS, vote
from reliability06 import SelectiveBrain, assess
from experiment06 import episode, settle
from hyp01 import load_core


def evaluate(k, seed, full=False):
    rng = Random(seed if type(seed) is int else 0)
    b = SelectiveBrain(k, ':memory:') if full else None
    history, audit = [[],[]], [[],[]]
    results = []
    for i in range(48):
        g = i % 2
        shadow = vote(history[g][-6:])[0]
        answer, check = assess(shadow, audit[g][-8:])
        if full:
            at, events = episode(k, i, g, (-1 if i%4<2 else 1))
            card = b.decide(str(i),at,events)
            assert (card['shadow'], card['answer'],card['check']) == (shadow,answer,check)
        y = rng.randrange(2) if type(seed) is int else int(g ^ (seed=='flip' and i>=24))
        if full:
            assert settle(b,card,y) == y
        history[g].append((i,y))
        actual = CONTINUE if y else STOP
        if shadow != PASS:
            audit[g].append((i,int(shadow==actual)))
        results.append((shadow,answer,actual))
    if full:
        assert len(list(b.mistakes())) == sum(a!=PASS and a!=y for s,a,y in results)
        b.close()
    return results


def report(rows):
    totals = {}
    for idx, key in enumerate(('raw','guarded')):
        yes = sum(r[idx]==r[2] for r in rows)
        abstain = sum(r[idx]==PASS for r in rows)
        totals[key] = [yes,len(rows)-abstain-yes,abstain]
    totals['baseline_on_guarded'] = [sum(a!=PASS and y==v for s,a,y in rows)
                                     for v in (CONTINUE,STOP)]
    return totals


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('run with assertions enabled')
    k = load_core(sys.argv[1])
    out = {}
    for scene in ['stable', 'flip']:
        rows = evaluate(k,scene,True)
        out[scene] = report(rows)
        out[scene]['second_half'] = report(rows[24:])
        out[scene]['mistakes'] = [i+1 for i,(_,a,y) in enumerate(rows) if a!=PASS and a!=y]
    noise = [evaluate(k,s,s in (4100,4131,4163)) for s in range(4100,4164)]
    out['noise'] = report(sum(noise,[]))
    out['noise']['silent_runs'] = sum(all(a==PASS for _,a,_ in rows) for rows in noise)
    print(json.dumps(out,ensure_ascii=False))
