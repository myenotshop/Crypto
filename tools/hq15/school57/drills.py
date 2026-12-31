"""Controlled transfer and abstention practice. Each family counts once."""
from pathlib import Path
import sys,random,json,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from discover import stepper,backward
from lesson import guarded

def family(rng,side):
    seq=[]
    x=rng.randint(2000,10000)
    for change in [10,18,-5,-6,-7,3,10,11,9,6]:
        drift=change+rng.choice([-1,0,1])
        y=x+drift
        seq.append([x,max(x,y)+rng.randint(1,3),min(x,y)-rng.randint(1,3),y])
        x=y
    seq[1][1]+=6
    seq[5][2]=min(r[2] for r in seq[2:7])-4
    ref=seq[1][1]
    for j in range(5,7):
        seq[j][3]=ref-14+6*(j-5)
        seq[j][1]=max(seq[j][:1]+seq[j][3:])+1
        seq[j][2]=min(seq[j][2],seq[j][0]-1,seq[j][3]-1)
        seq[j+1][0]=seq[j][3]
    seq[5][2]=min(r[2] for r in seq[2:7])-4
    for j in range(7,10):
        o=seq[j-1][3];c=ref+(j-6)*rng.randint(5,7)
        seq[j]=[o,max(o,c)+1,min(o,c)-1,c]
    def signed(seq):
        if side=='up':return seq
        return [[20000-o,20000-l,20000-h,20000-c] for o,h,l,c in seq]
    yield 'clear',signed(seq)
    yield 'two_only',signed(seq[:-1])
    yield 'third_returns',signed(seq[:-1]+[[seq[8][3],seq[8][3]+3,ref-2,ref-1]])
    yield 'third_equal',signed(seq[:-1]+[[seq[8][3],seq[8][3]+3,ref-1,ref]])
    yield 'only_wick',signed(seq[:7]+[[seq[6][3],ref+7,ref-12,ref-6]])
    yield 'two_counter',signed(seq[:4]+[[seq[4][0],seq[4][0]+3,seq[4][2],seq[4][0]+1],
        [seq[4][0]+1,max(seq[4][0]+3,seq[5][3]+1),seq[5][2],seq[5][3]]]+seq[6:])

def run():
    rng=random.Random(5817);stats=collections.Counter()
    for _ in range(120):
        side=rng.choice(('up','down'))
        for label,seq in family(rng,side):
            assert all(0<l<=min(o,c)<=max(o,c)<=h for o,h,l,c in seq)
            assert all(a[3]==b[0] for a,b in zip(seq,seq[1:]))
            expected={(2,6,10,side)} if label=='clear' else set()
            for reader in (stepper,backward):
                assert set(reader(seq))==expected,(label,seq,list(reader(seq)))
            stats[label]+=1
    return stats
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
