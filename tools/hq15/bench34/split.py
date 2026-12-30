from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path
def split_boards(ff,task,found,tmp,render,workers):
    n=(len(task['chosen'])+3)//4
    workers=min(workers,n)
    if workers<2:return render(ff,task,found,tmp)
    with TemporaryDirectory(dir=tmp) as td:
        def chunk(j):
            start=n*j//workers
            end=n*(j+1)//workers
            chosen=task['chosen'][start*4:end*4]
            path=Path(td)/str(j)
            path.mkdir()
            parts=render(ff,dict(task,chosen=chosen),found,path)
            if len(parts)<end-start:raise ValueError('Не все листы получены')
            return start,parts[:end-start],parts[end-start:]
        sheets=[];zooms=[]
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for start,sub,pics in pool.map(chunk,range(workers)):
                sheets.extend(p.replace(tmp/('sheet%03d.png'%i)) for i,p in enumerate(sub,start+1))
                zooms.extend(p.replace(tmp/p.name) for p in pics)
        return sheets+zooms
