"""Енот, Windows. python EnotStartup.py --install PATH_TO_VERIFIED_EXPORT
Only start a local copy of Enot, at the original address, in the current account.
"""
from contextlib import contextmanager
import datetime as dt
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
import uuid

ADDRESS = '127.0.0.1'
PORT = 8747
ORIGIN = 'http://127.0.0.1:8747'
ROOT = Path(__file__).resolve().parent
APP = ROOT / 'Enot.html'
SETTINGS = ROOT / 'EnotStartup.json'
LOG = ROOT / 'EnotStartup.log'
TASK = 'Enot.Local.8747'
SHA = '82334e10cd1b136efa0fe918cf6797d3540130029db5f58fd73fbd473e16465f'
KEY = 'enot-trial-v1'
MUTEX = threading.Lock()
LIMIT = 8 * 1024 * 1024

def check(value, error):
    if not value:
        raise ValueError(error)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def object_once(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), 'duplicate field')
    return result

def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(',', ':'))

def parse(raw):
    j = json.loads(raw, object_pairs_hook=object_once)
    canonical(j)  # Reject NaN, infinity and overflowing floats.
    check(type(j['v']) is int and j['v'] == 1 and j['engine'] == 'cd62582ebb12'
          and isinstance(j['events'], list)
          and all(isinstance(e, dict) and e.get('type') in ('enter','exit','skip','plan')
                  for e in j['events'])
          and type(j['state']['cursor']) is int and type(j['since']) is int
          and type(j.get('forgotten',0)) is int and j.get('forgotten',0) >= 0
          and isinstance(j['symbol'],str) and j['symbol']
          and isinstance(j['tf'],str) and j['tf'], 'unrecognized journal')
    return j

def signature(j):
    return tuple(j[k] for k in ('v', 'engine', 'symbol', 'tf', 'since'))

def check_extension(old, new):
    check(signature(new) == signature(old), 'different trial or profile')
    before, after = old['state']['cursor'], new['state']['cursor']
    check(after >= before, 'older copy')
    if before == after:
        check(canonical(new) == canonical(old), 'different journal at same time')
        return
    check(new.get('initialCursor') == old.get('initialCursor'), 'changed start')
    # Only the oldest skips can disappear (trader.js keeps 300). Plans, entries
    # and exits retain their exact order and contents, including across restarts.
    drop = new.get('forgotten',0) - old.get('forgotten',0)
    count = sum(e['type']=='skip' for e in new['events'])
    check(drop >= 0 and count <= 300 and (not drop or count == 300), 'bad skip count')
    kept = []
    for e in old['events']:
        if drop and e['type'] == 'skip':
            drop -= 1
        else:
            kept.append(e)
    check(canonical(new['events'][:len(kept)]) == canonical(kept), 'incomplete history')
    prior = old['state']
    latest = new['state']
    extra = new['events'][len(kept):]
    exits = [e for e in extra if e['type']=='exit']
    if prior.get('pos') is not None and not exits:
        check(latest.get('pos') == prior['pos'], 'position changed without exit')
    if 'equity' in prior:
        check(latest.get('equity') == (exits[-1]['equity'] if exits else prior['equity']),
              'unexplained change in equity')

@contextmanager
def folder_lock(folder):
    # A shared folder can also be checked by an updater or a second process.
    with MUTEX, (folder/'.enot-copy.lock').open('a+b') as f:
        f.seek(0)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        yield  # Closing the handle releases the lock even after an exception.

def atomic_bytes(dest, data):
    tmp = dest.with_name('.'+uuid.uuid4().hex+'.tmp')
    try:
        with tmp.open('xb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        check(tmp.read_bytes() == data, 'backup readback')
        os.replace(tmp, dest)
        check(dest.read_bytes() == data, 'published readback')
    finally:
        tmp.unlink(missing_ok=True)

def read_export(path):
    check(not path.is_symlink() and path.is_file() and path.stat().st_size <= LIMIT,
          'missing or invalid export')
    return path.read_bytes()

def latest_copy(config):
    """Called under folder_lock. Include pre-upgrade backups and crash orphans."""
    folder = Path(config['folder'])
    reference = read_export(Path(config['reference']))
    check(digest(reference) == config['hash'], 'reference missing or changed')
    anchor = parse(reference)
    sig = signature(anchor)
    head = folder/('.enot-head-'+digest(canonical(sig).encode())+'.receipt')
    if head.exists():
        receipt = json.loads(read_export(head),object_pairs_hook=object_once)
        name = receipt['file']
        check(Path(name).name == name and name.startswith(KEY+'-') and name.endswith('.json'),
              'invalid receipt')
        saved = read_export(folder/name)
        check(digest(saved) == receipt['sha256'], 'latest copy changed')
        item = parse(saved)
        check_extension(anchor,item)
        check(item['state']['cursor'] == receipt['cursor'], 'receipt cursor mismatch')
    # Never trust the OS timestamp. A newer export may have been written just
    # before a crash between publishing the immutable file and the receipt.
    rows = []
    for p in folder.iterdir():
        if not (p.name.startswith(KEY+'-') and p.name.endswith('.json')):
            continue
        data = read_export(p)
        obj = json.loads(data, object_pairs_hook=object_once)
        if signature(obj) != sig:
            continue
        if obj['state']['cursor'] >= anchor['state']['cursor']:
            rows.append((obj['state']['cursor'], p, digest(data)))
    current = anchor
    for _, p, expected in sorted(rows):
        data = read_export(p)
        check(digest(data) == expected, 'export changed during scan')
        obj = parse(data)
        check_extension(current,obj)
        current = obj
    if head.exists():
        check_extension(item,current)
    return current, head

def local_copy(config, raw):
    data = raw.encode('utf8')
    check(0 < len(data) <= LIMIT, 'journal size')
    j = parse(raw)
    folder = Path(config['folder'])
    with folder_lock(folder):
        anchor, head = latest_copy(config)
        check_extension(anchor,j)
        name = KEY + '-' + dt.datetime.now().strftime('%Y-%m-%d-%H%M%S-%f') + '-' + uuid.uuid4().hex + '.json'
        dest = folder/name
        check(not dest.exists(),'filename collision')
        atomic_bytes(dest,data)
        receipt = dict(file=name, bytes=len(data), sha256=digest(data), cursor=j['state']['cursor'])
        atomic_bytes(head,canonical(receipt).encode())
        return dict(receipt,reread=True)

# No writes to browser storage. Start only in the profile containing the trial.
PAGE = r"""<!doctype html><html lang="ru"><meta charset="utf-8"><title>Енот · запуск</title>
<style>body{background:#0d1420;color:#e6efff;padding:5%;font:18px system-ui}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style>
<h2>Енот</h2><pre id="out">Проверяю журнал…</pre><script>
(async()=>{
 const out=document.getElementById('out');
 try{
  const journal=localStorage.getItem('enot-trial-v1');
  if(!journal)throw Error('Здесь нет журнала. Открой прежний профиль Chrome. Новый опыт не начат.');
  if(!navigator.locks)throw Error('Нужен Chrome с поддержкой блокировки вкладок.');
  const locks=await navigator.locks.query();
  const live_writer=locks.held.filter(x=>x.name==='enot-trial').length;
  const r=await fetch('/backup',{method:'POST',headers:{'Content-Type':'application/json'},body:journal});
  if(!r.ok)throw Error('Не удалось подтвердить свежесть и целостность журнала. Запуск остановлен. Сохрани текущую вкладку и проверь копии. Не сбрасывай опыт.');
  const server={'enot-trial-v1':await r.json()};
  if(location.pathname==='/export'){out.textContent=JSON.stringify({live_writer,server,journal});return}
  if(live_writer){out.textContent='Енот уже работает в другой вкладке. Копия сохранена. Это окно можно закрыть.';return}
  location.replace('/Enot.html');
 }catch(e){out.textContent=e.message}
})();
</script></html>""".encode()

class Local(ThreadingHTTPServer):
    allow_reuse_address = False
    def server_bind(self):
        if os.name == 'nt':
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()
    def get_request(self):
        conn, addr = super().get_request()
        conn.settimeout(10)
        return conn, addr

class View(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def send(self, code, data=b'', mime='text/plain'):
        self.send_response(code)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def allowed(self):
        return self.headers.get('Host') == self.server.authority and self.headers.get('Sec-Fetch-Site') not in ('cross-site','same-site')
    def do_GET(self):
        if not self.allowed():
            return self.send(403)
        if self.path in ('/start','/export'):
            return self.send(200,PAGE,'text/html')
        if self.path=='/Enot.html':
            return self.send(200,self.server.content,'text/html')
        if self.path=='/health':
            return self.send(200,b'Enot.Local.8747 v2')
        if self.path=='/favicon.ico' and (ROOT/'Enot.ico').is_file():
            return self.send(200,(ROOT/'Enot.ico').read_bytes(),'image/x-icon')
        self.send(404)
    def do_POST(self):
        if (not self.allowed() or self.path!='/backup' or self.headers.get('Origin')!='http://'+self.server.authority
            or self.headers.get_content_type()!='application/json' or self.headers.get('Transfer-Encoding')):
            return self.send(403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            check(0<n<=LIMIT,'size')
            body=self.rfile.read(n)
            check(len(body)==n,'truncated')
            out=local_copy(self.server.cfg,body.decode('utf8'))
        except Exception:
            return self.send(409)
        self.send(200,json.dumps(out).encode(),'application/json')

def build(cfg,port=PORT):
    content=APP.read_bytes()
    check(digest(content)==SHA,'wrong Enot build')
    s=Local((ADDRESS,port),View)
    s.authority=ADDRESS+':'+str(s.server_port)
    s.content,s.cfg=content,cfg
    return s

def log(msg):
    with LOG.open('a',encoding='utf8') as f:
        f.write(dt.datetime.now().isoformat(timespec='seconds')+' '+msg+'\n')

def run():
    cfg=json.loads(SETTINGS.read_text(encoding='utf8'))
    # On installation an existing server still owns the port. Never kill it.
    deadline=time.monotonic()+900
    flag=ROOT/'EnotHandoff.once'
    handoff=flag.exists() and 0<=time.time()-flag.stat().st_mtime<120
    flag.unlink(missing_ok=True)
    log('waiting '+str(os.getpid()))
    while True:
        try:
            server=build(cfg)
            break
        except OSError:
            if time.monotonic()>=deadline:
                raise
            time.sleep(1)
    with server:
        log('ready '+str(os.getpid()))
        if not handoff:
            subprocess.Popen([cfg['chrome'],ORIGIN+'/start'],cwd=str(ROOT))
        server.serve_forever()

PS = r"""
$ErrorActionPreference='Stop'
$root=$env:ENOT_DIR
$python=$env:ENOT_PYW
$entry=Join-Path $root 'EnotStartup.py'
$argsEnot='"'+$entry+'" --run'
$user=[System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$name='Enot.Local.8747'
$ws=New-Object -ComObject WScript.Shell
$lnk=Join-Path ($ws.SpecialFolders.Item('Startup')) 'Enot.Local.8747.lnk'
if(Test-Path -LiteralPath $lnk){throw 'Enot startup shortcut already exists'}
$registered=$false
try {
 $svc=New-Object -ComObject Schedule.Service
 $svc.Connect()
 $folder=$svc.GetFolder('\')
 $def=$svc.NewTask(0)
 $def.RegistrationInfo.Description='Enot local journal, current user, port 8747'
 $def.Principal.UserId=$user
 $def.Principal.LogonType=3
 $def.Principal.RunLevel=0
 $def.Settings.DisallowStartIfOnBatteries=$false
 $def.Settings.StopIfGoingOnBatteries=$false
 $def.Settings.ExecutionTimeLimit='PT0S'
 $def.Settings.MultipleInstances=2
 $def.Settings.StartWhenAvailable=$true
 $trigger=$def.Triggers.Create(9)
 $trigger.UserId=$user
 $trigger.Delay='PT10S'
 $a=$def.Actions.Create(0)
 $a.Path=$python
 $a.Arguments=$argsEnot
 $a.WorkingDirectory=$root
 $task=$folder.RegisterTaskDefinition($name,$def,2,$user,$null,3)
 $registered=$true
 $read=$folder.GetTask($name)
 if(!$read.Enabled -or $read.Definition.Actions.Item(1).Path -ne $python -or $read.Definition.Triggers.Item(1).Type -ne 9){throw 'startup mismatch'}
 $null=$read.Run($null)
 'TASK'
} catch {
 if($registered -or $_.Exception.HResult -eq -2147024713){throw}
 if($folder -and ($folder.GetTasks(1) | Where-Object {$_.Name -eq $name})){throw 'Task exists'}
 $link=$ws.CreateShortcut($lnk)
 $link.TargetPath=$python
 $link.Arguments=$argsEnot
 $link.WorkingDirectory=$root
 $link.Description='Enot local journal, current user, port 8747'
 $link.Save()
 $check=$ws.CreateShortcut($lnk)
 if($check.TargetPath -ne $python -or $check.Arguments -ne $argsEnot){throw 'shortcut mismatch'}
 $shell=New-Object -ComObject Shell.Application
 $shell.ShellExecute($python,$argsEnot,$root,'open',1)
 'STARTUP'
}
"""

def install(ref):
    check(os.name=='nt','Requires Windows')
    dest=Path(os.environ['LOCALAPPDATA'])/'Enot'
    pyw=Path(sys.executable).with_name('pythonw.exe')
    chrome=next((Path(os.environ[k])/'Google/Chrome/Application/chrome.exe' for k in
                 ('PROGRAMFILES','PROGRAMFILES(X86)','LOCALAPPDATA') if k in os.environ
                 and (Path(os.environ[k])/'Google/Chrome/Application/chrome.exe').is_file()),None)
    check(chrome and pyw.is_file(),'Chrome or pythonw missing')
    check(digest((dest/'Enot.html').read_bytes())==SHA,'unexpected app')
    raw=ref.read_bytes()
    parse(raw)
    cfg=dict(folder=str(ref.parent),reference=str(ref),hash=digest(raw),chrome=str(chrome))
    check(not (dest/SETTINGS.name).exists() and not (dest/'EnotStartup.py').exists(),'already installed, check setup')
    copy=local_copy(cfg,raw.decode('utf8'))
    print('BACKUP VERIFIED',copy['bytes'],copy['sha256'],flush=True)
    with (dest/'EnotStartup.py').open('xb') as f:
        f.write(Path(__file__).read_bytes())
    with (dest/SETTINGS.name).open('x',encoding='utf8') as f:
        json.dump(cfg,f)
    # Skip only the first browser launch during a live handoff. Bound its lifetime.
    flag=dest/'EnotHandoff.once'
    flag.touch(exist_ok=False)
    ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    try:
        result=subprocess.run([str(ps),'-NoProfile','-NonInteractive','-Command',PS],check=True,
                    env=dict(os.environ,ENOT_DIR=str(dest),ENOT_PYW=str(pyw)),stdout=subprocess.PIPE,timeout=40)
        print(result.stdout.decode('ascii',errors='replace').strip(),flush=True)
        for _ in range(40):
            if (dest/LOG.name).is_file() and 'waiting ' in (dest/LOG.name).read_text(encoding='utf8'):
                print('RUNNING',flush=True)
                return
            time.sleep(.25)
        raise RuntimeError('check log before handoff')
    finally:
        if not (dest/LOG.name).is_file():
            flag.unlink(missing_ok=True)

if __name__=='__main__':
    if sys.argv[1:]==['--run']:
        try:
            run()
        except Exception as exc:
            log(type(exc).__name__+' '+str(exc))
            raise
    elif len(sys.argv)==3 and sys.argv[1]=='--install':
        install(Path(sys.argv[2]).resolve(strict=True))
    else:
        raise SystemExit(__doc__)
