"""Synthetic single-writer crash sweep. Pass a reviewed tools/enot-eval path."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os, shutil, subprocess, sys, json
from tempfile import TemporaryDirectory
from unittest.mock import Mock,patch
sys.path.insert(0,sys.argv[1])
import case_desktop as d

def controller(s):
    w=d.Window.__new__(d.Window)
    w.store,w.active,w.shown_pin=s,None,None
    w.body,w.picker,w.show_button,w.canvas,w.label,w.draw=[Mock() for i in range(6)]
    w.body.winfo_children.return_value=[]
    w.picker.get.return_value=''
    w.picker.set.side_effect=lambda x:setattr(w.picker.get,'return_value',x)
    w.refresh()
    return w

def tree(path):
    return {p.relative_to(path): (p.read_bytes(),p.stat().st_mtime_ns) if p.is_file() else None
            for p in path.rglob('*')}

def child():
    home=Path(sys.argv[2])
    s=d.Episodes(home)
    w=controller(s)
    if sys.argv[3]=='cut':
        count=0
        def step():
            nonlocal count
            if count==int(sys.argv[4]): os._exit(82)
            count+=1
        def hook(event,args):
            if event in ('os.mkdir','os.rename','os.link','os.rmdir','os.remove') or (
                event=='open' and str(home) in str(args[0]) and args[2] & (os.O_WRONLY|os.O_RDWR)):
                step()
        read=s.read
        s.read=lambda x:(step(),read(x))[1]
        sys.addaudithook(hook)
        w.new()
        assert w.active
        print(count)
        return
    prior=tree(home)
    adjacent=sys.argv[4:]
    extra=set(s.names())-set(adjacent)
    assert len(extra)<=1
    with patch.object(d.case,'_world',side_effect=AssertionError('future')) as world:
        ready=receipt=False
        if extra:
            key,=extra
            receipt=(s.receipts/key/'plan').exists()
            w.picker.set(key)
            w.open()
            ready=w.active==key
            if not ready:
                assert w.shown_pin is None
                w.reveal()
                try:s.reveal(key)
                except (ValueError,OSError):pass
                else:raise AssertionError('opened')
        for key in adjacent:
            w.picker.set(key)
            w.open()
            assert w.active==key
        assert tree(home)==prior
        w.new()
        assert w.active and w.active not in extra.union(adjacent)
        now=tree(home)
        assert all(now.get(k)==v for k,v in prior.items())
        world.assert_not_called()
        print(int(bool(extra)),int(receipt),int(ready))

def sweep():
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        seed=d.Episodes(root/'base')
        a,b=seed.new(),seed.new()
        seed.reveal(b)
        def run(folder,*args):
            return subprocess.run([sys.executable,'-I','-B',__file__,sys.argv[1],str(folder),*args],
                                  capture_output=True,text=True)
        shutil.copytree(seed.home,root/"control")
        count=run(root/'control','cut','-1')
        print("cuts",count.stdout,flush=True)
        assert count.returncode==0,count.stderr
        def one(i):
            folder=root/str(i)
            shutil.copytree(seed.home,folder)
            p=run(folder,'cut',str(i))
            assert p.returncode==82,(i,p.stderr)
            q=run(folder,'check',a,b)
            assert not q.returncode,(i,q.stderr)
            return q.stdout.strip()
        with ThreadPoolExecutor(4) as pool:
            rows=list(pool.map(one,range(int(count.stdout))))
        start=0
        for end in range(1,len(rows)+1):
            if end==len(rows) or rows[end]!=rows[start]:
                print(start,end-1,rows[start])
                start=end

if __name__=='__main__':
    assert __debug__
    if len(sys.argv)>2: child()
    else:sweep()
