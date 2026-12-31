"""Append to the reviewed Pilot queue on an isolated copy before window.py."""
import re
_original_collect=collect
_original_unpack=unpack
_process_zero=process

def slot(p):
    m=re.fullmatch(r'L1-(00|0[1-8]-of-08)(?: ?\(\d+\)| - (?:copy|копия|копія))?\.zip',p.name,re.I)
    return int(m[1][:2]) if m else None

def completed(p):
    return p.name=='video.bin'

def collect(old,paths=(),folder=None):
    if not paths and not folder:
        return dict(old)
    paths=list(map(Path,paths))
    dirs=[Path(folder)] if folder else list(dict.fromkeys(p.parent for p in paths))
    seen={}
    for d in dirs:
        disk(d)
        for p in d.iterdir():
            i=slot(p)
            if i is None:continue
            disk(p)
            ensure(p.is_file(),'Некорректная часть '+p.name)
            ensure(i not in seen,'Две копии части %02d. Оставьте одну.'%i)
            seen[i]=p
    if folder and not seen:
        d=dirs[0]
        ready=d/'L1-Unpacked' if (d/'L1-Unpacked').is_dir() else d
        disk(ready)
        result={}
        for i in range(1,9):
            p=ready/Path(NAMES[i]).stem/'video.bin'
            disk(p)
            if p.is_file():result[i]=p
        ensure(result,'Нет ZIP или распакованных частей Л1.')
        require_all(result)
        return result
    for i,p in seen.items():
        ensure(p.name.casefold()==NAMES[i].casefold(),'Проверьте имя '+p.name)
    if folder:
        # A new directory must not inherit stale slots from a previous selection.
        if any(seen):require_all(seen)
        return dict(sorted(seen.items()))
    for i,p in old.items():
        ensure(i not in seen or seen[i]==p,'Две копии части %02d. Очистите очередь.'%i)
    return _original_collect(old,paths)

def require_all(files):
    absent=[f'{n:02}' for n in range(1,9) if n not in files]
    ensure(not absent,'Не хватает частей '+', '.join(absent))

def digest_part(i,p,stop,total,report):
    disk(p)
    ensure(p.is_file(),'Нет части %02d'%i)
    h=hashlib.sha256()
    def take(f,size):
        ensure(0<size<=LIMIT and (i==8 or size==LIMIT),'Размер части %02d'%i)
        n=0
        while True:
            check_cancel(stop)
            b=f.read(1024**2)
            if not b:break
            total.update(b)
            h.update(b)
            n+=len(b)
            report(len(b)/size)
        ensure(n==size,'Неполная часть %02d'%i)
    if completed(p):
        ensure(p.parent.name==Path(NAMES[i]).stem,'Неверный номер распакованной части')
        with p.open('rb') as f:take(f,p.stat().st_size)
    else:
        ensure(p.name.casefold()==NAMES[i].casefold() and p.stat().st_size<=LIMIT+1048576,
               'Имя или размер ZIP %02d'%i)
        with zipfile.ZipFile(p) as z:
            ensure(z.namelist()==['video.bin'],'Состав части %02d'%i)
            with z.open('video.bin') as f:take(f,z.getinfo('video.bin').file_size)
    return h.digest()

def process(files,out,stop,event):
    ensure(files and set(files)<=set(range(9)),'Проверьте очередь.')
    check_cancel(stop)
    if set(files)=={0}:
        return _process_zero(files,out,stop,event)
    require_all(files)
    disk(out)
    ready=all(completed(files[i]) for i in range(1,9))
    ensure(ready or not any(completed(files[i]) for i in range(1,9)),'Выберите один комплект.')
    ensure(not ready or set(files)==set(range(1,9)),'Выберите только готовый каталог.')
    total=hashlib.sha256()
    hashes={}
    reuse=set()
    # No writes before verifying the whole ordered video, even for same-size replacements.
    for i in range(1,9):
        check_cancel(stop)
        p=files[i]
        event('verify',i,i-1)
        verified=0
        def verified_bytes(delta):
            nonlocal verified
            verified+=delta
            event('verify',i,i-1+min(1,verified))
        hashes[i]=digest_part(i,p,stop,total,verified_bytes)
        if ready:continue
        final=out/Path(NAMES[i]).stem
        disk(final)
        if final.exists():
            dst=final/'video.bin'
            disk(dst)
            ensure(dst.is_file() and set(final.iterdir())=={dst},'Неполная папка %02d'%i)
            # Compare the finished file to the validated bytes, never decompress again on reuse.
            with dst.open('rb') as r:
                h=hashlib.sha256()
                ensure(dst.stat().st_size<=LIMIT,'Лишние данные')
                copy_stream(r,None,stop,h,lambda n:None)
            ensure(h.digest()==hashes[i],'Готовая часть %02d отличается'%i)
            reuse.add(i)
    ensure(total.hexdigest()==VIDEO,'Части не совпали с SHA-256 исходного Л1. Запись не начата.')
    check_cancel(stop)
    if not ready:out.mkdir(exist_ok=True,parents=True)
    for k,i in enumerate(sorted(files)):
        check_cancel(stop)
        if ready or i in reuse:
            event('reused',i,k+1)
            continue
        event('step',i,k)
        done=0
        def report(delta):
            nonlocal done
            done+=delta
            event('progress',i,k+done)
        if i==0:
            used=_original_unpack(i,files[i],out,stop,hashlib.sha256(),report)
        else:
            # Stage the original unpacker, then verify actual payload before publishing.
            with tempfile.TemporaryDirectory(dir=out,prefix='.stage-') as tmp:
                h=hashlib.sha256()
                _original_unpack(i,files[i],Path(tmp),stop,h,report)
                check_cancel(stop)
                ensure(h.digest()==hashes[i],'Часть изменилась во время чтения')
                target=out/Path(NAMES[i]).stem
                ensure(not target.exists() and not linked(target),'Папка уже занята')
                (Path(tmp)/target.name).rename(target)
            used=False
        event('reused' if used else 'done',i,k+1)
    return 'Готово. Все 8 частей видео совпали с оригиналом Л1 по SHA-256.'
