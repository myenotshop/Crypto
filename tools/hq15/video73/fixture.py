"""Synthetic L1 layout. No lesson files, players, models or accounts."""
import hashlib,os,threading,zipfile,types
from pathlib import Path
SRC=Path(os.environ.get('SRC73',Path(__file__).resolve().parent.parent/'v0517'))
def source():
    raw=(SRC/'batch.py').read_text(encoding='utf8').replace('\r\n','\n').rstrip()+'\n'
    if hashlib.sha256(raw.encode()).hexdigest()!='2f7fd8f2451bbbafb34f99e692f08b4025aa00eda809fe5def59c427e9c0abd2':
        raise RuntimeError('Changed 0.5.17 input, review the adapter')
    return raw
def load(code):
    m=types.ModuleType('pilot73')
    exec(compile(code,'pilot73','exec'),m.__dict__)
    m.LIMIT=2*1024**2
    return m
def write(p,data):
    with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:z.writestr(zipfile.ZipInfo('video.bin',(2026,12,30,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)
def fixture(m,d):
    d.mkdir()
    stream=hashlib.sha256()
    for i in range(1,9):
        data=bytes([i])*(m.LIMIT if i<8 else 97)
        write(d/m.NAMES[i],data)
        stream.update(data)
    m.VIDEO=stream.hexdigest()
