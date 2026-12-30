"""Run in lab checkout using python -B bench.py /absolute/path/L1-00.zip"""
import sys,time,hashlib,statistics,tempfile,zipfile,shutil,json,platform
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import board_cache as cache
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v0519'))
import build,types
source=types.ModuleType("source")
source.subprocess=cache.subprocess
source.tempfile=tempfile
exec((HERE.parent/"v0519"/"source.py").read_text(encoding="utf8"),source.__dict__)
ff=shutil.which('ffmpeg')
source.Path=Path
PAUSE=.25
def run(file):
    plan=build.plan(file)
    assert hashlib.sha256(file.read_bytes()).hexdigest()=='cf1f48b1a9fbec6b03601d3e4e7c42e9afc2133eddf656fc45a2e3e4ffe89e82'
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        root=Path(td)
        found={};tasks=[];ref={}
        with zipfile.ZipFile(file) as z:
            for t in plan['tasks']:
                if t['id'] not in [39,71,96,129]:continue
                chosen=[r for r in t['chosen'] if 'frames/f%08d.png'%r[0] in z.namelist()]
                for i,tm,h in chosen:
                    p=root/('f%08d.png'%i)
                    p.write_bytes(z.read('frames/'+p.name))
                    found[i]=p
                tasks.append(dict(t,chosen=chosen,zoom=[i for i in t['zoom'] if i in found]))
        print('Frames',len(found),'sets',[(t['id'],len(t['chosen'])) for t in tasks],flush=True)
        warm=root/'cache'
        def trial(mode):
            log=[];cost=[];seq=[]
            def render(t):
                tmp=tempfile.TemporaryDirectory(dir=root)
                dst=Path(tmp.name)
                start=time.perf_counter()
                if mode in ('C','D'):
                    paths=cache.cached_boards(ff,t,found,dst,warm,source.boards,log.append)
                else:paths=source.boards(ff,t,found,dst)
                cost.append(time.perf_counter()-start)
                return tmp,paths
            def consume(t,result):
                tmp,paths=result
                with tmp:
                    sig=[(p.name,hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths]
                    if t['id'] in ref:assert ref[t['id']]==sig
                    else:ref[t['id']]=sig
                    seq.append(t['id'])
                    time.sleep(PAUSE)
            start=time.perf_counter()
            if mode=='A':
                for t in tasks:consume(t,render(t))
            else:
                with ThreadPoolExecutor(max_workers=1) as pool:
                    nxt=pool.submit(render,tasks[0])
                    for i,t in enumerate(tasks):
                        res=nxt.result()
                        if i+1<len(tasks):nxt=pool.submit(render,tasks[i+1])
                        consume(t,res)
            assert seq==[39,71,96,129]
            return dict(mode=mode,seconds=round(time.perf_counter()-start,4),render_seconds=round(sum(cost),4),log=log)
        init=[trial('A'),trial('D')]
        print('Warm-up',init,flush=True)
        assert init[1]['log']==['render']*4
        runs=[]
        for mode in 'ABCCBAABCCBA':
            value=trial(mode)
            print(value,flush=True);runs.append(value)
            if mode=='C':assert value['log']==['hit']*4
        checks=[]
        t=tasks[0];p=warm/(cache._bc_key(ff,t,source.boards)+'.sheets')
        original=p.read_bytes()
        def hit(tag):
            with tempfile.TemporaryDirectory(dir=root) as d:
                log=[]
                paths=cache.cached_boards(ff,t,found,Path(d),warm,source.boards,log.append)
                assert [(f.name,hashlib.sha256(f.read_bytes()).hexdigest()) for f in paths]==ref[t['id']]
                assert log==[tag] and p.read_bytes()==original
        for label,broken in [('flip',original[:-1]+bytes([original[-1]^1])),('truncated',original[:-12]),('trailing',original+b'x')]:
            p.write_bytes(broken)
            hit('render');hit('hit');checks.append(label)
        i,tm,h=t['chosen'][0];saved=found[i].read_bytes()
        found[i].write_bytes(saved+b'!')
        try:hit('hit');raise AssertionError()
        except ValueError:checks.append('source')
        found[i].write_bytes(saved)
        altered=[dict(t,zoom=[i]),dict(t,chosen=[[i,tm+1,h]]+t['chosen'][1:]),dict(t,chosen=list(reversed(t['chosen'])))]
        assert all(cache._bc_key(ff,x,source.boards)!=p.stem for x in altered)
        assert cache._bc_key(ff,t,trial)!=p.stem
        checks.extend(['zoom','time','order','renderer'])
        med={m:{k:statistics.median(x[k] for x in runs if x['mode']==m) for k in ('seconds','render_seconds')} for m in 'ABC'}
        print('Median',med)
        result=dict(system=platform.system(),python=platform.python_version(),ffmpeg=cache.subprocess.check_output([ff,'-version']).decode().splitlines()[0],source_png=len(found),sheets=sum((len(t['chosen'])+3)//4 for t in tasks),zoom=sum(len(t['zoom']) for t in tasks),set_ids=[t['id'] for t in tasks],signature=hashlib.sha256(json.dumps(ref,sort_keys=True).encode()).hexdigest(),pause_s_per_set=PAUSE,model_calls=0,checks=checks,warmup=init,trials=runs,median=med,cache_bytes=sum(f.stat().st_size for f in warm.glob('*.sheets')))
        (HERE/'results.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
