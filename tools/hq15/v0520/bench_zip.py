import zipfile,hashlib,sys,tempfile,time,statistics,platform,json
from pathlib import Path
from zip_stream import write_member
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    with zipfile.ZipFile(sys.argv[1]) as z:
        files=[]
        for name in z.namelist():
            if not name.endswith('.png'):continue
            x=d/Path(name).name;x.write_bytes(z.read(name));files.append(x)
            if len(files)==90:break
    (d/'lesson.json').write_text('{"note":"test"}');files.append(d/'lesson.json')
    def pack(mode):
        f=d/'test.zip';t=time.perf_counter()
        with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
            for p in files:
                if mode=='A':z.write(p,p.name,compress_type=zipfile.ZIP_STORED if p.suffix=='.png' else zipfile.ZIP_DEFLATED)
                else:write_member(z,p)
        dt=time.perf_counter()-t
        with zipfile.ZipFile(f) as z:assert z.testzip() is None
        full=time.perf_counter()-t
        with f.open('rb') as r:h=hashlib.file_digest(r,'sha256').hexdigest()
        return dt,full,h
    ref=pack('A')[2];runs={'A':[],'B':[]}
    for m in 'ABBA' * 3:
        dt,full,h=pack(m);assert h==ref;runs[m].append([round(dt,6),round(full,6)])
    print(json.dumps(dict(python=platform.python_version(),png=len(files)-1,bytes=sum(f.stat().st_size for f in files),
        same_archive=True,medians={k:list(map(statistics.median,zip(*v))) for k,v in runs.items()},times=runs),indent=2))
