"""Small frame handoff test. Only the byte string already checked is returned."""
import hashlib,sys,zipfile,json,tempfile
from pathlib import Path
from types import MappingProxyType
INDEX='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca'
def lookup(raw):
    if hashlib.sha256(raw).hexdigest()!=INDEX:raise ValueError('changed index')
    manifest=json.loads(raw)
    return MappingProxyType({int(s):manifest['frame_hashes'][s] for s in manifest['selected']})
def frame(root,table,ms):
    if type(ms) is not int or ms not in table:raise ValueError('unknown frame')
    path=root/'frames'/f'f{ms:08d}.png'
    if any(p.is_symlink() or getattr(p,'is_junction',lambda:False)() for p in (path,*path.parents)):
        raise ValueError('linked path')
    if not path.is_file():raise ValueError('missing frame')
    with path.open('rb') as f:data=f.read(16*1024**2+1)
    if len(data)>16*1024**2 or hashlib.sha256(data).hexdigest()!=table[ms]:
        raise ValueError('changed frame')
    return data
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    with zipfile.ZipFile(sys.argv[1]) as src,tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/'frames').mkdir()
        raw=src.read('index.json')
        tab=lookup(raw)
        assert len(tab)==398
        def reject(fn,*args):
            try:fn(*args)
            except ValueError:return
            raise AssertionError('not rejected')
        reject(lookup,raw+b' ')
        reject(frame,root,tab,-1)
        maxlen=0
        for k in tab:
            p=root/'frames'/f'f{k:08d}.png'
            data=src.read('frames/'+p.name)
            maxlen=max(maxlen,len(data))
            p.write_bytes(data)
            checked=frame(root,tab,k)
            p.write_bytes(bytes([data[0]^1])+data[1:])
            assert checked==data
            reject(frame,root,tab,k)
            p.unlink()
            reject(frame,root,tab,k)
        print(len(tab),'original frames verified; all same-size post-read changes and deletions rejected at next use; index and unknown ID rejected; max bytes',maxlen)
