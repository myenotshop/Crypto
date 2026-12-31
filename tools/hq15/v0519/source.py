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
def inputs(d):
    local(d)
    for folder in (d,d/'L1-Unpacked',d.parent if d.name=='L1-Unpacked' else d):
        if not safe(folder):continue
        for suffix in ('.zip','/video.bin'):
            paths=[folder/('L1-%02d-of-08'%i+suffix) for i in range(1,9)]
            if all(regular(p) for p in paths):
                return [local(p) for p in paths]
    videos=[p for p in d.iterdir() if regular(p) and p.suffix.lower() in ('.mp4','.mkv','.webm') and 3150*1024**2<p.stat().st_size<=3600*1024**2]
    need(len(videos)==1,'Выберите папку с 01–08, L1-Unpacked либо папку с одним оригиналом Л1.')
    return videos
def verify(paths,expected,stop,notify,dest=None,limit=450*1024**2):
    h=hashlib.sha256()
    with (dest.open('xb') if dest else contextlib.nullcontext()) as out:
        for n,p in enumerate(paths,1):
            guard(stop)
            notify('Источник Л1  ·  проверка %d из %d'%(n,len(paths)))
            with contextlib.ExitStack() as ctx:
                if p.suffix.lower()=='.zip':
                    z=ctx.enter_context(zipfile.ZipFile(p))
                    need(z.namelist()==['video.bin'],'Проверьте '+p.name)
                    f=ctx.enter_context(z.open('video.bin'))
                else:f=ctx.enter_context(p.open('rb'))
                size=0
                for block in iter(lambda:f.read(2**21),b''):
                    guard(stop)
                    size+=len(block)
                    need(size<=(limit if len(paths)>1 else limit*8),'Лишние данные в '+p.name)
                    h.update(block)
                    if out:out.write(block)
                need(size and (n==len(paths) or size==limit),'Неполная часть '+p.name)
    need(h.hexdigest()==expected,'Контрольная сумма видео отличается от Л1. Отправка заблокирована.')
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
def extract(ff,video,work,missing,found,stop,notify):
    ids=sorted(missing)
    def expr(lo,hi):
        if hi-lo==1:return 'eq(n,%d)'%ids[lo]
        mid=(lo+hi)//2
        return 'if(lt(n,%d),%s,%s)'%(ids[mid],expr(lo,mid),expr(mid,hi))
    with tempfile.TemporaryDirectory(dir=work) as td:
        tmp=Path(td)
        (tmp/'select.txt').write_text("settb=AVTB,select='"+expr(0,len(ids))+"',format=rgb24",encoding='ascii')
        for flag in ('-/filter:v','-filter_script:v'):
            args=[ff,'-nostdin','-hide_banner','-v','error','-xerror','-copyts','-start_at_zero',
                  '-protocol_whitelist','file','-format_whitelist','mov,matroska,webm','-i',str(video),
                  '-map','0:V:0','-an','-sn','-dn','-filter_threads','3',flag,'select.txt',
                  '-fps_mode','passthrough','-frames:v',str(len(ids)),'-map_metadata','-1',
                  '-c:v','png','-compression_level','2','-threads','3','s%08d.png']
            with tempfile.TemporaryFile() as log,subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                    stderr=log,creationflags=HIDE,cwd=tmp) as proc:
                try:
                    while proc.poll() is None:
                        guard(stop)
                        notify('Восстановление кадров  ·  %d из %d'%(len(list(tmp.glob('s*.png'))),len(ids)))
                        need(shutil.disk_usage(work).free>300*1024**2,'Недостаточно места для кадров.')
                        stop.wait(1)
                finally:
                    if proc.poll() is None:proc.kill();proc.wait()
                if not proc.returncode:break
                log.seek(0)
                if flag=='-/filter:v' and b'Unrecognized option' in log.read(4096):continue
                raise IntakeError('FFmpeg не смог восстановить кадры. Проверьте версию и место.')
        for n,i in enumerate(ids,1):
            p=tmp/('s%08d.png'%n)
            need(match(p,missing[i]),f'Кадр {i} не совпал с кэшем Л1. Нужен исходный FFmpeg.')
            dest=work/pic(i)
            os.replace(p,dest)
            found[i]=dest
def prepare(folder,base,work,plan,ff,stop,notify):
    paths=inputs(folder)
    frames=local(work/'images')
    frames.mkdir(exist_ok=True)
    found,missing=cache(base,plan,frames,stop,notify)
    with tempfile.TemporaryDirectory(dir=work) as td:
        video=Path(td)/'lesson.bin' if missing and len(paths)>1 else None
        if video:need(shutil.disk_usage(work).free>4000*1024**2+len(missing)*1024**2,'Недостаточно места для восстановления кэша.')
        verify(paths,plan['video'],stop,notify,video)
        if missing:extract(ff,video or paths[0],frames,missing,found,stop,notify)
    return found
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
        subprocess.run(args,cwd=tmp,stdin=pipe,creationflags=HIDE,capture_output=True,timeout=150,check=True)
    sheets=sorted(tmp.glob('sheet*.png'))
    need(len(sheets)==(len(task['chosen'])+3)//4,'Потерян лист кадров.')
    return sheets+pictures
