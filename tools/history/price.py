"""Phase 2. Only pricing is allowed to read post-signal opens/closes."""
from scan import *
from fractions import Fraction
import numpy as np

def path(rows,t,lag):
    first=t+lag*M
    entry=rows.get(first)
    if not entry:return None
    price=entry[0]
    worst=price
    for i in range(5):
        u=first+i*M
        bar=rows.get(u)
        if not bar:return None
        close=bar[3]
        worst=min(worst,bar[2])
        stop=1000*close<=997*price
        if stop or i==4:
            gross=float(Fraction(10000*(close-price),price))
            adverse=float(Fraction(10000*(price-worst),price))
            return (price,close,u,int(stop),gross,adverse)

def one(args):
    root,scanroot,out,sym,pin=args
    decisions=scanroot/(sym+'.csv')
    check(sha(decisions.read_bytes())==pin['inputs'][sym]['sha256'],'unfrozen decisions')
    prices,issues=minutes(root,sym)
    check(issues==pin['inputs'][sym]['quality'],'different market')
    table=[];n=0
    for row in csv.DictReader(decisions.open()):
        t=int(row['t'])
        check(t==START+n*S,'decision alignment')
        n+=1
        if row['status'] not in k.SIGNALS:continue
        p=int(row['label']=='REPEAT')
        h=int(p and row['reason']=='up_after_break')
        known=int(row['label']!='UNKNOWN')
        result=[t,row['label'],row['reason'],known,p,h]
        for lag in (1,2):
            pos=path(prices,t,lag)
            result.extend(pos if pos else ['']*6)
        table.append(result)
    check(n==(END-START)//S,'lost snapshots')
    data=out/(sym+'.csv')
    with data.open('x',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['t','label','reason','known','p','h']+
                   [x+str(lag) for lag in (1,2) for x in ('entry','exit','exit_at','stop','gross','adverse')])
        w.writerows(table)
    return sym,sha(data.read_bytes())

def run(root,scanroot,out):
    out.mkdir(exist_ok=True,parents=True)
    pin=json.loads((scanroot/'pin.json').read_bytes())
    check((scanroot/'pin.json').read_bytes()==(HERE/'pin.json').read_bytes(),'pin')
    check((root/'manifest.json').read_bytes()==(HERE/'manifest.json').read_bytes(),'archives')
    results={}
    with ProcessPoolExecutor(3) as pool:
        for s,d in pool.map(one,[(root,scanroot,out,s,pin) for s in SYMBOLS]):
            results[s]=d
    (out/'outcomes.json').write_text(enc(results))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
