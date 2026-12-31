"""Audit limited context in previously verified historic inputs. No text is emitted."""
import sys,hashlib,bisect,json
from pathlib import Path
if not __debug__:raise RuntimeError()
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from affected import source,parse
c=parse(Path(sys.argv[1]).read_bytes())
meta=source(Path(sys.argv[2]),'48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa')
parts=[r['Codex'] for h in meta['chunks'] for r in source(Path(sys.argv[3])/(h+'.json'),h)]
starts=[x[1] for x in c.values()]
ends=[x[2] for x in c.values()]
assert starts==sorted(starts) and ends==sorted(ends)
spans=[]
pos=1
for i,r in enumerate(parts):
    after=pos+len(r['lines'])
    assert r['lines']==list(range(pos,after))
    a=max(1,min(pos-1,1+bisect.bisect_left(ends,r['shown'][0][1]-30000)))
    b=min(len(c),max(after,bisect.bisect_right(starts,r['shown'][-1][1]+30000)))
    spans.append((a,b))
    pos=after
assert pos==2325
for j in range(302,306):print('part zero-based',j,'includes',*spans[j])
for a,b in [(1773,1782),(1566,1591),(1159,1165),(733,736),(753,755),(733,755),(939,948),(1229,1252),(1422,1427),
            (1490,1496),(1532,1555),(1695,1714),(1930,1940),(2036,2055),(2117,2129)]:
    complete=[j for j,(l,r) in enumerate(spans) if l<=a<=b<=r]
    partial=[j for j,(l,r) in enumerate(spans) if a<=r and l<=b and j not in complete]
    print(a,b,'complete',complete,'incomplete',partial)
    if a==1773:assert complete==[303,304]
    if a==1566:assert complete==[268]
print('Context only. A complete window cannot establish correct interpretation.')
