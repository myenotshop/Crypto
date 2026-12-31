"""Rebuild editorial records in separate interpreters. No serialized executable input."""
import runpy,io,sys,json,hashlib,subprocess,contextlib
from pathlib import Path
if not __debug__:raise RuntimeError()
base=Path(__file__).resolve().parent
def manifest():
    with contextlib.redirect_stdout(io.StringIO()):
        x=runpy.run_path(str(base/'exceptions.py'))
        x['check'](x['sealed'],True)
    def freeze(v):
        if type(v)==bytes:return {'size':len(v),'sha256':hashlib.sha256(v).hexdigest()}
        if type(v)==tuple:return [freeze(item) for item in v]
        if type(v) not in (bool,int,str):raise ValueError()
        return v
    def digest(v):
        raw=json.dumps(freeze(v),ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
        return hashlib.sha256(raw).hexdigest()
    hashes=tuple(digest(entry) for entry in x['sealed'])
    assert len(hashes)==len(set(hashes))==30
    return hashes,digest(hashes)
def run():
    sub=[sys.executable,'-IB',str(base/'independent.py'),*sys.argv[1:5],'child']
    a,b=[subprocess.check_output(sub) for _ in range(2)]
    assert a==b
    rows,total=json.loads(a)
    print('two fresh interpreters',len(rows),total)
    for i,t in enumerate(rows,1):print(i,t)
    print('Identity only, same host, same source and code. Not a second reading of the lecture.')
if __name__=='__main__':
    if len(sys.argv)==6 and sys.argv[-1]=='child':print(json.dumps(manifest()))
    elif len(sys.argv)==5:run()
    else:raise ValueError()
