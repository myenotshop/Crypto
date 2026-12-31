"""Enot L1 0.5.16 · local-only Windows preview and comparative trial."""
import os,sys,hashlib,json,shutil,statistics,subprocess,tempfile,threading,queue,time,zipfile,struct
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
PILOT = None
ID='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca'
VERSION='0.5.16-pilot'
HIDE=getattr(subprocess,'CREATE_NO_WINDOW',0)
MODES={'A':'Базовый режим  ·  2 задачи','B':'Новый режим  ·  3 задачи'}
ORDER='ABBAABBA'
VF='scale=768:432:force_original_aspect_ratio=decrease,pad=768:432:(ow-iw)/2:(oh-ih)/2,setsar=1,tile=2x2'
def sha(b):return hashlib.sha256(b).hexdigest()
def check(ok,reason):
    if not ok:raise ValueError(reason)
def check_stop(event):
    if event.is_set():raise InterruptedError('Тест остановлен. Исходный архив сохранён.')
def local(p):
    if not p.is_absolute() or str(p).startswith(chr(92)*2):return False
    if os.name=='nt':
        import ctypes
        if ctypes.windll.kernel32.GetDriveTypeW(p.anchor) not in (2,3):return False
    return p.is_file() and not p.is_symlink()
def lookup(base):
    name='ffmpeg.exe' if os.name=='nt' else 'ffmpeg'
    for entry in os.get_exec_path():
        d=Path(entry.strip('"'))
        if not d.is_absolute() or str(d).startswith(chr(92)*2):continue
        try:
            if d.resolve() in (base.resolve(),Path.cwd().resolve()):continue
            f=d/name
            if local(f) and os.access(f,os.X_OK):return f
        except OSError:pass
    raise ValueError('FFmpeg не найден в PATH. Проверьте установку из предыдущего запуска.')
def load(path,stop):
    check(local(path),'Выберите L1-00.zip на локальном диске.')
    check(path.stat().st_size<450*1024**2,'Нужен первый архив L1-00.zip.')
    with zipfile.ZipFile(path) as z:
        check(len(z.namelist())==len(set(z.namelist()))==400,'Нужен целый исходный L1-00.zip.')
        check(z.getinfo('index.json').file_size<3000000,'Нет индекса Л1.')
        data=z.read('index.json')
        check(sha(data)==ID,'Этот архив отличается от проверенного L1-00.zip.')
        manifest=json.loads(data)
        images={}
        for p in PILOT:
            for i,t in p['frames']:
                check_stop(stop)
                name='frames/f%08d.png'%i
                check(i not in images and manifest['selected'][str(i)]==t and z.getinfo(name).file_size<5*1024**2,'Нарушен порядок или размер кадра.')
                b=z.read(name)
                check(sha(b)==manifest['frame_hashes'][str(i)],'Повреждён кадр '+str(i))
                images[i]=b
        check(len(images)==126,'Не хватает кадров.')
        return images
def render(ff,tmp,mode,images,part,stop):
    check_stop(stop)
    dest=tmp/str(part['part'])
    dest.mkdir()
    command=[str(ff),'-nostdin','-v','error','-xerror']
    if mode=='B':command+=['-threads','2','-filter_threads','1']
    command+=['-f','image2pipe','-c:v','png','-i','pipe:0','-vf',VF,'-fps_mode','passthrough',
              '-threads','2','-compression_level','2','sheet%03d.png']
    opts=dict(cwd=dest,timeout=90,creationflags=HIDE,check=True,capture_output=True)
    if mode=='A':
        with tempfile.TemporaryFile(dir=dest) as src:
            for i,t in part['frames']:src.write(images[i])
            src.seek(0)
            subprocess.run(command,stdin=src,**opts)
    else:
        subprocess.run(command,input=b''.join(images[i] for i,t in part['frames']),**opts)
    check_stop(stop)
    files=sorted(dest.glob('sheet*.png'))
    check(len(files)==(len(part['frames'])+3)//4,'FFmpeg пропустил лист.')
    hashes=[]
    for n,f in enumerate(files,1):
        b=f.read_bytes()
        check(f.name=='sheet%03d.png'%n and b[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',b[16:24])==(1536,864),'Неверный размер или номер листа.')
        hashes.append(sha(b))
    return hashes
def sample(ff,mode,images,stop):
    check(mode in MODES,'Нет такого режима')
    with tempfile.TemporaryDirectory(prefix='enot-l1-') as d:
        with ThreadPoolExecutor(2 if mode=='A' else 3) as pool:
            results=list(pool.map(lambda p:render(ff,Path(d),mode,images,p,stop),PILOT))
        check(list(map(len,results))==[10,12,11],'Не все листы собраны.')
        return results
def stats(values):
    check(''.join(x[0] for x in values)==ORDER and all(x[1]>0 for x in values),'Серия не завершена.')
    a,b=[statistics.median(t for m,t in values if m==k) for k in 'AB']
    wins=sum(dict(values[i:i+2])['B']<dict(values[i:i+2])['A'] for i in range(0,8,2))
    return dict(baseline_s=round(a,4),candidate_s=round(b,4),factor=round(a/b,4),wins=wins,
                change_percent=round(100*(b/a-1),2))
def bench(file,ff,stop,publish):
    start=time.perf_counter()
    publish('progress',0,'Проверяю 126 кадров из L1-00.zip')
    version=subprocess.run([str(ff),'-version'],capture_output=True,creationflags=HIDE,check=True,timeout=12).stdout.splitlines()[0]
    check(version.startswith(b'ffmpeg version '),'FFmpeg не распознан.')
    images=load(file,stop)
    init=time.perf_counter()-start
    publish('images',images)
    known=None
    samples=[]
    for n,mode in enumerate(ORDER):
        check_stop(stop)
        publish('progress',n,MODES[mode]+'    •    '+str(n+1)+' / 8')
        t=time.perf_counter()
        result=sample(ff,mode,images,stop)
        sec=time.perf_counter()-t
        check_stop(stop)
        if known is None:known=result
        check(known==result,'Листы не совпали побайтно. Ускорение не принято.')
        samples.append([mode,sec])
        publish('sample',mode,sec)
    check_stop(stop)
    return dict(build=VERSION,stage='preview_only',media='L1-00',models=0,editor_install_changed=False,
                full_lesson=False,training=False,system=sys.platform,cpu_threads=os.cpu_count(),
                ffmpeg=version.decode('ascii','replace').split()[2][:42],python=sys.version.split()[0],
                frames=126,sheets=33,same_bytes=True,ordered_digest=sha(json.dumps(known).encode()),
                initial_s=round(init,4),runs=[[k,round(t,5)] for k,t in samples],
                result=stats(samples),elapsed_s=round(time.perf_counter()-start,3))
def save(folder,report):
    out=folder/('L1-Result-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.json')
    content=json.dumps(report,ensure_ascii=False,indent=2)
    with out.open('x',encoding='utf8') as f:f.write(content)
    check(json.loads(out.read_bytes())==report,'Ошибка чтения отчёта.')
    return out
