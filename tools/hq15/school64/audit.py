"""Verify provenance, immutable first attempts, score per case, and training-only deltas."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import run
from attribution import answer

def check(group):
    for seal in ['seal-'+group+'.txt','seal-s-'+group+'.txt']:
        for line in Path(seal).read_text().splitlines():
            h,name=line.split()
            assert hashlib.sha256(Path(Path(name).name).read_bytes()).hexdigest()==h
    q=Path(group+'.txt').read_text().splitlines()
    k=json.loads(Path('lyuda-'+group+'.json').read_bytes())
    sk=json.loads(Path('sveta-'+group+'.json').read_bytes())
    assert sk['terms']==[x[0] for x in k]
    assert len(q)==len(k)==len(set(q))
    first=Path('first-'+group+'.jsonl')
    version={'a':'answer','b':'attribution'}[group]
    with TemporaryDirectory() as d:
        out=Path(d)/'reproduce'
        run(q,out,version)
        assert out.read_bytes()==first.read_bytes()
    for desc,records in [('first',[json.loads(x) for x in first.read_text().splitlines()]),('practice',[answer(t) for t in q])]:
        assert len(records)==len(q)
        wrong=[];reason=[]
        for i,((n,c),x,text) in enumerate(zip(k,records,q),1):
            s=x['object']
            assert s==text.split('[',1)[1].split(']')[0].strip()
            for points in x.get('support',{}).values():
                for a,b,v in points:assert 0<=a<b<=len(s) and v==s[a:b]
            for a,b,v in x.get('quotes',{}).values():assert 0<=a<b<=len(s) and v==s[a:b]
            if x['term']!=n:wrong.append(i)
            if x['term']!=n or x['basis']!=c:reason.append(i)
            if desc=='practice':
                assert answer('Інші фази. ['+s+']')==x==answer('['+s+'] Новини викликали рух.')
        print(group,desc,'n=',len(k),'wrong labels',wrong,'wrong label or basis code',reason)
if __name__=='__main__':
    for group in sys.argv[1:]:check(group)
