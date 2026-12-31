"""Trace a disputed word in L1, including earlier versions. No automatic substitutions."""
from pathlib import Path
import sys, io, contextlib, runpy, re, json
if not __debug__:
    raise RuntimeError('assertions required')
with contextlib.redirect_stdout(io.StringIO()):
    w=runpy.run_path(str(Path(__file__).with_name('windows.py')))
c,ref,parts=(w[k] for k in ('c','ref','parts'))
pattern=re.compile(r'територіальн|территориальн',re.I)
def hits(obj):
    return sorted(k for k,v in obj.items() if isinstance(v,str) and pattern.search(v))
assert len(c)==2324 and len(ref)==1507 and len(parts)==378
print('SRT word stem', [n for n in c if pattern.search(c[n][3])])
print('SRT repeated phrase', [n for n in c if 'визначення корекції' in c[n][3].lower()])
archive=[(s,key,hits(json.loads(blob)['reply'])) for (s,key),blob in sorted(ref.items())]
final=[(s,i,hits(p[name])) for s,name in [('A','Codex'),('B','Claude Code')] for i,p in enumerate(parts,1)]
for label,rows in [('archive',archive),('final',final)]:
    print(label,len(rows),[(s,k,f) for s,k,f in rows if f])
    print('fields',sum(len(f) for _,_,f in rows))
assert [(s,k) for s,k,f in final if 'rules' in f]==[('B',361)]
assert [n for n in c if pattern.search(c[n][3])]==[2150]
assert [n for n in c if 'визначення корекції' in c[n][3].lower()]==[2117,2150]
a,b=w['windows'](2117,2117),w['windows'](2150,2150)
print('parts reaching cues',a,b,'shared',sorted(set(a)&set(b)))
print('manifest contains stem',bool(pattern.search(Path(sys.argv[2]).read_text(encoding="utf-8"))))
for s in 'AB':
    for lo,hi in ((2117,2127),(2131,2151)):
        w['verify'](w['get'](s,lo,hi),s,lo,hi,True)
print('Both surrounding passages verified for A and B. Literal search cannot decide what was spoken.')
