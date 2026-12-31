"""Teacher diagnostics on fixed addresses, never a grader or a new selection."""
from decimal import Decimal
from itertools import combinations
from datetime import datetime
from pathlib import Path
from collections import Counter
import csv, hashlib, sys, io, json

PINS={
'counts.csv':'6d56fa54547390e240e0392415fe344274ee3e40da70f7e0321b3e630342f714',
'movement.csv':'9485cbf499102a812e8d5b4e6ce0112209a45f1f1d04736fe2213e8cac9f9d5e',
'no_trend.csv':'884fab70a85ff3be8e1da7cfe20d69d74200ed6cec28caa9a680738fa9fefbdb'}
def check(test,label):
    if not test: raise ValueError(label)

def signed(raw,digest):
    check(hashlib.sha256(raw).hexdigest()==digest,'digest')
    return raw

def stamp(s):
    check(s.endswith('Z'),'UTC')
    return int(datetime.fromisoformat(s[:-1]+'+00:00').timestamp())

def sign(x):
    return int(x>0)-int(x<0)

def steps(c):
    return [y-x for x,y in zip(c,c[1:])]

def mode(q):
    check(len(q)==24,'width')
    h,l,c=zip(*q)
    move=c[-1]-c[0]
    path=sum(map(abs,steps(c)))
    if not path: return '?'
    hi=[max(h[:12]),max(h[12:])]
    lo=[min(l[:12]),min(l[12:])]
    if 100*abs(move)>=42*path and sign(move)==sign(hi[1]-hi[0])==sign(lo[1]-lo[0]):
        return 'up' if move>0 else 'down'
    if 100*abs(move)>15*path or 5*(min(hi)-max(lo))<3*(max(hi)-min(lo)):
        return '?'
    for k in range(3,21):
        x,y=c[k]-c[0],c[-1]-c[k]
        if x*y>=0 or 5*min(abs(x),abs(y))<path: continue
        if all(100*abs(d)>=42*sum(map(abs,steps(part))) for d,part in
               ((x,c[:k+1]),(y,c[k:]))):
            return 'turn'
    return 'no_trend'

def ratio(d):
    total=sum(map(abs,d))
    return Decimal(sum(d))/total if total else None

def fmt(x):
    return '-' if x is None else f'{x:.4f}'

def mirror(q):
    return [(-l,-h,-c) for h,l,c in q]

def strong(d,side):
    return side*sum(d)*100>=42*sum(map(abs,d)) and any(d)

def inspect(q,label):
    check(len(q)==96 and mode(q[-24:])==label,'classification')
    check(mode(mirror(q[-24:]))=={'up':'down','down':'up','no_trend':'no_trend'}[label],'mirror')
    prev=[mode(q[i:i+24]) for i in (0,24,48)]
    closes=[x[-1] for x in q]
    d=steps(closes[-24:])
    side={'up':1,'down':-1,'no_trend':0}[label]
    i=max(range(23),key=lambda i: d[i]*side if side else abs(d[i]))
    other=d[:i]+d[i+1:]
    fraction=abs(Decimal(d[i])/sum(d)) if side else None
    def flag(s):
        if not any(s): return 'flat'
        if side: return 'holds' if strong(s,side) else 'lost'
        return 'holds' if 100*abs(sum(s))<=15*sum(map(abs,s)) else 'lost'
    return [*prev,sign(closes[71]-closes[0]),sign(closes[-1]-closes[0]),fmt(ratio(d)),
            i+2,fmt(fraction),fmt(ratio(other)),flag(other),fmt(ratio(d[1:])),flag(d[1:]),
            fmt(Decimal(sum(d[-2:]))/sum(d) if side else None)]

def slice_ending(data,start,end,step):
    k=data['t'].index(start)
    check(end-start==96*step and data['t'][k:k+96]==list(range(start,end,step)),'bar times')
    q=list(zip(*(data[f][k:k+96] for f in 'hlc')))
    check(len(q)==96 and all(h>=c>=l>0 for h,l,c in q),'prices')
    return q

def controls():
    check(mode([(2,1,1)]*24)=='?','flat')
    check(strong([71,-29],1) and not strong([70,-30],1),'42pct')
    check(mode([(200,1,Decimal(x)) for x in [100,123,106,122,106,124,115]*3+[100,105,100]])=='no_trend','oscillation')
    check(mode([(200,1,Decimal(x)) for x in list(range(12,0,-1))+list(range(1,13))])=='turn','turn')
    try: signed(b'x','0'*64)
    except ValueError: pass
    else: raise AssertionError('wrong digest')
    print('controls flat / boundary / oscillation / turn / digest OK')

def main(folder,source):
    def rows(name):
        data=signed((folder/name).read_bytes(),PINS[name])
        return list(csv.DictReader(io.StringIO(data.decode())))
    src={(r['coin'],r['tf'],r['block']):r['sha256_source'] for r in rows('counts.csv')}
    check(len(src)==20,'inventory')
    for (coin,tf,block),digest in src.items():
        signed((source/(('older' if block=='older' else '')+coin+tf+'.json')).read_bytes(),digest)
    entries=rows('movement.csv')+rows('no_trend.csv')
    check(len(entries)==30 and len({(x['instrument'],x['tf'],x['candidate']) for x in entries})==30,'cases')
    uses=set()
    periods=[]
    table=['id instrument tf last24_utc filter p1 p2 p3 sign72 sign96 eff24 step_to share_net eff_without test_without eff23 test23 last2_share'.split()]
    for i,r in enumerate(entries,1):
        coin,tf,block,label=r['instrument'].removesuffix('USDT'),r['tf'],r['block'],r['candidate']
        step={'15m':900,'1h':3600}[tf]
        a,b,c=[stamp(r[f]) for f in ('start_utc','last24_start_utc','end_exclusive_utc')]
        check(c-b==24*step and b-a==72*step and (r['bars'],r['scored'])==('96','24'),'bounds')
        periods.append((a,c))
        key=coin,tf,block
        path=source/(('older' if block=='older' else '')+coin+tf+'.json')
        data=json.loads(signed(path.read_bytes(),src[key]),parse_float=Decimal)
        uses.add(key)
        q=slice_ending(data,a,c,step)
        info=inspect(q,label)
        k=data['t'].index(c)
        for f in 'hlc':data[f][k]=Decimal('NaN')
        check(inspect(slice_ending(data,a,c,step),label)==info,'future dependency')
        table.append([i,coin,tf,r['last24_start_utc'],label,*info])
    check(all(c<=u or v<=a for (a,c),(u,v) in combinations(periods,2)),'overlap')
    print('sources used / listed',len(uses),len(src),'pairs',len(list(combinations(periods,2))))
    for label in ['up','down','no_trend']:
        group=[r for r in table[1:] if r[4]==label]
        print(label,len(group),'without',Counter(r[-4] for r in group),'23',Counter(r[-2] for r in group))
    return ('\n'.join('\t'.join(map(str,line)) for line in table)+'\n').encode()

if __name__=='__main__':
    check(len(sys.argv) in (3,4) and sys.argv[3:] in ([],['--write']),'windows2 binance [--write]')
    controls()
    result=main(Path(sys.argv[1]),Path(sys.argv[2]))
    target=Path(__file__).with_suffix('.tsv')
    if sys.argv[3:]:target.write_bytes(result)
    check(target.read_bytes()==result,'different result')
    print(hashlib.sha256(result).hexdigest())
