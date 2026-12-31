"""Check commitments, first outputs and references. Optional window file stays local."""
import hashlib,json,sys,subprocess,tempfile
from pathlib import Path
def read(name):return json.loads(Path(name).read_bytes())
def records(name):return [json.loads(x) for x in Path(name).read_text().splitlines()]
for p in ['seal-c.txt','seal-s-c.txt']:
    for line in Path(p).read_text().splitlines():
        sig,name=line.split()
        assert hashlib.sha256(Path(Path(name).name).read_bytes()).hexdigest()==sig
x=read('c.json')
a=read('lyuda-c.json')
b=read('sveta-c.json')
y=records('first-c.jsonl')
assert len(x)==len(a)==len(b['terms'])==len(y)==len(b['support'])==12
with tempfile.TemporaryDirectory() as d:
    out=Path(d)/'attempt'
    subprocess.run([sys.executable,'-I','-B','challenge.py','concept','c.json',out],check=True)
    assert out.read_bytes()==Path('first-c.jsonl').read_bytes()
for j,((nodes,edges),row,(n,why),m,support) in enumerate(zip(x,y,a,b['terms'],b['support']),1):
    assert n==m==row['term'] and why==row['reason'],j
    assert sorted(edges)==row['relations']
    refs={i:t for i,t in row['references']}
    assert all(nodes[i]==t for i,t in refs.items())
    for edge in support:
        assert edge in row['relations'] and int(edge[0]) in refs and int(edge[2]) in refs,j
print('12 matching term, reason and endpoints. Not independent charts.')
prices=records('first-m15.jsonl')
assert len(prices)==177
assert all(all(p[k] is None for k in ['cycle','phase','trend']) for p in prices)
if len(sys.argv)>1:
    windows=read(sys.argv[1]);manifest=read('windows.json')
    assert len(windows)==len(manifest)==3
    for i,((info,sig),bars) in enumerate(zip(manifest,windows)):
        assert len(bars)==60
        assert hashlib.sha256(json.dumps(bars,separators=(',',':')).encode()).hexdigest()==sig
        for j,b in enumerate(bars[1:]):
            decision=prices[59*i+j]
            assert decision['close_time']==b[0]+900
            assert decision['change']==(1 if b[4]>bars[0][4] else -1 if b[4]<bars[0][4] else 0)
        print(info['symbol'],'59 prefixes OK')
else:print('Price verification skipped. Supply original windows locally.')
