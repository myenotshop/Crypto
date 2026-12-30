"""Open diagnostics only. Preserve both interpretations. Never issues an order or changes a model."""
import json,sys,hashlib
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P.parent))
from hq15.training import learner
def compare(x,learned):
    # First closing price beyond a line is a reading of U02.5, not an inferred universal rule.
    text=learner.read(x,('close',1,1))
    clip=learner.read(x,learned)
    if 'UNKNOWN' in (text[0],clip[0]):code='unresolved'
    elif text[0]!=clip[0]:code='different_event'
    elif text[1:]!=clip[1:]:code='different_time'
    else:code='same'
    return code,text,clip

def exercise():
    raw=(P/'training/practice_copy/memory.json').read_bytes()
    memo=json.loads(raw)
    assert hashlib.sha256((P/'training/learner.py').read_bytes()).hexdigest()==memo['learner_sha256']
    assert memo['rule']==['close',3,1]
    counts=Counter()
    samples={}
    for mid in (100,200,300):
        for gap in (6,10):
            for direction in (1,-1):
                for side in (1,-1):
                    for case,prices in [('wick',[-2]),('one',[2]),('two',[2,3]),('three',[2,3,4]),('back',[2,3,-1])]:
                        p=mid
                        bars=[]
                        for offset in prices:
                            q=mid+side*(gap+offset)
                            h=max(p,q)+1
                            l=min(p,q)-1
                            if case=='wick':
                                if side==1:h=mid+gap+1
                                else:l=mid-gap-1
                            bars.append([p,h,l,q])
                            p=q
                        x=dict(direction=direction,upper=mid+gap,lower=mid-gap,bars=bars)
                        code,text,video=compare(x,memo['rule'])
                        expected='CONF' if side==direction else 'BOS'
                        assert text==(learner.WAIT if case=='wick' else (expected,1,1))
                        assert video==({'three':(expected,3,3),'back':learner.UNKNOWN}.get(case,learner.WAIT))
                        counts[code]+=1
                        if mid==100 and gap==10 and direction==side==1:
                            samples[case]=dict(input=x,text=text,video=video,status=code)
    assert counts==dict(same=24,different_event=48,different_time=24,unresolved=24)
    return dict(training_memory=hashlib.sha256(raw).hexdigest(),counts=counts,
        unique_cases=5,variations=24,independent_exam=False,examples=samples)
if __name__=='__main__':
    print(json.dumps(exercise(),indent=2))
