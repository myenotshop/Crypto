"""Portable Windows wrapper for our fixed 4.3 distribution."""
import base64,hashlib,sys,zipfile
from pathlib import Path
src,dst=map(Path,sys.argv[1:])
body=r'''@echo off & setlocal DisableDelayedExpansion & chcp 65001 >nul & python.exe -I -B -X utf8 -x "%~f0" & if errorlevel 1 (pause & exit /b 1) else (exit /b 0)
import sys,os,io,base64,zipfile,hashlib,subprocess,runpy,tempfile
from pathlib import Path
PACK="""
@DATA@
"""
def main():
    check=sys.argv[1:]==['--check']
    if not check and os.name!='nt':raise RuntimeError('Нужна Windows.')
    if sys.version_info<(3,12):raise RuntimeError('Нужен Python 3.12 или новее.')
    blob=base64.b64decode(''.join(PACK.split()),validate=True)
    if hashlib.sha256(blob).hexdigest()!='@SHA@':raise RuntimeError('Неполный файл программы.')
    if not check and sys.argv[1:]!=['--window']:
        subprocess.Popen([sys.executable,'-I','-B','-X','utf8','-x',str(Path(__file__).resolve()),'--window'],
            creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return
    with tempfile.TemporaryDirectory() as folder,zipfile.ZipFile(io.BytesIO(blob)) as z:
        if z.namelist()!=['Енот.pyw','study.py','Запуск.cmd','Начни здесь.txt']:raise RuntimeError('Повреждена сборка.')
        for name in ['Енот.pyw','study.py']:z.extract(name,folder)
        page=str(Path(folder)/'Енот.pyw')
        if check:
            s=runpy.run_path(page)['service']
            if len(s.unpack_plan()['tasks'])!=137 or s.sha(base64.b64decode(s.EDITOR))!=s.EDITOR_SHA:raise RuntimeError('Ошибка состава')
            print('OK 4.3 / 0.5.19',s.PLAN_SHA)
        else:runpy.run_path(page,run_name='__main__')
try:main()
except Exception as exc:
    if sys.argv[1:]==['--window'] and os.name=='nt':
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,str(exc),'Енот · Ошибка запуска 4.3',16)
    else:raise
'''
data=src.read_bytes()
out=body.replace('@DATA@',base64.encodebytes(data).decode()).replace('@SHA@',hashlib.sha256(data).hexdigest())
dst.write_bytes(out.replace('\n','\r\n').encode('utf8'))
print(dst.name,hashlib.sha256(dst.read_bytes()).hexdigest())
