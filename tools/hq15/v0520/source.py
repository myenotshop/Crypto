import base64,contextlib,hashlib,html,os,queue,shutil,threading,time,zipfile,zlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
NAMES={'A':'Codex','B':'Claude Opus','C':'Сверка Codex'}
HIDE=getattr(subprocess,'CREATE_NO_WINDOW',0)
class IntakeError(Exception):pass
def need(ok,message):
    if not ok:raise IntakeError(message)
def sha(data):return hashlib.sha256(data).hexdigest()
def unpack_plan():
    raw=base64.b64decode(PAYLOAD)
    need(sha(raw)==PLAN_SHA,'Повреждена сборка. Распакуйте программу заново.')
    return json.loads(zlib.decompress(raw))
def encoded(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()
def stamp():return datetime.now(timezone.utc).isoformat()
def safe(p):
    return not (p.is_symlink() or getattr(p,'is_junction',lambda:False)())
def local(p):
    need(p.is_absolute() and not str(p).startswith(chr(92)*2) and all(safe(x) for x in [p,*p.parents]),'Нужна обычная локальная папка без ссылок.')
    if os.name=='nt':
        import ctypes
        need(ctypes.windll.kernel32.GetDriveTypeW(p.anchor) in (2,3),'Выберите локальный диск.')
    return p
def regular(p):return safe(p) and p.is_file()
def save(p,raw):
    if not isinstance(raw,bytes):raw=encoded(raw)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name,p)
def read(p):
    need(regular(p),'Повреждён файл '+p.name)
    return json.loads(p.read_bytes())
def guard(stop):
    if stop.is_set():raise InterruptedError('Пауза. Завершённые этапы сохранены.')
@contextlib.contextmanager
def exclusive(base):
    local(base).mkdir(parents=True,exist_ok=True)
    with local(base/'queue.lock').open('a+b') as f:
        if not f.tell():f.write(b'0');f.flush()
        f.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            raise IntakeError('Уже работает очередь Л1. Дубль не запущен.') from None
        yield
def binary(name):
    ext='.exe' if os.name=='nt' else ''
    dirs=[s for s in os.get_exec_path() if os.path.isabs(s) and not s.startswith(chr(92)*2) and Path(s).resolve()!=Path.cwd().resolve()]
    if os.name=='nt' and name=='gh':dirs.append(str(Path(os.environ['ProgramFiles'])/'GitHub CLI'))
    for d in dirs:
        p=Path(d)/(name+ext)
        if p.is_file() and os.access(p,os.X_OK):return str(p)
    raise IntakeError('Не найден '+name+' в PATH.')
def pic(i):return 'f%08d.png'%i
def match(p,digest):
    return regular(p) and p.stat().st_size<6*1024**2 and sha(p.read_bytes())==digest
def cache(base,plan,work,stop,notify):
    folders=[work]
    home=base/plan['video'][:24]
    if safe(home) and home.is_dir():
        folders.extend(f for f in home.iterdir() if safe(f) and f.is_dir() and re.fullmatch('[a-fA-F0-9]{18}',f.name))
    found={};missing={}
    for k,task in enumerate(plan['tasks']):
        guard(stop)
        if k%8==0:notify(f'Проверка кэша  ·  {k+1} из {len(plan["tasks"])}')
        for i,t,h in task['chosen']:
            for folder in folders:
                p=folder/pic(i)
                if match(p,h):
                    found[i]=p
                    break
            else:missing[i]=h
    return found,missing
def boards(ff,task,found,tmp):
    pictures=[]
    with tempfile.TemporaryFile(dir=tmp) as pipe:
        for i,t,h in task['chosen']:
            p=found[i]
            raw=p.read_bytes()
            need(sha(raw)==h,'Изменился кадр '+str(i))
            pipe.write(raw)
            if i in task['zoom']:
                close=tmp/('frame%d.png'%i)
                close.write_bytes(raw)
                pictures.append(close)
        pipe.seek(0)
        vf='scale=768:432:force_original_aspect_ratio=decrease,pad=768:432:(ow-iw)/2:(oh-ih)/2,setsar=1,tile=2x2'
        args=[ff,'-nostdin','-v','error','-xerror','-f','image2pipe','-c:v','png','-i','pipe:0','-vf',vf,
              '-fps_mode','passthrough','-threads','2','-compression_level','2','sheet%03d.png']
        stop=task.get('_cancel') or threading.Event()
        guard(stop)
        with subprocess.Popen(args,cwd=tmp,stdin=pipe,creationflags=HIDE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as proc:
            limit=time.monotonic()+150
            try:
                while proc.poll() is None:
                    if stop.wait(.04):guard(stop)
                    if time.monotonic()>limit:raise subprocess.TimeoutExpired(args,150)
                need(proc.returncode==0,'Не удалось собрать лист.')
            finally:
                if proc.poll() is None:proc.kill();proc.wait()
    sheets=sorted(tmp.glob('sheet*.png'))
    need(len(sheets)==(len(task['chosen'])+3)//4,'Потерян лист кадров.')
    return sheets+pictures
