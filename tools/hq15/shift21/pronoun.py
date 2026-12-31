"""Reproduce the speech sample, numbers and old response exposure. No inference from regex alone."""
from pathlib import Path
import contextlib,runpy,io,json,re,collections
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    w=runpy.run_path(str(Path(__file__).with_name('windows.py')))
c=w['c']
ids=[n for n,(_,a,b,t) in c.items() if re.search(r'\bвоно\b',t,re.I)]
controls=[n for n in ids if n not in [803,1830]]
assert len(ids)==24 and len(controls)==22
print('numbers',ids)
print('substring only',[n for n,(_,a,b,t) in c.items() if 'воно' in t.lower() and n not in ids])
def interval(n):
    return c[n][1]-800,c[n][2]+800
clips=[]
for n in ids:
    a,b=interval(n)
    if clips and a<=clips[-1][1] and b-clips[-1][0]<=17000:
        clips[-1][1]=b
        clips[-1][2].append(n)
    else:clips.append([a,b,[n]])
print('short clips ms',len(clips),sum(b-a for a,b,v in clips))
for a,b,v in clips:print(v,a,b)
for n in [803,1830]:
    print(n,'owner',w['owner'][n],'windows',w['windows'](n,n))
    for side in 'AB':
        packet=w['get'](side,n,n)
        w['verify'](packet,side,n,n,True)
        hits=[]
        for k,raw in zip(*packet[-2:]):
            r=json.loads(raw)['reply']
            for f in ('observations','rules','gaps'):
                terms=re.findall(r'лонг\w*|long\w*|\bвоно\b',r[f],re.I)
                if terms:hits.append((k,f,terms))
        print(side,'stages',len(packet[-2]),'links',w['index'][side,n],'hits',hits)
        assert all(u.lower()=='воно' for k,f,terms in hits for u in terms)
print('No conclusion from word absence about direction expressed in other words.')
