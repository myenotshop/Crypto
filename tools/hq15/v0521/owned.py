"""Control exactly one local video process group. No matching by name or global process lists."""
import signal
class OwnedVideo:
    def __init__(self,args,root):
        self.job=None
        self.proc=None
        if os.name=='nt':
            import ctypes as ct
            from ctypes import wintypes as w
            k=ct.WinDLL('kernel32',use_last_error=True)
            self.k=k
            for name,ret,argspec in [('CreateJobObjectW',w.HANDLE,[ct.c_void_p,w.LPCWSTR]),
                    ('AssignProcessToJobObject',w.BOOL,[w.HANDLE,w.HANDLE]),
                    ('OpenProcess',w.HANDLE,[w.DWORD,w.BOOL,w.DWORD]),
                    ('TerminateJobObject',w.BOOL,[w.HANDLE,w.UINT]),('CloseHandle',w.BOOL,[w.HANDLE])]:
                f=getattr(k,name);f.restype=ret;f.argtypes=argspec
            self.job=k.CreateJobObjectW(None,None)
            if not self.job:raise ct.WinError(ct.get_last_error())
        try:
            self.proc=subprocess.Popen(args,cwd=root,stdin=subprocess.PIPE,stderr=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,env=env(),creationflags=HIDE,start_new_session=os.name!='nt')
            if self.job:
                handle=self.k.OpenProcess(0x0101,False,self.proc.pid)
                if not handle:raise ct.WinError(ct.get_last_error())
                try:
                    if not self.k.AssignProcessToJobObject(self.job,handle):raise ct.WinError(ct.get_last_error())
                finally:self.k.CloseHandle(handle)
            # The worker must not launch any children until the job is attached.
            self.proc.stdin.write(b'RUN\n');self.proc.stdin.close()
        except BaseException:
            if self.proc is not None:
                self.proc.kill();self.proc.wait();self.proc.stdout.close()
                if self.proc.stdin:self.proc.stdin.close()
            self.close()
            raise
    def halt(self):
        if self.job:
            need(self.k.TerminateJobObject(self.job,1),'Windows не подтвердила остановку. Новые файлы заблокированы.')
        else:
            try:os.killpg(self.proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
    def close(self):
        if self.job:self.k.CloseHandle(self.job);self.job=None
