"""Run against the single-file build. Give the original L1-00.zip as optional argument."""
import hashlib, tempfile, zipfile, threading, sys, types
from pathlib import Path
from build import build

def test(src=None):
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp).resolve()
        target=build(root)
        with zipfile.ZipFile(target) as z:
            raw=z.read(z.namelist()[0])
            assert b'askopenfilenames(' in raw and b'askopenfilename(' not in raw
            assert b'\n' not in raw.replace(b'\r\n',b'')
            b=types.ModuleType('pilot')
            b.__file__=str(root/'Enot.cmd')
            exec(compile(raw.split(b'\n',1)[1],'Enot.cmd','exec'),b.__dict__)
        stop=threading.Event()
        log=[]
        def event(k,i,v):
            if k!='progress':
                log.append((k,i))
        if src:
            zero=b.collect({},[Path(src).resolve()])
            assert 0 in zero
            b.process({0:zero[0]},root/'zero',stop,event)
            assert len(list((root/'zero/L1-00/frames').glob('*.png')))==398
            assert len(b.load(zero[0],stop))==126
            print('00 passed, 398 PNG, FLAC and index. 126 preview frames loaded.')
        out=root/'Результат с пробелом'
        b.LIMIT=2*1024**2
        blocks=[bytes([k])*b.LIMIT for k in range(1,8)]+[b'last']
        b.VIDEO=hashlib.sha256(b''.join(blocks)).hexdigest()
        def put(folder,k,blob):
            p=root/folder/b.NAMES[k]
            p.parent.mkdir(exist_ok=True)
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('video.bin',blob)
            return p
        paths=[put('Все',k,v) for k,v in enumerate(blocks,1)]
        one=put('Первая',1,blocks[0])
        two=put('Вторая',2,blocks[1])
        files=b.collect({},[one])
        b.process(files,out,stop,event)
        original=out/one.stem/'video.bin'
        t=original.stat().st_mtime_ns
        files=b.collect(files,[two])
        assert files=={1:one,2:two}
        assert b.collect(files,[])==files
        b.process(files,out,stop,event)
        assert original.stat().st_mtime_ns==t
        assert log[-3:]==[('reused',1),('step',2),('done',2)]
        print('One then two, independent folders, original retained.')
        allfiles=b.collect({},paths[::-1])
        assert allfiles==b.collect({},[paths[-1]])==b.collect({},folder=paths[0].parent)
        log.clear()
        assert 'SHA-256' in b.process(allfiles,out,stop,event)
        assert [i for k,i in log if k=='step']==list(range(1,9))
        for p,v in zip(paths,blocks):
            assert (out/p.stem/'video.bin').read_bytes()==v
        print('8 synthetic ZIPs, reverse selection / folder / single choice, output bytes OK.')
        def reject(fn,exc=ValueError):
            try:fn()
            except exc:return
            raise AssertionError('should fail')
        def cancel(k,i,v):
            if k=='progress' and i==2:stop.set()
        reject(lambda:b.process(allfiles,root/'stop',stop,cancel),InterruptedError)
        assert list((root/'stop').iterdir())==[root/'stop'/one.stem]
        stop.clear()
        corrupt=put('broken',3,b'bad')
        reject(lambda:b.process({3:corrupt},out,stop,event))
        swapped={**allfiles,1:paths[1],2:paths[0]}
        reject(lambda:b.process(swapped,root/'swapped',stop,event))
        original.write_bytes(b'!'*b.LIMIT)
        reject(lambda:b.process(allfiles,out,stop,event))
        assert original.read_bytes()==b'!'*b.LIMIT
        with zipfile.ZipFile(corrupt,'w') as z:z.writestr('../bad',b'bad')
        reject(lambda:b.process({3:corrupt},out,stop,event))
        print('Stop, wrong size, wrong order, output conflict, traversal rejected.')
        return b
if __name__=='__main__':test(*sys.argv[1:])
