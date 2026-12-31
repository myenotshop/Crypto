"""Show insufficient counterbars without erasing local crossings."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from draw import draw
def explain(seq,events):
    for idx,side,end in events:
        field,s=(1,1) if side=='H' else (2,-1)
        line=seq[idx-1][field]
        before=list(enumerate(seq[idx:end-3],idx+1))
        against=[j for j,b in before if s*(b[3]-b[0])<0]
        eligible=[j for j,b in before if j in against and s*(b[field]-line)<=0]
        wick=[j for j,b in before if s*(b[field]-line)>0]
        yield dict(anchor=idx,side=side,third=end,opposing=against,eligible=eligible,
                   wick_beyond=wick,too_few=len(eligible)<3,structural_role='unverified')
if __name__=='__main__':
    first=json.load(open('first.json'))
    print(json.dumps({k:list(explain(x,first[k][-1]['triple'])) for k,s,d,x in draw(sys.argv[1])}))
