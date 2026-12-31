"""Exercise the embedded runtime, not a mock version of the hashing and archive functions."""
import hashlib,zipfile,sys,tempfile,json,runpy,io,base64,os
from pathlib import Path
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    with zipfile.ZipFile(sys.argv[1]) as z:z.extractall(root)
    s=runpy.run_path(str(root/'Енот.pyw'))['service']
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(s.EDITOR))) as z:z.extractall(root)
    sys.path.insert(0,str(root))
    import engine
    folder=root/'lesson';folder.mkdir()
    sources=[]
    with zipfile.ZipFile(sys.argv[2]) as z:
        for name in z.namelist():
            if not name.endswith('.png'):continue
            p=folder/engine.pic(len(sources));p.write_bytes(z.read(name));sources.append(p)
            if len(sources)==25:break
    meta=dict(picks=[dict(i=k) for k in range(len(sources))],title='Урок')
    for name,data in (('lesson.json',json.dumps(meta)),('timeline.csv','i,t\n'),('index.html','Текст')):
        p=folder/name;p.write_text(data,encoding='utf8');sources.append(p)
    target=folder/'lesson.zip'
    for mode in (0,1):
        with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
            for f in sources:
                if mode:engine.zip_stream.write_member(z,f)
                else:z.write(f,f.name,compress_type=zipfile.ZIP_STORED if f.suffix=='.png' else zipfile.ZIP_DEFLATED)
        if mode:assert first==engine.fingerprint(target)
        else:first=engine.fingerprint(target)
    receipt=folder/'receipt.json'
    engine.dump(receipt,dict(key='open',hashes={p.name:engine.fingerprint(p) for p in sources+[target]}))
    assert engine.get_ready(folder,'open')==meta
    assert engine.get_ready(folder,'other') is None
    for f in [sources[0],sources[-1],target]:
        data=f.read_bytes()
        f.write_bytes(data[:-1]+bytes([data[-1]^1]))
        assert engine.get_ready(folder,'open') is None
        f.write_bytes(data)
    print('engine cache, SHA, corruption, ZIP OK')
