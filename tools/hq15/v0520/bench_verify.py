import zipfile,hashlib,sys,tempfile,time,statistics,json,concurrent.futures as cf
from pathlib import Path
def digest(f):
    with f.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()
def check(archive,files,workers):
    if workers==1:return [digest(archive)]+[digest(p) for p in files]
    with cf.ThreadPoolExecutor(workers-1) as pool:
        job=pool.submit(digest,archive)
        if workers==2: hashes=[digest(p) for p in files]
        else:hashes=list(pool.map(digest,files))
        return [job.result()]+hashes
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);files=[]
        with zipfile.ZipFile(sys.argv[1]) as z:
            for name in z.namelist():
                if not name.endswith('.png'):continue
                p=d/Path(name).name;p.write_bytes(z.read(name));files.append(p)
                if len(files)==180:break
        archive=d/'lesson.zip'
        with zipfile.ZipFile(archive,'w') as z:
            for p in files:z.write(p,p.name)
        ref=check(archive,files,1);runs={i:[] for i in range(1,5)}
        for count in [1,2,3,4,4,3,2,1]*3:
            t=time.perf_counter();assert check(archive,files,count)==ref
            runs[count].append(round(time.perf_counter()-t,6))
        print(json.dumps(dict(medians={i:statistics.median(v) for i,v in runs.items()},png=len(files),runs=runs),indent=2))
