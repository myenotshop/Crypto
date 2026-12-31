"""Join adjacent short cold PNG sets in one FFmpeg invocation."""
import zlib,struct,hashlib,tempfile,subprocess
from pathlib import Path
from functools import lru_cache
@lru_cache(maxsize=2)
def _black_png(header):
    w,h,depth,color,comp,filter_,interlace=struct.unpack('>IIBBBBB',header)
    if (depth,color,comp,filter_,interlace)!=(8,2,0,0,0) or not (1<=w<=4096 and 1<=h<=2304):
        raise ValueError('Нужен RGB8 без чересстрочной развёртки.')
    def block(typ,raw):
        return struct.pack('>I',len(raw))+typ+raw+struct.pack('>I',zlib.crc32(typ+raw))
    return b'\x89PNG\r\n\x1a\n'+block(b'IHDR',header)+block(b'IDAT',zlib.compress(bytes((3*w+1)*h),1))+block(b'IEND',b'')
def batch_boards(ff,tasks,found,dirs,render):
    synthetic=[];mapped={};zooms=[];outputs=[];fmt=None
    class InMemory:
        def __init__(self,raw):self.raw=raw
        def read_bytes(self):return self.raw
    def append(blob):
        j=len(synthetic)
        synthetic.append([j,j,hashlib.sha256(blob).hexdigest()])
        mapped[j]=InMemory(blob)
    for task,dst in zip(tasks,dirs,strict=True):
        prior=-1;zoom=[]
        for i,t,digest in task['chosen']:
            p=found[i]
            if type(i)!=int or i<=prior or type(t)!=int or t<0 or p.is_symlink() or not p.is_file() or p.stat().st_size>6*1024**2:
                raise ValueError('Нарушен порядок или размер входных кадров.')
            raw=p.read_bytes()
            prior=i
            if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('Изменился кадр.')
            if fmt is None:fmt=raw[16:29]
            if fmt!=raw[16:29]:raise ValueError('Разные размеры или форматы.')
            append(raw)
            if i in task['zoom']:
                close=dst/('frame%d.png'%i)
                close.write_bytes(raw);zoom.append(close)
        if prior==-1 or len(zoom)!=len(task['zoom']):raise ValueError('Отсутствует кадр.')
        zooms.append(zoom)
        if dst!=dirs[-1]:
            while len(synthetic)%4:append(_black_png(fmt))
    with tempfile.TemporaryDirectory(dir=dirs[0].parent) as tmp:
        paths=render(ff,{'chosen':synthetic,'zoom':[]},mapped,Path(tmp))
        start=0
        for t,dst,zoom in zip(tasks,dirs,zooms,strict=True):
            n=(len(t['chosen'])+3)//4
            outputs.append([p.replace(dst/('sheet%03d.png'%j)) for j,p in enumerate(paths[start:start+n],1)]+zoom)
            start+=n
        if start!=len(paths):raise ValueError('Количество листов изменилось.')
    return outputs
