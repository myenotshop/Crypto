"""Post-audit sensitivity check only. Use the same arguments as cross.py."""
from cross import bars, ms, read, D
import sys, zipfile, statistics
from pathlib import Path

with zipfile.ZipFile(sys.argv[1]) as z:
    rows=[r for r in read(z,'signals.csv') if r['independent']=='1']
assert len(rows)==1318
horizons=(1,3,6)
labels=['same','prior1h','prior3h','prior6h','prior6h_or_same']
total=[0]*len(labels)
print('symbol n',*labels)
for pair in sorted(set(r['symbol'] for r in rows)):
    data={int(r['close_time'])+1:r for r in bars(Path(sys.argv[2]),pair,5)}
    selected=[ms(r['signal_t']) for r in rows if r['symbol']==pair]
    step=300000
    def qualifies(t):
        f=data[t]
        q=D(f['quote_volume'])
        if q<100000 or 100*(D(f['high'])-D(f['low']))<D(f['open']):
            return False
        med=statistics.median(D(data[t-i*step]['quote_volume']) for i in range(1,13))
        return med>0 and q>=2*med
    scores=[]
    for t in selected:
        h=[qualifies(t-step*i) for i in range(73)]
        scores.append([h[0],*[any(h[1:n*12+1]) for n in horizons],any(h)])
    counts=[sum(c) for c in zip(*scores)]
    print(pair,len(selected),*counts)
    total=[a+b for a,b in zip(total,counts)]
print('TOTAL',len(rows),*total)
assert total[0]==181
