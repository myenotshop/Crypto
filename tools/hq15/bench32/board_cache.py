"""Append after source.py in the single-file builder. No credentials, model calls or shell."""
import hashlib, json, marshal, os, shutil, struct, subprocess, sys, tempfile
from pathlib import Path
from functools import lru_cache

def _bc_hash(raw):
    return hashlib.sha256(raw).hexdigest()

def _bc_plain(p):
    return not p.is_symlink() and not getattr(p,'is_junction',lambda:False)()

def _bc_stamp(p):
    s=p.stat()
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

@lru_cache(maxsize=4)
def _bc_tool(exe,identity):
    # FFmpeg may be >150 MiB. Hash once per process per executable identity.
    h=hashlib.sha256()
    with open(exe,'rb') as f:
        for data in iter(lambda:f.read(1048576),b''):h.update(data)
    with tempfile.TemporaryDirectory() as tmp:
        result=subprocess.run([exe,'-version'],cwd=tmp,capture_output=True,timeout=30,
                  creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),stdin=subprocess.DEVNULL,check=True)
    if _bc_stamp(exe)!=identity:raise ValueError('Во время проверки изменился FFmpeg.')
    h.update(result.stdout)
    return h.hexdigest()

def _bc_key(ff,task,render):
    exe=Path(ff).resolve(strict=True)
    tool=_bc_tool(exe,_bc_stamp(exe))
    # The complete function code carries all filter literals and FFmpeg switches.
    spec=['sheets-v1',sys.version_info[:3],_bc_hash(marshal.dumps(render.__code__)),tool,
          task.get('id'),task['chosen'],task['zoom']]
    return _bc_hash(json.dumps(spec,separators=(',',':')).encode('utf8'))

def _bc_check(raw):
    if not (45<=len(raw)<=6*1024**2 and raw[:8]==b'\x89PNG\r\n\x1a\n'
            and raw[12:16]==b'IHDR' and raw[16:24]==struct.pack('>II',1536,864)
            and raw.endswith(b'IEND\xaeB`\x82')):
        raise ValueError('Неверный лист PNG.')

def _bc_load(path,key,n,tmp):
    # Only the expected number of known files, no archive-provided paths.
    with path.open('rb') as stream, tempfile.TemporaryDirectory(dir=tmp) as staging:
        if stream.read(32)!=bytes.fromhex(key):raise ValueError('Не тот комплект.')
        dest=[]
        for idx in range(1,n+1):
            size=int.from_bytes(stream.read(4),'big')
            if not 45<=size<=6*1024**2:raise ValueError('Неверный размер.')
            digest=stream.read(32)
            raw=stream.read(size)
            if len(raw)!=size or hashlib.sha256(bytes.fromhex(key)+idx.to_bytes(4,'big')+raw).digest()!=digest:raise ValueError('Повреждён кэш.')
            _bc_check(raw)
            name='sheet%03d.png'%idx
            (Path(staging)/name).write_bytes(raw)
            dest.append(tmp/name)
        if stream.read(1):raise ValueError('Лишние данные.')
        for p in dest:(Path(staging)/p.name).replace(p)
        return dest

def _bc_store(path,key,sheets):
    # Atomic replacement; only replace a failed cache file, never a source image.
    if shutil.disk_usage(path.parent).free < 512*1024**2:return
    with tempfile.TemporaryDirectory(dir=path.parent) as td:
        target=Path(td)/'new'
        with target.open('xb') as f:
            f.write(bytes.fromhex(key))
            for idx,p in enumerate(sheets,1):
                raw=p.read_bytes()
                _bc_check(raw)
                f.write(len(raw).to_bytes(4,'big'))
                f.write(hashlib.sha256(bytes.fromhex(key)+idx.to_bytes(4,'big')+raw).digest())
                f.write(raw)
            f.flush();os.fsync(f.fileno())
        target.replace(path)

def cached_boards(ff,task,found,tmp,cache_dir,render,trace=None):
    """Drop-in wrapper for the original renderer. Cache failures fall back to rendering."""
    root=Path(cache_dir)
    if not found:return render(ff,task,found,tmp)
    selected=task['chosen']
    out=[]
    last=-1
    for i,t,digest in selected:
        if type(i)!=int or i<=last or type(t)!=int or t<0:
            raise ValueError('Нарушен порядок кадров.')
        last=i
        p=found[i]
        if not _bc_plain(p) or not p.is_file() or p.stat().st_size>6*1024**2:
            raise ValueError('Проверьте исходный кадр '+str(i))
        raw=p.read_bytes()
        if _bc_hash(raw)!=digest:raise ValueError('Изменился исходный кадр '+str(i))
        if i in task['zoom']:out.append((tmp/('frame%d.png'%i),raw))
    if not selected or len(out)!=len(task['zoom']):raise ValueError('Нет кадра для увеличения.')
    n=(len(selected)+3)//4
    try:
        if not all(_bc_plain(p) for p in (root,*root.parents)):raise ValueError()
        root.mkdir(exist_ok=True)
        key=_bc_key(ff,task,render)
        path=root/(key+'.sheets')
        if not _bc_plain(path):raise ValueError()
    except (OSError,ValueError,subprocess.SubprocessError,AttributeError,TypeError):
        if trace:trace('bypass')
        return render(ff,task,found,tmp)
    if path.is_file():
        try:sheets=_bc_load(path,key,n,tmp)
        except (ValueError,OSError):pass
        else:
            for p,raw in out:p.write_bytes(raw)
            if trace:trace('hit')
            return sheets+[p for p,_ in out]
    if trace:trace('render')
    files=render(ff,task,found,tmp)
    try:_bc_store(path,key,files[:n])
    except (OSError,ValueError):pass
    return files
