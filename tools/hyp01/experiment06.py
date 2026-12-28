"""Deterministic prequential exercise. No market data or orders."""
import json
from random import Random
import sys

from brain06 import Brain, CONTINUE, STOP, PASS, vote, explain
from demo import sample
from hyp01 import load_core


def episode(k, index, high, side, *, at=None):
    at = at if at is not None else (2+index*2)*k.DAY
    offset = at-2*k.DAY
    data = []
    for t, a, row in sample(k, -30, side):
        if high and t >= 2*k.DAY-k.M5:
            row = row[:4] + (30000*k.UNIT,)
        data.append((t+offset, a+offset, row))
    return at, data


def settle(brain, card, outcome, lag=0):
    k = brain.k
    at = card['radar']['at']
    price = card['price'] + card['side'] * (1 if outcome else -1) * k.UNIT
    end = at+3*k.M5
    return brain.observe(at, card['family'], end-k.MIN, end+lag, price)


def run(k, scenario):
    b = Brain(k, ':memory:')
    truth, permutation = Random(3106), Random(9028)
    history, trials, trace = [], [], []
    for i in range(48):
        high = bool(i % 2)
        side = 1 if i % 4 < 2 else -1
        at, events = episode(k, i, high, side)
        card = b.decide('sim-'+str(i), at, events)
        group = card['group']
        assert group == ('high' if high else 'regular')
        known = history.copy()
        shuffled = [y for _, _, y in known]
        permutation.shuffle(shuffled)
        scratch = [(t,g,y) for (t,g,_),y in zip(known,shuffled)]
        def predict(rows):
            return vote([(t,y) for t,g,y in rows if g == group][-6:])[0]
        answers = dict(memory=card['answer'], fixed=CONTINUE,
                       shuffled=predict(scratch), frozen=predict(known[:24]))
        assert predict(known) == card['answer']
        # Reveal only after all four answers have been fixed.
        value = truth.randrange(2) if scenario=='noise' else int(high ^ (scenario=='flip' and i>=24))
        actual = settle(b, card, value)
        history.append((at,group,actual))
        trials.append((answers, CONTINUE if actual else STOP))
        if scenario=='flip' and i in (24,26,28,32,34,36):
            trace.append([i+1,explain(card),actual])
    def score(rows):
        output = {}
        for name in trials[0][0]:
            right = sum(a[name] == y for a,y in rows)
            held = sum(a[name] == PASS for a,y in rows)
            output[name] = [right,len(rows)-right-held,held]
        return output
    stats = score(trials)
    assert stats['memory'][1] == len(list(b.mistakes()))
    b.close()
    shared = [r for r in trials if PASS not in r[0].values()]
    matched = [r for r in trials if r[0]['memory'] != PASS]
    return dict(all=stats, second_half=score(trials[24:]), shared=score(shared),
                at_memory_coverage=score(matched), trace=trace)


if __name__ == '__main__':
    core = load_core(sys.argv[1])
    print(json.dumps({s: run(core, s) for s in ['stable','flip','noise']},
                     ensure_ascii=False, indent=2))
