"""Local robustness check. Temporary output only, real 00, no media published."""
import os,sys,tempfile,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check
from hold00 import install

def test(archive):
    if not __debug__:raise RuntimeError('Assertions required')
    m=check.module(True)
    assert check.digest(archive)==m.ZERO
    ev=threading.Event()
    with tempfile.TemporaryDirectory() as t:
        out=Path(t)
        files={0:archive}
        def run():return m.process(files,out,ev,lambda *e:None)
        run()
        original=m._hash00
        hits=[]
        def hook(p,stop):
            h=original(p,stop)
            if p.name=='index.json':
                st=p.stat()
                try:
                    with p.open('r+b') as f:
                        f.write(b'!')
                    os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))
                    hits.append('changed')
                except PermissionError:hits.append('denied')
            return h
        m._hash00=hook
        if os.name=='nt':install(m)
        try:run()
        except ValueError as e:
            assert hits==['changed'] and 'изменён при проверке' in str(e)
            print(os.name,'post-hash mutation detected by final stat comparison')
        else:
            assert hits==['denied']
            print(os.name,'post-hash write denied')
    assert check.digest(archive)==m.ZERO

if __name__=='__main__':test(Path(sys.argv[1]).absolute())
