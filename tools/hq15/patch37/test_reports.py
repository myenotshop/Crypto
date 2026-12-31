"""Offline fixtures, no model, Git or GitHub calls. Run python -B test_reports.py /path/to/orig15"""
from pathlib import Path
import sys,types,time,json,statistics,hashlib,base64,threading,urllib.parse,platform
from fast_reports import patch

HERE=Path(__file__).resolve().parent
ROOT=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(ROOT))
import engine,quick,delivery,video_memory_v2 as mem
def module(name):
    path=ROOT/(name+'.py')
    code=patch(path.name,path.read_text(encoding='utf8'))
    mod=types.ModuleType('patched_'+name)
    mod.__file__=str(path)
    exec(compile(code,str(path),'exec'),mod.__dict__)
    return mod
eng2,quick2,delivery2=map(module,('engine','quick','delivery'))
for n in ['video_memory.py','video_memory_v2.py','legacy_delivery.py']:
    code=(ROOT/n).read_text(encoding='utf8')
    assert patch(n,code)==code

def make(n,size):
    text='Текст <&> "лекция" '+('я'*size)
    parts=[dict(first=i,last=i,shown=[[i,1000*i]],anchors=[i],zoom=[],lines=[i+1],**dict.fromkeys(mem.FIELDS,text)) for i in range(n)]
    return dict(schema=mem.SCHEMA,video='a'*64,captions='b'*64,mode='study',frames=n,cues=n,pictures=n,status='candidate',
                reviews={name:dict(parts=parts,summary=dict.fromkeys(mem.FIELDS,'Наблюдение')) for name in mem.AUTHORS})

def bench(label,fn,loops):
    expected=fn(0)
    assert fn(1)==expected
    times=[[],[]]
    for i in [0,1,1,0]*3:
        start=time.perf_counter()
        for j in range(loops):out=fn(i)
        elapsed=time.perf_counter()-start
        assert out==expected
        times[i].append(round(elapsed/loops,7))
    med=list(map(statistics.median,times))
    report=dict(label=label,repeats_per_sample=loops,samples_s=times,medians_s=med,speedup=med[0]/med[1])
    if isinstance(expected,bytes):report.update(bytes=len(expected),sha256=hashlib.sha256(expected).hexdigest())
    print(label,med,report['speedup'],report.get('bytes'),flush=True)
    return report

def html_checks():
    target=Path('/fixture')
    box=[]
    for m in engine,quick,eng2,quick2:
        m.write=lambda p,raw:box.append(raw)
    text='<щётка> & É "реплика"'
    meta=dict(title=text,count=3000,picks=[dict(i=i,t=i/4) for i in range(1000)],
              cues=[dict(stamp='00:01',text=text*5,frame=i%1000) for i in range(8000)],note=text)
    answers={name:dict(ok=True,text=text,progress=dict(parts=137,total=137,pictures=3000,cues=2290),review=r)
             for name,r in make(137,750)['reviews'].items()}
    rows=[dict(name=text,state=text,folder=str(target),source=text,url=text,kb=text,alignment='<b>ok</b>',review_time=.2,send_time=.3,used=0,answers=answers)]
    lim=types.SimpleNamespace(used=0,cap=None)
    def dash(i):
        (quick,quick2)[i].dashboard(target,rows,lim,True)
        return box.pop()
    def lesson(i):
        (engine,eng2)[i].lesson(target,meta)
        return box.pop()
    for m in quick,quick2:
        m.dashboard(target,[],lim,False)
    assert box.pop()==box.pop()
    for m in engine,eng2:
        m.lesson(target,dict(meta,cues=[]))
    assert box.pop()==box.pop()
    assert not box
    return [bench('dashboard',dash,3),bench('lesson',lesson,3)]

class Api:
    def __init__(self,files,latency=.001,bad=None):
        self.files=files
        self.bad=bad
        self.latency=latency
        self.seen=[];self.live=self.peak=0;self.lock=threading.Lock()
        self.head='1'*40
    def __call__(self,method,endpoint):
        assert method=='GET'
        if endpoint=='':return dict(id=delivery.RID,full_name=delivery.REPO,private=True,default_branch='main',permissions={'push':True})
        if endpoint=='/git/ref/heads/main':return {'object':dict(sha=self.head)}
        path,ref=endpoint.split('?ref=')
        assert ref==self.head and path.startswith('/contents/')
        name=urllib.parse.unquote(path[len('/contents/'):])
        if name.startswith('tools/'):
            raw=(ROOT/Path(name).name).read_bytes()
        elif name not in self.files:return None
        else:raw=self.files[name]
        if '/parts/' in name:
            with self.lock:
                self.seen.append(name);self.live+=1;self.peak=max(self.peak,self.live)
            try:
                time.sleep(self.latency*(1+int(name[-7],16)/40))
                if name==self.bad:raise delivery.Retry()
            finally:
                with self.lock:self.live-=1
        return dict(type='file',path=name,encoding='base64',content=base64.b64encode(raw),
                    sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def read_checks():
    obj=make(112,5000);key=mem.validate(obj);items=mem.pack(obj)
    kb,hq=mem.paths(key)
    ids=json.loads(items[kb])['chunks']
    names=[mem.piece_path(key,c) for c in ids]
    assert len(names)==14,len(names)
    def read(i):
        api=Api(items,.012)
        head,result=(delivery,delivery2)[i].existing(api,key)
        assert head==api.head and result==obj
        assert sorted(api.seen)==sorted(names) and api.peak==(1,4)[i]
        return result
    result=bench('readback_14_fake',read,1)
    result.update(mock_latency_base_ms=12,max_parallel=4,bytes=sum(map(len,items.values())))
    assert delivery2.existing(Api({}),key)[1] is None
    small=make(1,3)
    assert delivery2.existing(Api(mem.pack(small)),mem.validate(small))[1]==small
    for label,files,bad,limit in [('badManifest',{**items,kb:items[kb]+b' '},None,0),('missingReport',{**items,hq:b'!!!'},None,14),
                                  ('missingFirst',{**items,names[0]:b'X'},None,1),('badFirst',items,names[0],1),
                                  ('badSecond',items,names[1],5),('badMiddle',{**items,names[6]:b'!'},None,9),
                                  ('badLast',items,names[-1],14)]:
        err=[]
        for m in delivery,delivery2:
            api=Api(files,bad=bad)
            try:m.existing(api,key)
            except Exception as e:err.append((type(e),str(e)))
            else:raise AssertionError(label)
            assert api.peak<=4 and len(api.seen)<=limit and not api.live
            assert len(set(api.seen))==len(api.seen) and set(api.seen)<=set(names[:limit])
        assert err[0]==err[1] and err[0][0] is engine.IntakeError,label
    return result

if __name__=='__main__':
    results=html_checks()+[read_checks()]
    (HERE/'reports_results.json').write_text(json.dumps(dict(os=platform.system(),python=platform.python_version(),results=results),indent=2)+'\n')
    print('OK: byte equality, order, bounded requests, original failures, immutable reader checks.')
