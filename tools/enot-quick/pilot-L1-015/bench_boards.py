"""Compare actual 0.5.15 board render with explicitly bounded threading."""
import hashlib,subprocess,tempfile,statistics,time
from pathlib import Path
from unittest.mock import patch
import readers
real=subprocess.run
def previous(args,**kw):
    args=list(args)
    i=args.index('-filter_threads')
    assert args[i-2:i+2]==['-threads','4','-filter_threads','3']
    del args[i-2:i+2]
    return real(args,**kw)
def bench(folder,size,n,count):
    shots=[dict(i=i) for i in range(1,n+1)]
    real(['ffmpeg','-v','error','-nostdin','-y','-f','lavfi','-i',f'testsrc2=s={size}:r=12:d=4','-frames:v',str(n),'-threads','3','-compression_level','2','f%08d.png'],cwd=folder,check=True)
    baseline=None
    spans=[[],[]]
    for rep in range(count):
        for version in ((0,1) if rep%2==0 else (1,0)):
            with tempfile.TemporaryDirectory(dir=folder) as tmp,patch.object(subprocess,'run',(previous,real)[version]):
                t=time.monotonic()
                files=readers.boards(folder,shots,Path(tmp))
                spans[version].append(time.monotonic()-t)
                raw=[p.read_bytes() for p in files]
                if baseline is None:baseline=raw
                assert raw==baseline and len(raw)==(n+3)//4
    print(size,n,count,[round(statistics.median(x),4) for x in spans],hashlib.sha256(b''.join(raw)).hexdigest(),flush=True)
with tempfile.TemporaryDirectory() as tmp:
    for x in [('1920x1080',48,7),('800x600',17,2),('720x1280',9,2),('160x90',4,2)]:
        bench(Path(tmp),*x)
