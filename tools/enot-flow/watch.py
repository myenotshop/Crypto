"""Windows companion. Run as the signed-in owner, with Python -I."""
import gzip, hashlib, ipaddress, json, os, shutil, sqlite3, subprocess, tempfile, time
from pathlib import Path
from datetime import datetime

base=Path(__file__).resolve().parent
pin=base/'enot_known_hosts'
host=str(ipaddress.IPv4Address(pin.read_text('ascii').split()[0]))
ssh=[str(Path(os.environ['SystemRoot'])/'System32/OpenSSH/ssh.exe'),'-T','-F','none',
     '-i',str(Path.home()/'.ssh/enot-hq'),'-o','BatchMode=yes','-o','IdentitiesOnly=yes',
     '-o','StrictHostKeyChecking=yes','-o','HostKeyAlgorithms=ssh-ed25519',
     '-o','UserKnownHostsFile=enot_known_hosts','-o','UpdateHostKeys=no',
     '-o','ClearAllForwardings=yes','-o','ConnectTimeout=12','-o','ServerAliveInterval=30',
     '-o','ServerAliveCountMax=3','root@'+host]
def remote(command,out=subprocess.PIPE,timeout=40):
    return subprocess.run(ssh+['cd /var/lib/enot-flow && '+command],cwd=base,stdout=out,
                          stdin=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=timeout,
                          creationflags=subprocess.CREATE_NO_WINDOW)
def check():
    r=remote('systemctl is-active --quiet enot-flow && runuser -u enot-flow -- python3 /opt/enot-flow/check.py')
    if not r.stdout: raise RuntimeError('SSH or service unavailable')
    info=json.loads(r.stdout)
    (base/'health.json').write_text(json.dumps(info,indent=2))
    if r.returncode: raise RuntimeError('Data, disk or backup check failed')
    folder=Path('D:/Enot-Backups')
    folder.mkdir(exist_ok=True)
    dest=folder/'flow.sqlite.gz'
    manifest=folder/'verified.json'
    stamp=remote('stat -c "%Y %s" flow.sqlite.gz')
    stamp.check_returncode()
    ts,size=map(int,stamp.stdout.split())
    if dest.exists() and manifest.exists() and dest.stat().st_size==size and json.loads(manifest.read_text())['time']==ts:
        return
    if shutil.disk_usage(folder).free < 2*info['db_bytes']+size+10*1024**3:
        raise RuntimeError('Low backup space')
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        packed=Path(tmp)/'new.gz'
        with packed.open('wb') as f:
            remote('cat flow.sqlite.gz',f,7200).check_returncode()
        sha=remote('sha256sum flow.sqlite.gz',timeout=600)
        sha.check_returncode()
        with packed.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
        if packed.stat().st_size!=size or digest!=sha.stdout.decode().split()[0]:
            raise RuntimeError('Backup mismatch')
        db=Path(tmp)/'restore.sqlite'
        with gzip.open(packed,'rb') as f, db.open('wb') as g: shutil.copyfileobj(f,g,1024**2)
        con=sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)
        try:
            if con.execute('pragma quick_check').fetchone()!=('ok',): raise RuntimeError('Integrity failure')
            series=con.execute('select k,count(*),max(id),max(id)-min(id)+1-count(*) from trades group by k order by k').fetchall()
            oi=con.execute('select k,count(*),max(received) from oi where error is null group by k order by k').fetchall()
            if len(series)!=12 or len(oi)!=6: raise RuntimeError('Missing series')
            if sum(s[3] for s in series)!=con.execute('select coalesce(sum(hi-lo+1),0) from gaps').fetchone()[0]:
                raise RuntimeError('Undocumented gaps')
        finally: con.close()
        report=dict(time=ts,sha256=digest,series=series,oi=oi)
        m=Path(tmp)/'verified.json'
        m.write_text(json.dumps(report,indent=2))
        os.replace(packed,dest)
        os.replace(m,manifest)
    print('Verified restore:',sum(s[1] for s in series),'records;',len(series),'series;',len(oi),'OI')
def main():
    log=base/'watch.log'
    state=base/'watch.json'
    try:
        check()
        state.write_text('{"errors":0}')
        result='OK'
    except Exception as e:
        result=str(e) if isinstance(e,RuntimeError) else type(e).__name__
        n=json.loads(state.read_text())['errors']+1 if state.exists() else 1
        state.write_text(json.dumps(dict(errors=n)))
        if n==2 or n%24==0:
            subprocess.Popen([str(Path(os.environ['SystemRoot'])/'System32/msg.exe'),os.environ['USERNAME'],
                '/TIME:120','Енот: проверьте сбор данных и резервную копию. Две или более проверки подряд не прошли.'],
                creationflags=subprocess.CREATE_NO_WINDOW)
    with log.open('a',encoding='utf8') as f: print(datetime.now().isoformat(timespec='seconds'),result,file=f)
    return int(result!='OK')
if __name__=='__main__': raise SystemExit(main())
