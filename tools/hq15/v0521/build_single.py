"""Bundle the unchanged local Windows Coordinator 4.5 into one renameable launcher."""
import base64,hashlib,sys,zipfile,subprocess,tempfile,re
from pathlib import Path
src,dst=map(Path,sys.argv[1:])
sha='d8a2723c297597039ca1b184549a3508da9b01a9100ada35a7dc2abc639ec808'
raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest()==sha
with zipfile.ZipFile(src) as package:
    versions=re.findall(r'(?m)^APP_VERSION = "v([0-9]+(?:[.][0-9]+)+)"[ \t]*\r?$',package.read('Енот.pyw').decode('utf8'))
if len(versions)!=1:raise ValueError('Нет однозначной версии Координатора.')
version=versions[0]
launcher=f'Енот {version}.cmd'
template=r'''@echo off & setlocal DisableDelayedExpansion & goto :enot
r"""
:enot
chcp 65001 >nul
set "NoDefaultCurrentDirectoryInExePath=1"
set "ENOT_SOURCE=%~f0"
cd /d "%SystemRoot%"
py.exe -3 -I -B -c "import sys;sys.exit(sys.version_info[:2] < (3,12))" >nul 2>&1
if not errorlevel 1 goto :usepy
python.exe -I -B -c "import sys;sys.exit(sys.version_info[:2] < (3,12))" >nul 2>&1
if errorlevel 1 goto :missing
python.exe -I -B -X utf8 -x "%ENOT_SOURCE%"
goto :finished
:usepy
py.exe -3 -I -B -X utf8 -x "%ENOT_SOURCE%"
:finished
if errorlevel 1 goto :failed
exit /b 0
:missing
echo Не найден Python 3.12 или новее через py.exe и python.exe.
:failed
echo Енот не запустился. Выше указана причина.
pause
exit /b 1
"""
import sys,os,tempfile,zipfile,runpy,io,base64,hashlib,subprocess
from pathlib import Path
pack="""
@DATA@
"""
def main():
    data=base64.b64decode(''.join(pack.split()),validate=True)
    if hashlib.sha256(data).hexdigest()!='@SHA@':
        raise ValueError('Нарушена целостность программы.')
    if sys.version_info<(3,12):raise RuntimeError('Нужен Python 3.12 или новее.')
    check=sys.argv[1:]==['--check']
    if not check and os.name!='nt':raise RuntimeError('Для Windows 10 или 11.')
    if not check and sys.argv[1:]!=['--window']:
        child=subprocess.Popen([sys.executable,'-I','-B','-X','utf8','-x',str(Path(__file__).resolve()),'--window'],
            creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            if child.wait(timeout=.45):raise RuntimeError('Ошибка запуска приложения.')
        except subprocess.TimeoutExpired:pass
        return
    with tempfile.TemporaryDirectory(prefix='Enot45-') as root,zipfile.ZipFile(io.BytesIO(data)) as z:
        for f in ('Енот.pyw','study.py'):
            (Path(root)/f).write_bytes(z.read(f))
        app=runpy.run_path(str(Path(root)/'Енот.pyw'))
        service=app['service']
        if app['APP_VERSION']!='v4.5' or [item['id'] for item in service.unpack_plan()['tasks']]!=[36,38,41,86,129]:
            raise RuntimeError('Проверьте версию программы.')
        if check:
            assert not hasattr(service,'runlesson')
            assert service.sha(base64.b64decode(service.EDITOR))==service.EDITOR_SHA
            print('OK 4.5')
            return
        app['run']()
try:main()
except Exception as exc:
    if sys.argv[1:]==['--window'] and os.name=='nt':
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,type(exc).__name__+' · '+str(exc),'Енот · Координатор 4.5',16)
    else:raise
'''
blob=template.replace('@DATA@',base64.encodebytes(raw).decode()).replace('@SHA@',sha).replace('\n','\r\n').encode()
with zipfile.ZipFile(dst,'w') as z:z.writestr(zipfile.ZipInfo(launcher,(2026,12,30,14,55,0)),blob,compress_type=zipfile.ZIP_DEFLATED)
with tempfile.TemporaryDirectory() as td,zipfile.ZipFile(dst) as z:
    assert z.testzip() is None and z.namelist()==[launcher]
    root=Path(td)
    for name in [launcher,'Штаб 1.5.cmd','Мой Енот (4.5) ! & ещё.cmd']:
        file=root/'Новая папка'/name
        file.parent.mkdir(exist_ok=True)
        file.write_bytes(z.read(launcher))
        subprocess.run([sys.executable,'-I','-B','-X','utf8','-x',str(file),'--check'],check=True,cwd=root)
        file.unlink()
print(dst.stat().st_size,hashlib.sha256(dst.read_bytes()).hexdigest())
