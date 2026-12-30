import hashlib, json, os, shutil, tempfile, zipfile, threading, queue
from pathlib import Path

NAMES = ['L1-00.zip'] + [f'L1-{i:02d}-of-08.zip' for i in range(1,9)]
VIDEO = '01d17cd1b82328fad1473c151c332d95883a03cdb645a5ead19b42fc5ab02581'
ZERO = 'cf1f48b1a9fbec6b03601d3e4e7c42e9afc2133eddf656fc45a2e3e4ffe89e82'
LIMIT = 450*1024**2

def linked(p):
    return p.is_symlink() or getattr(p,'is_junction',lambda:False)()

def ensure(ok,msg):
    if not ok:
        raise ValueError(msg)

def disk(p):
    ensure(p.is_absolute() and not str(p).startswith(chr(92)*2),'Выберите папку на компьютере.')
    if os.name=='nt':
        import ctypes
        ensure(ctypes.windll.kernel32.GetDriveTypeW(p.anchor) in (2,3),'Выберите локальный диск.')
    ensure(not any(linked(d) for d in (p,*p.parents)),'Выберите обычную папку без ссылок.')

def collect(old, paths=(), folder=None):
    chosen = {}
    for p in map(Path,paths):
        disk(p)
        names = [s.lower() for s in NAMES]
        ensure(p.name.lower() in names and p.is_file(),'Не подходит '+p.name+'. Выберите исходные ZIP Л1.')
        i = names.index(p.name.lower())
        ensure(i not in chosen or chosen[i]==p,'Оставьте одну копию '+NAMES[i])
        chosen[i]=p
    result = dict(old)
    for d in ([Path(folder)] if folder else dict.fromkeys(p.parent for p in chosen.values())):
        disk(d)
        for i,name in enumerate(NAMES):
            p=d/name
            if p.is_file() and not linked(p) and (folder or i not in result):
                result[i]=p
    result.update(chosen)
    return dict(sorted(result.items()))

def check_cancel(stop):
    if stop.is_set():
        raise InterruptedError('Остановлено. Готовые папки сохранены.')

def copy_stream(reader, writer, stop, digest, update):
    while True:
        check_cancel(stop)
        block=reader.read(1024**2)
        if not block:
            break
        if writer:
            writer.write(block)
        digest.update(block)
        update(len(block))

def unpack(i,src,out,stop,full,update):
    disk(src)
    ensure(src.is_file() and src.stat().st_size<=LIMIT+1048576,'Проверьте размер и наличие ZIP.')
    dest=out/Path(NAMES[i]).stem
    ensure(not linked(dest),'Вместо папки обнаружена ссылка.')
    reuse=dest.exists()
    ensure(not reuse or dest.is_dir(),'Выберите другую папку результата.')
    if i==0:
        fingerprint=hashlib.sha256()
        with src.open('rb') as f:
            copy_stream(f,None,stop,fingerprint,lambda n:None)
        ensure(fingerprint.hexdigest()==ZERO,'Копия архива 00 отличается от оригинала.')
    with zipfile.ZipFile(src) as z:
        if i==0:
            ensure(len(z.infolist())==400 and z.getinfo('index.json').file_size<3000000,'Неверный индекс.')
            raw=z.read('index.json')
            ensure(hashlib.sha256(raw).hexdigest()=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','Неверный индекс.')
            manifest=json.loads(raw)
            targets=['index.json','audio.flac']+['frames/f%08d.png'%int(k) for k in manifest['selected']]
            ensure(sorted(z.namelist())==sorted(targets),'Неполный набор кадров.')
        else:
            targets=['video.bin']
            ensure(z.namelist()==targets,'Ожидалась часть видео Л1.')
            size=z.getinfo('video.bin').file_size
            ensure(size==LIMIT or (i==8 and 0<size<LIMIT),'Неполная видеочасть.')
        total=sum(info.file_size for info in z.infolist())
        ensure(0<total<=LIMIT,'Недопустимый объём ZIP.')
        if not reuse:
            ensure(shutil.disk_usage(out).free>total+8*1024**2,'Недостаточно места для следующей части.')
        with tempfile.TemporaryDirectory(dir=out,prefix='.enot-') as tmp:
            work=dest if reuse else Path(tmp)/'part'
            if not reuse:
                work.mkdir()
                if i==0:
                    (work/'frames').mkdir()
            for name in targets:
                check_cancel(stop)
                p=work/name
                if reuse:
                    disk(p)
                    ensure(p.is_file() and p.stat().st_size==z.getinfo(name).file_size,
                           'Уже есть неполная папка. Выберите другую папку результата.')
                    with z.open(name) as a,p.open('rb') as b:
                        while True:
                            check_cancel(stop)
                            block=a.read(1024**2)
                            ensure(block==b.read(1024**2),'Копия на диске отличается. Смените папку результата.')
                            if not block:
                                break
                            if i:
                                full.update(block)
                            update(len(block)/total)
                else:
                    with z.open(name) as a,p.open('xb') as b:
                        copy_stream(a,b,stop,full if i else hashlib.sha256(),lambda n:update(n/total))
                ensure(p.stat().st_size==z.getinfo(name).file_size,'Неполная запись.')
            check_cancel(stop)
            if not reuse:
                ensure(not dest.exists() and not linked(dest),'Папка уже занята.')
                work.rename(dest)
    return reuse

def process(files, out, stop, event):
    ensure(files,'Добавьте ZIP Л1.')
    disk(out)
    out.mkdir(exist_ok=True,parents=True)
    full=hashlib.sha256()
    for k,i in enumerate(sorted(files)):
        check_cancel(stop)
        event('step',i,k)
        done=0
        def progress(delta):
            nonlocal done
            done+=delta
            event('progress',i,k+done)
        try:
            reused=unpack(i,files[i],out,stop,full,progress)
        except InterruptedError:
            raise
        except Exception as exc:
            raise ValueError(NAMES[i]+' — '+(str(exc) if isinstance(exc,ValueError) else
               'не удалось прочитать ZIP или записать файлы. Проверьте архив, место и доступ.')) from exc
        event('reused' if reused else 'done',i,k+1)
    missing=[str(i).zfill(2) for i in range(1,9) if i not in files]
    if missing:
        return 'Готово. Для полного видео осталось добавить '+', '.join(missing)+'.'
    ensure(full.hexdigest()==VIDEO,'Части распакованы, но видео не совпало с Л1. Проверьте номера и исходные ZIP.')
    return 'Готово. Все 8 частей видео совпали с оригиналом Л1 по SHA-256.'
