"""Compare SCR-005's unmodified questions against frozen A1 and the new branch.
Usage: python3 tools/rdn/check-n3.py QA_ROOT OLD_RDN ZIP_DIR EMPTY_OUTPUT_DIR
"""
from pathlib import Path
import subprocess,sys,os,json,hashlib,zipfile,io,csv,tempfile,decimal
if not __debug__:raise RuntimeError('assertions required')
qa,old,archives,out=map(lambda p:Path(p).resolve(),sys.argv[1:])
src=Path(__file__).resolve().parent
out.mkdir(exist_ok=True,parents=True)
def node(script,*args,base=src,code=0):
    res=subprocess.run(['node',script,*args],env=dict(os.environ,SRC=str(base)),stdout=subprocess.PIPE)
    if res.returncode!=code:raise RuntimeError((script,res.returncode,res.stdout[-500:]))
    return res.stdout
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
m5={}
for symbol,x in json.loads((qa/'auto-a/prices.json').read_text())['symbols'].items():
    p=archives/x['file']
    assert digest(p)==x['sha256']
    with zipfile.ZipFile(p) as z:
        bars=list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))))
        assert len(bars)==8928
        assert all(int(r['open_time'])==1735689600000+300000*i for i,r in enumerate(bars))
        assert [[int(r['open_time']),*[decimal.Decimal(r[k])*x['priceScale'] for k in ('open','high','low','close')]]
                for r in bars[::288]]==x['candles']
    m5[symbol]=dict(sha256=digest(p),bars=len(bars),checked=len(x['candles']))
runner=qa/'n3/run-a1.js'
node(qa/'n3/n3.js','--check')
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    # Original SCR-005 cuts omitted manual. Keep the unchanged input as
    # a negative control. Only the separate synthetic adapter supplies false.
    explicit=root/'explicit.js'
    key='cancelRequests: q.requests'
    adapter=runner.read_text()
    assert adapter.count(key)==1
    explicit.write_text(adapter.replace(key,'manual: false, '+key))
    for name,script,baseline,after in [('n3','n3/n3.js',160,204),('fixtures1','retry-a1/retry.js',120,82)]:
        f=root/(name+'.json')
        f.write_bytes(node(qa/script,'--fixtures'))
        for v,base,wanted,code in [('oldN3',old,baseline,1),('rdn',src,after,int(name=='fixtures1'))]:
            if name=='n3' and v=='rdn':
                raw=node(runner,f,'--json',code=1)
                assert json.loads(raw)['same']==168 and not json.loads(raw)['danger']
                (out/'n3-missing-manual.json').write_bytes(raw)
            data=node(explicit if v=='rdn' else runner,f,'--json',base=base,code=code)
            result=json.loads(data)
            assert result['same']==wanted and result['questions']==(204 if name=='n3' else 122)
            if v=='rdn':assert not result['danger']
            (out/(name+'-'+v+'.json')).write_bytes(data)
    extra=root/'plus.json'
    extra.write_bytes(node(src/'enrich-n3.js',f))
    data=node(explicit,extra,'--json')
    assert json.loads(data)['same']==122
    (out/'enriched.json').write_bytes(data)
    for f in [f,extra]:
        (out/(f.stem+'-review.json')).write_bytes(node(src/'review-a1.js',f))
(out/'qa-sources.json').write_text(json.dumps(dict(m5=m5,inputs={s:digest(qa/s) for s in
    ['auto-a/prices.json','n3/n3.js','n3/run-a1.js','retry-a1/retry.js']}),indent=2)+'\n')
