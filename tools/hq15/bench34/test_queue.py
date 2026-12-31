from queue_boards import BoardWindow
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep

def run():
    jobs=[{'id':j} for j in range(9)]
    for n in [1,2,4]:
        for stop in [None,1,3]:
            starts=[];paths=[]
            def render(t):
                i=t['id']
                starts.append(i)
                if i%2:sleep(.002)
                root=TemporaryDirectory(dir=Path(__file__).resolve().parent)
                paths.append(Path(root.name))
                return root,i
            with BoardWindow(jobs,render,n) as queue:
                for i,task in enumerate(jobs):
                    tmp,number=queue.take(task)
                    with tmp:
                        assert number==i
                        if i==stop:break
            assert not any(p.exists() for p in paths)
            assert len(set(starts))==len(starts)
            assert max(starts)<= (8 if stop is None else stop+n)
if __name__=='__main__':
    run()
    print('BoardWindow ok')
