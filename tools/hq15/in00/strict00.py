"""Build an isolated Pilot copy. No writes to the source or installation."""
import hashlib
from pathlib import Path

def build(batch, window):
    from adapter import attach
    for name, expected in [
        ('intake.py','7d54d5d3fd3a0fd844b97b70787cee5ed1ba54741a40eda8ecef4c1dc32eeca5'),
        ('adapter.py','858d63450d57f9ce9c5171bc3d34ff594d746b7b1d3da8710993a2a28bcb7831')]:
        raw=(Path(__file__).resolve().parent.parent/'video73'/name).read_text('utf8')
        if hashlib.sha256(raw.encode()).hexdigest()!=expected:
            raise ValueError('review changed video73')
    base=attach(batch,window)
    if base.count('def gui():')!=1:raise ValueError('unexpected GUI')
    return base.replace('def gui():',GUARD+'\ndef gui():')

GUARD=r'''
_process73=process

def _names00(root,expected):
    disk(root)
    ensure(root.is_dir(),'Нет папки '+root.name)
    entries={p.name for p in root.iterdir()}
    diff=sorted(entries ^ expected)
    if diff:
        name=diff[0]
        label='Лишний объект ' if name in entries else 'Отсутствует '
        raise ValueError(label+root.name+'/'+repr(name)[:80]+'. Проверьте папку 00.')

def _layout00(root,frames):
    _names00(root,{'frames','index.json','audio.flac'})
    _names00(root/'frames',frames)
    for leaf in [root/'index.json',root/'audio.flac',*(root/'frames'/x for x in frames)]:
        disk(leaf)
        ensure(leaf.is_file(),'Не файл в комплекте 00')

def _hash00(p,stop):
    disk(p)
    with p.open('rb') as src:
        h=hashlib.sha256()
        copy_stream(src,None,stop,h,lambda n:None)
    return h.hexdigest()

def _verify00(root,frames,index,stop):
    _layout00(root,frames)
    expected={'index.json':'bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca',
              'audio.flac':'a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08'}
    expected.update({'frames/'+n:index['frame_hashes'][str(int(n[1:-4]))] for n in frames})
    stamps={}
    def stamp(p):
        st=p.stat()
        return st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_ino
    for name,sha in expected.items():
        check_cancel(stop)
        p=root/name
        stamps[p]=stamp(p)
        ensure(_hash00(p,stop)==sha,'00 изменён при проверке: '+name)
    _layout00(root,frames)
    ensure(all(stamp(p)==s for p,s in stamps.items()),'00 изменён при проверке')
    check_cancel(stop)

def process(files,out,stop,event):
    if 0 not in files:
        result=_process73(files,out,stop,event)
        return result+' Комплект 00 не проверен.'
    check_cancel(stop)
    src=files[0]
    disk(src)
    disk(out)
    ensure(src.is_file() and src.stat().st_size==329015191,'Проверьте размер архива 00.')
    with zipfile.ZipFile(src) as z:
        ensure(z.getinfo('index.json').file_size==1271091,'Размер индекса 00')
        raw=z.read('index.json')
        ensure(hashlib.sha256(raw).hexdigest()=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','Неверный индекс 00')
    index=json.loads(raw)
    frames={'f%08d.png'%int(k) for k in index['selected']}
    root=out/'L1-00'
    disk(root)
    if root.exists():_layout00(root,frames)
    result=_process73(files,out,stop,event)
    _verify00(root,frames,index,stop)
    return result+' Комплект 00 проверен отдельно.'
'''
