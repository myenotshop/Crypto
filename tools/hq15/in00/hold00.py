"""Candidate for local Windows copies. Keep read-only shared handles during final verification."""
import ctypes, os
from contextlib import contextmanager, ExitStack
from pathlib import Path

@contextmanager
def readonly(path):
    from ctypes import wintypes as w
    lib=ctypes.WinDLL('kernel32', use_last_error=True)
    acquire=lib.CreateFileW
    acquire.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]
    acquire.restype=w.HANDLE
    close=lib.CloseHandle
    close.argtypes=[w.HANDLE]
    close.restype=w.BOOL
    # GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL
    handle=acquire(str(path),0x80000000,1,None,3,0x80,None)
    if handle==w.HANDLE(-1).value:
        raise OSError(ctypes.get_last_error(),'Не удалось открыть для проверки 00',path.name)
    try:yield
    finally:
        if not close(handle):raise ctypes.WinError(ctypes.get_last_error())

def guarded(verify,opener,layout,disk):
    def wrapped(root,frames,index,stop):
        layout(root,frames)
        with ExitStack() as stack:
            for p in [root/'index.json',root/'audio.flac',*(root/'frames'/x for x in sorted(frames))]:
                if stop.is_set():raise InterruptedError('Остановлено')
                disk(p)
                stack.enter_context(opener(p))
            return verify(root,frames,index,stop)
    return wrapped

def install(module):
    if os.name!='nt':raise OSError('Windows prototype only')
    module._verify00=guarded(module._verify00,readonly,module._layout00,module.disk)

def selftest():
    import tempfile, threading
    import check
    if not __debug__:raise RuntimeError('Assertions required')
    m=check.module(True)
    active=set()
    stop=threading.Event()
    @contextmanager
    def mock(path):
        if path.name=='b.png' and fail:raise PermissionError('busy')
        active.add(path)
        try:yield
        finally:active.remove(path)
    def verify(root,frames,index,stop):
        assert len(active)==400
        if fail_verify:raise ValueError('changed')
        return True
    frames={'a.png','b.png'}|{str(i)+'.png' for i in range(396)}
    fn=guarded(verify,mock,m._layout00,m.disk)
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        (root/'frames').mkdir()
        for f in frames:(root/'frames'/f).touch()
        for name in ['index.json','audio.flac']:(root/name).touch()
        for fail,fail_verify,error in [(False,False,None),(True,False,PermissionError),(False,True,ValueError)]:
            try:result=fn(root,frames,None,stop)
            except Exception as e:assert type(e) is error
            else:assert error is None and result
            assert not active
            print('mock handles, all released',error)
        stop.set()
        try:fn(root,frames,None,stop)
        except InterruptedError:assert not active
        else:raise AssertionError('stop')
        print('mock stop passed')
        if os.name=='nt':
            path=root/'index.json'
            with readonly(path):
                assert path.read_bytes()==b''
                for action in (lambda:path.open('r+b').close(),lambda:path.rename(root/'moved')):
                    try:action()
                    except PermissionError:pass
                    else:raise AssertionError('concurrent change allowed')
            with path.open('r+b'):pass
            print('Windows temporary file: concurrent open for writing and rename rejected')
        else:print('Windows native check NOT RUN')

if __name__=='__main__':
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    selftest()
