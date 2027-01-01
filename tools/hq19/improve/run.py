"""Run from this folder, give paths to tools/hq19/exam, practice80, lesson hq15 and ZIP dir."""
import hashlib,json,sys,time,statistics,subprocess as sp,tempfile
from pathlib import Path
base,g,e,z=map(lambda x:Path(x).resolve(),sys.argv[1:5])
if len(sys.argv)==5:
    with tempfile.TemporaryDirectory() as td:
        times={'original':[],'slice':[]}
        for i in range(3):
            for mode in (('slice','original') if i%2 else ('original','slice')):
                output=Path(td)/mode
                start=time.perf_counter()
                sp.run([sys.executable,'-B',__file__,*sys.argv[1:],mode,str(output)],check=True)
                raw=output.read_bytes()
                if i==0 and mode=='original':
                    baseline=raw
                    assert len(baseline.splitlines())==1209
                    altered=bytearray(raw); altered[32]^=1
                    assert altered!=baseline
                if raw!=baseline:raise ValueError('different output')
                times[mode].append(time.perf_counter()-start)
                print(i+1,mode,round(times[mode][-1],4),hashlib.sha256(raw).hexdigest(),flush=True)
        a,b=map(statistics.median,times.values())
        print('median seconds original, slice, ratio, decrease %',a,b,a/b,100*(1-b/a))
    sys.exit()
mode,output=sys.argv[5:]
sys.path.insert(0,str(base))
sys.argv=[str(base/'check_hold.py'),str(g),str(e),str(z)]
source=(base/'check_hold.py').read_text()
intro,body=source.split('tasks=[',1)
exec(intro)
from fast80 import index
def sliced(folder,t):
    raw,by_time,k=index(folder/t['файл'])
    start=by_time[t['с']]
    n=t['свечей']
    def num(s):
        a,_,b=s.partition(b'.')
        if not a.isdigit() or (b and not b.isdigit()): raise ValueError(s)
        return int(a+b.ljust(k,b'0'))
    rs=[[int(r[0])//1000,*map(num,r[1:])] for r in raw[start:start+n]]
    if len(rs)!=n or any(row[0]!=t['с']+i*900 for i,row in enumerate(rs)):raise ValueError('grid')
    return rs
if mode=='slice':
    candles=sliced
    load=index
elif mode!='original':raise ValueError(mode)
with open(output,'w') as f:
    code='tasks=['+body.replace('    if new!=orig:',"""    f.write(json.dumps([t['id'],rows,orig,new],sort_keys=True,ensure_ascii=False)+'\\n')
    if new!=orig:""")
    exec(code)
