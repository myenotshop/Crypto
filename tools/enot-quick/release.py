"""Build a local editor release from the previous package and reviewed sources. Never pushes."""
import base64, hashlib, io, json, re, sys, zipfile
from pathlib import Path

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(manifest,package):
    old=json.loads(manifest.read_bytes())
    raw=base64.b64decode(b''.join(package.read_bytes().split()),validate=True)
    if len(raw)!=old['size'] or sha(raw)!=old['sha256']:raise ValueError('package mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files={n:z.read(n) for n in z.namelist()}
    if not all(re.fullmatch(r'[A-Za-z0-9_-]+\.(txt|cmd|py)',n) for n in files):raise ValueError('name')
    return old,files

def main(mode,manifest,package,work,out=None):
    old,files=load(Path(manifest),Path(package))
    work=Path(work)
    if mode=='unpack':
        work.mkdir()
        for name,data in files.items():(work/name).write_bytes(data)
        return
    if mode!='build' or not out:raise ValueError('use unpack or build')
    sums=files.pop('SHA256SUMS.txt')
    hashes={n:h for h,n in (line.split('  ') for line in sums.decode('ascii').splitlines())}
    if set(p.name for p in work.iterdir() if p.is_file() and not p.name.startswith('.'))!=set(files)|{'SHA256SUMS.txt'}:
        raise ValueError('review the file list before adding or removing modules')
    for n in files:
        files[n]=(work/n).read_bytes()
        hashes[n]=sha(files[n])
    ver=re.search(rb'NAME = "Enot-Quick-(\d+\.\d+\.\d+)-HQ"',files['verify_kit.py'])[1].decode()
    if tuple(map(int,ver.split('.')))<=tuple(map(int,old['version'].split('.'))):raise ValueError('increase version')
    files['SHA256SUMS.txt']=''.join(f'{h}  {n}\r\n' for n,h in hashes.items()).encode('ascii')
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        for n,data in files.items():
            z.writestr(zipfile.ZipInfo(n),data,compress_type=zipfile.ZIP_DEFLATED)
    raw=b.getvalue()
    if len(raw)>700000 or sum(map(len,files.values()))>3000000:raise ValueError('package too large')
    result=Path(out)
    result.mkdir()
    (result/'package.b64').write_bytes(base64.encodebytes(raw))
    info=dict(schema=1,version=ver,size=len(raw),sha256=sha(raw))
    (result/'stable.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8')

if __name__=='__main__': main(*sys.argv[1:])
