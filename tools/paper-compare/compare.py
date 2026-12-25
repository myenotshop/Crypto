"""PAPER-02. Run on a COPY of a closed replay from SCR-009. No account or network."""
from pathlib import Path
import importlib.util, json, math, statistics, sys

def load_engine(path):
    spec=importlib.util.spec_from_file_location('paper_baseline',path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

M=60000
def outcome(d,a,b):
    if d not in (1,-1) or not (0<a<math.inf and 0<b<math.inf):
        raise ValueError('bad price or direction')
    return 100*(d*(b/a-1)-.0007*(1+b/a))

def decide(side,history,next1,next2):
    if side not in (-1,1) or len(history)!=5 or any(not 0<x<math.inf for x in history+[next1,next2]):
        raise ValueError('invalid input')
    x=side*history[-1]
    if side*next1>=x:
        return 'no_pullback'
    if side*next1<=min(side*v for v in history):
        return 'cancelled'
    if side*next2<=x:
        return 'unconfirmed'
    return 'enter'

def compare(side,history,future):
    if len(future)<5 or any(x is None for x in future[:5]):
        return {'status':'incomplete'}
    if not all(0<x<math.inf for x in future[:5]):
        raise ValueError('bad future')
    action=decide(side,history,future[0],future[1])
    delayed=outcome(side,future[2],future[4])
    return dict(status=action,A=outcome(side,future[1],future[4]),
                B=delayed if action=='enter' else 0,C=0,D=delayed)

def aggregate(rows):
    done=[x for x in rows if x['status']!='incomplete']
    trades=[x for x in done if x['status']=='enter']
    def avg(group,k):
        return statistics.fmean(x[k] for x in group) if group else None
    return dict(n=len(done),pending=len(rows)-len(done),entries=len(trades),
                decision={k:sum(x['status']==k for x in done) for k in ('no_pullback','cancelled','unconfirmed','enter')},
                means={k:avg(done,k) for k in 'ABCD'},matched={k:avg(trades,k) for k in 'ABCD'},
                wins={k:sum(x[k]>0 for x in done) for k in 'ABD'})

def run(root,engine):
    baseline=json.loads((root/'backlog.json').read_text())['log']
    cut=json.loads((root/'cut.json').read_text())
    info=json.loads((root/'exchangeInfo.json').read_text())
    names=sorted({x['symbol'] for x in info['symbols'] if x['status']=='TRADING' and
      x['contractType']=='PERPETUAL' and x['quoteAsset']=='USDT' and
      x.get('underlyingType')=='COIN' and engine.valid(x['symbol'])})
    raw={s:json.loads((root/'raw'/(s+'.json')).read_text()) for s in names}
    if len(names)!=514 or len(baseline)!=78:
        raise ValueError('unexpected dataset')
    for s,bars in raw.items():
        if len(bars)!=480: raise ValueError(s)
        for i,b in enumerate(bars):
            if b[0]!=cut+(i-480)*M or b[6]!=b[0]+M-1 or not 0<float(b[4])<math.inf:
                raise ValueError('invalid minute '+s)
    rows=[]
    for j,x in enumerate(baseline):
        t=x['T']
        i=480+(t-cut)//M
        if not x['historical'] or i!=95+5*j or t%M or x['checked']!=len(names):
            raise ValueError('wrong cohort')
        pool=[]
        for s,k in raw.items():
            c,v=engine.series(k[i-95:i],t)
            m=engine.motion(c,v)
            if m and m['side']:
                pool.append((-m['score'],s,m['side'],c))
        pool.sort()
        best,name,d,_=pool[0]
        if name!=x['symbol'] or d!=x['side'] or abs(best+x['score'])>1e-9:
            raise ValueError('replay mismatch '+str(t))
        peers=[]
        for score,s,side,c in pool:
            if score!=best: break
            f=[float(b[4]) for b in raw[s][i:i+5]]
            peers.append(dict(symbol=s,side=side,opposite5=(c[-1]-c[-6])*side<0,
                         **compare(side,c[-5:],f)))
        a=peers[0]
        if a['status']!='incomplete':
            if x['status']!='closed' or abs(a['A']-x['net'])>1e-9:
                raise ValueError('cost mismatch')
        elif x['status']!='planned':
            raise ValueError('lost outcome')
        rows.append(dict(T=t,**a,leaders=peers))
    tied=[x for x in rows if len(x['leaders'])>1 and x['status']!='incomplete']
    equal=[{k:statistics.fmean(y[k] for y in x['leaders']) for k in 'ABCD'}
           for x in rows if x['status']!='incomplete']
    return dict(full=aggregate(rows),long=aggregate([x for x in rows if x['side']==1]),
        short=aggregate([x for x in rows if x['side']==-1]),
        opposite5=aggregate([x for x in rows if x['opposite5']]),
        tied=len(tied),equal={k:statistics.fmean(y[k] for y in equal) for k in 'ABCD'},signals=rows)

if __name__=='__main__':
    engine=load_engine(Path(__file__).resolve().parents[1]/'paper-vps'/'paper.py' if len(sys.argv)<3 else sys.argv[2])
    report=run(Path(sys.argv[1]),engine)
    print(json.dumps(report,allow_nan=False,ensure_ascii=False))
