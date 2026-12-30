from fixture import *
from tempfile import TemporaryDirectory
import shutil
with TemporaryDirectory() as t:
    m=load(source())
    d=Path(t)/'zip'
    target=Path(t)/'out'
    fixture(m,d)
    p=d/m.NAMES[4]
    cp=d/(p.stem+' (1).zip')
    shutil.copyfile(p,cp)
    print('duplicate ignored',m.collect({},folder=d)[4]==p)
    cp.unlink()
    p.unlink()
    print('missing #04 accepted into queue',len(m.collect({},folder=d))==7)
    write(p,b'X'*m.LIMIT)
    try:m.process(m.collect({},folder=d),target,threading.Event(),lambda *x:None)
    except ValueError as e:print('wrong #04',str(e),'files already written',len(list(target.glob('*/video.bin'))))
    print('ready folder found',len(m.collect({},folder=target)))
