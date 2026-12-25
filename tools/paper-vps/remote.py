"""Used by the Windows launcher over the already pinned SSH connection."""
import fcntl, json, os, shutil, subprocess, time, pwd
from pathlib import Path

APP=Path('/opt/enot-paper')
UNIT=Path('/etc/systemd/system')
TIMER='enot-paper.timer'
JOB='enot-paper.service'
FLOW='enot-flow.service'

def run(*argv,check=True,timeout=70):
    return subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,
                          timeout=timeout,check=check,stdin=subprocess.DEVNULL)
def active(unit):
    return run('systemctl','is-active','--quiet',unit,check=False).returncode==0
def info():
    # Filter by MESSAGE before applying the count. A long traceback can span 50+ lines.
    q=run('journalctl','--no-pager','-o','cat','-u',JOB,'--grep=^ENOT24 ','-n','1',check=False)
    lines=q.stdout if q.returncode==0 else ''
    latest=next((json.loads(l[7:]) for l in reversed(lines.splitlines()) if l.startswith('ENOT24 ')),None)
    result=run('systemctl','show',JOB,'-p','Result','--value',check=False).stdout.strip()
    return dict(timer=active(TIMER),flow=active(FLOW),latest=latest,result=result,
                now=int(time.time()*1000),enabled=run('systemctl','is-enabled','--quiet',TIMER,check=False).returncode==0)

def files(bundle):
    return {APP/'paper.py':bundle['paper.py'], UNIT/JOB:bundle[JOB],UNIT/TIMER:bundle[TIMER]}

def owned(items):
    for p,data in items.items():
        if p.is_symlink() or not p.is_file() or p.stat().st_uid!=0 or p.stat().st_mode&0o022 or p.read_text()!=data:
            return False
    return True

def install(bundle,mode):
    if os.geteuid()!=0 or not Path('/opt/enot-flow').is_dir() or not Path('/var/lib/enot-flow/flow.sqlite').is_file():
        raise RuntimeError('wrong_host')
    if mode=='status':
        return info()
    items=files(bundle)
    if APP.is_symlink():
        raise RuntimeError('collision')
    ours=owned(items)
    if mode=='stop':
        if not ours:
            raise RuntimeError('collision')
        run('systemctl','disable','--now',TIMER)
        run('systemctl','stop',JOB)
        return info()
    if mode!='start':
        raise RuntimeError('mode')
    if ours and active(TIMER):
        return info()
    if not active(FLOW):
        raise RuntimeError('collector')
    if not Path('/usr/bin/python3').is_file() or not shutil.which('systemd-analyze'):
        raise RuntimeError('platform')
    if shutil.disk_usage('/var/lib').free<8*1024**3:
        raise RuntimeError('space')
    if not ours:
        if any(p.exists() or p.is_symlink() for p in [APP,*items]) or any(
                run('systemctl','show',name,'-p','LoadState','--value',check=False).stdout.strip()!='not-found'
                for name in (TIMER,JOB)):
            raise RuntimeError('collision')
        try:
            pwd.getpwnam('enot-paper')
        except KeyError:
            pass
        else:
            raise RuntimeError('collision')
    created=[]
    began=False
    try:
        if not ours:
            APP.mkdir(mode=0o755)
            APP.chmod(0o755)
            for p,content in items.items():
                with p.open('x') as f:
                    created.append(p)
                    f.write(content)
                p.chmod(0o644)
            run('systemd-analyze','verify',str(UNIT/JOB),str(UNIT/TIMER))
            run('systemctl','daemon-reload')
        began=True
        sec=time.time()%60
        if sec>17 or sec<3:
            time.sleep((63-sec)%60)
        before=int(time.time()//60)*60000
        run('systemctl','start',JOB)
        for retry in range(5):
            state=info()
            x=state['latest']
            if x and x['last'][0]>=before:
                break
            if retry<4:
                time.sleep(1)
        if not x or x['last'][0]<before or x['last'][2] in ('partial','stale') or not state['flow']:
            raise RuntimeError('first_scan')
        run('systemctl','enable','--now',TIMER)
        status=info()
        if not status['flow'] or not status['timer'] or not status['enabled']:
            raise RuntimeError('timer')
        return status
    except Exception:
        if began:
            run('systemctl','disable','--now',TIMER,check=False)
            run('systemctl','stop',JOB,check=False)
        for p in reversed(created):
            p.unlink(missing_ok=True)
        if created:
            if not any(APP.iterdir()):
                APP.rmdir()
            run('systemctl','daemon-reload')
        raise

def go(bundle,mode):
    with open('/run/enot-paper-install.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            print(json.dumps(install(bundle,mode)))
        except RuntimeError as e:
            print(json.dumps({'error':str(e)}))
        except subprocess.CalledProcessError as e:
            print(json.dumps({'error':'command','step':' '.join(e.cmd[:2])}))
        except Exception as e:
            print(json.dumps({'error':type(e).__name__}))
