"""D53. Read-only audit of round2/out18 at 9c6944c6. Standard Python, no quotes needed."""
import csv
import sys
from pathlib import Path

root = Path(sys.argv[1])
def rows(name):
    with (root / (name + '.csv')).open(encoding='utf8') as stream:
        return list(csv.DictReader(stream))

rules = ('close2','delay','close3','big1','big15','big2','big1third','big15third','big2third')
coins = {'older': {'BTC','LINK','XRP'}, 'recent': {'BTC','LINK','XRP','ETH','SOL'}}
coins['combined'] = coins['recent']
data = {(r['period'],r['coin'],r['signal']):r for r in rows('by_coin')
        if r['interval']=='15m' and r['signal'] in rules}
ref = {('combined' if r['scope']=='main' else r['scope'],r['signal']):r
       for r in rows('results') if r['interval']=='15m' and r['signal'] in rules}

def totals(rs):
    names='eligible signals tooLate gap overlap filled goal stop both timeout positive6'.split()
    vals = {k:sum(int(r[k]) for r in rs) for k in names}
    for r in rs:
        assert int(r['filled']) == sum(int(r[k]) for k in names[6:10])
        assert int(r['signals']) == sum(int(r[k]) for k in names[2:6])
        assert int(r['positive6'])<=int(r['filled'])<=int(r['eligible'])
    vals[0]=sum(float(r['gross_per_fill'] or 0)*int(r['filled']) for r in rs)
    for c in [3,6,10]:
        vals[c]=sum(float(r['net%d_per_event'%c])*int(r['eligible']) for r in rs)
    v = sum(float(r["net6_per_fill"] or 0)*int(r["filled"]) for r in rs)
    assert abs(v-vals[6]) <= 0.000011*vals["eligible"]
    vals[6]=v
    return vals

def table(period,drop=None):
    selected=sorted(coins[period]-{drop})
    out={k:totals([data[period,coin,k] for coin in selected]) for k in rules}
    assert len({r['eligible'] for r in out.values()})==1
    for k,r in out.items():
        if drop is None:
            expected=totals([ref[period,k]])
            for key in r:
                # CSV precision of five decimal places, absolute error of two sums.
                assert abs(r[key]-expected[key]) <= (0.000011*r['eligible'] if isinstance(key,int) else 0)
    return out

def subtract(a,b):
    assert not any(x[k] for x in [a,b] for k in ['overlap','gap'])
    diff={k:a[k]-b[k] for k in ['filled','goal','stop','both','timeout','positive6',0,6]}
    assert all(v>=0 for k,v in diff.items() if isinstance(k,str))
    n=diff['filled']
    print(*(diff[k] for k in ['filled','goal','stop','both','timeout','positive6']),
          'gross/net6 per fill',round(diff[0]/n,4),round(diff[6]/n,4))

for period in coins:
    print('Period, omitted, eligible, net6 [C2, wait, C3], C3-C2 [0,3,6,10], wait-C2, C3-wait')
    for drop in [None]+sorted(coins[period]):
        tab=table(period,drop)
        a,b,c=(tab[k] for k in rules[:3])
        n=a['eligible']
        print(period,drop,n,*(round(x[6]/n,5) for x in (a,b,c)),
              *(round((c[i]-a[i])/n,5) for i in [0,3,6,10]),
              round((b[6]-a[6])/n,5),round((c[6]-b[6])/n,5))
    tab=table(period)
    if period=='recent':
        print('C2, wait, C3 counts [fills, goals, stops, both, timeout, positive], net6/fill')
        for k in rules[:3]:
            t=tab[k]
            print(k,*(t[f] for f in ['filled','goal','stop','both','timeout','positive6']),round(t[6]/t['filled'],4))
        print('wait minus C3, same execution time')
        subtract(tab['delay'],tab['close3'])
    for suffix in ['', 'third']:
        for lo,hi in [('big1','big15'),('big15','big2')]:
            print(period,lo+suffix,'minus',hi+suffix)
            subtract(tab[lo+suffix],tab[hi+suffix])
        top=tab['big2'+suffix]
        print(period, 'big2'+suffix,top['filled'],round(top[6]/top['filled'],4))

for suffix in ['', 'third']:
    print('BTC recent in 1.5 to <2, '+suffix)
    subtract(totals([data['recent','BTC','big15'+suffix]]),totals([data['recent','BTC','big2'+suffix]]))
