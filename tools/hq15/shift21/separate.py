"""No answer keys or hashes at the time of an event. Compare independent expected windows."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from groups import c,groups,cores,group,raw,packet
from copy import deepcopy
if not __debug__:raise ValueError()
def at_time(start,end,cut,source):
    if any(type(i)!=int for i in (start,end,cut)) or not 1<=start<=end<=len(source) or not 1<=cut<=len(source):raise ValueError()
    # cut is the last fully observed subtitle, NOT a financial event timestamp.
    return tuple((i,source[i][3]) for i in range(start,min(cut,end)+1))
def retrospective(i):
    return [(a,b) for a,b in [(758,830),(876,894)] if a<=cores[i][-1] and b>=cores[i][0]]
def contexts(i):
    a,b=cores[i][0],cores[i][-1]
    return [n for n,(_,x,y,_) in c.items() if y>=c[a][1]-30000 and x<=c[b][2]+30000]
expected={38:[(758,830)],39:[(758,830)],40:[(758,830)],41:[(758,830)],42:[(758,830)],
          46:[(876,894)],47:[(876,894)]}
assert {i:retrospective(i) for i in cores if retrospective(i)}==expected
assert sum(map(len,expected.values()))==7
assert packet(13,raw,757)[1] and packet(13,raw,757)[2] and not packet(13,raw,757)[3]
print('old internal packet reveals group and primary fingerprints even before start')
for i in sorted(expected):print('retrospective only',i,group(i),retrospective(i))
for a,b in [(758,830),(876,894),(1057,1106),(1222,1228),(1233,1252)]:
    for cut in range(a-1,b+1):
        got=at_time(a,b,cut,c)
        assert [x[0] for x in got]==list(range(a,cut+1))
        future={k:(k,0,0,'future') if k>cut else v for k,v in c.items()}
        assert got==at_time(a,b,cut,future)
        if cut>=a:
            future[cut]=(cut,0,0,'now')
            assert got!=at_time(a,b,cut,future)
    print(a,b,'future replacement invariant',b-a+2,'visible change detected',b-a+1)
for i in [39,40,46,47,57,58,60,61,62,70,71,72,75,76,77,78,79]:
    n=contexts(i)
    print('primary',i,n[0],n[-1])
assert 795 in contexts(39) and 796 not in contexts(39)
assert 1099 not in contexts(60) and 1094 in contexts(61) and 1102 not in contexts(61)
assert 1102 in contexts(62) and 1064 not in contexts(62)
assert not set(at_time(1222,1228,1221,c))
print('source only; no A/B, packet, future group ID or digests returned by at_time')
