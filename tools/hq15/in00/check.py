"""Offline checks for real 00. Only the temporary recovery directory is modified."""
import hashlib, json, os, sys, tempfile, threading, types, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'video73'))
sys.path.insert(0, str(ROOT / 'in00'))
from adapter import attach

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def module(fixed):
    base = ROOT / 'v0517'
    batch, window = [(base / name).read_text('utf8') for name in ('batch.py','window.py')]
    if fixed:
        from strict00 import build
        code = build(batch,window)
    else:
        code = attach(batch, window)
    m = types.ModuleType('copy00')
    exec(compile(code,'pilot','exec'),m.__dict__)
    return m

def cross(archive, old):
    with zipfile.ZipFile(archive) as a, zipfile.ZipFile(old) as b:
        idx = json.loads(a.read('index.json'))
        prior = json.loads(b.read('index.json'))
        log = json.loads((ROOT.parent/'hq14/pack_result.json').read_text('utf8'))
        assert idx['video']==log['media'] and idx['captions']==log['srt']
        assert len(idx['frame_hashes'])==prior['receipt_unique']==16673
        assert len(idx['selected'])==398 and len(prior['selected_ms'])==192
        assert len(b.infolist())==230 and b.testzip() is None
        assert len(a.infolist())==400
        first, second = idx['selected'],prior['selected_ms']
        both = first.keys() & second.keys()
        assert all(first[k]==second[k] for k in both)
        for z,frames in [(a,first),(b,second)]:
            members = {f'frames/f{int(k):08d}.png' for k in frames}
            assert {x for x in z.namelist() if x.startswith('frames/')}==members
            for k in frames:
                assert hashlib.sha256(z.read(f'frames/f{int(k):08d}.png')).hexdigest()==idx['frame_hashes'][k]
        assert len(both)==11 and len(first.keys()|second.keys())==579
        print('PNG 398 + 192, shared time and digest 11, unique IDs 579, index-only 16094')
        return {n:hashlib.sha256(a.read(n)).hexdigest() for n in a.namelist()}

def run(archive,old,fixed):
    m=module(fixed)
    assert digest(archive)==m.ZERO and digest(old)=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
    expected=cross(archive,old)
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'L1-Unpacked'
        dest=out/'L1-00'
        files=m.collect({},paths=[archive])
        assert files=={0:archive}
        ev=threading.Event()
        def attempt(callback=lambda *args:None):
            return m.process(files,out,ev,callback)
        def stop(k,i,v):
            if k=='progress' and v>0.1:ev.set()
        try:attempt(stop)
        except InterruptedError:pass
        else:raise AssertionError('missed stop')
        assert not list(out.iterdir())
        ev.clear()
        m=module(fixed)
        assert '01, 02, 03, 04, 05, 06, 07, 08' in attempt()
        def snapshot():
            return {str(p.relative_to(dest).as_posix()):(digest(p),p.stat().st_mtime_ns,p.stat().st_ino)
                    for p in dest.rglob('*') if p.is_file()}
        original=snapshot()
        assert {k:v[0] for k,v in original.items()}==expected
        events=[]
        attempt(lambda *args:events.append(args))
        assert ('reused',0,1) in events and snapshot()==original
        print('00 stop clean, restart 400/400 exact, reuse 400 unchanged (hash, mtime_ns, inode)')
        def blocked(name,required=True):
            try:attempt()
            except ValueError as e:
                print(name,'REJECT',str(e)[:115])
                return
            print(name,'ACCEPT')
            if required:raise AssertionError(name)
        pic=next((dest/'frames').iterdir())
        body=pic.read_bytes()
        stat=pic.stat()
        pic.write_bytes(bytes([body[0]^1])+body[1:])
        os.utime(pic,ns=(stat.st_atime_ns,stat.st_mtime_ns))
        blocked('equal size and time')
        pic.write_bytes(body)
        os.utime(pic,ns=(stat.st_atime_ns,stat.st_mtime_ns))
        for extra in [dest/'stale.txt',dest/'frames/f99999999.png']:
            extra.write_bytes(b'test')
            blocked(extra.name,fixed)
            assert extra.read_bytes()==b'test'
            extra.unlink()
        if fixed:
            sub=dest/'frames'/'foreign'
            sub.mkdir()
            blocked('nested directory')
            sub.rmdir()
            moved=out/'held'
            pic.rename(moved)
            blocked('missing png')
            pic.symlink_to(moved)
            blocked('linked png')
            pic.unlink()
            moved.rename(pic)
            def late(k,i,v):
                if k=='reused' and i==0:
                    pic.write_bytes(body[:-1]+bytes([body[-1]^1]))
                    os.utime(pic,ns=(stat.st_atime_ns,stat.st_mtime_ns))
            try:attempt(late)
            except ValueError as e:print('late mutation REJECT',e)
            else:raise AssertionError('late change')
            pic.write_bytes(body)
            os.utime(pic,ns=(stat.st_atime_ns,stat.st_mtime_ns))
            from fixture import fixture
            z=Path(d)/'synthetic'
            sim=module(True)
            sim.LIMIT=2*1024**2
            fixture(sim,z)
            sim.process(sim.collect({},folder=z),out,ev,lambda *args:None)
            extra=dest/'frames'/'extra.png'
            extra.write_bytes(b'test')
            msg=sim.process(sim.collect({},folder=out),out,ev,lambda *args:None)
            assert '00 не проверен' in msg
            print('synthetic ready path',msg)
            blocked('00 after ready')
            extra.unlink()
            assert '00 проверен отдельно' in attempt()
            print('clean 00 after ready verified')
        assert snapshot()==original
        assert digest(archive)==m.ZERO and digest(old)=='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
        print('both input ZIP hashes unchanged')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Do not optimize assertions away')
    if len(sys.argv)!=4 or sys.argv[1] not in ('before','after'):raise SystemExit('before|after ZIP00 EVIDENCE')
    run(Path(sys.argv[2]).absolute(),Path(sys.argv[3]).absolute(),sys.argv[1]=='after')
