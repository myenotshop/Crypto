"""Open exercise. One clean ascending or mirrored descending sequence. No labels or levels as inputs."""
from pathlib import Path
import json,sys,hashlib
here=Path(__file__).resolve().parent
parent=here.parent
sys.path.insert(0,str(parent.parent))
from hq15.training35 import local_points
from hq15.training34 import structure
from hq15.training import learner

def memory(folder):
    return json.loads((parent/folder/'practice_copy/memory.json').read_bytes())
swing,price,event=map(memory,['training35','training34','training'])
for file,expected in swing['pins'].items():
    if file in ('training/reference/enot.py','training34/structure.py','training35/local_points.py','training34/practice_copy/memory.json'):
        if hashlib.sha256((parent/file).read_bytes()).hexdigest()!=expected:raise ValueError(file)
if hashlib.sha256((parent/'training/learner.py').read_bytes()).hexdigest()!=event['learner_sha256']:raise ValueError('learner')
if swing['rule']!=[1,-1,'strict','strict'] or event['rule']!=['close',3,1]:raise ValueError('scope changed')

def read(rows,t):
    """Consume only bars as they become available. Never promote an exercise to a market decision."""
    if type(t)!=int or t<1 or type(rows)!=list:return {'state':'invalid'}
    pts=local_points.read(dict(rows=rows,t=t),price['rule'],swing['rule'])
    if pts is None:return {'state':'invalid'}
    if len(pts)<4:return {'state':'waiting'}
    p=pts[:4]
    form=''.join(x[1] for x in p)
    if form not in ('hlhl','lhlh') or len(set(x[0] for x in p))!=4:return {'state':'ambiguous'}
    trend=structure.trend(*[[x[2] for x in p if x[1]==s] for s in 'hl'],price['rule'])
    if (form,trend) not in [('hlhl','UP'),('lhlh','DOWN')]:return {'state':'ambiguous'}
    up=trend=='UP'
    known=max(x[3] for x in p)
    level=p[2][2];edge=p[3][2]
    result=dict(state='local',point=p[3][0],price=edge,local_at=p[3][3],
                line_candidate=level,line_known_at=known,role=None,confirmed_at=None)
    if not (level>edge if up else level<edge):return {'state':'ambiguous'}
    # Use only a simple sequence starting at the bar immediately after the last pivot.
    # A new pivot, disputed return, pause or mixed context never confirms this exercise.
    bars,issues=local_points.AI.validate(local_points.AI.cut(rows,t,t),t,t)
    if issues:return {'state':'invalid'}
    tail=bars[p[3][0]:]
    def unclear():return dict(result,state='unresolved')
    for k,b in enumerate(tail):
        if b['received']!=b['end']:return unclear()
        if (b['l']<=edge if up else b['h']>=edge):return unclear()
        if k==0 and not min(level,edge)<b['c']<max(level,edge):return unclear()
        if k>0 and (b['c']<=level if up else b['c']>=level):return unclear()
        if k==event['rule'][1]:
            if any(x[0]<=b['end'] and x[3]<=b['end'] for x in pts[4:]):return unclear()
            if known>b['end']:return unclear()
            case=dict(direction=1 if up else -1,upper=max(edge,level),lower=min(edge,level),
                      bars=[[r[f] for f in 'ohlc'] for r in tail[:k+1]])
            if learner.read(case,event['rule'])!=('CONF',k+1,k+1):return unclear()
            return dict(result,state='candidate',role='HL' if up else 'LH',confirmed_at=b['end'])
    return result

if __name__=='__main__':
    for line in sys.stdin:
        x=json.loads(line)
        if set(x)!={'rows','t'}:raise ValueError('only rows and time')
        print(json.dumps(read(x['rows'],x['t'])))
