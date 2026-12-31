import tempfile,sys,time,hashlib,zipfile,shutil,subprocess,statistics,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'bench32'))
import bench as b
def setup(root):
    file=Path(sys.argv[1]).resolve()
    assert hashlib.sha256(file.read_bytes()).hexdigest()=='cf1f48b1a9fbec6b03601d3e4e7c42e9afc2133eddf656fc45a2e3e4ffe89e82'
    plan=b.build.plan(file)
    found={};tasks=[]
    with zipfile.ZipFile(file) as z:
        for t in plan['tasks']:
            if t['id'] not in [39,71,96,129]:continue
            chosen=[r for r in t['chosen'] if 'frames/f%08d.png'%r[0] in z.namelist()]
            for i,tm,h in chosen:
                p=root/('f%08d.png'%i)
                p.write_bytes(z.read('frames/'+p.name));found[i]=p
            tasks.append(dict(t,chosen=chosen,zoom=[i for i in t['zoom'] if i in found]))
    return tasks,found
def candidate(option):
    data=(here.parent/'v0519'/'source.py').read_text().split('def boards(')[-1]
    data='def boards('+data
    scope=dict(b.source.__dict__)
    if option:
        thd,thf,the=option
        data=data.replace("'-f','image2pipe'",f"'-threads','{thd}','-filter_threads','{thf}','-f','image2pipe'").replace("'-threads','2','-compression_level'",f"'-threads','{the}','-compression_level'")
    exec(data,scope)
    return scope['boards']
def run():
    with tempfile.TemporaryDirectory(dir=here) as td:
        root=Path(td)
        tasks,found=setup(root)
        ref={}
        modes={'base':None,'a':(2,1,2),'b':(4,1,2),'c':(4,2,4),'d':(6,2,4),'e':(8,2,6),'f':(0,2,2),'g':(0,4,4),'h':(0,0,8),'i':(1,1,1)}
        results=[]
        for mode in ['base',*modes,*reversed(modes)]:
            render=candidate(modes[mode])
            times=[]
            for t in tasks:
                with tempfile.TemporaryDirectory(dir=root) as tmp:
                    start=time.perf_counter()
                    paths=render(b.ff,t,found,Path(tmp))
                    times.append(round(time.perf_counter()-start,5))
                    sig=[(f.name,hashlib.sha256(f.read_bytes()).hexdigest()) for f in paths]
                    assert ref.setdefault(t['id'],sig)==sig
            print(mode,round(sum(times),4),times,flush=True)
            results.append(dict(mode=mode,time=times))
            (here/'pilot.json').write_text(json.dumps(dict(modes=modes,runs=results),indent=2)+'\n')
if __name__=='__main__':run()
