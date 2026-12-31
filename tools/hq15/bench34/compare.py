import pilot
from pilot import b,setup,Path,here,tempfile,time,hashlib,statistics,json
from batch import batch_boards
from concurrent.futures import ThreadPoolExecutor
def run():
    with tempfile.TemporaryDirectory(dir=here) as td:
        root=Path(td)
        tasks,found=setup(root)
        ref={};runs=[]
        def trial(mode):
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                dirs=[Path(tmp)/str(t['id']) for t in tasks]
                for d in dirs:d.mkdir()
                def single(index):
                    return b.source.boards(b.ff,tasks[index],found,dirs[index])
                start=time.perf_counter()
                out=[]
                if mode=='A':
                    for i in range(4):
                        out.append(single(i))
                        if i==0:first=time.perf_counter()-start
                elif mode in ('B','C'):
                    n=2 if mode=='B' else 4
                    for i in range(0,4,n):
                        out.extend(batch_boards(b.ff,tasks[i:i+n],found,dirs[i:i+n],b.source.boards))
                        if i==0:first=time.perf_counter()-start
                else:
                    with ThreadPoolExecutor(max_workers=int(mode)) as pool:
                        for idx,paths in enumerate(pool.map(single,range(4))):
                            out.append(paths)
                            if idx==0:first=time.perf_counter()-start
                seconds=time.perf_counter()-start
                for t,paths in zip(tasks,out,strict=True):
                    sig=[(f.name,hashlib.sha256(f.read_bytes()).hexdigest()) for f in paths]
                    assert ref.setdefault(t['id'],sig)==sig,(t['id'],mode,sig,ref[t['id']])
                item=dict(mode=mode,total=round(seconds,5),first=round(first,5))
                print(item,flush=True)
                runs.append(item)
                (here/'results.json').write_text(json.dumps(dict(runs=runs,signature=hashlib.sha256(json.dumps(ref,sort_keys=True).encode()).hexdigest()),indent=2)+'\n')
        trial('A')
        for mode in 'ABC2442CBAABC2442CBA':trial(mode)
if __name__=='__main__':run()
