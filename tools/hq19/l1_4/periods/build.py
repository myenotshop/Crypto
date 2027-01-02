"""python3 -IB build.py ПАПКА_АРХИВОВ > ряды.json — 4/6/8/12 ч из часовых BTCUSDT USD-M 2023, сверка с готовыми свечами биржи. Ряды не публиковать."""
import json,sys,zipfile
from pathlib import Path
P=Path(sys.argv[1]);H=3600000
def get(tf):
    o=[]
    for m in range(1,7):
        z=zipfile.ZipFile(P/f'BTC-{tf}-2023-{m:02}.zip')
        for l in z.read(z.namelist()[0]).decode().split('\n'):
            if l[:1].isdigit():
                v=l.split(',')[:5];o.append([int(v[0])]+[round(float(x)*10) for x in v[1:]])
    return o
h=get('1h');assert all(b[0]-a[0]==H for a,b in zip(h,h[1:])),'дыра'
print('часовых',len(h),'дыр 0',file=sys.stderr);out={}
for n in (4,6,8,12):
    g={}
    for r in h:g.setdefault(r[0]//(n*H)*(n*H),[]).append(r)
    rows=[[t,x[0][1],max(r[2] for r in x),min(r[3] for r in x),x[-1][4]] for t,x in sorted(g.items()) if len(x)==n]
    nat=get(f'{n}h');bad=[(a,b) for a,b in zip(rows,nat) if a!=b]
    print(f'{n} ч: собрано {len(rows)}, у биржи {len(nat)}, не совпало {len(bad)}',bad[:3],file=sys.stderr);out[n]=rows
json.dump(out,sys.stdout)
