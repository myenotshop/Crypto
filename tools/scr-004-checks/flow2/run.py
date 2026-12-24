import subprocess,sys,pathlib,time,threading,tempfile,shutil
d=pathlib.Path(sys.argv[1]).resolve(); prof=pathlib.Path(tempfile.mkdtemp(prefix='edge-',dir=d)); exe=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
p=subprocess.Popen([exe,'--headless=new',f'--user-data-dir={prof}','--no-first-run','--no-default-browser-check','--disable-sync','--disable-extensions','--enable-logging=stderr','--v=0',(d/'accept.html').as_uri()],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
L=[]; done=threading.Event()
def rd():
    for b in p.stderr:
        s=b.decode('utf8','replace').rstrip(); L.append(s)
        if 'HQTEST done' in s: done.set()
threading.Thread(target=rd,daemon=True).start(); ok=done.wait(108)
subprocess.run(['taskkill','/PID',str(p.pid),'/T','/F'],capture_output=True); p.wait(10); time.sleep(1)
print('завершено страницей:',ok)
for s in L:
    if 'HQTEST' in s: print(s[s.index('HQTEST'):].rsplit('", source:',1)[0])
print('прочие строки консоли страницы:',[s[:300] for s in L if 'CONSOLE' in s and 'HQTEST' not in s][:8]); print('прочих служебных строк браузера',sum('HQTEST' not in s and 'CONSOLE' not in s for s in L))
if not ok: print('\n'.join(L[-8:])[:1500])
shutil.rmtree(prof,ignore_errors=True); print('профиль удалён',not prof.exists())
