"""Extra deterministic checks. The fixture bytes are not decoded as images."""
from tempfile import TemporaryDirectory
from pathlib import Path
import board_cache as cache
import shutil
def run():
    with TemporaryDirectory(dir=Path(__file__).resolve().parent) as root:
        tmp=Path(root)
        exe=shutil.which('ffmpeg')
        items={}
        manifest=[]
        for i in range(6):
            p=tmp/f'f{i}.png';p.write_bytes(bytes([i]))
            items[i]=p
            manifest.append([i,i*10,cache._bc_hash(p.read_bytes())])
        task={'chosen':manifest,'zoom':[]}
        def render(ff,t,f,d):
            out=[]
            for i in range(2):
                target=d/('sheet%03d.png'%(i+1))
                target.write_bytes(b'\x89PNG\r\n\x1a\n0000IHDR'+cache.struct.pack('>II',1536,864)+bytes([i])*20+b'IEND\xaeB`\x82')
                out.append(target)
            return out
        def test():
            log=[]
            with TemporaryDirectory(dir=root) as td:
                cache.cached_boards(exe,task,items,Path(td),tmp/'cache',render,log.append)
            return log
        assert test()==['render'] and test()==['hit']
        target=next((tmp/'cache').glob('*.sheets'))
        data=target.read_bytes()
        split=32+36+int.from_bytes(data[32:36],'big')
        for broken in [data[:32]+data[split:]+data[32:split],data[1:],data[:-1],data+b'!']:
            target.write_bytes(broken)
            assert test()==['render'] and target.read_bytes()==data and test()==['hit']
        task['chosen']=manifest[::-1]
        try:test()
        except ValueError:pass
        else:raise AssertionError('unordered frames accepted')
        task['chosen']=manifest
        task['zoom']=[0]
        assert test()==['render'] and test()==['hit']
        items[0].write_bytes(b'!')
        try:test()
        except ValueError:pass
        else:raise AssertionError('different source accepted')
        print('Integrity OK: swapped records, shifted header, truncation, trailing bytes, source order, zoom, changed source.')
if __name__=='__main__':run()
