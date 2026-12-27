"""Open pilot on A1 raw bars. No network access. study.events reflects shorts."""
import json
import sys
from collections import Counter
from statistics import mean
import study


def forecast(first, second, level):
    inside = (second[3] > level) - (second[3] < level)
    extended = second[2] < first[2]
    decision = inside if (inside == 1 and not extended) or (inside == -1 and extended) else 0
    return inside, decision


def label(bars, atr):
    anchor = bars[0][0]
    for _,high,low,_ in bars:
        up, down = high >= anchor+atr, low <= anchor-atr
        if up or down:
            return 'both' if up and down else ('fade' if up else 'follow')
    return 'neither'


def generate(raw):
    for coin,side,day,level,atr,p in study.events(raw,Counter()):
        close,rule = forecast(p[0],p[1],level)
        outcome = label(p[2:],atr)
        bp = 10000*(p[8][3]-p[2][0])/abs(p[2][0])
        yield dict(coin=coin, side=side, day=day, returned=p[0][3]>level,
                   close=close, rule=rule, fade=1, follow=-1, bp=bp, outcome=outcome)


def stats(rows, policy):
    picked = [r for r in rows if r[policy]]
    hits = sum(r['outcome']==('fade' if r[policy]>0 else 'follow') for r in picked)
    dist = Counter(r['outcome'] for r in picked)
    n = len(picked)
    gross = [r[policy]*r['bp'] for r in picked]
    return dict(all=len(rows),n=n,first=dict(dist),hits=hits,
                hit_rate=round(hits/n,5) if n else None,
                best_constant_same=max(dist['fade'],dist['follow']),
                gross_trade_bp=round(mean(gross),4) if n else None,
                net_trade_bp=round(mean(gross)-14,4) if n else None,
                net_episode_bp=round((sum(gross)-14*n)/len(rows),4) if rows else None)


def summary(raw):
    rows = list(generate(raw))
    groups = {'all':rows,'immediate_return':[r for r in rows if r['returned']],
              'feb_mar':[r for r in rows if r['day'] < '2025-04'],
              'apr_may':[r for r in rows if r['day'] >= '2025-04']}
    for key in ['side','coin']:
        for val in sorted(set(r[key] for r in rows)):
            groups[val]=[r for r in rows if r[key]==val]
    out = {}
    for k,g in groups.items():
        part = {p:stats(g,p) for p in ['rule','close','fade','follow']}
        for signal,name in [(1,'fade_signal'),(-1,'follow_signal'),(0,'abstain')]:
            sub = [r for r in g if r['rule']==signal]
            part[name]=stats(sub,'follow' if signal<0 else 'fade')
        part['close_same']=stats([r for r in g if r['rule']],'close')
        assert part['close_same']['hits']==part['rule']['hits']
        out[k]=part
    return out


if __name__=='__main__':
    print(json.dumps(summary(study.load(sys.argv[1])),indent=2,sort_keys=True))
