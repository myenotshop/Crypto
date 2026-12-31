"""Local instrumentation of the pinned reader request. No prompt, media, response or environment in metrics."""
import ast,base64,hashlib,json,re,sys,time,threading
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from timing20 import EXPECTED,IntakeError
if not __debug__:raise RuntimeError("checks required")
class Recorder:
    def __init__(self):
        self.lock=threading.Lock()
        self.rows=[]
    def invoke(self,client,side,stage,attempt,gate,**kw):
        if side not in ('A','B') or stage not in ('native','board','zoom','merge') or type(attempt)!=int or attempt not in (0,1):
            raise ValueError('unrecognized request')
        row=dict(side=side,stage=stage,attempt=attempt,gate_ns=None,request_ns=None,
                 subprocess_ns=None,duration_ms=None,duration_api_ms=None,outcome='gate_failed')
        start=time.monotonic_ns()
        def process(*args,**kwargs):
            begin=time.monotonic_ns()
            try:
                return client['run'](*args,**kwargs)
            finally:
                row['subprocess_ns']=time.monotonic_ns()-begin
        def observe(event):
            for key in ('duration_ms','duration_api_ms'):
                value=event.get(key)
                if type(value)==int and value>=0:row[key]=value
        ready=None
        try:
            gate()
            ready=time.monotonic_ns()
            row['outcome']='unconfirmed'
            reply=client['request'](side=side,process=process,observe=observe,**kw)
            row['outcome']='decoded_not_validated'
            return reply
        finally:
            end=time.monotonic_ns()
            row['gate_ns']=(ready if ready is not None else end)-start
            if ready is not None:row['request_ns']=end-ready
            with self.lock:self.rows.append(row)
def build(raw,run,env,linked,confirmed_opus):
    if hashlib.sha256(raw).hexdigest()!=EXPECTED:raise ValueError('reader version')
    source=raw.decode()
    node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='request')
    section=ast.get_source_segment(source,node)
    scope=dict(globals(),env=env,linked=linked,confirmed_opus=confirmed_opus)
    for a,b in [('images,folder):','images,folder,process,observe):'),('subprocess.run(','process('),('confirmed_opus(events)','confirmed_opus(events)\n        observe(ev)')]:
        assert section.count(a)==1
        section=section.replace(a,b)
    exec(section,scope)
    return dict(request=scope['request'],run=run)
def test(raw):
    recorder=Recorder()
    scenarios=['success','missing','bad','quota','timeout','blocked']
    count=0
    def run(*a,**kw):
        nonlocal count
        count+=1
        if mode=='timeout':raise TimeoutError()
        if mode=='quota':return SimpleNamespace(returncode=1,stderr=b'quota',stdout=b'')
        event=dict(type='result',subtype='success',result='{"example":"test-answer"}')
        if mode=='success':event.update(duration_ms=112,duration_api_ms=74)
        if mode=='bad':event.update(duration_ms=True,duration_api_ms=-1)
        return SimpleNamespace(returncode=0,stdout=json.dumps(event).encode())
    def gate():
        if mode=='blocked':raise InterruptedError()
    stub=build(raw,run,lambda:{},lambda _:False,lambda _:None)
    for mode in scenarios:
        try:
            result=recorder.invoke(stub,'B','zoom',int(mode=='missing'),gate,
                exe='never-run',prompt='test-prompt',images=[],folder=Path('.'))
        except (TimeoutError,InterruptedError,IntakeError) as e:
            assert type(e)=={'blocked':InterruptedError,'quota':IntakeError,'timeout':TimeoutError}[mode]
        else:
            assert mode in scenarios[:3] and result=={'example':'test-answer'}
    assert count==5 and len(recorder.rows)==6
    for i,r in enumerate(recorder.rows):
        assert r['outcome']==('decoded_not_validated' if i<3 else 'gate_failed' if i==5 else 'unconfirmed')
        assert r['gate_ns']>=0 and r['attempt']==int(i==1)
        assert (r['duration_ms'],r['duration_api_ms'])==((112,74) if i==0 else (None,None))
        if i==5:assert r['subprocess_ns'] is r['request_ns'] is None
        else:assert r['request_ns']>=r['subprocess_ns']>=0
        assert all(v not in str(r) for v in ['test-answer','test-prompt','never-run'])
    print('6 scenarios: success, missing fields, invalid fields, quota, timeout, blocked before launch')
    print('5 stub calls, 0 real calls, 0 automatic retries; 3 decoded, 2 unconfirmed, 1 gate failure')
    print('No inference of model compute time or acceptance. No media, prompts or replies recorded.')
if __name__=='__main__':test(Path(sys.argv[1]).read_bytes())
