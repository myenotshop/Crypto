import sys,json,hashlib
from pathlib import Path
from decimal import Decimal
from collections import Counter
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from discover import stepper,backward,negatives
def sha(x):return hashlib.sha256(x).hexdigest()
def norm(a):return (json.dumps(a,separators=(',',':'),sort_keys=True)+'\n').encode()
def inputs(folder):
    for sym in ('XRP','LINK','DOGE'):
        records=json.loads((folder/(sym+'58.json')).read_bytes(),parse_float=Decimal)
        assert len(records)==1096
        seq=[]
        for i,(stamp,*prices) in enumerate(records):
            assert stamp==1672531200+i*86400
            values=[p*100000000 for p in prices]
            assert all(x==int(x) for x in values)
            o,h,l,c=map(int,values)
            assert 0<l<=min(o,c)<=max(o,c)<=h
            seq.append([o,h,l,c])
        yield sym,seq

def run(folder,mode):
    output={}
    for sym,seq in inputs(folder):
        if mode=='lock':
            key=norm(sorted(backward(seq)))
            (folder/(sym+'.sealed')).write_bytes(key)
            output[sym]=dict(input_sha=sha(norm(seq)),ref_sha=sha(key))
        elif mode=='first':
            output[sym]=sorted(stepper(seq))
        elif mode=='audit':
            key=(folder/(sym+'.sealed')).read_bytes()
            lock=json.loads((here/'lock.json').read_bytes())[sym]
            assert sha(norm(seq))==lock['input_sha'] and sha(key)==lock['ref_sha']
            answers=json.loads((here/'first.json').read_bytes())[sym]
            observed=set(map(tuple,answers));ref=set(map(tuple,json.loads(key)))
            assert ref==set(backward(seq))
            counts=negatives(seq)
            bad=0
            for anchor,edge,t,side in observed:
                s,k=(1,1) if side=='up' else (-1,2)
                u=s*seq[anchor-1][k]
                if not (all(s*row[3]<u for row in seq[anchor:t-3]) and
                        all(s*row[3]>u for row in seq[t-3:t])):bad+=1
            for i in range(1,len(seq)+1):
                assert list(sorted(stepper(seq[:i])))==sorted(x for x in observed if x[2]<=i)
            output[sym]=dict(census=counts,matches=len(ref&observed),missing=sorted(ref-observed),
               extra=sorted(observed-ref),duplicates=len(answers)-len(observed),invalid_breaks=bad)
        else:raise ValueError(mode)
    return norm(output)
if __name__=='__main__':sys.stdout.buffer.write(run(Path(sys.argv[1]),sys.argv[2]))
