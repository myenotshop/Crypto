"""Mechanical checks only. Do not import the predictor when auditing its output."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from draw import draw,canonical

def arithmetic(seq):
    dirs=[]
    points={}
    triple=[]
    for side,col,sign in [('H',1,1),('L',2,-1)]:
        prices=[sign*x[col] for x in seq]
        pivots=[n for n,(x,y,z) in enumerate(zip(prices,prices[1:],prices[2:]),2) if x<y>z]
        points[side]=pivots
        if len(pivots)>1:
            dirs.append(seq[pivots[-1]-1][col]-seq[pivots[-2]-1][col])
        for i in pivots:
            mask=''.join('1' if sign*row[3]>prices[i-1] else '0' for row in seq[i:])
            lead=len(mask)-len(mask.lstrip('0'))
            if mask[lead:].startswith('111'):
                triple.append([i,side,i+lead+3])
    tr='UNKNOWN'
    if len(dirs)==2:
        if min(dirs)>0:tr='UP'
        if max(dirs)<0:tr='DOWN'
    return {'VIDEO':points,'SKR5':sorted(triple),'HM':tr}

def project(r):
    return dict(VIDEO={k:r[k] for k in 'HL'},SKR5=sorted(r['triple']),HM=r['trend'])

def main(folder):
    manifest=json.loads(Path('manifest.json').read_bytes())
    raw=Path('first.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='bf45259c90437ab9054f2c11db19940f1bc8d7f8757a1432b61963b1bce68c02'
    student=json.loads(raw)
    judge=json.loads(Path('judge.json').read_bytes())
    answers={}
    for k,s,d,x in draw(folder):
        assert manifest[k]==dict(symbol=s,start=d,digest=hashlib.sha256(canonical(x)).hexdigest())
        steps=student[k]
        assert len(steps)==len(x)==16
        check=arithmetic(x)
        differences={i:[m for m,b in arithmetic(x[:i]).items() if b!=project(a)[m]] for i,a in enumerate(steps,1)}
        blind={m:v[k] for m,v in judge.items()}
        blind['SKR5'].sort()
        answers[k]=dict(mechanical=check,student_wrong=[m for m,b in check.items() if project(steps[-1])[m]!=b],
            blind_wrong=[m for m,b in check.items() if blind[m]!=b],
            prefix_wrong={i:w for i,w in differences.items() if w},filtered=len(steps[-1]['filtered']))
    assert set(answers)==set('ABCDEF')
    print(json.dumps(answers,sort_keys=True))
if __name__=='__main__':main(sys.argv[1])
