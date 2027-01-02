"""Локальная сверка прежнего пакета доказательств. Не извлекает файлы архива."""
from pathlib import Path
import sys, zipfile, hashlib, json
from fractions import Fraction
idx, archive = map(Path,sys.argv[1:])
meta=json.loads(idx.read_bytes())
frames=meta['frame_hashes']
print('index',len(frames),'video',meta['video'])
print('evidence',hashlib.sha256(archive.read_bytes()).hexdigest())
with zipfile.ZipFile(archive) as z:
    for n in [157166,157971]:
        path=f'frames/f{n:08d}.png'
        if z.namelist().count(path)!=1 or z.getinfo(path).file_size>32*1024**2:
            raise ValueError(path)
        digest=hashlib.sha256(z.read(path)).hexdigest()
        if digest!=frames[str(n)]: raise ValueError('hash '+path)
        print(n,digest,'ms at 60 fps',round(Fraction(n*1000,60)))
