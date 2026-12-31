"""Offline coverage. Reconstruct only ordering and exact core-text inputs, never run study()."""
import ast,sys,json,csv,hashlib,io
from pathlib import Path
if not __debug__:raise ValueError()
here=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(here/'shift20'))
from context20b import parse
c=parse(Path(sys.argv[1]).read_bytes())
def read(path,sha):
    data=(here/path).read_bytes()
    assert hashlib.sha256(data).hexdigest()==sha
    return data.decode()
b=read('v0519/build.py','5622c3af4fbb682e2dfc8cef2455361a64f70fdf5f9e1ad330712cb66e973be0')
s=read('v0519/study.py','05a13dc48d0a84693211e1803b3ab06e712d4064a46024caecf177780f043775')
m=read('../hq14/matrix.csv','1d57a799776b10e37b4c45ff9ae274abb7e4b8998f8bbc57d4b5f307765b8d1e')
ranges=ast.literal_eval(next(n.value for n in ast.walk(ast.parse(b)) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='reviewed'))
assert "tasks=sorted(plan['tasks'],key=lambda t:(not t['critical'],t['id']))" in s
assert "tasks[((pos-1)//5)*5:pos]" in s and "if len(group)!=len(expected):" in s
cores={}
for row in csv.DictReader(io.StringIO(m)):
    a,z=map(int,row['Реплики'].split('–'))
    cores[int(row['ID'])]=list(range(a,z+1))
assert len(cores)==137 and sum(cores.values(),[])==list(c)
def priority(i):return any(a<=cores[i][-1] and z>=cores[i][0] for a,z in ranges)
order=sorted(cores,key=lambda i:(not priority(i),i))
groups={i//5+1:order[i:i+5] for i in range(0,len(order),5)}
def group(n):return next(g for g,k in groups.items() if n in k)
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False).encode()).hexdigest()
# Synthetic receipts with cue dependencies, not the actual A/B answers.
raw={(i,x):digest([x,i,[c[j] for j in core]]) for i,core in cores.items() for x in 'AB'}
before=raw.copy()
wanted=set()
for a,z in [(758,830),(876,894),(890,891),(890,894),(916,926),(941,948),(957,967),(981,1002),(1025,1038),(1064,1104)]:
    ids=[i for i,k in cores.items() if a<=k[-1] and z>=k[0]]
    g=sorted(set(map(group,ids)))
    if a in (758,876):wanted.update(g)
    print(a,z,'episodes',ids,'C',g)
assert wanted=={1,2,13,14}
def packet(g,receipts,cut):
    members=groups[g]
    if any((i,x) not in receipts for i in members for x in 'AB'):return None
    assert type(cut)==int and cut in c
    # Retrospective audit only. Group IDs and fingerprints reveal future information.
    return (g,tuple(members),tuple(receipts[i,x] for i in members for x in 'AB'),
            tuple(c[j] for a,z in [(758,830),(876,894)] for j in range(a,z+1)
                  if j<=cut and any(a<=cores[i][-1] and z>=cores[i][0] for i in members)))
n=0
for g in sorted(wanted):
    print('C%03d'%g,groups[g])
    ref=packet(g,raw,2324)
    for i in groups[g]:
        for x in 'AB':
            altered=raw.copy()
            del altered[i,x]
            assert packet(g,altered,2324) is None
            assert all(packet(k,altered,2324)==packet(k,raw,2324) for k in wanted-{g})
            altered[i,x]=raw[i,'A' if x=='B' else 'B']
            assert packet(g,altered,2324)!=ref
            n+=1
    for cut in (757,758,796,810,829,875,890,891,894):
        assert packet(g,raw,cut)[-1]==tuple(t for t in ref[-1] if t[0]<=cut)
assert raw==before
print('simulated primary records unchanged',len(raw),'omissions and swaps each',n,'cutoffs',len(wanted)*9)
