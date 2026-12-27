"""Exploratory checks defined AFTER reading the pilot. No tuning."""
from collections import Counter
from random import Random
import json
import sys
import study


def audit(raw):
    sample = list(study.events(raw,Counter()))
    rows = study.evaluate(sample)
    days = sorted(set(row['day'] for row in rows))
    if len(days) != 120:
        raise ValueError('Need all 120 calendar days')
    checks = {}
    for name in study.NAMES:
        by_day = {d:[0,0,0] for d in days}
        gross = cost = fixed = 0.
        for (coin,side,day,level,atr,path),row in zip(sample,rows):
            val, state = row[name]
            by_day[day][1] += 1
            by_day[day][0] += val
            if state in ('cancel','absent'):
                continue
            by_day[day][2] += 1
            j = study.signals(path,level)[study.NAMES.index(name)]
            entry = path[j+1][0]
            stop = path[0][2] - .25*atr
            gross_r, s = study.play(path,j,stop,0)
            assert s == state
            price_move = gross_r * (entry-stop)
            fee = abs(entry)*.0014
            assert abs((price_move-fee)/(entry-stop+fee) - val) < 1e-9
            gross += price_move/abs(entry)
            cost += fee/(entry-stop+fee)
            fixed += price_move/(entry-stop+fee)
        n = sum(v[2] for v in by_day.values())
        # Circular moving blocks, all symbols together by UTC event day.
        groups = [[sum(by_day[days[(i+k)%120]][col] for k in range(7))
                   for col in range(3)] for i in range(120)]
        rng = Random(2712)
        draws = []
        for _ in range(4000):
            block = [rng.choice(groups) for k in range(17)]
            total, ideas, trades = map(sum,zip(*block))
            draws.append((total/ideas,total/trades))
        checks[name] = dict(entered=n, gross_bp=gross*10000/n, net_bp=gross*10000/n-14,
                            gross_fixed_r=fixed/n, cost_fixed_r=cost/n,
                            block95=[(sorted(x)[99],sorted(x)[3899]) for x in zip(*draws)])
    return checks


if __name__=='__main__':
    print(json.dumps(audit(study.load(sys.argv[1])),indent=2,sort_keys=True))
