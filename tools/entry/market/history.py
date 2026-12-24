"""M1 sensitivity on the existing SCR-005 sample. No network. Python >= 3.10."""
import csv, hashlib, json, re, sys, zipfile, io
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

MIN = 60000
OCT = 1759276800000
NOV = 1761955200000
MANIFEST = '31e65a8d6911353790dbcfb695362c7425cb95cbb1acbba5626dffd2497d97d4'
PILOT = '29feccd4926bd2bd0f68bbdf3c044524eed4b7f1ffc38ba7c96cdf1e768984cc'
HEADER = 'symbol,T,group,side,L,next_open,exit,A,B,C,C_touch'.split(',')


def check(condition, msg):
    if not condition:
        raise ValueError(msg)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def price(s):
    a, _, b = s.partition('.')
    check(a.isdigit() and (not b or b.isdigit()) and not b[8:].strip('0'), s)
    return int(a+b[:8].ljust(8,'0'))


def candles(folder, symbol, manifest):
    bars = {}
    for label, start, end in [('2025-10', OCT, NOV), ('2025-11-01', NOV, NOV+86400000)]:
        name = symbol+'-1m-'+label+'.zip'
        f = folder/name
        check(digest(f)==manifest[name]==Path(str(f)+'.CHECKSUM').read_text().split()[0], name)
        last = start-1
        with zipfile.ZipFile(f) as z, z.open(name[:-3]+'csv') as raw:
            for row in csv.reader(io.TextIOWrapper(raw,encoding='ascii')):
                if row[0]=='open_time':
                    continue
                t = int(row[0])
                check(len(row)==12 and last<t<end and t%MIN==0 and int(row[6])==t+MIN-1, name)
                last = t
                bars[t]=row[1:5]
    return bars


def outcome(path, side):
    # Prices are integer multiples of 1e-8. Boundaries and exit are x100.
    level = path[0][0]
    stop, target = level*(100-side),level*(100+3*side)
    exit100 = 100*path[-1][3]
    first, reason = len(path), 'end'
    for j,(o,h,l,c) in enumerate(path):
        bad, good = (100*l<=stop,100*h>=target) if side==1 else (100*h>=stop,100*l<=target)
        if bad or good:
            first = j
            reason = 'both' if bad and good else 'stop' if bad else 'target'
            exit100 = (min(stop,100*o) if side==1 else max(stop,100*o)) if bad else target
            break
    # T+1 is index 0. T+4 closes at T+5. The opening of T+6 is index 5.
    b = path[5][0]
    if first<5:
        skip='early'
    elif (path[3][3]-level)*side<=0:
        skip='no_confirm'
    elif (100*b-stop)*side<=0 or (target-100*b)*side<=0:
        skip='outside'
    else:
        skip=None

    def passive(equality):
        if skip:
            return skip
        if (b-level)*side<=0:
            return 'cross'
        for j in range(5,10):
            o,h,l,_=path[j]
            if (o*100-target)*side>=0:
                return 'target_first'
            distance = (l-level if side==1 else level-h)
            if distance<0 or (distance==0 and equality):
                # A resting limit lies between the initial quote and stop.
                # A bar also reaching target need not have filled first.
                if j==first and reason=='target' and (o-level)*side>0:
                    return 'order_unknown'
                return reason
            if j==first:
                return 'target_first'
        return 'expired'
    return (level,b,exit100,reason,skip or reason,passive(False),passive(True)),first


def worker(args):
    folder, symbol, events, manifest = args
    bars = candles(folder,symbol,manifest)
    out=[]
    for t,group,refs in events:
        path = []
        for j in range(1,361):
            o,h,l,c=map(price,bars[t+j*MIN])
            check(0<l<=min(o,c)<=max(o,c)<=h,(symbol,t,j))
            path.append((o,h,l,c))
        for side,key in [(1,'long'),(-1,'short')]:
            row,first=outcome(path,side)
            old=refs[key]
            check(old['first']=={'both':'unclear','end':'none'}.get(row[3],row[3])
                  and old['minute']==(first+1 if first<360 else None),(symbol,t,key))
            level,b,exit100=row[:3]
            net=(side*(exit100-100*level)-0.0004*(exit100+100*level))/level
            check(abs(net-old['worst'])<1e-9,(symbol,t,key,net,old))
            out.append((symbol,t,group,side,*row))
    return out


def main(folder,out):
    check(digest(folder/'manifest.json')==MANIFEST,'manifest')
    manifest=json.loads((folder/'manifest.json').read_bytes())
    by_symbol=defaultdict(list)
    if (folder/'result.json').exists():
        check(digest(folder/'result.json')==PILOT,'pilot')
        for e in json.loads((folder/'result.json').read_bytes())['events']:
            by_symbol[e['symbol']].append((e['T'],e['status'],e['path']))
    else:
        raise ValueError('requires original SCR-005 result.json')
    check(len(by_symbol)==460 and sum(map(len,by_symbol.values()))==23715,'coverage')
    for s,items in by_symbol.items():
        check(re.fullmatch('[A-Z0-9]+USDT',s) and all(OCT<=t<NOV and t%300000==0 for t,_,_ in items),s)
        check(len({x[0] for x in items})==len(items),s)
    with ProcessPoolExecutor(5) as pool, out.open('x', newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(HEADER)
        for rows in pool.map(worker, ((folder,s,by_symbol[s],manifest) for s in sorted(by_symbol))):
            w.writerows(rows)
    print(out,digest(out))


if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
