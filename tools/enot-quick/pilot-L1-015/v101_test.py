"""V101. python -I -B v101_test.py READERS.py [QUICK.py]   Без сети, клиентов, ffmpeg и медиа."""
import contextlib,contextvars,hashlib,importlib.util,io,itertools,json,re,sys,tempfile,threading,types
from base64 import b64decode
from pathlib import Path
from urllib.parse import unquote
NAMES={'A':'Codex','B':'Claude Code'}
N=6
class IntakeError(Exception):pass

class Trace:
    def __init__(self):
        self.c=threading.Condition();self.rows=[];self.late=[]
    def add(self,*row):
        with self.c:self.rows.append(row);self.c.notify_all()
    def n(self,*head):return sum(r[:len(head)]==head for r in self.rows)
    def until(self,why,test,limit=10,soft=False):
        with self.c:
            if not self.c.wait_for(test,limit) and not soft:self.late.append(why)
    def after(self,mark,side,kinds=('probe','start')):
        at=self.rows.index(mark) if mark in self.rows else len(self.rows)
        return [r for r in self.rows[at+1:] if r[0] in kinds and r[1]==side]
T=Trace()

def stub(name,**kw):
    m=types.ModuleType(name);m.__dict__.update(kw);sys.modules[name]=m;return m
def directory(home,name):
    d=home/name;d.mkdir(exist_ok=True);return d
def emit(kind,*a):
    if kind=='side' and a[4]:T.add('final',{v:k for k,v in NAMES.items()}[a[0]],a[1])
class Allowance:
    def __init__(self,cap=None,live=False):self.cap,self.used,self.lock=cap,0,threading.Lock();self.cv=threading.Condition();self.live=live
    def snapshot(self):return self.used,self.cap,0,False,0,0
    def take(self,name,retry=False,cancel=None):
        if cancel is not None and cancel.is_set():raise IntakeError('Остановлено.')
        with self.lock:self.used+=1
        return self.used,self.cap
    def wake(self):T.add('wake')
    def stop(self,closed=False):pass
class Cost:
    def __init__(self):self.hits=self.read=self.to_merge=self.possible=self.missed=0
    def miss(self,stage):self.missed+=1
class Frames:
    def __init__(self,meta):pass
    def read(self,i):return b'x'
    def close(self):pass
class Run:
    def __init__(self,path):self.lock=threading.Lock();self.path,self.t=path,0.;self.raw=dict(status='running',stages=[],cached=False)
    def flush(self):self.raw['seconds']=1.
def base_stubs():
    stub('engine',IntakeError=IntakeError,pic=lambda i:f'{i}.png',stamp=lambda t:f'{t:.0f}',linked=lambda p:p.is_symlink(),
         dump=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False),'utf8'),directory=directory,fingerprint=None,EXT={'.mp4'},
         doc=lambda t:'<html><main>',locked=lambda b:contextlib.nullcontext(),write=lambda p,b:p.write_bytes(b),
         prepare=lambda p,home,base,cat:(base,QMETA))
    stub('budget',current=contextvars.ContextVar('gate',default=None),Allowance=Allowance,Cost=Cost,MAX=99,
         estimate=lambda *a:dict(hits=0),summary=lambda e:'',details=lambda e:'')
    def same(pool,fn,*a):return pool.submit(contextvars.copy_context().run,fn,*a)
    stub('watch',checkpoint=lambda **kw:None,emit=emit,same_job=same,clock=str,stage=lambda *a,**k:None,focus=lambda i:None,Run=Run,
         submit=lambda pool,fn,i,*a:same(pool,fn,*a),audit=contextvars.ContextVar('L1',default=None))
    stub('sequence',plan=lambda folder,meta:meta['blocks'],Frames=Frames)
    stub('delivery',source_id=lambda folder,meta:(meta['key'],''))
    stub('video_memory',FIELDS=('observations','rules','gaps'),clean=lambda s:s,paths=lambda k:(k,k))
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m

class Lab:
    """Один урок. Каждый run — новый Limit, то есть новый запуск программы с тем же кэшем."""
    def __init__(self,mod,root,zoom=()):
        self.mod,self.root,self.zoom=mod,root,set(zoom)
        self.folder=directory(root,'lesson')
        blocks=[]
        for n in range(N):
            shots=[dict(i=10*n+k,t=10.*n+k) for k in (0,5)]
            for s in shots:(self.folder/f"{s['i']}.png").write_bytes(b'x')
            blocks.append(dict(first=10*n,last=10*n+9,shots=shots,context=[],lines=[dict(number=n+1,stamp='0',text=f'реплика {n}')]))
        self.meta=dict(mode='study',key='k1',blocks=blocks,cues=[1]*N)
    def run(self,hook=lambda *a:None,width=2,slow=None):
        global T
        T=t=Trace();m=self.mod
        def request(side,exe,prompt,images,folder):
            data=json.loads(prompt.rsplit('\n',1)[1])
            lo,hi=map(int,re.search(r'first=(\d+), last=(\d+)',prompt).groups())
            stage='merge' if not images else 'board' if images[0].name.startswith('sheet') else 'zoom'
            unit=(side,stage,lo//10)
            t.add('start',*unit)
            try:bad=hook(t,*unit)
            except IntakeError:t.add('error',*unit);raise
            if bad:t.add('error',*unit)
            else:t.add('reply',*unit)
            tag=hashlib.sha256((side+stage+json.dumps(data,sort_keys=True)).encode()).hexdigest()[:12]
            r=dict(first=lo+bool(bad),last=hi,observations=f'{stage} {lo} {tag}',rules='р',gaps='п')
            if images:
                r.update(anchors=[data['shots'][0][0]],links=[])
                if stage=='board' and unit[::2] in self.zoom:r['detail']=[data['shots'][1][0]]
            return r
        def boards(folder,shots,tmp):
            (tmp/'sheet001.png').write_bytes(b'x');return [tmp/'sheet001.png']
        m.request,m.boards=request,boards
        m.check=lambda side:side
        m.probe=lambda side,exe:t.add('probe',side)
        m.lanes=lambda mode,n:width
        if not hasattr(m,'_wait'):m._wait=getattr(m,'wait',None)
        m.wait=slow(m._wait,t) if slow else m._wait
        box=[]
        th=threading.Thread(target=lambda:box.append(m.review(self.folder,self.meta,m.Limit(None))),daemon=True)
        with contextlib.redirect_stdout(io.StringIO()):th.start();th.join(40)
        if not box:raise SystemExit('ЗАВИСАНИЕ ИЛИ ИСКЛЮЧЕНИЕ review')
        if t.late:raise SystemExit('НЕ НАСТУПИЛО '+str(t.late))
        return {k:box[0][v] for k,v in NAMES.items()},t
    def part(self,side,n):
        base=self.cache(side)
        matches=list(base.glob(f'part-{n}-*.json'))
        if len(matches)>1:raise AssertionError('ambiguous test input')
        return matches[0] if matches else base/f'part-{n}.json'
    def cache(self,side):return next(self.root.glob('*-'+self.meta['key']))/side

def units(t,side,kind='start'):return sorted(r[2:] for r in t.rows if r[0]==kind and r[1]==side)
def need(lab,side):
    return sorted([('board',n) for n in range(N)]+[('zoom',n) for s,n in lab.zoom if s==side]+[('merge',0)])
RESULT=[]
def verdict(k,name,ok,note):
    RESULT.append(ok);print(('PASS ' if ok else 'FAIL ')+k,name,'·',note,flush=True)
def halted(t,side):return ('final',side,'Остановлено')

def restart(lab,t1,name,clean):
    ans,t=lab.run()
    for s in NAMES:
        miss=sorted(set(need(lab,s))-set(units(t1,s,'reply')))
        got=units(t,s)
        ok=got==miss and t.n('probe',s)==bool(miss) and ans[s]['ok'] and ans[s]['review']==clean[s]['review']
        verdict('K4',name+' · '+s,ok,f'переиспользовано {len(need(lab,s))-len(miss)}, запрошено {len(got)}, проверок клиента {t.n("probe",s)}, итог равен эталону {ans[s].get("review")==clean[s]["review"]}')

def scenarios(mod):
    fresh=lambda zoom=():Lab(mod,Path(tempfile.mkdtemp(dir=TMP)).resolve(),zoom)
    for f,width,bad,kind in itertools.product('AB',(1,2),(0,3),('лимит','границы')):
        g='BA'['AB'.index(f)];sib=bad^1
        zoom={(f,sib),(g,5)}
        clean,_=fresh(zoom).run()
        lab=fresh(zoom)
        def hook(t,side,stage,n):
            if side==g:
                t.until('остановка '+f,lambda:t.n('final',f))
            elif (stage,n)==('board',bad):
                t.until('запросы '+g,lambda:t.n('start',g)>=width)
                if width==2:t.until('сосед',lambda:t.n('start',f,'board',sib))
                if kind=='границы':return True
                raise IntakeError('Клиент сообщил о лимите. Повторите после восстановления.')
            elif width==2 and (stage,n)==('board',sib):t.until('wake',lambda:t.n('wake'))
        ans,t=lab.run(hook,width)
        name=f'отказ {f}, часть {bad}, потоков {width}, {kind}'
        late=t.after(halted(t,f),g)
        flying=t.n('start',g)-len(late)
        verdict('K1',name,not late,f'у {g} уже шло {flying}, начато после остановки {f} {len(late)} {[r[2:] for r in late]}')
        if width==2:
            own=t.after(('wake',),f)
            verdict('K2',name,not own,f'новых у {f} {len(own)}, ответ соседа сохранён {lab.part(f,sib).is_file()}')
        verdict('K2',name+' · попыток',t.n('start',f,'board',bad)==(2 if kind=='границы' else 1),str(t.n('start',f,'board',bad)))
        if kind=='лимит':restart(lab,t,name,clean)
    for f in 'AB':
        g='BA'['AB'.index(f)]
        zoom={(f,0),(g,5)}
        clean,_=fresh(zoom).run()
        # другая сторона закончила раньше
        lab=fresh(zoom)
        def last(t,side,stage,n):
            if side==f and (stage,n)==('board',3):
                t.until('готово '+g,lambda:t.n('final',g));raise IntakeError('Ошибка клиента.')
        ans,t=lab.run(last)
        verdict('K1',f'{g} закончила до отказа {f}',ans[g]['ok'] and not t.after(halted(t,f),g),'0 после')
        restart(lab,t,f'{g} закончила до отказа {f}',clean)
        # отказ увеличения
        lab=fresh(zoom)
        def zoomfail(t,side,stage,n):
            if side==f and stage=='zoom':raise IntakeError('Ошибка клиента.')
        ans,t=lab.run(zoomfail,1)
        _,t2=lab.run()
        got=units(t2,f)
        verdict('K5',f'отказ увеличения {f}',('zoom',0) in got and ('board',0) not in got and not ans[f]['ok'],f'при повторе {got}')
        # окно до установки остановки
        lab=fresh({(f,1)})
        def race(t,side,stage,n):
            if side==f and (stage,n)==('board',0):
                t.until('сосед',lambda:t.n('start',f,'board',1));raise IntakeError('Ошибка клиента.')
            if side==f and (stage,n)==('board',1):t.until('отказ виден',lambda:t.n('seen'))
        def slow(wait,t):
            def held(fs,**k):
                done,rest=wait(fs,**k)
                if any(x.exception() for x in done) and not t.n('seen'):
                    t.add('seen');t.until('',lambda:t.n('start',f,'zoom',1),1,True)
                return done,rest
            return held
        if mod.__dict__.get('_wait') is None:verdict('K3',f,False,'нет точки wait, тест адаптировать')
        else:
            _,t=lab.run(race,2,slow)
            own=t.after(('seen',),f)
            verdict('K3',f'задержанная остановка {f}',not own,f'новых у {f} {[r[2:] for r in own]}')
        # несовпадающий вход
        lab=fresh();lab.run()
        lab.meta['blocks'][2]['lines'][0]['text']='другая реплика'
        _,t=lab.run()
        verdict('K6','изменена реплика · '+f,units(t,f)==[('board',2),('merge',0)],str(units(t,f)))
        lab.part(f,4).write_bytes(lab.part(g,4).read_bytes())
        _,t=lab.run()
        verdict('K6','подложен ответ другой стороны · '+f,units(t,f)==[('board',4)] and not units(t,g),str(units(t,f)))
        lab.meta['key']='k2'
        _,t=lab.run()
        verdict('K6','другой источник · '+f,units(t,f)==need(lab,f),f'запрошено {len(units(t,f))}')
        # повреждение, другая сторона без кэша
        lab=fresh();clean,_=lab.run()
        p=lab.part(f,3)
        d=json.loads(p.read_bytes());d['reply']['observations']+=' изменено';p.write_text(json.dumps(d,ensure_ascii=False),'utf8')
        for x in lab.cache(g).glob('*.json'):x.unlink()
        ans,t=lab.run(lambda t,side,stage,n:t.until('итог '+f,lambda:t.n('final',f)) if side==g else None)
        again,t2=lab.run()
        spent=len(units(t,g))
        verdict('K7','повреждён ответ '+f,ans[f].get('review')==clean[f]['review'] or not ans[f]['ok'] and spent<=2,f'{f} готова {ans[f]["ok"]}, запросов {g} {spent}')
        verdict('K9','запуск после повреждения '+f,again[f].get('review')==clean[f]['review'],f'{f} готова {again[f]["ok"]}, запрошено {units(t2,f)}')

QMETA=dict(count=20,note='',source_sha256='0'*64,key='k',picks=[dict(i=0,t=0.),dict(i=10,t=1.)],
           cues=[dict(number=1,start_ms=0,stamp='0',text='СЕКРЕТНАЯ РЕПЛИКА')])
def transfer(path):
    log=[];store={};oks={}
    class Book:
        def __init__(s,b):s.current=[dict(phase='wait')]
        def __getattr__(s,k):return lambda *a,**kw:None
    def api(verb,url,body=None):
        assert verb=='PUT';log.append('замер');store[unquote(url.split('/contents/')[1])]=b64decode(body['content'])
    note=lambda word,ret:lambda *a:(log.append(word),ret)[1]
    stub('delivery',REPO='x/y',GitHub=lambda:api,message=str,retry=lambda f:f(),source_id=lambda f,m:('k',''),
         existing=lambda a,k:('h',None),snapshot=lambda a:('h',store.get),compose=note('пакет',{}),
         queue=note('очередь',Path('p')),deliver=note('урок','h'*40),binary=None)
    stub('resume_queue',Book=Book);stub('folder_plan');stub('legacy_delivery',deliver=None)
    stub('course_srt',Catalog=lambda:None);stub('url_import',VideoLink=type('VideoLink',(),{}),sources=None,download=None)
    stub('video_memory_v2',paths=lambda k:('kb','r'),MODES={'study':''})
    class Limit:
        used,cap,forecast=2,None,None
        def __init__(s,cap):s.gate=Allowance()
    def review(folder,meta,limit):
        return {v:dict(ok=oks[k],text='СЕКРЕТНЫЙ ОТВЕТ',progress=dict(parts=1,total=2,pictures=1,cues=1,links=[[1,10]],empty_parts=[]),
                **({'review':dict(parts=[])} if oks[k] else {})) for k,v in NAMES.items()}
    stub('readers',NAMES=NAMES,Limit=Limit,review=review,check=lambda s:s,program=None,env=None)
    q=load('quick_v101',path)
    q.shutil=types.SimpleNamespace(which=lambda x:x)
    import os
    os.environ['ENOT_FIRST_TEST']='1'
    for a,b,consent in itertools.product((True,False),(True,False),(True,False)):
        home=Path(tempfile.mkdtemp(dir=TMP)).resolve();video=home/'СЕКРЕТ.mp4';video.write_bytes(b'x')
        log.clear();store.clear();oks.update(A=a,B=b)
        with contextlib.redirect_stdout(io.StringIO()):q.benchmark(home,[video],True,None,True,False,'study',send_metrics=consent)
        want=(['пакет','очередь','урок'] if a and b else [])+(['замер'] if consent else [])
        raw=b''.join(store.values()).decode()
        state=json.loads(raw)['status'] if raw else '—'
        ok=log==want and 'СЕКРЕТ' not in raw and state==('—' if not consent else 'candidate_read_back' if a and b else 'incomplete')
        verdict('K8',f'A {a}, B {b}, согласие на замер {consent}',ok,f'действия {log}, статус {state}')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as TMP:
        base_stubs()
        scenarios(load('readers_v101',sys.argv[1]))
        if len(sys.argv)>2:transfer(sys.argv[2])
    print(f'ИТОГ {sum(RESULT)}/{len(RESULT)}')
    raise SystemExit(not all(RESULT))
