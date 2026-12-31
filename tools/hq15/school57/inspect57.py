from pathlib import Path
import sys, json, collections, hashlib
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'school54'))
from market import load
from daily import scan
from continuity import day
def relation(segment,level,side):
    """Orient the former opposite boundary so the original trend side is positive."""
    marks=[]
    for before,row in zip(segment,segment[1:]):
        o,h,l,c=row
        x,y,z=[side*(p-level) for p in (before[3],o,c)]
        near=min(side*(h-level),side*(l-level))
        if before[3]!=o and min(x,y)<=0<=max(x,y):m='G'
        elif not y or not z or o==c:m='='
        elif y>0 and z<0:m='X'
        elif y<0 and z<0:m='B'
        elif y<0 and z>0:m='R'
        elif near<0:m='W'
        elif near==0:m='T'
        else:m='.'
        marks.append(m)
    text=''.join(marks)
    if 'XBB' in text or 'BBB' in text:group='three_closes'
    elif 'G' in text or '=' in text:group='boundary_or_gap'
    elif 'XBR' in text:group='return_third'
    elif any(x in text for x in 'XBR'):group='other_body'
    elif 'W' in text:group='wick'
    elif 'T' in text:group='touch'
    else:group='clear'
    return group,text

def replay(name,bars,times):
    a=scan(bars,times)
    points=a['first']['points']
    data=[]
    for h in a['hits']:
        i,j,end=h['origin'],h['anchor'],h['known']
        sign=1 if h['trend']=='UP' else -1
        mids=[p for p in points if i<p[0]<j]
        assert len(mids)==1
        m=mids[0]
        segment=bars[j-1:end]
        group,trace=relation(segment,m[2],sign)
        data.append(dict(symbol=name,anchor=day(times[j-1]),at=day(times[end-1]),
            role=h['role'],prior=day(times[m[0]-1]),group=group,trace=trace,
            duration=end-j,structural_role_verified=False))
    return data

def historical(folder):
    pinned=json.loads((root.parent/'school54/fixed.json').read_bytes())
    for sym in ['BTC','ETH','SOL']:
        data=load(Path(folder),sym)
        assert hashlib.sha256(json.dumps(data).encode()).hexdigest()==pinned[sym]['input_sha256']
        yield sym,data,[1672531200+i*86400 for i in range(len(data))]
if __name__=='__main__':
    rows=[x for args in historical(sys.argv[1]) for x in replay(*args)]
    old=json.loads((root.parent/'school54/continuous.json').read_bytes())
    assert [(r['symbol'],r['anchor'],r['at']) for r in rows]==[(k,r['anchor'],r['known']) for k,v in old.items() for r in v['records']]
    print(json.dumps(rows,indent=2))
