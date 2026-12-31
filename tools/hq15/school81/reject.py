from audit import Path,sys,zipfile,json,packs,compare
import tempfile
p,q=map(Path,sys.argv[1:3])
with tempfile.TemporaryDirectory() as temp:
    tmp=Path(temp)
    forged=tmp/'unrelated.zip'
    with zipfile.ZipFile(forged,'w') as fp:
        fp.writestr('index.json','{}')
    for left,right in [(forged,q),(p,forged)]:
        try:packs(left,right)
        except ValueError as e:print('rejected',str(e))
        else:raise AssertionError
    try:compare([set()]*378,'A',dict(captions='bad',video='bad'))
    except ValueError as e:print('rejected',str(e))
    else:raise AssertionError
    with zipfile.ZipFile(p) as z: idx=json.loads(z.read('index.json'))
    try:compare([set()]*378,'A',idx)
    except ValueError as e:print('rejected',str(e))
    else:raise AssertionError
